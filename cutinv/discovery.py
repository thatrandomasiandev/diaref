"""Discovery execution for Cut-Invariant search and update runs."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from .blast import (
    BlastRefusal,
    theta_blast_safe_blastp_argv,
    theta_blast_safe_env,
    theta_blast_safe_makeblastdb_argv,
    validate_blast_argv,
    validate_makeblastdb_argv,
    write_blast_alias,
)
from .contract import ContractRefusal, SearchRequest, refuse_before_search
from .diamond import build_blastp_argv, build_makedb_argv, run_blastp as run_diamond_blastp
from .diamond import run_makedb as run_diamond_makedb
from .halo import reference_halo
from .plan import validate_shard_boundaries
from .records import Record


M8_COLUMNS = 12
DIAMOND_BINARY = "/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"


@dataclass(frozen=True, slots=True)
class DiscoveryIndex:
    """Discovered subject identifiers per query."""

    subjects_by_query: dict[str, set[str]]
    subjects_by_query_index: dict[int, set[int]]
    shard_commands: tuple[Path, ...]


def discover_shards(
    *,
    engine: str,
    query_records: Sequence[Record],
    reference_records: Sequence[Record],
    run_dir: str | os.PathLike[str],
    shard_boundaries: Sequence[tuple[int, int]] | None,
    L: int,
    tau: int = 0,
    query_indices: Iterable[int] | None = None,
    reference_indices: Iterable[int] | None = None,
    output_name: str = "subjects.json",
    label: str = "discovery",
) -> DiscoveryIndex:
    """Run caller-pinned discovery shards and build ``U_q``.

    Shard boundaries are not inferred here.  A missing boundary list refuses
    before any DIAMOND or BLAST+ subprocess is started.
    """

    if tau != 0:
        raise ContractRefusal("nonzero_tripwire_tau", f"tau={tau}")
    if shard_boundaries is None:
        raise ContractRefusal("missing_pin", "explicit shard boundaries are required")

    selected_queries = tuple(range(len(query_records)) if query_indices is None else sorted(set(query_indices)))
    selected_reference = set(range(len(reference_records)) if reference_indices is None else set(reference_indices))
    boundaries = validate_shard_boundaries(len(reference_records), shard_boundaries)

    root = Path(run_dir)
    _ensure_tree(root)
    query_path = root / "discovery" / f"{label}.queries.faa"
    _write_fasta(query_path, query_records, selected_queries)

    by_query: dict[str, set[str]] = {query_records[index].accession: set() for index in selected_queries}
    by_query_index: dict[int, set[int]] = {index: set() for index in selected_queries}
    reference_index = {record.accession: index for index, record in enumerate(reference_records)}
    command_paths: list[Path] = []

    for shard_index, (start, stop) in enumerate(boundaries):
        primary = set(range(start, stop)) & selected_reference
        if not selected_queries or not primary:
            continue
        shard_subjects = sorted((primary | reference_halo(reference_records, primary)) & selected_reference)
        if not shard_subjects:
            continue

        reference_path = root / "discovery" / f"{label}-shard-{shard_index}.faa"
        out_path = root / "discovery" / f"{label}-shard-{shard_index}.m8"
        stderr_path = root / "logs" / f"{label}-{shard_index}.stderr.txt"
        _write_fasta(reference_path, reference_records, shard_subjects)

        query_letters = _letters(query_records, selected_queries)
        reference_letters = _letters(reference_records, shard_subjects)
        n = len(reference_records)
        min_seq_length = _min_sequence_length(reference_records)
        if engine == "diamond":
            argv = _run_diamond_discovery(
                query_path=query_path,
                reference_path=reference_path,
                out_path=out_path,
                stderr_path=stderr_path,
                L=L,
                query_letters=query_letters,
                reference_letters=reference_letters,
                tau=tau,
            )
            alias_path = None
        elif engine == "blast":
            argv, alias_path = _run_blast_discovery(
                root=root,
                query_path=query_path,
                reference_path=reference_path,
                out_path=out_path,
                stderr_path=stderr_path,
                L=L,
                n=n,
                min_seq_length=min_seq_length,
                label=f"{label}-{shard_index}",
            )
        else:
            raise ContractRefusal("command_outside_qualified_set", f"unsupported engine {engine!r}")

        command_path = root / "commands" / f"{label}-{shard_index}.json"
        command_doc: dict[str, object] = {
            "engine": engine,
            "kind": "discovery",
            "argv": argv,
            "L": L,
            "n": n,
            "min_seq_length": min_seq_length,
            "query_letters": query_letters,
            "reference_letters": reference_letters,
            "shard_index": shard_index,
            "shard": [start, stop],
            "primary_subject_indices": sorted(primary),
            "search_subject_indices": shard_subjects,
            "query_indices": list(selected_queries),
            "stderr_log": str(stderr_path.relative_to(root)),
            "out": str(out_path.relative_to(root)),
        }
        if alias_path is not None:
            command_doc["alias"] = str(alias_path.relative_to(root))
        _write_json(command_path, command_doc)
        command_paths.append(command_path)

        for query_id, subject_ids in _parse_m8_targets(out_path).items():
            if query_id not in by_query:
                continue
            by_query[query_id].update(subject_ids)
            query_index = _query_index_by_accession(query_records, query_id)
            by_query_index.setdefault(query_index, set()).update(
                index for subject in subject_ids if (index := reference_index.get(subject)) is not None
            )

    _write_discovery_index(root / "discovery" / output_name, by_query, by_query_index)
    return DiscoveryIndex(by_query, by_query_index, tuple(command_paths))


def _run_diamond_discovery(
    *,
    query_path: Path,
    reference_path: Path,
    out_path: Path,
    stderr_path: Path,
    L: int,
    query_letters: int,
    reference_letters: int,
    tau: int,
) -> tuple[list[str], Path]:
    db_path = reference_path.with_suffix(reference_path.suffix + ".dmnd")
    makedb = build_makedb_argv(diamond=DIAMOND_BINARY, reference=reference_path, database=db_path)
    refuse_before_search(SearchRequest(engine="diamond", argv=makedb, kind="makedb"))
    run_diamond_makedb(diamond=DIAMOND_BINARY, reference=reference_path, database=db_path)
    argv = build_blastp_argv(diamond=DIAMOND_BINARY, database=db_path, query=query_path, out=out_path, L=L)
    refuse_before_search(
        SearchRequest(
            engine="diamond",
            argv=argv,
            reference_letters=reference_letters,
            query_letters=query_letters,
            tau=tau,
        )
    )
    run_diamond_blastp(
        diamond=DIAMOND_BINARY,
        database=db_path,
        query=query_path,
        out=out_path,
        L=L,
        query_letters=query_letters,
        reference_letters=reference_letters,
        stderr_log=stderr_path,
        tau=tau,
    )
    return argv


def _run_blast_discovery(
    *,
    root: Path,
    query_path: Path,
    reference_path: Path,
    out_path: Path,
    stderr_path: Path,
    L: int,
    n: int,
    min_seq_length: int,
    label: str,
) -> list[str]:
    db_path = root / "discovery" / f"{label}.blastdb"
    make_argv = theta_blast_safe_makeblastdb_argv(reference_path, db_path)
    validate_makeblastdb_argv(make_argv)
    _run_subprocess(make_argv, stderr_path=stderr_path, env=theta_blast_safe_env())
    alias_path = write_blast_alias(str(db_path) + ".pal", [db_path.name], n, min_seq_length)
    argv = theta_blast_safe_blastp_argv(db_path, query_path, out_path, L, n)
    validate_blast_argv(argv, L, n)
    _run_subprocess(argv, stderr_path=stderr_path, env=theta_blast_safe_env(), append_stderr=True)
    return argv, alias_path


def _run_subprocess(
    argv: Sequence[str],
    *,
    stderr_path: Path,
    env: Mapping[str, str],
    append_stderr: bool = False,
) -> None:
    stderr_path.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(list(argv), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=dict(env), check=False)
    stderr = completed.stderr.decode(errors="replace")
    mode = "a" if append_stderr else "w"
    with stderr_path.open(mode, encoding="utf-8", newline="\n") as handle:
        handle.write(stderr)
    if completed.returncode != 0:
        raise BlastRefusal(f"BLAST+ command failed with return code {completed.returncode}: {stderr[-400:]}")


def _ensure_tree(root: Path) -> None:
    for name in ("commands", "logs", "discovery", "replay", "delta"):
        (root / name).mkdir(parents=True, exist_ok=True)


def _write_fasta(path: Path, records: Sequence[Record], indices: Iterable[int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        for index in indices:
            record = records[index]
            handle.write(b">" + record.header.encode("utf-8") + b"\n")
            handle.write(record.sequence + b"\n")


def _letters(records: Sequence[Record], indices: Iterable[int]) -> int:
    return sum(len(records[index].sequence) for index in indices)


def _min_sequence_length(records: Sequence[Record]) -> int:
    lengths = [len(record.sequence) for record in records]
    if not lengths:
        raise ContractRefusal("missing_pin", "reference must be non-empty")
    return min(lengths)


def _parse_m8_targets(path: Path) -> dict[str, set[str]]:
    targets: dict[str, set[str]] = {}
    if not path.exists():
        return targets
    with path.open("rb") as handle:
        for raw in handle:
            line = raw.rstrip(b"\r\n")
            if not line:
                continue
            fields = line.split(b"\t")
            if len(fields) < 2:
                raise ValueError(f"m8 row has fewer than two columns: {path}")
            targets.setdefault(fields[0].decode("utf-8"), set()).add(fields[1].decode("utf-8"))
    return targets


def _query_index_by_accession(records: Sequence[Record], accession: str) -> int:
    for index, record in enumerate(records):
        if record.accession == accession:
            return index
    raise KeyError(accession)


def _write_discovery_index(path: Path, by_query: Mapping[str, set[str]], by_query_index: Mapping[int, set[int]]) -> None:
    _write_json(
        path,
        {
            "subjects_by_query": {key: sorted(value) for key, value in sorted(by_query.items())},
            "subjects_by_query_index": {str(key): sorted(value) for key, value in sorted(by_query_index.items())},
        },
    )


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
