"""Grouped replay execution for Cut-Invariant runs."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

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
from .plan import GroupPlan
from .publish import PublishGroup
from .records import Record


DIAMOND_BINARY = "/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"


@dataclass(frozen=True, slots=True)
class GroupReplay:
    """Replay output and publication metadata for one primary query group."""

    group_index: int
    rows: tuple[bytes, ...]
    publish_group: PublishGroup
    command_path: Path
    out_path: Path


def replay_group(
    *,
    engine: str,
    query_records: Sequence[Record],
    reference_records: Sequence[Record],
    plan: GroupPlan,
    run_dir: str | os.PathLike[str],
    L: int,
    tau: int = 0,
) -> GroupReplay:
    """Run exactly one replay search subprocess for ``plan``."""

    if tau != 0:
        raise ContractRefusal("nonzero_tripwire_tau", f"tau={tau}")

    root = Path(run_dir)
    for name in ("commands", "logs", "replay"):
        (root / name).mkdir(parents=True, exist_ok=True)

    query_path = root / "replay" / f"group-{plan.group_index}.queries.faa"
    reference_path = root / "replay" / f"group-{plan.group_index}.subjects.faa"
    out_path = root / "replay" / f"group-{plan.group_index}.m8"
    stderr_path = root / "logs" / f"replay-{plan.group_index}.stderr.txt"
    _write_fasta(query_path, query_records, plan.replay_queries)
    _write_fasta(reference_path, reference_records, plan.replay_subjects)

    query_letters = _letters(query_records, plan.replay_queries)
    reference_letters = _letters(reference_records, plan.replay_subjects)
    n = len(reference_records)
    min_seq_length = _min_sequence_length(reference_records)

    if engine == "diamond":
        argv = _run_diamond_replay(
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
        argv, alias_path = _run_blast_replay(
            root=root,
            query_path=query_path,
            reference_path=reference_path,
            out_path=out_path,
            stderr_path=stderr_path,
            L=L,
            n=n,
            min_seq_length=min_seq_length,
            group_index=plan.group_index,
        )
    else:
        raise ContractRefusal("command_outside_qualified_set", f"unsupported engine {engine!r}")

    primary_query_ids = tuple(query_records[index].accession for index in plan.primary_queries)
    candidate_subject_ids = tuple(reference_records[index].accession for index in plan.candidate_subjects)
    rows = tuple(_read_rows(out_path))
    publish_group = PublishGroup(
        rows=rows,
        queries=frozenset(primary_query_ids),
        subjects=frozenset(candidate_subject_ids),
        query_order=primary_query_ids,
    )

    command_path = root / "commands" / f"replay-{plan.group_index}.json"
    command_doc: dict[str, object] = {
        "engine": engine,
        "kind": "replay",
        "argv": argv,
        "L": L,
        "n": n,
        "min_seq_length": min_seq_length,
        "query_letters": query_letters,
        "reference_letters": reference_letters,
        "group_index": plan.group_index,
        "range": [plan.start, plan.stop],
        "primary_queries": list(plan.primary_queries),
        "replay_queries": list(plan.replay_queries),
        "candidate_subjects": list(plan.candidate_subjects),
        "replay_subjects": list(plan.replay_subjects),
        "query_order": list(primary_query_ids),
        "query_ids": list(primary_query_ids),
        "subject_ids": list(candidate_subject_ids),
        "stderr_log": str(stderr_path.relative_to(root)),
        "out": str(out_path.relative_to(root)),
    }
    if alias_path is not None:
        command_doc["alias"] = str(alias_path.relative_to(root))
    _write_json(command_path, command_doc)

    return GroupReplay(plan.group_index, rows, publish_group, command_path, out_path)


def write_groups_manifest(path: str | os.PathLike[str], groups: Sequence[GroupReplay]) -> None:
    """Record the replay group order and publication inputs."""

    _write_json(
        Path(path),
        {
            "groups": [
                {
                    "group_index": group.group_index,
                    "query_order": list(group.publish_group.query_order),
                    "query_ids": sorted(group.publish_group.queries),
                    "subject_ids": sorted(group.publish_group.subjects),
                    "replay_out": str(group.out_path.name),
                }
                for group in groups
            ]
        },
    )


def _run_diamond_replay(
    *,
    query_path: Path,
    reference_path: Path,
    out_path: Path,
    stderr_path: Path,
    L: int,
    query_letters: int,
    reference_letters: int,
    tau: int,
) -> list[str]:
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


def _run_blast_replay(
    *,
    root: Path,
    query_path: Path,
    reference_path: Path,
    out_path: Path,
    stderr_path: Path,
    L: int,
    n: int,
    min_seq_length: int,
    group_index: int,
) -> tuple[list[str], Path]:
    db_path = root / "replay" / f"group-{group_index}.blastdb"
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


def _write_fasta(path: Path, records: Sequence[Record], indices: Sequence[int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        for index in indices:
            record = records[index]
            handle.write(b">" + record.header.encode("utf-8") + b"\n")
            handle.write(record.sequence + b"\n")


def _letters(records: Sequence[Record], indices: Sequence[int]) -> int:
    return sum(len(records[index].sequence) for index in indices)


def _min_sequence_length(records: Sequence[Record]) -> int:
    lengths = [len(record.sequence) for record in records]
    if not lengths:
        raise ContractRefusal("missing_pin", "reference must be non-empty")
    return min(lengths)


def _read_rows(path: Path) -> list[bytes]:
    if not path.exists():
        return []
    with path.open("rb") as handle:
        return [line.rstrip(b"\r\n") + b"\n" for line in handle if line.strip()]


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
