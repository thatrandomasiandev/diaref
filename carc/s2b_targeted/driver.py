#!/usr/bin/env python3
"""S2b targeted synthetic pair.

The edit rule and the replay are carc/s2b_targeted/PROTOCOL.md.
Development data. Not O1, not S3, and not a speed claim.

Usage:
  python3 -I carc/s2b_targeted/driver.py --self-check
  python3 -I carc/s2b_targeted/driver.py OUT DIAMOND
"""
from __future__ import annotations

import inspect
import json
import random
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True

Record = tuple[str, str, str]

LABEL = "S2B_TARGETED"
SEED = 20261124
RADII = (16, 32)
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
INSERT_LO = 50
INSERT_HI = 101
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
SENTENCES = (
    "The full rule gives d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "Each control gives d > 0 on at least one of the 11 pairs.",
    "If a control gives d = 0, the outcome for that control is UNEXERCISED, not a pass.",
    "The driver does not edit the command and does not rerun the cell.",
)
EXPECTED = (
    ("TE", "WP_001026276.1", "sp|A9BCC5|CH10_PROM4", "CH10_PROM4"),
    ("TE", "WP_001026276.1", "sp|Q5GST6|CH10_WOLTR", "CH10_WOLTR"),
    ("W1", "WP_000070491.1", "sp|P26319|FIMZ_SALTY", "FIMZ_SALTY"),
    ("TE", "WP_000107384.1", "sp|Q00407|VHUA_METVO", "VHUA_METVO"),
    ("TE", "WP_000137873.1", "sp|Q31S42|RPAA_SYNE7", "RPAA_SYNE7"),
    ("TE", "WP_000256438.1", "sp|Q0WWW9|XYLL3_ARATH", "XYLL3_ARATH"),
    ("TE", "WP_000493792.1", "sp|Q39QB5|NUOI2_GEOMG", "NUOI2_GEOMG"),
    ("W1", "WP_000106759.1", "sp|P59394|CAIB_SHIFL", "CAIB_SHIFL"),
    ("W1", "WP_000135625.1", "sp|A0JY70|ATP6_ARTS2", "ATP6_ARTS2"),
    ("W1", "WP_000135625.1", "sp|A4WNY6|ATP6_CERS5", "ATP6_CERS5"),
    ("W1", "WP_000179819.1", "sp|P41775|COX3_MYTED", "COX3_MYTED"),
)


def install_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    entries = [str(root), str(root / "engineering"), str(root / "halo")]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries
    return root


ROOT = install_path()

import fast_update  # noqa: E402
from carc.s2b import driver as s2b  # noqa: E402
from carc.window.driver import REGISTERED  # noqa: E402


class StopTarget(Exception):
    """The edit rule stopped. The target is named. DIAMOND has not started."""

    def __init__(self, target: str, reason: str, kind: str) -> None:
        super().__init__(f"{target}: {reason}")
        self.target = target
        self.reason = reason
        self.kind = kind


@dataclass(frozen=True)
class Edit:
    index: int
    accession: str
    kind: str
    target: str


@dataclass(frozen=True)
class _Plan:
    target: str
    target_index: int
    target_accession: str
    delete_index: int
    modify_index: int
    new_sequence: str
    side: str
    insert_accession: str
    insert_sequence: str


def refuse_checkout(path: Path) -> None:
    if path == SHARED:
        raise s2b.Invalid("refusing to run from the shared checkout")
    if SHARED.exists() and path.resolve() == SHARED.resolve():
        raise s2b.Invalid("refusing to run from the shared checkout")


def require_prediction(path: Path) -> None:
    if not path.is_file():
        raise s2b.Invalid(f"PREDICTION.md is required: {path}")
    text = path.read_text(encoding="utf-8")
    missing = [sentence for sentence in SENTENCES if sentence not in text]
    if missing:
        raise s2b.Invalid("PREDICTION.md is missing a committed sentence: " + missing[0])


