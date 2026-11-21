"""Command line interface for Cut-Invariant entry points."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, Sequence

from .check import check_run
from .contract import ContractRefusal
from .discovery import DiscoveryIndex, discover_shards
from .plan import build_group_plans
from .publish import PublicationRefused, publish_groups
from .records import Record, read_fasta
from .replay import GroupReplay, replay_group, write_groups_manifest
from .update import (
    deletion_neighborhood,
    identity_delta,
    letter_halo,
    parse_m8_targets,
    total_letters,
)


RHO_Q = (16, 31)
RHO_E = (48, 36)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "search":
            return _cmd_search(args)
        if args.command == "update":
            return _cmd_update(args)
        if args.command == "check":
            report = check_run(args.run)
            return 0 if report.status == "pass" else 2
    except (ContractRefusal, PublicationRefused, ValueError) as exc:
        out = getattr(args, "out", None) or getattr(args, "run", None)
        if out is not None:
            _write_refusal(Path(out), str(exc))
        print(str(exc), file=sys.stderr)
        return 2
    parser.error("unknown command")
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cutinv")
    subparsers = parser.add_subparsers(dest="command", required=True)

    search = subparsers.add_parser("search")
    search.add_argument("--engine", choices=("diamond", "blast"), required=True)
    search.add_argument("--query", required=True)
    search.add_argument("--reference", required=True)
    search.add_argument("--out", required=True)
    search.add_argument("--groups", type=int, required=True)
    search.add_argument("--shards", help="Explicit shard boundaries, e.g. 0:100,100:250")

    update = subparsers.add_parser("update")
    update.add_argument("--engine", choices=("diamond", "blast"), required=True)
    update.add_argument("--old-query", required=True)
    update.add_argument("--new-query", required=True)
    update.add_argument("--old-reference", required=True)
    update.add_argument("--new-reference", required=True)
    update.add_argument("--old-out", required=True)
    update.add_argument("--out", required=True)
    update.add_argument("--groups", type=int, required=True)
    update.add_argument("--shards", help="Explicit shard boundaries over the new reference, e.g. 0:100,100:250")

    check = subparsers.add_parser("check")
    check.add_argument("--run", required=True)
    return parser


def _cmd_search(args: argparse.Namespace) -> int:
    if args.groups <= 0:
        raise ValueError("refusal.invalid_groups")
    if not args.shards:
        raise ContractRefusal("missing_pin", "explicit shard boundaries are required")

    run_dir = Path(args.out)
    _ensure_tree(run_dir)
    query_records = read_fasta(args.query)
    reference_records = read_fasta(args.reference)
    L = total_letters(reference_records)
    shards = _parse_shards(args.shards)

    discovery = discover_shards(
        engine=args.engine,
        query_records=query_records,
        reference_records=reference_records,
        run_dir=run_dir,
        shard_boundaries=shards,
        L=L,
    )
    per_query_subjects = [discovery.subjects_by_query_index.get(index, set()) for index in range(len(query_records))]
    plans = build_group_plans(
        query_records,
        reference_records,
        per_query_subjects,
        g=args.groups,
        shard_boundaries=shards,
    )
    replays = [
        replay_group(
            engine=args.engine,
            query_records=query_records,
            reference_records=reference_records,
            plan=plan,
            run_dir=run_dir,
            L=L,
        )
        for plan in plans
    ]
    _publish(run_dir, replays, tau=0)
    _write_manifest(
        run_dir,
        {
            "mode": "search",
            "engine": args.engine,
            "query": str(Path(args.query)),
            "reference": str(Path(args.reference)),
            "groups": args.groups,
            "shards": [list(pair) for pair in shards],
            "reference_record_count": len(reference_records),
            "reference_letters": L,
            "tau": 0,
        },
    )
    check_run(run_dir)
    return 0


def _cmd_update(args: argparse.Namespace) -> int:
    if args.groups <= 0:
        raise ValueError("refusal.invalid_groups")
    if not args.shards:
        raise ContractRefusal("missing_pin", "explicit shard boundaries are required")

    run_dir = Path(args.out)
    _ensure_tree(run_dir)
    q0 = read_fasta(args.old_query)
    q1 = read_fasta(args.new_query)
    e0 = read_fasta(args.old_reference)
    e1 = read_fasta(args.new_reference)
    L = total_letters(e1)
    shards = _parse_shards(args.shards)

    ref_delta = identity_delta(e0, e1)
    query_delta = identity_delta(q0, q1)
    delta_plus = set(ref_delta.plus)
    delta_minus = set(ref_delta.minus)
    h_delta_plus = letter_halo(e1, delta_plus, *RHO_E)
    n_delta_minus = deletion_neighborhood(e0, e1, delta_minus, *RHO_E)
    discovery_reference = delta_plus | h_delta_plus | n_delta_minus

    changed_queries = set(query_delta.plus)
    delta_queries = changed_queries | letter_halo(q1, changed_queries, *RHO_Q)
    subset_queries = set(range(len(q1))) - delta_queries

    subset_index = discover_shards(
        engine=args.engine,
        query_records=q1,
        reference_records=e1,
        run_dir=run_dir,
        shard_boundaries=shards,
        L=L,
        query_indices=subset_queries,
        reference_indices=discovery_reference,
        output_name="subset-subjects.json",
        label="discovery-subset",
    )
    full_index = discover_shards(
        engine=args.engine,
        query_records=q1,
        reference_records=e1,
        run_dir=run_dir,
        shard_boundaries=shards,
        L=L,
        query_indices=delta_queries,
        reference_indices=range(len(e1)),
        output_name="full-deltaq-subjects.json",
        label="discovery-full-deltaq",
    )
    _aggregate_m8(run_dir, "discovery-subset", run_dir / "discovery" / "subset.m8")
    _aggregate_m8(run_dir, "discovery-full-deltaq", run_dir / "discovery" / "full-deltaq.m8")

    candidates = _update_candidates(
        q1=q1,
        e1=e1,
        old_out=Path(args.old_out),
        subset_index=subset_index,
        full_index=full_index,
        delta_queries=delta_queries,
    )
    _write_candidate_m8(run_dir / "replay" / "candidate.m8", candidates)
    per_query_subjects = _candidate_indices(q1, e1, candidates)
    _write_subjects_json(run_dir / "discovery" / "subjects.json", candidates, per_query_subjects)

    plans = build_group_plans(
        q1,
        e1,
        per_query_subjects,
        g=args.groups,
        shard_boundaries=shards,
    )
    replays = [
        replay_group(
            engine=args.engine,
            query_records=q1,
            reference_records=e1,
            plan=plan,
            run_dir=run_dir,
            L=L,
        )
        for plan in plans
    ]
    _publish(run_dir, replays, tau=0)

    _write_delta_json(run_dir / "delta" / "reference.json", ref_delta, h_delta_plus, n_delta_minus)
    _write_delta_json(run_dir / "delta" / "query.json", query_delta, set(), delta_queries)
    _write_manifest(
        run_dir,
        {
            "mode": "update",
            "engine": args.engine,
            "old_query": str(Path(args.old_query)),
            "new_query": str(Path(args.new_query)),
            "old_reference": str(Path(args.old_reference)),
            "new_reference": str(Path(args.new_reference)),
            "old_out": str(Path(args.old_out)),
            "groups": args.groups,
            "shards": [list(pair) for pair in shards],
            "reference_record_count": len(e1),
            "reference_letters": L,
            "delta_plus_count": len(delta_plus),
            "delta_minus_count": len(delta_minus),
            "modified_record_count": ref_delta.modified_record_count,
            "H_delta_plus_count": len(h_delta_plus),
            "N_delta_minus_count": len(n_delta_minus),
            "tau": 0,
        },
    )
    check_run(run_dir)
    return 0


def _update_candidates(
    *,
    q1: Sequence[Record],
    e1: Sequence[Record],
    old_out: Path,
    subset_index: DiscoveryIndex,
    full_index: DiscoveryIndex,
    delta_queries: set[int],
) -> dict[str, set[str]]:
    # Use the reviewed parser for old rows; discovery targets come from fresh indices.
    old_targets = parse_m8_targets(old_out)
    e1_ids = {record.accession for record in e1}
    candidates: dict[str, set[str]] = {}
    for index, record in enumerate(q1):
        if index in delta_queries:
            candidates[record.accession] = set(full_index.subjects_by_query.get(record.accession, set())) & e1_ids
        else:
            candidates[record.accession] = (
                set(old_targets.get(record.accession, set())) & e1_ids
            ) | (set(subset_index.subjects_by_query.get(record.accession, set())) & e1_ids)
    return candidates


def _publish(run_dir: Path, replays: Sequence[GroupReplay], tau: int) -> None:
    if tau != 0:
        raise PublicationRefused("refusal.nonzero_tripwire_tau")
    write_groups_manifest(run_dir / "replay" / "groups.json", replays)
    body = publish_groups([group.publish_group for group in replays], tau=tau)
    (run_dir / "published.m8").write_bytes(body)


def _candidate_indices(
    query_records: Sequence[Record],
    reference_records: Sequence[Record],
    candidates: dict[str, set[str]],
) -> list[set[int]]:
    reference_index = {record.accession: index for index, record in enumerate(reference_records)}
    per_query: list[set[int]] = []
    for query in query_records:
        per_query.append({reference_index[subject] for subject in candidates.get(query.accession, set()) if subject in reference_index})
    return per_query


def _aggregate_m8(run_dir: Path, label: str, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    body = bytearray()
    for path in sorted((run_dir / "discovery").glob(f"{label}-shard-*.m8")):
        body.extend(path.read_bytes())
    out.write_bytes(bytes(body))


def _write_manifest(run_dir: Path, fields: dict[str, object]) -> None:
    fields.update(
        {
            "development_exact_is_not_O1": True,
            "O1": "open",
            "O6_global_dependency": "open",
            "O8": "open",
            "O9": "open",
        }
    )
    _write_json(run_dir / "manifest.json", fields)


def _write_delta_json(path: Path, delta: object, first_context: Iterable[int], second_context: Iterable[int]) -> None:
    _write_json(
        path,
        {
            "minus": sorted(getattr(delta, "minus")),
            "plus": sorted(getattr(delta, "plus")),
            "modified_minus": sorted(getattr(delta, "modified_minus")),
            "modified_plus": sorted(getattr(delta, "modified_plus")),
            "modified_record_count": getattr(delta, "modified_record_count"),
            "context_a": sorted(first_context),
            "context_b": sorted(second_context),
        },
    )


def _write_candidate_m8(path: Path, candidates: dict[str, set[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        for query in sorted(candidates):
            for subject in sorted(candidates[query]):
                handle.write(f"{query}\t{subject}\n".encode("utf-8"))


def _write_subjects_json(path: Path, candidates: dict[str, set[str]], per_query_subjects: Sequence[set[int]]) -> None:
    _write_json(
        path,
        {
            "subjects_by_query": {key: sorted(value) for key, value in sorted(candidates.items())},
            "subjects_by_query_index": {str(index): sorted(value) for index, value in enumerate(per_query_subjects)},
        },
    )


def _parse_shards(text: str) -> list[tuple[int, int]]:
    boundaries: list[tuple[int, int]] = []
    for chunk in text.split(","):
        if ":" not in chunk:
            raise ContractRefusal("missing_pin", "shards must use start:stop pairs")
        start_text, stop_text = chunk.split(":", 1)
        try:
            start = int(start_text)
            stop = int(stop_text)
        except ValueError as exc:
            raise ContractRefusal("missing_pin", "shards must be integer start:stop pairs") from exc
        boundaries.append((start, stop))
    if not boundaries:
        raise ContractRefusal("missing_pin", "explicit shard boundaries are required")
    return boundaries


def _ensure_tree(run_dir: Path) -> None:
    for relative in ("commands", "logs", "discovery", "replay", "delta"):
        (run_dir / relative).mkdir(parents=True, exist_ok=True)


def _write_refusal(run_dir: Path, reason: str) -> None:
    _ensure_tree(run_dir)
    normalized = reason if reason.startswith("refusal.") else f"refusal.{reason}"
    _write_json(
        run_dir / "check.json",
        {
            "status": "refused",
            "reasons": [normalized],
        },
    )


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(main())
