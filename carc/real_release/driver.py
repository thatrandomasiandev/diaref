#!/usr/bin/env python3
"""Real-release incremental test: Swiss-Prot 2026_03 → 2026_04.

full: cutinv discovery/replay/publish with maintained W ∪ H_ρE(W); cross-check
via carc/s2b_rev_nwindow one_cell_rev. reuse_only / no_halo as registered.
Stock θ_nr without --dbsize; 2026_04 stock twice for O8.

Usage:
  python3 -I carc/real_release/driver.py --self-check
  python3 -I carc/real_release/driver.py OUT DIAMOND
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

LABEL = "REAL_RELEASE"
G = 4
E0_PATH = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
E0_MD5 = "bc9d398533e6df582b563c6c03093bd0"
E0_N = 575748
E0_L = 209017843
E1_PATH = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/swissprot-fallback-list/"
    "uniprot_sprot_current.fasta.gz"
)
E1_MD5 = "1be1a2a9a44d67f799bac78caa005a10"
E1_N = 576073
E1_L = 209202719
CHURN = {"added": 332, "removed": 7, "modified": 25}
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
SENTENCES = (
    "The full cell has d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "d >= 1 on at least one workload, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "Both workloads with d = 0 is UNEXERCISED, not a pass.",
    "The driver does not edit the command and does not rerun the cell.",
    "Timings are development timing, not a claim.",
)


def install_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    entries = [
        str(root),
        str(root / "engineering"),
        str(root / "halo"),
        str(root / "nrec"),
    ]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries
    return root


ROOT = install_path()

import fast_update  # noqa: E402
import nrec as maintained_nrec  # noqa: E402
from carc.s2b import driver as s2b  # noqa: E402
from carc.s2b_flip import driver as flip  # noqa: E402
from carc.s2b_rev_nwindow import driver as nwindow  # noqa: E402


class Stop(Exception):
    """Registered stop: O8, full d≠0, or executor≠driver."""


def refuse_shared() -> None:
    root = Path(__file__).resolve().parents[2]
    if root.resolve() == SHARED.resolve():
        raise s2b.Invalid("refusing the shared checkout")


def require_prediction(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    missing = [s for s in SENTENCES if s not in text]
    if missing:
        raise s2b.Invalid(f"PREDICTION.md lacks: {missing}")


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_release(path: Path, md5: str, n: int, letters: int, tag: str) -> list:
    if not path.is_file():
        raise s2b.Invalid(f"missing {tag}: {path}")
    if md5_file(path) != md5:
        raise s2b.Invalid(f"{tag} md5 drifted")
    records = fast_update.read_fasta_fast(path)
    if len(records) != n:
        raise s2b.Invalid(f"{tag} n={len(records)} expected {n}")
    if s2b.letter_total(records) != letters:
        raise s2b.Invalid(f"{tag} L drifted")
    return records


def to_cutinv_records(records: list) -> list:
    from cutinv.records import Record as CutRecord

    out = []
    for accession, header, sequence in records:
        if isinstance(sequence, bytes):
            seq = sequence
        else:
            seq = sequence.encode("ascii")
        out.append(CutRecord(accession=accession, header=header, sequence=seq))
    return out


def maintained_W(e0: list, e1: list, radii: flip.Radii) -> set[int]:
    sel = maintained_nrec.selection(e0, e1, radii.before_e, radii.after_e)
    return set(sel["delta"]) | set(sel["n_rec"])


def discovery_letters(e1: list, indices: set[int]) -> int:
    return s2b.letter_total(e1, sorted(indices))


def stock_search(
    *,
    binary: Path,
    out: Path,
    tag: str,
    queries: list,
    query_path: Path,
    db: Path,
    db_letters: int,
) -> tuple[bytes, float]:
    q_letters = s2b.letter_total(queries)
    body, wall = s2b.search(
        binary,
        db,
        query_path,
        out / f"{tag}.m8",
        out / f"{tag}_tmp",
        dbsize=None,
        db_letters=db_letters,
        query_letters=q_letters,
        tag=tag,
    )
    return body, wall


def run_reuse_only(
    *,
    binary: Path,
    directory: Path,
    radii: flip.Radii,
    e1: list,
    queries: list,
    l1: int,
    stock_old: bytes,
    stock_new: bytes,
    db_cache: dict,
) -> dict:
    """Old targets ∩ E1 only; no discovery; replay and publish via s2b path."""
    directory.mkdir(parents=True, exist_ok=True)
    e1_ids = {record[0] for record in e1}
    old_targets = s2b.targets_of(stock_old, None)
    u_q = {
        record[0]: set(old_targets.get(record[0], set())) & e1_ids for record in queries
    }
    started = time.perf_counter()
    groups = s2b.group_ranges(len(queries), G)
    index_new = {record[0]: index for index, record in enumerate(e1)}
    replay_bodies: list[bytes] = []
    for group_index, (start, end) in enumerate(groups):
        members = set(range(start, end))
        query_idx = sorted(
            members | nwindow.letter_halo(queries, members, radii.before_q, radii.after_q)
        )
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise s2b.Unresolved(sorted(unknown)[0])
        ref_seeds = {index_new[subject] for subject in u_g}
        ref_idx = (
            sorted(
                ref_seeds
                | nwindow.letter_halo(e1, ref_seeds, radii.before_e, radii.after_e)
            )
            if u_g
            else []
        )
        group_dir = directory / f"g{group_index}"
        if not query_idx or not ref_idx:
            replay_bodies.append(b"")
            continue
        ref_letters = s2b.letter_total(e1, ref_idx)
        s2b.require_db_fence(ref_letters, f"reuse_only g{group_index}")
        qfa = group_dir / "q.faa"
        rfa = group_dir / "r.faa"
        s2b.write_fasta(queries, query_idx, qfa)
        s2b.write_fasta(e1, ref_idx, rfa)
        rdb = group_dir / "db"
        flip.ensure_database(
            binary, rfa, rdb, group_dir / "makedb_tmp", group_dir / "makedb.log", db_cache
        )
        body, _wall = s2b.search(
            binary,
            rdb,
            qfa,
            group_dir / "out.m8",
            group_dir / "tmp",
            dbsize=l1,
            db_letters=ref_letters,
            query_letters=s2b.letter_total(queries, query_idx),
            tag=f"reuse_only g{group_index}",
        )
        replay_bodies.append(body)
    candidate, tau = s2b.candidate_bytes(replay_bodies, groups, queries, u_q)
    cpu_s = time.perf_counter() - started
    (directory / "candidate.m8").write_bytes(candidate)
    delta = s2b.compare.multiset_delta(stock_new, candidate)
    return {
        "plan": "reuse_only",
        "body": candidate,
        "tau": tau,
        "cpu_seconds_update": cpu_s,
        "sum_q_abs_U": sum(len(v) for v in u_q.values()),
        "n_queries_nonempty_U": sum(1 for v in u_q.values() if v),
        "ordered_equal": s2b.compare.ordered_equal(stock_new, candidate),
        "publication_equals_stock": delta["d"] == 0
        and s2b.compare.ordered_equal(stock_new, candidate),
        **delta,
    }


def run_no_halo(
    *,
    binary: Path,
    directory: Path,
    radii: flip.Radii,
    e0: list,
    e1: list,
    queries: list,
    l1: int,
    e1_db: Path,
    stock_old: bytes,
    stock_new: bytes,
    db_cache: dict,
) -> dict:
    """Discovery on W only (omit H(W)); keep subjects in W."""
    directory.mkdir(parents=True, exist_ok=True)
    w = maintained_W(e0, e1, radii)
    # Temporarily reuse one_cell_rev machinery by forcing disc = W via a local path.
    e1_ids = {record[0] for record in e1}
    w_names = {e1[i][0] for i in w}
    disc_idx = sorted(w)
    changed = flip.delta_q(queries, queries, radii)
    started = time.perf_counter()
    if changed:
        raise s2b.Execution("no_halo expects Q0=Q1 (empty query delta)")
    rest = list(range(len(queries)))
    if disc_idx and rest:
        disc_letters = s2b.letter_total(e1, disc_idx)
        s2b.require_db_fence(disc_letters, "no_halo discovery")
        disc_fa = directory / "disc.faa"
        s2b.write_fasta(e1, disc_idx, disc_fa)
        disc_db = directory / "disc_db"
        flip.ensure_database(
            binary, disc_fa, disc_db, directory / "disc_makedb_tmp", directory / "disc_makedb.log", db_cache
        )
        query_fa = directory / "disc_q.faa"
        s2b.write_fasta(queries, rest, query_fa)
        body, _wall = s2b.search(
            binary,
            disc_db,
            query_fa,
            directory / "disc.m8",
            directory / "disc_tmp",
            dbsize=l1,
            db_letters=disc_letters,
            query_letters=s2b.letter_total(queries, rest),
            tag="no_halo discovery",
        )
        raw_targets = s2b.targets_of(body, e1_ids)
        subset_targets = {
            query: {subject for subject in subjects if subject in w_names}
            for query, subjects in raw_targets.items()
        }
        subset_targets = {q: s for q, s in subset_targets.items() if s}
    else:
        subset_targets = {}
    old_targets = s2b.targets_of(stock_old, None)
    u_q = s2b.build_u(queries, changed, e1_ids, old_targets, subset_targets, {})
    groups = s2b.group_ranges(len(queries), G)
    partition = s2b.Partition(e0, e1, modifications_are_retained=False)
    replay_bodies: list[bytes] = []
    for group_index, (start, end) in enumerate(groups):
        members = set(range(start, end))
        query_idx = sorted(
            members | nwindow.letter_halo(queries, members, radii.before_q, radii.after_q)
        )
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise s2b.Unresolved(sorted(unknown)[0])
        ref_seeds = {partition.index_new[subject] for subject in u_g}
        ref_idx = (
            sorted(
                ref_seeds
                | nwindow.letter_halo(e1, ref_seeds, radii.before_e, radii.after_e)
            )
            if u_g
            else []
        )
        group_dir = directory / f"g{group_index}"
        if not query_idx or not ref_idx:
            replay_bodies.append(b"")
            continue
        ref_letters = s2b.letter_total(e1, ref_idx)
        s2b.require_db_fence(ref_letters, f"no_halo g{group_index}")
        qfa = group_dir / "q.faa"
        rfa = group_dir / "r.faa"
        s2b.write_fasta(queries, query_idx, qfa)
        s2b.write_fasta(e1, ref_idx, rfa)
        rdb = group_dir / "db"
        flip.ensure_database(
            binary, rfa, rdb, group_dir / "makedb_tmp", group_dir / "makedb.log", db_cache
        )
        body, _wall = s2b.search(
            binary,
            rdb,
            qfa,
            group_dir / "out.m8",
            group_dir / "tmp",
            dbsize=l1,
            db_letters=ref_letters,
            query_letters=s2b.letter_total(queries, query_idx),
            tag=f"no_halo g{group_index}",
        )
        replay_bodies.append(body)
    candidate, tau = s2b.candidate_bytes(replay_bodies, groups, queries, u_q)
    cpu_s = time.perf_counter() - started
    (directory / "candidate.m8").write_bytes(candidate)
    delta = s2b.compare.multiset_delta(stock_new, candidate)
    return {
        "plan": "no_halo",
        "body": candidate,
        "tau": tau,
        "cpu_seconds_update": cpu_s,
        "abs_W": len(w),
        "abs_disc": len(disc_idx),
        "disc_letters": discovery_letters(e1, set(disc_idx)),
        "sum_q_abs_U": sum(len(v) for v in u_q.values()),
        "n_queries_nonempty_U": sum(1 for v in u_q.values() if v),
        "ordered_equal": s2b.compare.ordered_equal(stock_new, candidate),
        "publication_equals_stock": delta["d"] == 0
        and s2b.compare.ordered_equal(stock_new, candidate),
        **delta,
    }


def run_cutinv_full(
    *,
    directory: Path,
    radii: flip.Radii,
    e0: list,
    e1: list,
    queries: list,
    stock_old: bytes,
    stock_new: bytes,
) -> dict:
    """Executor full cell: cutinv discovery/replay/publish with W ∪ H(W)."""
    from cutinv.check import check_run
    from cutinv.cli import _publish, _write_candidate_m8, _write_subjects_json
    from cutinv.discovery import discover_shards
    from cutinv.plan import build_group_plans
    from cutinv.replay import replay_group
    from cutinv.update import parse_m8_targets

    directory.mkdir(parents=True, exist_ok=True)
    for relative in ("commands", "logs", "discovery", "replay", "delta"):
        (directory / relative).mkdir(parents=True, exist_ok=True)

    q_cut = to_cutinv_records(queries)
    e0_cut = to_cutinv_records(e0)
    e1_cut = to_cutinv_records(e1)
    l1 = sum(len(r.sequence) for r in e1_cut)
    if l1 != E1_L:
        raise s2b.Execution(f"cutinv L(E1)={l1} != {E1_L}")

    w = maintained_W(e0, e1, radii)
    disc = nwindow.maintained_discovery_db(e1, w, radii)
    w_names = {e1[i][0] for i in w}
    shards = [(0, len(e1_cut))]

    # Persist old stock for parse_m8_targets.
    old_out = directory / "old_stock.m8"
    old_out.write_bytes(stock_old)

    started = time.perf_counter()
    subset_index = discover_shards(
        engine="diamond",
        query_records=q_cut,
        reference_records=e1_cut,
        run_dir=directory,
        shard_boundaries=shards,
        L=l1,
        query_indices=range(len(q_cut)),
        reference_indices=disc,
        output_name="subset-subjects.json",
        label="discovery-subset",
    )
    # Keep subjects in W.
    filtered: dict[str, set[str]] = {}
    for query, subjects in subset_index.subjects_by_query.items():
        kept = {s for s in subjects if s in w_names}
        if kept:
            filtered[query] = kept

    old_targets = parse_m8_targets(old_out)
    e1_ids = {r.accession for r in e1_cut}
    candidates: dict[str, set[str]] = {}
    for record in q_cut:
        candidates[record.accession] = (
            set(old_targets.get(record.accession, set())) & e1_ids
        ) | (set(filtered.get(record.accession, set())) & e1_ids)

    _write_candidate_m8(directory / "replay" / "candidate.m8", candidates)
    ref_index = {r.accession: i for i, r in enumerate(e1_cut)}
    per_query_subjects = [
        {ref_index[s] for s in candidates.get(q.accession, set()) if s in ref_index}
        for q in q_cut
    ]
    _write_subjects_json(directory / "discovery" / "subjects.json", candidates, per_query_subjects)

    plans = build_group_plans(q_cut, e1_cut, per_query_subjects, g=G, shard_boundaries=shards)
    replays = [
        replay_group(
            engine="diamond",
            query_records=q_cut,
            reference_records=e1_cut,
            plan=plan,
            run_dir=directory,
            L=l1,
        )
        for plan in plans
    ]
    _publish(directory, replays, tau=0)
    (directory / "manifest.json").write_text(
        json.dumps(
            {
                "mode": "update",
                "engine": "diamond",
                "plan": "full_W_union_H",
                "groups": G,
                "shards": [[0, len(e1_cut)]],
                "reference_record_count": len(e1_cut),
                "reference_letters": l1,
                "abs_W": len(w),
                "abs_W_union_H": len(disc),
                "tau": 0,
                "development_exact_is_not_O1": True,
                "O1": "open",
                "O6_global_dependency": "open",
                "O8": "open",
                "O9": "open",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    report = check_run(directory)
    if report.status != "pass":
        raise s2b.Execution(f"cutinv check refused: {report.reasons}")
    cpu_s = time.perf_counter() - started

    published = (directory / "published.m8").read_bytes()
    delta = s2b.compare.multiset_delta(stock_new, published)
    u_q = candidates
    disc_letters = discovery_letters(e1, disc)
    return {
        "plan": "full",
        "executor": "cutinv",
        "body": published,
        "cpu_seconds_update": cpu_s,
        "abs_W": len(w),
        "abs_W_union_H": len(disc),
        "disc_letters": disc_letters,
        "disc_fraction_of_L": disc_letters / float(l1),
        "sum_q_abs_U": sum(len(v) for v in u_q.values()),
        "n_queries_nonempty_U": sum(1 for v in u_q.values() if v),
        "ordered_equal": s2b.compare.ordered_equal(stock_new, published),
        "publication_equals_stock": delta["d"] == 0
        and s2b.compare.ordered_equal(stock_new, published),
        **delta,
    }


def differing_lines_report(stock: bytes, body: bytes, limit: int = 20) -> list[str]:
    """RDEL §1 style: sample unmatched lines from the multiset delta."""
    from collections import Counter

    left = Counter(s2b.compare.lines_of(stock))
    right = Counter(s2b.compare.lines_of(body))
    only_stock = []
    only_body = []
    for line, count in (left - right).items():
        only_stock.extend([line] * count)
    for line, count in (right - left).items():
        only_body.extend([line] * count)
    report = []
    for line in only_stock[:limit]:
        report.append(f"only_stock\t{line}")
    for line in only_body[:limit]:
        report.append(f"only_body\t{line}")
    report.append(f"only_stock_count={len(only_stock)} only_body_count={len(only_body)}")
    return report


def run_measurement(out: Path, binary: Path) -> int:
    refuse_shared()
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    radii = nwindow.radii_from_context()
    if (radii.before_q, radii.after_q, radii.before_e, radii.after_e) != (16, 31, 48, 36):
        raise s2b.Invalid(f"unexpected radii {radii}")

    e0 = load_release(E0_PATH, E0_MD5, E0_N, E0_L, "2026_03")
    e1 = load_release(E1_PATH, E1_MD5, E1_N, E1_L, "2026_04")
    w = maintained_W(e0, e1, radii)
    disc = nwindow.maintained_discovery_db(e1, w, radii)

    out.mkdir(parents=True, exist_ok=True)
    nwindow.create_work_root(out)
    db_cache: dict = {}

    e0_fa = out / "E0_2026_03.faa"
    e1_fa = out / "E1_2026_04.faa"
    nwindow.write_faa(e0_fa, e0)
    nwindow.write_faa(e1_fa, e1)
    e0_db = out / "db" / "e0"
    e1_db = out / "db" / "e1"
    flip.ensure_database(binary, e0_fa, e0_db, out / "db" / "e0_tmp", out / "db" / "e0.log", db_cache)
    flip.ensure_database(binary, e1_fa, e1_db, out / "db" / "e1_tmp", out / "db" / "e1.log", db_cache)

    workloads = []
    for name, path, md5 in s2b.WORKLOADS:
        records = fast_update.read_fasta_fast(path)
        workloads.append((name, Path(path), records))

    payload = {
        "label": LABEL,
        "registered": True,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "s3": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "pair": {
            "old": {"release": "2026_03", "md5": E0_MD5, "n": E0_N, "L": E0_L},
            "new": {"release": "2026_04", "md5": E1_MD5, "n": E1_N, "L": E1_L},
            "churn": CHURN,
        },
        "radii": {
            "before_q": radii.before_q,
            "after_q": radii.after_q,
            "before_e": radii.before_e,
            "after_e": radii.after_e,
        },
        "W": {"abs_W": len(w), "abs_W_union_H": len(disc)},
        "workloads": {},
        "outcome": "prediction_holds",
        "timing_label": "development timing, not a claim",
    }

    try:
        for name, path, queries in workloads:
            qfa = out / f"queries_{name}.faa"
            s2b.write_fasta(queries, list(range(len(queries))), qfa)
            stock_dir = out / "stock" / name
            stock_dir.mkdir(parents=True, exist_ok=True)

            stock_old, wall_old = stock_search(
                binary=binary,
                out=stock_dir,
                tag="2026_03",
                queries=queries,
                query_path=qfa,
                db=e0_db,
                db_letters=E0_L,
            )
            stock_new_a, wall_new_a = stock_search(
                binary=binary,
                out=stock_dir,
                tag="2026_04_a",
                queries=queries,
                query_path=qfa,
                db=e1_db,
                db_letters=E1_L,
            )
            stock_new_b, wall_new_b = stock_search(
                binary=binary,
                out=stock_dir,
                tag="2026_04_b",
                queries=queries,
                query_path=qfa,
                db=e1_db,
                db_letters=E1_L,
            )
            if stock_new_a != stock_new_b:
                raise Stop(f"O8: stock 2026_04 replicates differ for {name}")
            stock_new = stock_new_a

            # full: cutinv executor
            cut = run_cutinv_full(
                directory=out / name / "full_cutinv",
                radii=radii,
                e0=e0,
                e1=e1,
                queries=queries,
                stock_old=stock_old,
                stock_new=stock_new,
            )
            if cut["d"] != 0:
                report = differing_lines_report(stock_new, cut["body"])
                (out / name / "full_cutinv" / "DIFF_LINES.txt").write_text(
                    "\n".join(report) + "\n", encoding="utf-8"
                )
                raise Stop(f"registered failure: full cutinv {name} d={cut['d']}")

            # full: s2b_rev_nwindow cross-check
            nw = nwindow.one_cell_rev(
                binary=binary,
                out=out / name,
                workload="full_nwindow",
                mode="main",
                radii=radii,
                e0=e0,
                e1=e1,
                queries=queries,
                l1=E1_L,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
                blind_modified=False,
            )
            nw_body = (out / name / "full_nwindow" / "main" / "candidate.m8").read_bytes()
            if nw_body != cut["body"]:
                raise Stop(
                    f"executor≠driver on full {name}: "
                    f"cutinv_sha256={hashlib.sha256(cut['body']).hexdigest()} "
                    f"nwindow_sha256={hashlib.sha256(nw_body).hexdigest()}"
                )
            if nw["d"] != 0:
                raise Stop(f"registered failure: full nwindow {name} d={nw['d']}")

            reuse = run_reuse_only(
                binary=binary,
                directory=out / name / "reuse_only",
                radii=radii,
                e1=e1,
                queries=queries,
                l1=E1_L,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )
            no_halo = run_no_halo(
                binary=binary,
                directory=out / name / "no_halo",
                radii=radii,
                e0=e0,
                e1=e1,
                queries=queries,
                l1=E1_L,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )

            def verdict(plan: str, row: dict) -> str:
                if plan == "full":
                    if (
                        row["d"] == 0
                        and row["ordered_equal"]
                        and row["publication_equals_stock"]
                    ):
                        return "PASS"
                    return "FAIL"
                if plan == "reuse_only":
                    if row["d"] >= 1:
                        return "EXERCISED"
                    return "UNEXERCISED"
                return "exploratory"

            payload["workloads"][name] = {
                "query_path": str(path),
                "n_queries": len(queries),
                "stock_replicate_equal": True,
                "stock_cpu_seconds": {
                    "2026_03": wall_old,
                    "2026_04_a": wall_new_a,
                    "2026_04_b": wall_new_b,
                    "label": "development timing, not a claim",
                },
                "measurements": {
                    "abs_W": len(w),
                    "abs_W_union_H": len(disc),
                    "W_union_H_letters": discovery_letters(e1, disc),
                    "W_union_H_fraction_of_L": discovery_letters(e1, disc) / float(E1_L),
                    "sum_q_abs_U_full": cut["sum_q_abs_U"],
                    "n_queries_nonempty_U_full": cut["n_queries_nonempty_U"],
                    "cpu_seconds_update_full": cut["cpu_seconds_update"],
                    "cpu_seconds_stock_2026_04": wall_new_a,
                    "timing_label": "development timing, not a claim",
                },
                "cells": {
                    "full": {
                        "d": cut["d"],
                        "ordered_equal": cut["ordered_equal"],
                        "publication_equals_stock": cut["publication_equals_stock"],
                        "executor_equals_driver": True,
                        "nwindow_d": nw["d"],
                        "verdict": verdict("full", cut),
                    },
                    "reuse_only": {
                        "d": reuse["d"],
                        "ordered_equal": reuse["ordered_equal"],
                        "publication_equals_stock": reuse["publication_equals_stock"],
                        "verdict": verdict("reuse_only", reuse),
                    },
                    "no_halo": {
                        "d": no_halo["d"],
                        "ordered_equal": no_halo["ordered_equal"],
                        "publication_equals_stock": no_halo["publication_equals_stock"],
                        "verdict": verdict("no_halo", no_halo),
                    },
                },
            }

        reuse_ds = [
            payload["workloads"][name]["cells"]["reuse_only"]["d"] for name, _, _ in workloads
        ]
        if all(d == 0 for d in reuse_ds):
            payload["reuse_only_status"] = "UNEXERCISED"
        elif any(d >= 1 for d in reuse_ds):
            payload["reuse_only_status"] = "EXERCISED"
        else:
            payload["reuse_only_status"] = "unexpected"

    except Stop as exc:
        payload["outcome"] = "stopped"
        payload["stop_reason"] = str(exc)
        (out / "result.json").write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"real-release: STOP: {exc}", file=sys.stderr)
        return 2

    (out / "result.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("real-release: prediction_holds")
    return 0


def self_check() -> None:
    refuse_shared()
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    protocol = (Path(__file__).resolve().parent / "PROTOCOL.md").read_text(encoding="utf-8")
    for needle in (
        "2026_03",
        "2026_04",
        "bc9d398533e6df582b563c6c03093bd0",
        "1be1a2a9a44d67f799bac78caa005a10",
        "209202719",
        "cutinv",
        "s2b_rev_nwindow",
        "development timing, not a claim",
        "Do not touch S3",
    ):
        if needle not in protocol:
            raise AssertionError(f"PROTOCOL.md missing {needle!r}")

    # Tiny maintained W sanity (no DIAMOND).
    old = [(f"a{i}", f"a{i}", "A" * 80) for i in range(10)]
    new = list(old)
    new[5] = ("a5", "a5", "B" * 80)
    new.append(("z", "z", "Z" * 80))
    radii = flip.Radii(16, 31, 48, 36, "self-check")
    ctx = nwindow.radii_from_context()
    if (ctx.before_q, ctx.after_q, ctx.before_e, ctx.after_e) != (16, 31, 48, 36):
        raise AssertionError(ctx)

    sel = maintained_nrec.selection(old, new, 48, 36)
    w = set(sel["delta"]) | set(sel["n_rec"])
    if not w:
        raise AssertionError("expected nonempty W on toy pair")

    # cutinv import (clone must carry the package)
    try:
        import cutinv.discovery  # noqa: F401
        import cutinv.replay  # noqa: F401
        import cutinv.publish  # noqa: F401
    except ImportError as exc:
        raise AssertionError(f"cutinv not importable: {exc}") from exc

    # Optional on-disk pair check when present (CARC).
    if E0_PATH.is_file() and E1_PATH.is_file():
        e0 = load_release(E0_PATH, E0_MD5, E0_N, E0_L, "2026_03")
        e1 = load_release(E1_PATH, E1_MD5, E1_N, E1_L, "2026_04")
        w_real = maintained_W(e0, e1, radii)
        disc = nwindow.maintained_discovery_db(e1, w_real, radii)
        if not w_real or not disc or not w_real <= disc:
            raise AssertionError("real-pair W / discovery inconsistent")
        print(f"pair_ok abs_W={len(w_real)} abs_W_union_H={len(disc)}")
    else:
        print("pair_on_disk: skipped")

    print("real-release: self-check passed")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["--self-check"]:
        self_check()
        return 0
    if len(args) != 2:
        print("usage: driver.py OUT DIAMOND | --self-check", file=sys.stderr)
        return 2
    out = Path(args[0])
    binary = Path(args[1])
    if out.exists():
        print(f"output directory already exists: {out}", file=sys.stderr)
        return 2
    if not binary.is_file():
        print(f"diamond binary missing: {binary}", file=sys.stderr)
        return 2
    try:
        return run_measurement(out, binary)
    except (s2b.Invalid, s2b.Execution, s2b.Unresolved) as exc:
        print(f"real-release: FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