def create_tmpdir(path: Path) -> None:
    """Job 14384614 passed --tmpdir of a directory that did not exist."""
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise s2b.Execution(f"tmpdir was not created: {path}")


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> tuple[str, float]:
    if argv.count("--tmpdir") != 1:
        raise s2b.Execution("DIAMOND argv does not carry one --tmpdir")
    tmp = Path(argv[argv.index("--tmpdir") + 1])
    create_tmpdir(tmp)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    proc = subprocess.run(
        [str(binary), *argv],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    wall = time.perf_counter() - started
    log_path.write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr[-2000:].decode("utf-8", "replace")
        raise s2b.Execution(f"{argv[0]} exited {proc.returncode}: {tail}")
    return proc.stderr.decode("utf-8", "replace"), wall


def makedb_argv(fasta: Path, database: Path, tmp: Path) -> list[str]:
    argv = [
        "makedb",
        "--in",
        str(fasta),
        "--db",
        str(database),
        "--threads",
        "8",
        "--tmpdir",
        str(tmp),
    ]
    if "--dbsize" in argv or "-b" in argv or argv.count("--tmpdir") != 1:
        raise s2b.Execution("makedb argv changed")
    if argv[argv.index("--threads") + 1] != "8":
        raise s2b.Execution("makedb dropped --threads 8")
    return argv


def makedb(binary: Path, fasta: Path, database: Path, tmp: Path, log_path: Path) -> float:
    _log, wall = run_diamond(binary, makedb_argv(fasta, database, tmp), log_path)
    written = database.with_suffix(".dmnd")
    alternate = Path(str(database) + ".dmnd")
    if not written.is_file() and not alternate.is_file():
        raise s2b.Execution(f"makedb did not write {database}.dmnd")
    return wall


def ensure_database(
    binary: Path,
    fasta: Path,
    database: Path,
    tmp: Path,
    log_path: Path,
    cache: dict[Path, float],
) -> float:
    if database in cache:
        return cache[database]
    wall = makedb(binary, fasta, database, tmp, log_path)
    cache[database] = wall
    return wall


def search(
    binary: Path,
    database: Path,
    query: Path,
    out: Path,
    tmp: Path,
    *,
    dbsize: int | None,
    db_letters: int,
    query_letters: int,
    tag: str,
) -> tuple[bytes, float]:
    s2b.contract.check_preconditions(db_letters, query_letters, tag)
    s2b.require_db_fence(db_letters, tag)
    argv = s2b.blast_argv(database, query, out, tmp, dbsize=dbsize)
    if argv.count("--tmpdir") != 1:
        raise s2b.Execution(f"{tag}: blastp dropped --tmpdir")
    if dbsize is None and "--dbsize" in argv:
        raise s2b.Execution(f"{tag}: stock argv carries --dbsize")
    if dbsize is not None and argv[argv.index("--dbsize") + 1] != str(dbsize):
        raise s2b.Execution(f"{tag}: --dbsize is not L(E1)")
    log, wall = run_diamond(binary, argv, out.with_suffix(".log"))
    s2b.contract.check_log(log, tag)
    return out.read_bytes(), wall


def render_manifest(edits: list[Edit], *, stopped: str | None = None) -> str:
    lines = [
        "# synthetic E1 edits",
        "",
        "Seed 20261124. Delete and modify indices are E0 indices. Insert indices are E1 indices.",
        "",
    ]
    if stopped is not None:
        lines.append(stopped)
        lines.append("")
    lines.append("index\taccession\tkind\ttarget")
    for edit in edits:
        if edit.kind not in {"delete", "modify", "insert"}:
            raise s2b.Execution(f"unknown edit kind {edit.kind}")
        lines.append(f"{edit.index}\t{edit.accession}\t{edit.kind}\t{edit.target}")
    lines.append("")
    return "\n".join(lines)


def _draw_one(reference: list[Record], target: dict, rng: random.Random, used: set[int], targets: set[int]) -> _Plan:
    name = target["name"]
    index = target["index"]
    if not 0 <= index < len(reference) or reference[index][0] != target["e"]:
        raise s2b.Invalid(f"target {name} is not at index {index}")
    halo = fast_update.halo(reference, {index}, RADII[0], RADII[1])
    if index in halo:
        raise s2b.Execution(f"{name}: halo returned the target index")
    if len(halo) < 2:
        raise StopTarget(name, f"halo has {len(halo)} records", "halo_short")
    ordered = tuple(sorted(halo))
    delete_at = rng.choice(ordered)
    modify_at = rng.choice(tuple(item for item in ordered if item != delete_at))
    if delete_at == modify_at:
        raise s2b.Execution(f"{name}: delete and modify are the same index")
    if delete_at in targets or modify_at in targets or delete_at in used or modify_at in used:
        raise StopTarget(name, "the draw would edit a target or a record already used", "edit_conflict")
    sequence = reference[modify_at][2]
    if not sequence:
        raise StopTarget(name, "the modify record has an empty sequence", "edit_conflict")
    position = rng.randrange(len(sequence))
    current = sequence[position]
    letters = tuple(letter for letter in ALPHABET if letter != current)
    if not letters:
        raise s2b.Execution(f"{name}: the alphabet has no replacement residue")
    replacement = rng.choice(letters)
    updated = sequence[:position] + replacement + sequence[position + 1 :]
    if len(updated) != len(sequence) or sum(left != right for left, right in zip(updated, sequence)) != 1:
        raise s2b.Execution(f"{name}: the substitution is not one residue")
    side = rng.choice(("before", "after"))
    length = rng.randrange(INSERT_LO, INSERT_HI)
    insert_sequence = "".join(rng.choice(ALPHABET) for _ in range(length))
    insert_accession = f"syn|{SEED}|{name}"
    if any(record[0] == insert_accession for record in reference):
        raise StopTarget(name, "the insert accession is already in E0", "edit_conflict")
    used.add(delete_at)
    used.add(modify_at)
    return _Plan(
        target=name,
        target_index=index,
        target_accession=target["e"],
        delete_index=delete_at,
        modify_index=modify_at,
        new_sequence=updated,
        side=side,
        insert_accession=insert_accession,
        insert_sequence=insert_sequence,
    )


def _apply(reference: list[Record], plans: list[_Plan]) -> tuple[list[Record], list[Edit]]:
    modified = list(reference)
    deleted: set[int] = set()
    for plan in plans:
        if plan.delete_index == plan.modify_index or plan.delete_index == plan.target_index:
            raise s2b.Execution(f"{plan.target}: the plan edits the target or one record twice")
        if plan.modify_index == plan.target_index or plan.target_index in deleted:
            raise s2b.Execution(f"{plan.target}: the plan edits the target")
        accession, header, _sequence = modified[plan.modify_index]
        modified[plan.modify_index] = (accession, header, plan.new_sequence)
        deleted.add(plan.delete_index)
    before = {plan.target_index: plan for plan in plans if plan.side == "before"}
    after = {plan.target_index: plan for plan in plans if plan.side == "after"}
    if len(before) + len(after) != len(plans):
        raise s2b.Execution("an insert side is neither before nor after")
    built: list[Record] = []
    placed: dict[str, int] = {}
    for index, record in enumerate(modified):
        plan = before.get(index)
        if plan is not None:
            placed[plan.target] = len(built)
            built.append((plan.insert_accession, plan.insert_accession, plan.insert_sequence))
        if index not in deleted:
            built.append(record)
        plan = after.get(index)
        if plan is not None:
            placed[plan.target] = len(built)
            built.append((plan.insert_accession, plan.insert_accession, plan.insert_sequence))
    edits: list[Edit] = []
    for plan in plans:
        if plan.target not in placed:
            raise s2b.Execution(f"{plan.target}: the insert was not placed")
        edits.append(Edit(plan.delete_index, reference[plan.delete_index][0], "delete", plan.target))
        edits.append(Edit(plan.modify_index, reference[plan.modify_index][0], "modify", plan.target))
        edits.append(Edit(placed[plan.target], plan.insert_accession, "insert", plan.target))
    return built, edits


def plan_edits(
    reference: list[Record],
    targets: list[dict],
    rng: random.Random,
) -> tuple[list[Record], list[Edit]]:
    """Build synthetic E1. Halos are one call each on ``reference``, before any edit."""
    if type(rng) is not random.Random:
        raise TypeError("the generator must be random.Random")
    if len({target["index"] for target in targets}) != len(targets):
        raise s2b.Invalid("two targets share an index")
    if len({target["name"] for target in targets}) != len(targets):
        raise s2b.Invalid("two targets share a name")
    target_indices = {target["index"] for target in targets}
    used: set[int] = set()
    plans: list[_Plan] = []
    seen_inserts: set[str] = set()
    for target in targets:
        plan = _draw_one(reference, target, rng, used, target_indices)
        if plan.insert_accession in seen_inserts:
            raise StopTarget(plan.target, "duplicate insert accession", "edit_conflict")
        seen_inserts.add(plan.insert_accession)
        plans.append(plan)
    return _apply(reference, plans)


def check_edit_result(reference: list[Record], edited: list[Record], edits: list[Edit], targets: list[dict]) -> None:
    if len(edits) != 3 * len(targets):
        raise s2b.Execution("the manifest does not have three edits per target")
    partition = s2b.Partition(reference, edited, modifications_are_retained=False)
    blinded = s2b.Partition(reference, edited, modifications_are_retained=True)
    n_targets = len(targets)
    if len(partition.modified) != n_targets or len(blinded.modified) != n_targets:
        raise s2b.Execution("modified count is not the target count")
    if len(partition.delta_minus) != 2 * n_targets or len(partition.delta_plus) != 2 * n_targets:
        raise s2b.Execution("delta counts are not two per target")
    if len(edited) != len(reference):
        raise s2b.Execution("deletions and insertions did not preserve n")
    positions = {record[0]: index for index, record in enumerate(edited)}
    cursor = 0
    for target in targets:
        halo = fast_update.halo(reference, {target["index"]}, RADII[0], RADII[1])
        rows = edits[cursor : cursor + 3]
        cursor += 3
        if [row.kind for row in rows] != ["delete", "modify", "insert"] or any(row.target != target["name"] for row in rows):
            raise s2b.Execution(f"{target['name']}: edit order is not delete, modify, insert")
        delete, modify, insert = rows
        if delete.index not in halo or modify.index not in halo or delete.index == modify.index:
            raise s2b.Execution(f"{target['name']}: the halo edits are not two distinct halo indices")
        if target["index"] in {delete.index, modify.index} or target["e"] in {delete.accession, modify.accession}:
            raise s2b.Execution(f"{target['name']}: the target record was edited")
        if reference[delete.index][0] != delete.accession or delete.accession in positions:
            raise s2b.Execution(f"{target['name']}: delete row does not match E0")
        if reference[modify.index][0] != modify.accession:
            raise s2b.Execution(f"{target['name']}: modify row does not match E0")
        old = reference[modify.index]
        new = edited[positions[modify.accession]]
        if new[0] != old[0] or new[1] != old[1] or len(new[2]) != len(old[2]):
            raise s2b.Execution(f"{target['name']}: the modified record did not keep its accession and length")
        if sum(left != right for left, right in zip(old[2], new[2])) != 1:
            raise s2b.Execution(f"{target['name']}: the modification is not one residue")
        if modify.index not in partition.delta_minus or positions[modify.accession] not in partition.delta_plus:
            raise s2b.Execution(f"{target['name']}: the modified accession is not in both delta sets")
        if modify.index in blinded.delta_minus or positions[modify.accession] in blinded.delta_plus:
            raise s2b.Execution(f"{target['name']}: the control left the modified accession in a delta set")
        if delete.index not in partition.delta_minus:
            raise s2b.Execution(f"{target['name']}: the deletion is not in Delta-")
        if insert.index != positions[insert.accession] or insert.index not in partition.delta_plus:
            raise s2b.Execution(f"{target['name']}: the insertion is not in Delta+")
        if insert.accession in {record[0] for record in reference}:
            raise s2b.Execution(f"{target['name']}: the insert accession was already in E0")
        inserted = edited[insert.index]
        if inserted[0] != insert.accession or inserted[1] != insert.accession:
            raise s2b.Execution(f"{target['name']}: the insert header is not the accession")
        if not INSERT_LO <= len(inserted[2]) < INSERT_HI or any(letter not in ALPHABET for letter in inserted[2]):
            raise s2b.Execution(f"{target['name']}: the insert is not the drawn protein")
        target_record = reference[target["index"]]
        if edited[positions[target["e"]]] != target_record:
            raise s2b.Execution(f"{target['name']}: the target record changed")
        if abs(positions[target["e"]] - insert.index) != 1:
            raise s2b.Execution(f"{target['name']}: the insert is not adjacent to the target")
        if target["index"] in partition.delta_minus or positions[target["e"]] in partition.delta_plus:
            raise s2b.Execution(f"{target['name']}: the target identity entered a delta set")
    if cursor != len(edits):
        raise s2b.Execution("edit rows remain after the last target")


def resolve_targets(reference: list[Record]) -> list[dict]:
    positions: dict[str, list[int]] = {}
    for index, record in enumerate(reference):
        positions.setdefault(record[0], []).append(index)
    resolved = []
    for spec in REGISTERED:
        hits = positions.get(spec["e"], [])
        if len(hits) != 1:
            raise s2b.Invalid(
                f"target {spec['name']} accession {spec['e']} occurs {len(hits)} times"
            )
        resolved.append({**spec, "index": hits[0]})
    return resolved


def write_all_fasta(records: list[Record], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for _accession, header, sequence in records:
            handle.write(f">{header}\n{sequence}\n")


def write_result(path: Path, payload: dict) -> None:
    if any("speed" in key for key in payload):
        raise s2b.Execution("result carries a speed field")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def pair_body(body: bytes, query: str, subject: str) -> bytes:
    kept = []
    for line in s2b.compare.lines_of(body):
        qseqid, sseqid = s2b.compare.pair_of(line)
        if qseqid == query and sseqid == subject:
            kept.append(line)
    return "".join(f"{line}\n" for line in kept).encode("utf-8")


def pair_d(stock: bytes, candidate: bytes, query: str, subject: str) -> int:
    return s2b.compare.multiset_delta(pair_body(stock, query, subject), pair_body(candidate, query, subject))["d"]


def score_control(pair_ds: list[int]) -> str:
    if not pair_ds:
        raise s2b.Execution("control has no pair scores")
    for value in pair_ds:
        if type(value) is not int or value < 0:
            raise s2b.Execution(f"pair d is not a count: {value!r}")
    if any(value > 0 for value in pair_ds):
        return "exercised"
    return "UNEXERCISED"


def one_cell(
    *,
    binary: Path,
    out: Path,
    workload: str,
    mode: str,
    e0: list[Record],
    e1: list[Record],
    queries: list[Record],
    l1: int,
    e1_db: Path,
    stock_old: bytes,
    stock_new: bytes,
    db_cache: dict[Path, float],
) -> dict:
    blinded = mode == "no_modified"
    partition = s2b.Partition(e0, e1, modifications_are_retained=blinded)
    changed = s2b.delta_q(queries, queries)
    directory = out / workload / mode
    directory.mkdir(parents=True, exist_ok=True)
    e1_ids = {record[0] for record in e1}
    timings: list[dict] = []
    disc_idx = sorted(s2b.discovery_indices(partition, mode))
    if l1 != s2b.letter_total(e1):
        raise s2b.Execution("discovery dbsize is not the counted L(E1)")

    if changed:
        full_query = directory / "deltaq.faa"
        s2b.write_fasta(queries, sorted(changed), full_query)
        body, wall = search(
            binary,
            e1_db,
            full_query,
            directory / "deltaq.m8",
            directory / "deltaq_tmp",
            dbsize=l1,
            db_letters=s2b.letter_total(e1),
            query_letters=s2b.letter_total(queries, sorted(changed)),
            tag=f"{workload} {mode} deltaq",
        )
        timings.append({"step": "deltaq", "wall_s": wall})
        full_targets = s2b.targets_of(body, e1_ids)
    else:
        full_targets = {}

    rest = [index for index in range(len(queries)) if index not in changed]
    if disc_idx and rest:
        disc_letters = s2b.letter_total(e1, disc_idx)
        s2b.require_db_fence(disc_letters, f"{workload} {mode} discovery")
        disc_fa = directory / "disc.faa"
        s2b.write_fasta(e1, disc_idx, disc_fa)
        disc_db = directory / "disc_db"
        wall_db = ensure_database(
            binary,
            disc_fa,
            disc_db,
            directory / "disc_makedb_tmp",
            directory / "disc_makedb.log",
            db_cache,
        )
        timings.append({"step": "disc_makedb", "wall_s": wall_db})
        query_fa = directory / "disc_q.faa"
        s2b.write_fasta(queries, rest, query_fa)
        body, wall = search(
            binary,
            disc_db,
            query_fa,
            directory / "disc.m8",
            directory / "disc_tmp",
            dbsize=l1,
            db_letters=disc_letters,
            query_letters=s2b.letter_total(queries, rest),
            tag=f"{workload} {mode} discovery",
        )
        timings.append({"step": "discovery", "wall_s": wall})
        subset_targets = s2b.targets_of(body, e1_ids)
    else:
        subset_targets = {}

    old_targets = s2b.targets_of(stock_old, None)
    u_q = s2b.build_u(queries, changed, e1_ids, old_targets, subset_targets, full_targets)
    groups = s2b.group_ranges(len(queries), s2b.G)
    replay_bodies: list[bytes] = []
    for group_index, (start, end) in enumerate(groups):
        members = set(range(start, end))
        query_idx = sorted(members | s2b.hq(len(queries), members))
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise s2b.Unresolved(sorted(unknown)[0])
        ref_idx = sorted(
            {partition.index_new[subject] for subject in u_g}
            | set(
                fast_update.halo(
                    e1,
                    {partition.index_new[subject] for subject in u_g},
                    RADII[0],
                    RADII[1],
                )
            )
        ) if u_g else []
        group_dir = directory / f"g{group_index}"
        if not query_idx or not ref_idx:
            replay_bodies.append(b"")
            continue
        ref_letters = s2b.letter_total(e1, ref_idx)
        s2b.require_db_fence(ref_letters, f"{workload} {mode} g{group_index}")
        qfa = group_dir / "q.faa"
        rfa = group_dir / "r.faa"
        s2b.write_fasta(queries, query_idx, qfa)
        s2b.write_fasta(e1, ref_idx, rfa)
        rdb = group_dir / "db"
        wall_db = ensure_database(
            binary,
            rfa,
            rdb,
            group_dir / "makedb_tmp",
            group_dir / "makedb.log",
            db_cache,
        )
        timings.append({"step": f"replay_{group_index}_makedb", "wall_s": wall_db})
        body, wall = search(
            binary,
            rdb,
            qfa,
            group_dir / "out.m8",
            group_dir / "tmp",
            dbsize=l1,
            db_letters=ref_letters,
            query_letters=s2b.letter_total(queries, query_idx),
            tag=f"{workload} {mode} g{group_index}",
        )
        timings.append({"step": f"replay_{group_index}", "wall_s": wall})
        replay_bodies.append(body)

    candidate, tau = s2b.candidate_bytes(replay_bodies, groups, queries, u_q)
    (directory / "candidate.m8").write_bytes(candidate)
    delta = s2b.compare.multiset_delta(stock_new, candidate)
    return {
        "mode": mode,
        "ordered_equal": s2b.compare.ordered_equal(stock_new, candidate),
        "tau": tau,
        "sum_q_abs_U": sum(len(subjects) for subjects in u_q.values()),
        "abs_E1": len(e1),
        "delta_minus": len(partition.delta_minus),
        "delta_plus": len(partition.delta_plus),
        "modified": len(partition.modified),
        "discovery_n": len(disc_idx),
        "wall": timings,
        "candidate": candidate,
        **delta,
    }


def load_inputs() -> tuple[list[Record], int, int, list[tuple[str, Path, list[Record]]]]:
    reference = s2b.load_checked(s2b.E1_PATH, s2b.E1_MD5, "E0")
    n_ref = len(reference)
    l_ref = s2b.letter_total(reference)
    if n_ref != s2b.E1_N or l_ref != s2b.E1_L:
        raise s2b.Invalid(f"E0 n {n_ref} L {l_ref} != {s2b.E1_N} {s2b.E1_L}")
    workloads = []
    for name, path, md5 in s2b.WORKLOADS:
        records = s2b.load_checked(path, md5, name)
        if not records:
            raise s2b.Invalid(f"{name} has no records")
        workloads.append((name, path, records))
    return reference, l_ref, n_ref, workloads


def run(out: Path, binary: Path) -> int:
    refuse_checkout(Path(__file__).resolve().parents[2])
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    if not binary.is_file():
        raise s2b.Invalid(f"binary missing: {binary}")
    found_sha = s2b.file_sha256(binary)
    if found_sha != s2b.BINARY_SHA256:
        raise s2b.Invalid(f"binary sha256 {found_sha} != {s2b.BINARY_SHA256}")
    out.mkdir(parents=True, exist_ok=True)
    reference, l0, n0, workloads = load_inputs()
    targets = resolve_targets(reference)
    try:
        edited, edits = plan_edits(reference, targets, random.Random(SEED))
    except StopTarget as error:
        manifest = render_manifest(
            [],
            stopped=f"Stopped before any edit. Target: {error.target}. {error.reason}",
        )
        (out / "MANIFEST.md").write_text(manifest, encoding="utf-8")
        write_result(
            out / "result.json",
            {
                "label": LABEL,
                "outcome": error.kind,
                "target": error.target,
                "reason": error.reason,
                "o1": "open",
                "o8": "open",
                "o6_global": "open",
                "s3": False,
                "development_exact_is_o1": False,
            },
        )
        print(f"stopped target={error.target} {error.reason}")
        return 0
    check_edit_result(reference, edited, edits, targets)
    s2b.contract.check_records(edited, "E1", hashes=False)
    true = s2b.Partition(reference, edited, modifications_are_retained=False)
    l1 = s2b.letter_total(edited)
    s2b.require_db_fence(l0, "E0")
    s2b.require_db_fence(l1, "E1")
    fasta = out / "synthetic_e1.faa"
    write_all_fasta(edited, fasta)
    (out / "MANIFEST.md").write_text(render_manifest(edits), encoding="utf-8")
    payload: dict = {
        "label": LABEL,
        "development_exact_is_o1": False,
        "s3": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "source_commit": s2b.SOURCE_COMMIT,
        "admission_file": s2b.ADMISSION_FILE,
        "admission_lines": s2b.ADMISSION_LINES,
        "admission_reads_L": False,
        "identity": "(accession, sha256(sequence bytes with newline bytes removed))",
        "seed": SEED,
        "g": s2b.G,
        "counts": {
            "delta_minus": len(true.delta_minus),
            "delta_plus": len(true.delta_plus),
            "modified": len(true.modified),
            "n_e0": n0,
            "n_e1": len(edited),
            "L_e0": l0,
            "L_e1": l1,
        },
        "workloads": [],
        "controls": {},
    }
    db_root = out / "db"
    db_root.mkdir(parents=True, exist_ok=True)
    db_cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    e1_db = db_root / "e1"
    ensure_database(binary, s2b.E1_PATH, e0_db, db_root / "e0_tmp", db_root / "e0_makedb.log", db_cache)
    ensure_database(binary, fasta, e1_db, db_root / "e1_tmp", db_root / "e1_makedb.log", db_cache)
    control_rows: dict[str, list[dict]] = {"no_deletion": [], "no_modified": []}
    outcome = "prediction_holds"
    for name, query_path, queries in workloads:
        q_letters = s2b.letter_total(queries)
        stock_old, wall_old = search(
            binary,
            e0_db,
            query_path,
            out / name / "stock_e0.m8",
            out / name / "stock_e0_tmp",
            dbsize=None,
            db_letters=l0,
            query_letters=q_letters,
            tag=f"{name} stock E0",
        )
        stock_new, wall_new = search(
            binary,
            e1_db,
            query_path,
            out / name / "stock_e1.m8",
            out / name / "stock_e1_tmp",
            dbsize=None,
            db_letters=l1,
            query_letters=q_letters,
            tag=f"{name} stock E1",
        )
        workload_row: dict = {
            "name": name,
            "n_query": len(queries),
            "stock_e0_wall_s": wall_old,
            "stock_e1_wall_s": wall_new,
            "cells": [],
        }
        main = one_cell(
            binary=binary,
            out=out,
            workload=name,
            mode="main",
            e0=reference,
            e1=edited,
            queries=queries,
            l1=l1,
            e1_db=e1_db,
            stock_old=stock_old,
            stock_new=stock_new,
            db_cache=db_cache,
        )
        main.pop("candidate")
        workload_row["cells"].append(main)
        workload_row["sum_q_abs_U"] = main["sum_q_abs_U"]
        workload_row["abs_E1"] = main["abs_E1"]
        payload["workloads"].append(workload_row)
        print(
            f"{name} |Delta-|={payload['counts']['delta_minus']} "
            f"|Delta+|={payload['counts']['delta_plus']} "
            f"modified={payload['counts']['modified']} "
            f"sum_q_|U_q|={main['sum_q_abs_U']} |E1|={main['abs_E1']}"
        )
        print(f"{name} full d={main['d']}")
        if not main["ordered_equal"]:
            outcome = "unexplained"
            payload["outcome"] = outcome
            payload["stopped_before"] = f"{name} controls"
            write_result(out / "result.json", payload)
            print("outcome=unexplained")
            return 0
        if main["tau"] > 0:
            outcome = "tau"
            payload["outcome"] = outcome
            payload["stopped_before"] = f"{name} controls"
            write_result(out / "result.json", payload)
            print("outcome=tau")
            return 0
        if main["d"] != 0:
            raise s2b.Execution(f"{name}: ordered bytes match and d is {main['d']}")
        specs = [row for row in targets if row["workload"] == name]
        for mode, key in (("no_deletion", "C_no_deletion"), ("no_modified", "C_no_modified")):
            cell = one_cell(
                binary=binary,
                out=out,
                workload=name,
                mode=mode,
                e0=reference,
                e1=edited,
                queries=queries,
                l1=l1,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )
            candidate = cell.pop("candidate")
            rows = []
            for spec in specs:
                value = pair_d(stock_new, candidate, spec["q"], spec["e"])
                row = {"name": spec["name"], "workload": name, "q": spec["q"], "e": spec["e"], "d": value}
                rows.append(row)
                control_rows[mode].append(row)
            cell["pairs"] = rows
            workload_row["cells"].append(cell)
            printed = " ".join(f"{row['name']}={row['d']}" for row in rows)
            print(f"{name} {key} {printed}")
        write_result(out / "result.json", payload)
    for mode, key in (("no_deletion", "C_no_deletion"), ("no_modified", "C_no_modified")):
        values = [row["d"] for row in control_rows[mode]]
        if len(values) != len(EXPECTED):
            raise s2b.Execution(f"{key} scored {len(values)} pairs")
        verdict = score_control(values)
        payload["controls"][key] = {"outcome": verdict, "pairs": control_rows[mode]}
        if verdict == "UNEXERCISED":
            outcome = "UNEXERCISED"
        print(f"{key} outcome={verdict}")
    payload["outcome"] = outcome
    write_result(out / "result.json", payload)
    print(f"outcome={outcome}")
    return 0


def _records(names: list[str], length: int = 100) -> list[Record]:
    return [(name, f"{name} extra", "A" * length) for name in names]


def _mirror_draw(reference: list[Record], index: int, name: str, rng: random.Random) -> dict:
    halo = tuple(sorted(fast_update.halo(reference, {index}, 16, 32)))
    delete_at = rng.choice(halo)
    modify_at = rng.choice(tuple(item for item in halo if item != delete_at))
    sequence = reference[modify_at][2]
    position = rng.randrange(len(sequence))
    replacement = rng.choice(tuple(letter for letter in ALPHABET if letter != sequence[position]))
    updated = sequence[:position] + replacement + sequence[position + 1 :]
    side = rng.choice(("before", "after"))
    length = rng.randrange(INSERT_LO, INSERT_HI)
    insert_sequence = "".join(rng.choice(ALPHABET) for _ in range(length))
    return {
        "delete_at": delete_at,
        "modify_at": modify_at,
        "updated": updated,
        "side": side,
        "insert_sequence": insert_sequence,
        "insert_accession": f"syn|{SEED}|{name}",
    }


def self_check() -> None:
    real_read = fast_update.read_fasta_fast
    real_run = subprocess.run

    def opened(path: Path):
        raise AssertionError(f"self-check read a FASTA: {path}")

    def launched(*_args, **_kwargs):
        raise AssertionError("self-check started a process")

    fast_update.read_fasta_fast = opened
    subprocess.run = launched
    try:
        _self_check_body()
    finally:
        fast_update.read_fasta_fast = real_read
        subprocess.run = real_run


def _self_check_body() -> None:
    if fast_update.halo is not s2b.fast_update.halo:
        raise AssertionError("halo is not engineering/fast_update.py halo")
    if (s2b.BEFORE, s2b.AFTER) != RADII or s2b.G != 4:
        raise AssertionError("registered radii or g drifted")
    if s2b.THETA_NR != s2b.contract.THETA + ["--no-ranking"]:
        raise AssertionError("theta_nr drifted")
    got = tuple((row["workload"], row["q"], row["e"], row["name"]) for row in REGISTERED)
    if got != EXPECTED or len(REGISTERED) != 11:
        raise AssertionError("REGISTERED is not the 11-target tuple")
    if tuple(row[0] for row in s2b.WORKLOADS) != ("TE", "W1"):
        raise AssertionError("workloads are not TE then W1")
    if s2b.E1_N != 575748 or s2b.E1_L != 209017843:
        raise AssertionError("Swiss-Prot 2026_03 pin drifted")
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        missing = Path(tmp) / "PREDICTION.md"
        missing.write_text("The full rule gives d = 0.\n", encoding="utf-8")
        try:
            require_prediction(missing)
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("a file missing a prediction sentence was accepted")
        try:
            refuse_checkout(SHARED)
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("the shared checkout was accepted")
        created = Path(tmp) / "nested" / "stock_e0_tmp"
        create_tmpdir(created)
        if not created.is_dir():
            raise AssertionError("tmpdir was not created")

    if s2b.group_ranges(300, 4)[0] != (0, 75) or s2b.group_ranges(1000, 4)[-1] != (750, 1000):
        raise AssertionError("group_ranges drifted")
    queries = [(f"q{i}", f"q{i}", "Q" * 20) for i in range(8)]
    if s2b.delta_q(queries, queries) != set():
        raise AssertionError("Q0 = Q1 did not make DeltaQ empty")

    names = [f"r{i:02d}" for i in range(10)]
    reference = _records(names)
    targets = [
        {"name": "T3", "e": "r03", "index": 3, "workload": "TE", "q": "q3"},
        {"name": "T6", "e": "r06", "index": 6, "workload": "W1", "q": "q6"},
    ]
    calls: list[tuple[int, set[int], int, int]] = []
    real_halo = fast_update.halo

    def counting(entries, keep, before, after):
        calls.append((len(entries), set(keep), before, after))
        return real_halo(entries, keep, before, after)

    fast_update.halo = counting
    try:
        edited, edits = plan_edits(reference, targets, random.Random(SEED))
    finally:
        fast_update.halo = real_halo
    if calls != [(10, {3}, 16, 32), (10, {6}, 16, 32)]:
        raise AssertionError(f"halo calls were not one per target on the full reference: {calls}")
    if reference != _records(names):
        raise AssertionError("planning mutated E0")
    check_edit_result(reference, edited, edits, targets)
    again, edits_again = plan_edits(reference, targets, random.Random(SEED))
    if again != edited or edits_again != edits:
        raise AssertionError("the seed did not reproduce the edits")
    mirror = random.Random(SEED)
    expected = [
        _mirror_draw(reference, 3, "T3", mirror),
        _mirror_draw(reference, 6, "T6", mirror),
    ]
    positions = {record[0]: index for index, record in enumerate(edited)}
    for target, draw, base in zip(targets, expected, (0, 3)):
        delete, modify, insert = edits[base : base + 3]
        if delete.index != draw["delete_at"] or modify.index != draw["modify_at"]:
            raise AssertionError("draw order drifted from the protocol")
        if edited[positions[reference[modify.index][0]]][2] != draw["updated"]:
            raise AssertionError("the modified sequence is not the one-residue draw")
        if insert.accession != draw["insert_accession"]:
            raise AssertionError("insert accession drifted")
        if edited[insert.index][2] != draw["insert_sequence"]:
            raise AssertionError("insert sequence drifted")
        target_at = positions[target["e"]]
        if draw["side"] == "before" and insert.index != target_at - 1:
            raise AssertionError("before did not place the protein immediately before the target")
        if draw["side"] == "after" and insert.index != target_at + 1:
            raise AssertionError("after did not place the protein immediately after the target")
    text = render_manifest(edits)
    rows = [
        line.split("\t")
        for line in text.splitlines()
        if len(line.split("\t")) == 4 and line.split("\t")[2] in {"delete", "modify", "insert"}
    ]
    if len(rows) != 6 or [row[2] for row in rows] != ["delete", "modify", "insert"] * 2:
        raise AssertionError("MANIFEST.md rows drifted")
    if any(len(row) != 4 or row[1] == "" or row[3] == "" for row in rows):
        raise AssertionError("a manifest row is missing the index, accession, or kind")
    part = s2b.Partition(reference, edited, modifications_are_retained=False)
    plus = set(part.delta_plus)
    letter = set(fast_update.halo(edited, plus, 16, 32))
    omitted = plus | letter
    if s2b.discovery_indices(part, "no_deletion") != omitted:
        raise AssertionError("C_no_deletion did not omit only N_E1")
    if s2b.discovery_indices(part, "main") != omitted | s2b.n_e1(part):
        raise AssertionError("the full rule dropped N_E1 or the letter halo")
    l1 = s2b.letter_total(edited)
    if l1 == s2b.E1_L:
        raise AssertionError("fixture L collided with Swiss-Prot L")
    stock = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=None)
    pinned = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=l1)
    if "--dbsize" in stock or pinned[pinned.index("--dbsize") + 1] != str(l1):
        raise AssertionError("stock or discovery dbsize drifted")
    if stock.count("--tmpdir") != 1:
        raise AssertionError("blastp dropped --tmpdir")
    made = makedb_argv(Path("in.faa"), Path("db"), Path("tmp"))
    if made[0] != "makedb" or "--tmpdir" not in made or "--dbsize" in made or "-b" in made:
        raise AssertionError("makedb argv drifted")
    diamond_src = inspect.getsource(run_diamond)
    if diamond_src.find("create_tmpdir") < 0 or diamond_src.find("create_tmpdir") > diamond_src.find("subprocess.run"):
        raise AssertionError("tmpdir is created after the DIAMOND process")
    for function in (makedb, search):
        body = inspect.getsource(function)
        if "subprocess.run" in body or "run_diamond" not in body:
            raise AssertionError(f"{function.__name__} does not go through run_diamond")
    run_src = inspect.getsource(run)
    if "while" in run_src or "score_control" not in run_src:
        raise AssertionError("the driver retries a cell")
    line = "q\te\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40"
    same = (line + "\n").encode()
    changed = (line[:-2] + "41\n").encode()
    if pair_d(same, same, "q", "e") != 0 or pair_d(same, changed, "q", "e") == 0:
        raise AssertionError("pair d drifted")
    unrelated = same + b"q\tother\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40\n"
    if pair_d(same, unrelated, "q", "e") != 0 or s2b.compare.multiset_delta(same, unrelated)["d"] == 0:
        raise AssertionError("an unrelated line moved the pair, or the full-output d ignored it")
    if score_control([0, 0]) != "UNEXERCISED" or score_control([0, 2]) != "exercised":
        raise AssertionError("control outcome drifted")
    try:
        score_control([])
    except s2b.Execution:
        pass
    else:
        raise AssertionError("an empty control was scored")

    edge = _records(["only", "next"])
    try:
        plan_edits(edge, [{"name": "EDGE", "e": "only", "index": 0}], random.Random(SEED))
    except StopTarget as exc:
        if exc.target != "EDGE" or exc.kind != "halo_short" or "EDGE" not in str(exc):
            raise AssertionError("a short halo did not name the target")
    else:
        raise AssertionError("a one-record halo was edited")
    try:
        plan_edits([("solo", "solo", "A" * 40)], [{"name": "SOLO", "e": "solo", "index": 0}], random.Random(SEED))
    except StopTarget as exc:
        if exc.target != "SOLO" or exc.kind != "halo_short":
            raise AssertionError(exc)
    else:
        raise AssertionError("an empty halo was edited")

    near = _records(["r0", "r1", "r2", "r3"])
    try:
        plan_edits(
            near,
            [
                {"name": "NEAR", "e": "r1", "index": 1},
                {"name": "FAR", "e": "r2", "index": 2},
            ],
            random.Random(SEED),
        )
    except StopTarget as exc:
        if exc.target != "NEAR" or exc.kind != "edit_conflict":
            raise AssertionError("a draw onto another target was not named and stopped")
    else:
        raise AssertionError("a target record was edited")
    if near != _records(["r0", "r1", "r2", "r3"]):
        raise AssertionError("a stopped draw mutated E0")

    shared = _records(["a", "b", "c", "d", "e", "f"])
    try:
        plan_edits(
            shared,
            [
                {"name": "A", "e": "b", "index": 1},
                {"name": "B", "e": "d", "index": 3},
            ],
            random.Random(SEED),
        )
    except StopTarget as exc:
        if exc.target != "B" or exc.kind != "edit_conflict":
            raise AssertionError("a reused halo index was redrawn instead of named")
    else:
        raise AssertionError("one halo record was edited for two targets")

    located = resolve_targets([(row["e"], row["e"], "M" * 12) for row in REGISTERED])
    if [row["index"] for row in located] != list(range(11)) or located[0]["name"] != "CH10_PROM4":
        raise AssertionError("target indices were not the accession positions")
    try:
        resolve_targets([("sp|OTHER|X", "sp|OTHER|X", "MMM")])
    except s2b.Invalid as exc:
        if "CH10_PROM4" not in str(exc):
            raise AssertionError("a missing target was not named")
    else:
        raise AssertionError("a missing target was accepted")

    stopped = render_manifest([], stopped="Stopped before any edit. Target: EDGE. halo has 1 records")
    if "EDGE" not in stopped or "\tdelete\t" in stopped:
        raise AssertionError("a stop manifest named an edit or dropped the target")
    payload = {
        "wall_s": 0.0,
        "outcome": "UNEXERCISED",
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "s3": False,
    }
    if any("speed" in key for key in payload) or payload["o1"] != "open":
        raise AssertionError("result schema drifted")
    import tempfile as tmpmod

    with tmpmod.TemporaryDirectory() as tmp:
        root = Path(tmp)
        seen: list[list[str]] = []

        def fake_run(argv, stdout=None, stderr=None, check=False):
            flag = argv.index("--tmpdir")
            if not Path(argv[flag + 1]).is_dir():
                raise AssertionError("tmpdir was missing when the process started")
            seen.append(list(argv))
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        blocked = subprocess.run
        subprocess.run = fake_run
        try:
            run_diamond(Path("diamond"), ["blastp", "--tmpdir", str(root / "stock_e0_tmp")], root / "blast.log")
            run_diamond(Path("diamond"), makedb_argv(Path("in.faa"), Path("db"), root / "makedb_tmp"), root / "makedb.log")
            if len(seen) != 2 or seen[0][1] != "blastp" or seen[1][1] != "makedb":
                raise AssertionError("a DIAMOND process started without a created --tmpdir")
        finally:
            subprocess.run = blocked
        try:
            run_diamond(Path("diamond"), ["blastp"], root / "bare.log")
        except s2b.Execution:
            pass
        else:
            raise AssertionError("DIAMOND started with no --tmpdir")
        if len(seen) != 2:
            raise AssertionError("a process started after --tmpdir was refused")
    print("s2b_targeted self-check ok")


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    if len(argv) != 2:
        print("usage: driver.py OUT DIAMOND | driver.py --self-check", file=sys.stderr)
        return 2
    out = Path(argv[0])
    binary = Path(argv[1])
    try:
        return run(out, binary)
    except s2b.Invalid as error:
        print(f"INVALID_INPUT: {error}", file=sys.stderr)
        if out.exists():
            write_result(
                out / "result.json",
                {"label": LABEL, "outcome": "invalid_input", "reason": str(error), "o1": "open", "o8": "open", "o6_global": "open"},
            )
        return 2
    except (s2b.Execution, s2b.Unresolved, s2b.contract.ContractError) as error:
        print(f"EXECUTION: {error}", file=sys.stderr)
        if out.exists():
            result_path = out / "result.json"
            existing: dict = {}
            if result_path.is_file():
                try:
                    loaded = json.loads(result_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    loaded = {}
                if isinstance(loaded, dict):
                    existing = loaded
            existing["label"] = LABEL
            existing["outcome"] = "execution"
            existing["reason"] = str(error)
            write_result(result_path, existing)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
