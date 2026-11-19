#!/usr/bin/env python3
"""S2b development pilot.

Development EXACT is ordered byte equality with the stock of (Q1, E1).
It is not O1 and it is not a speed claim. The procedure is carc/s2b/PROTOCOL.md.

Usage:
  python3 -I carc/s2b/driver.py OUT DIAMOND
  python3 -I carc/s2b/driver.py --self-check
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

Record = tuple[str, str, str]

LABEL = "S2B"
G = 4
BEFORE = 16
AFTER = 32
FENCE = 268435456
BLOCK_LETTERS = 2_000_000_000
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
SOURCE_COMMIT = "6dc57174369ba131d35a21db9735a48ac01e6610"
ADMISSION_FILE = "pilots/pilot1_halo/inputs/diamond-src/src/stats/score_matrix.cpp"
ADMISSION_LINES = "239-240"

E0_PATH = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_01.fasta.gz")
E0_MD5 = "5245b19456d9a063b13c46602269bc5f"
E0_N = 574627
E1_PATH = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
E1_MD5 = "bc9d398533e6df582b563c6c03093bd0"
E1_N = 575748
E1_L = 209017843

WORKLOADS = (
    (
        "TE",
        Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "a703200e3967517b57f8f7469bb1bd8c",
    ),
    (
        "W1",
        Path(
            "/scratch1/jjt_373/halo-carc/transfer_20261116/files/"
            "pilots/pilot4b_two_axis/work/q1000.faa"
        ),
        "73885735a402007a416ddcc7ef8b694a",
    ),
)

MODES = ("main", "no_deletion", "no_modified")
PREDICTION_RE = re.compile(r"^(C_no_deletion|C_no_modified): d>0 = (yes|no)$", re.M)


class Invalid(Exception):
    """A pinned input failed. No search is a result."""


class Execution(Exception):
    """makedb, blastp, or the tabular file failed."""


class Unresolved(Exception):
    """A printed id is not a record id of the file that produced it."""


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
from carc.shard import compare  # noqa: E402
from carc.shard.split import group_ranges  # noqa: E402
from halo import contract  # noqa: E402

THETA_NR = list(contract.THETA_NR)


def sequence_digest(sequence: str) -> bytes:
    """SHA-256 of the sequence bytes with newline bytes removed.

    ``read_fasta_fast`` already removes ``\\n`` and keeps ``\\r``. Removing
    ``\\n`` again is the same byte string on those records.
    """
    return hashlib.sha256(sequence.encode("utf-8").replace(b"\n", b"")).digest()


def identity_of(record: Record) -> tuple[str, bytes]:
    """(accession, sequence hash). Accession is the first whitespace token."""
    accession, _header, sequence = record
    return accession, sequence_digest(sequence)


def window_indices(n: int, anchors: set[int]) -> set[int]:
    """Indices k with anchor - 16 < k <= anchor + 32, clipped to ``[0, n)``.

    The counts are records. The anchor itself is included. This is not
    ``fast_update.halo``.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    out: set[int] = set()
    for anchor in anchors:
        if isinstance(anchor, bool) or not isinstance(anchor, int):
            raise TypeError(f"anchor {anchor!r} is not an integer")
        if anchor < 0 or anchor >= n:
            raise IndexError(f"anchor {anchor} outside 0..{n - 1}")
        start = max(0, anchor - BEFORE + 1)
        stop = min(n, anchor + AFTER + 1)
        out.update(range(start, stop))
    return out


def hq(n: int, seeds: set[int]) -> set[int]:
    """Record window outside the seeds. Same interval as ``window_indices``."""
    return window_indices(n, seeds) - seeds


class Partition:
    """Identity partition of two ordered files."""

    def __init__(
        self,
        old: list[Record],
        new: list[Record],
        *,
        modifications_are_retained: bool,
    ) -> None:
        self.old = old
        self.new = new
        self._check_accessions(old, "old")
        self._check_accessions(new, "new")
        old_ids = [identity_of(record) for record in old]
        new_ids = [identity_of(record) for record in new]
        if len(old_ids) != len(set(old_ids)) or len(new_ids) != len(set(new_ids)):
            raise Invalid("duplicate (accession, sequence hash) inside one file")
        old_set = set(old_ids)
        new_set = set(new_ids)
        hash_old = {record[0]: digest for record, (_acc, digest) in zip(old, old_ids)}
        hash_new = {record[0]: digest for record, (_acc, digest) in zip(new, new_ids)}
        self.modified = {
            accession
            for accession, digest in hash_old.items()
            if accession in hash_new and hash_new[accession] != digest
        }
        self.retained = {
            accession
            for accession, digest in hash_old.items()
            if accession in hash_new and hash_new[accession] == digest
        }
        if modifications_are_retained:
            self.retained |= self.modified
        treat = self.modified if modifications_are_retained else set()
        self.delta_minus = [
            index
            for index, record in enumerate(old)
            if record[0] not in treat and old_ids[index] not in new_set
        ]
        self.delta_plus = [
            index
            for index, record in enumerate(new)
            if record[0] not in treat and new_ids[index] not in old_set
        ]
        self.index_new = {record[0]: index for index, record in enumerate(new)}

    @staticmethod
    def _check_accessions(records: list[Record], kind: str) -> None:
        seen: dict[str, int] = {}
        for index, (accession, _header, _sequence) in enumerate(records):
            if not accession:
                raise Invalid(f"{kind} record {index} has an empty accession")
            previous = seen.setdefault(accession, index)
            if previous != index:
                raise Invalid(f"{kind} duplicate accession {accession!r}")


def map_site(old: list[Record], site: int, retained: set[str], index_new: dict[str, int]) -> int:
    """E1 index of the nearest preceding retained accession, or 0."""
    cursor = site - 1
    while cursor >= 0:
        accession = old[cursor][0]
        if accession in retained:
            return index_new[accession]
        cursor -= 1
    return 0


def n_e1(partition: Partition) -> set[int]:
    """Record window around each deletion site. Not the letter halo."""
    mapped = {
        map_site(partition.old, site, partition.retained, partition.index_new)
        for site in partition.delta_minus
    }
    return window_indices(len(partition.new), mapped)


def delta_q(old: list[Record], new: list[Record]) -> set[int]:
    """Added queries, modified queries, and unchanged queries in the record window."""
    if len({record[0] for record in old}) != len(old):
        raise Invalid("duplicate accession in Q0")
    if len({record[0] for record in new}) != len(new):
        raise Invalid("duplicate accession in Q1")
    hash_old = {record[0]: identity_of(record)[1] for record in old}
    added: set[int] = set()
    modified: set[int] = set()
    unchanged: set[int] = set()
    for index, record in enumerate(new):
        accession, digest = identity_of(record)
        previous = hash_old.get(accession)
        if previous is None:
            added.add(index)
        elif previous != digest:
            modified.add(index)
        else:
            unchanged.add(index)
    changed = added | modified
    nearby = window_indices(len(new), changed) & unchanged
    return added | modified | nearby


def discovery_indices(partition: Partition, mode: str) -> set[int]:
    """E1 indices searched for q not in DeltaQ.

    ``no_deletion`` leaves out ``N_E1``. ``no_modified`` is a partition that
    already treated modified accessions as retained.
    """
    if mode not in MODES:
        raise ValueError(mode)
    plus = set(partition.delta_plus)
    seeds = plus
    halo = fast_update.halo(partition.new, seeds, BEFORE, AFTER) if seeds else set()
    found = plus | set(halo)
    if mode != "no_deletion":
        found |= n_e1(partition)
    return found


def letter_total(records: list[Record], indices: list[int] | None = None) -> int:
    if indices is None:
        return sum(len(sequence) for _acc, _header, sequence in records)
    return sum(len(records[index][2]) for index in indices)


def write_fasta(records: list[Record], indices: list[int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for index in indices:
            _accession, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def file_md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def blast_argv(
    database: Path,
    query: Path,
    out: Path,
    tmp: Path,
    *,
    dbsize: int | None,
) -> list[str]:
    argv = [
        "blastp",
        "--db",
        str(database),
        "--query",
        str(query),
        "--out",
        str(out),
        "--tmpdir",
        str(tmp),
        *THETA_NR,
    ]
    if dbsize is None:
        if "--dbsize" in argv:
            raise Execution("stock argv carries --dbsize")
        return argv
    if dbsize <= 0:
        raise Execution(f"--dbsize {dbsize} is not a positive letter total")
    argv.extend(["--dbsize", str(dbsize)])
    return argv


def require_prediction(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise Invalid(f"PREDICTION.md is required: {path}")
    found = dict(PREDICTION_RE.findall(path.read_text(encoding="utf-8")))
    missing = [name for name in ("C_no_deletion", "C_no_modified") if name not in found]
    if missing:
        raise Invalid(f"PREDICTION.md has no committed d>0 line for {missing}")
    return found


def candidate_bytes(replay_bodies: list[bytes], groups: list[tuple[int, int]], queries: list[Record], u_q: dict[str, set[str]]) -> tuple[bytes, int]:
    """Concatenate rho_G over group replays. Old-stock bytes are not an argument."""
    parts: list[str] = []
    tau = 0
    for body, (start, end) in zip(replay_bodies, groups):
        group_ids = {queries[index][0] for index in range(start, end)}
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        for line in compare.lines_of(body):
            query_id, subject_id = compare.pair_of(line)
            if query_id not in group_ids or subject_id not in u_g:
                continue
            parts.append(line + "\n")
            if subject_id not in u_q[query_id]:
                tau += 1
    return "".join(parts).encode("utf-8"), tau


def targets_of(body: bytes, legal: set[str] | None) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for line in compare.lines_of(body):
        query_id, subject_id = compare.pair_of(line)
        if legal is not None and subject_id not in legal:
            raise Unresolved(subject_id)
        found.setdefault(query_id, set()).add(subject_id)
    return found


def build_u(
    queries: list[Record],
    changed: set[int],
    e1_ids: set[str],
    old_targets: dict[str, set[str]],
    subset_targets: dict[str, set[str]],
    full_targets: dict[str, set[str]],
) -> dict[str, set[str]]:
    built: dict[str, set[str]] = {}
    for index, record in enumerate(queries):
        query_id = record[0]
        if index in changed:
            built[query_id] = set(full_targets.get(query_id, set())) & e1_ids
        else:
            kept = set(old_targets.get(query_id, set())) & e1_ids
            kept |= set(subset_targets.get(query_id, set())) & e1_ids
            built[query_id] = kept
    return built


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> tuple[str, float]:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if "--tmpdir" in argv:
        Path(argv[argv.index("--tmpdir") + 1]).mkdir(parents=True, exist_ok=True)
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
        raise Execution(f"{argv[0]} exited {proc.returncode}: {tail}")
    return proc.stderr.decode("utf-8", "replace"), wall


def makedb(binary: Path, fasta: Path, database: Path, log_path: Path) -> float:
    _log, wall = run_diamond(
        binary,
        ["makedb", "--in", str(fasta), "--db", str(database), "--threads", "8"],
        log_path,
    )
    if not database.with_suffix(".dmnd").is_file() and not Path(str(database) + ".dmnd").is_file():
        raise Execution(f"makedb did not write {database}.dmnd")
    return wall


def require_db_fence(db_letters: int, tag: str) -> None:
    """Single-block fence. ``--dbsize`` is not this letter count."""
    if isinstance(db_letters, bool) or not isinstance(db_letters, int):
        raise Execution(f"{tag}: db_letters {db_letters!r} is not an integer")
    if not 0 < db_letters < FENCE:
        raise Execution(f"{tag}: db_letters {db_letters} is outside 0 < db_letters < {FENCE}")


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
    contract.check_preconditions(db_letters, query_letters, tag)
    if db_letters >= FENCE:
        raise Execution(f"{tag}: db_letters {db_letters} is not below {FENCE}")
    argv = blast_argv(database, query, out, tmp, dbsize=dbsize)
    log, wall = run_diamond(binary, argv, out.with_suffix(".log"))
    contract.check_log(log, tag)
    return out.read_bytes(), wall


def self_check() -> None:
    predictions = require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    if set(predictions) != {"C_no_deletion", "C_no_modified"}:
        raise AssertionError(predictions)

    old: list[Record] = [(f"a{i:02d}", f"a{i:02d} extra", "A" * 100) for i in range(40)]
    new: list[Record] = []
    for i in range(40):
        if i == 20:
            continue
        sequence = "B" * 100 if i == 5 else "A" * 100
        header = f"a{i:02d} renamed" if i == 7 else f"a{i:02d} extra"
        new.append((f"a{i:02d}", header, sequence))
    new.append(("z", "z extra", "Z" * 100))

    main = Partition(old, new, modifications_are_retained=False)
    if "a05" not in main.modified:
        raise AssertionError("modified accession missing")
    if 5 not in main.delta_plus or old.index(next(r for r in old if r[0] == "a05")) not in set(main.delta_minus):
        raise AssertionError("modified accession is not in both Delta sets")
    a05_old = next(i for i, record in enumerate(old) if record[0] == "a05")
    a05_new = next(i for i, record in enumerate(new) if record[0] == "a05")
    if a05_old not in main.delta_minus or a05_new not in main.delta_plus:
        raise AssertionError((main.delta_minus, main.delta_plus))
    if new[-1][0] != "z" or (len(new) - 1) not in main.delta_plus:
        raise AssertionError("pure addition is not in Delta+")
    if any(record[0] == "z" for record in old):
        raise AssertionError("fixture")
    if (len(new) - 1) in main.delta_minus:
        raise AssertionError("pure addition entered Delta-")
    a20 = next(i for i, record in enumerate(old) if record[0] == "a20")
    if a20 not in main.delta_minus:
        raise AssertionError("pure deletion missing from Delta-")
    if any(record[0] == "a20" for record in new):
        raise AssertionError("fixture")
    if "a07" in main.modified or "a07" not in main.retained:
        raise AssertionError("header-only change is a retained identity")
    if any(new[i][0] == "a07" for i in main.delta_plus):
        raise AssertionError("retained identity entered Delta+")

    deletion_window = n_e1(main)
    plus = set(main.delta_plus)
    letter = set(fast_update.halo(new, plus, BEFORE, AFTER))
    if deletion_window == letter:
        raise AssertionError("N_E1 collapsed to the letter halo")
    if not (deletion_window - plus - letter):
        raise AssertionError("N_E1 has no index outside Delta+ and H_E")
    mapped = map_site(old, a20, main.retained, main.index_new)
    if mapped != main.index_new["a19"]:
        raise AssertionError(mapped)
    expected = window_indices(len(new), {mapped})
    if (mapped - BEFORE) in expected or (mapped - BEFORE + 1) not in expected:
        raise AssertionError("record interval is not (mapped-16, mapped+32]")
    if expected != {k for k in range(len(new)) if mapped - BEFORE < k <= mapped + AFTER}:
        raise AssertionError("window helper drifted")

    # Leading deletion: E0 = (gone, kept), E1 = (kept,). Site 0 maps to 0.
    leading_old = [("gone", "gone", "G" * 50), ("kept", "kept", "K" * 50)]
    leading_new = [("kept", "kept", "K" * 50)]
    leading = Partition(leading_old, leading_new, modifications_are_retained=False)
    if map_site(leading.old, 0, leading.retained, leading.index_new) != 0:
        raise AssertionError("a site with no preceding retained accession must map to 0")

    queries_old = [(f"q{i:02d}", f"q{i:02d}", "Q" * 80) for i in range(80)]
    queries_new = list(queries_old)
    queries_new[20] = ("q20", "q20", "R" * 80)
    queries_new.append(("q80", "q80", "S" * 80))
    changed = delta_q(queries_old, queries_new)
    if 20 not in changed or 80 not in changed:
        raise AssertionError("modified and added queries are not in DeltaQ")
    if 20 - BEFORE in changed or (20 - BEFORE + 1) not in changed:
        raise AssertionError("DeltaQ record window boundary")
    if 20 + AFTER not in changed or 20 + AFTER + 1 in changed:
        raise AssertionError("DeltaQ after-boundary")
    context = hq(len(queries_new), {20})
    walked = set(fast_update.halo(queries_new, {20}, BEFORE, AFTER))
    if context == walked or not (context - walked):
        raise AssertionError("H_Q is the letter walk")

    no_deletion = discovery_indices(main, "no_deletion")
    full = discovery_indices(main, "main")
    only_window = full - no_deletion
    if not only_window or only_window & letter or only_window & plus:
        raise AssertionError("C_no_deletion did not drop only N_E1")
    blinded = Partition(old, new, modifications_are_retained=True)
    if blinded.modified != main.modified:
        raise AssertionError("modified count changed under the control")
    if any(record[0] == "a05" for i, record in enumerate(old) if i in blinded.delta_minus):
        raise AssertionError("C_no_modified left the modified accession in Delta-")
    if any(record[0] == "a05" for i, record in enumerate(new) if i in blinded.delta_plus):
        raise AssertionError("C_no_modified left the modified accession in Delta+")
    if a05_new in blinded.delta_plus or a05_old in blinded.delta_minus:
        raise AssertionError("C_no_modified kept the modified identity in a Delta set")

    groups = group_ranges(10, 4)
    if groups != [(0, 3), (3, 6), (6, 8), (8, 10)]:
        raise AssertionError(groups)
    if group_ranges(300, 4)[0] != (0, 75) or group_ranges(1000, 4)[-1] != (750, 1000):
        raise AssertionError("group_ranges drifted from carc/shard/split.py")

    stock_argv = blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=None)
    pinned_argv = blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=E1_L)
    if "--dbsize" in stock_argv:
        raise AssertionError("stock carries --dbsize")
    if pinned_argv[pinned_argv.index("--dbsize") + 1] != str(E1_L):
        raise AssertionError("discovery/replay dbsize")
    if THETA_NR != contract.THETA + ["--no-ranking"]:
        raise AssertionError("theta_nr drifted")

    tiny = [("q", "q", "QQQQ"), ("p", "p", "PPPP")]
    u_q = {"q": {"s"}, "p": set()}
    body, tau = candidate_bytes(
        [b"q\ts\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40\np\ts\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40\n"],
        [(0, 1)],
        tiny,
        u_q,
    )
    if body != b"q\ts\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40\n" or tau != 0:
        raise AssertionError((body, tau))
    old_only = b"FROM_OLD\n"
    if old_only.decode() in body.decode():
        raise AssertionError("candidate accepted an old-stock line")

    schema = {"wall_s": 0.0, "outcome": "exact"}
    if any("speed" in key for key in schema):
        raise AssertionError("speed field")
    require_db_fence(E1_L, "fixture")
    try:
        require_db_fence(FENCE, "fixture")
    except Execution:
        pass
    else:
        raise AssertionError("fence accepted the 256 MiB boundary")
    print("s2b self-check ok")


def load_checked(path: Path, md5: str, kind: str) -> list[Record]:
    if not path.is_file():
        raise Invalid(f"{kind} missing: {path}")
    found = file_md5(path)
    if found != md5:
        raise Invalid(f"{kind} md5 {found} != {md5}")
    records = fast_update.read_fasta_fast(path)
    try:
        contract.check_records(records, kind, hashes=False)
    except contract.ContractError as error:
        raise Invalid(str(error)) from error
    return records


def prepare_inputs() -> tuple[list[Record], list[Record], int, int, list[tuple[str, Path, list[Record]]]]:
    e0 = load_checked(E0_PATH, E0_MD5, "E0")
    e1 = load_checked(E1_PATH, E1_MD5, "E1")
    n0 = len(e0)
    n1 = len(e1)
    l0 = letter_total(e0)
    l1 = letter_total(e1)
    if n0 != E0_N:
        raise Invalid(f"E0 n {n0} != {E0_N}")
    if n1 != E1_N or l1 != E1_L:
        raise Invalid(f"E1 n {n1} L {l1} != {E1_N} {E1_L}")
    workloads = []
    for name, path, md5 in WORKLOADS:
        records = load_checked(path, md5, name)
        if not records:
            raise Invalid(f"{name} has no records")
        workloads.append((name, path, records))
    return e0, e1, l0, l1, workloads


def ensure_database(binary: Path, fasta: Path, database: Path, log_path: Path, cache: dict[Path, float]) -> float:
    if database in cache:
        return cache[database]
    wall = makedb(binary, fasta, database, log_path)
    cache[database] = wall
    return wall


def write_result(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def cell_directories(root: Path, workload: str, mode: str) -> Path:
    path = root / workload / mode
    path.mkdir(parents=True, exist_ok=True)
    return path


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
    partition = Partition(e0, e1, modifications_are_retained=blinded)
    changed = delta_q(queries, queries)
    directory = cell_directories(out, workload, mode)
    e1_ids = {record[0] for record in e1}
    timings: list[dict] = []
    disc_idx = sorted(discovery_indices(partition, mode))

    if changed:
        full_query = directory / "deltaq.faa"
        write_fasta(queries, sorted(changed), full_query)
        body, wall = search(
            binary,
            e1_db,
            full_query,
            directory / "deltaq.m8",
            directory / "deltaq_tmp",
            dbsize=l1,
            db_letters=letter_total(e1),
            query_letters=letter_total(queries, sorted(changed)),
            tag=f"{workload} {mode} deltaq",
        )
        timings.append({"step": "deltaq", "wall_s": wall})
        full_targets = targets_of(body, e1_ids)
    else:
        full_targets = {}

    rest = [index for index in range(len(queries)) if index not in changed]
    if disc_idx and rest:
        disc_letters = letter_total(e1, disc_idx)
        require_db_fence(disc_letters, f"{workload} {mode} discovery")
        disc_fa = directory / "disc.faa"
        write_fasta(e1, disc_idx, disc_fa)
        disc_db = directory / "disc_db"
        wall_db = ensure_database(binary, disc_fa, disc_db, directory / "disc_makedb.log", db_cache)
        timings.append({"step": "disc_makedb", "wall_s": wall_db})
        query_fa = directory / "disc_q.faa"
        write_fasta(queries, rest, query_fa)
        body, wall = search(
            binary,
            disc_db,
            query_fa,
            directory / "disc.m8",
            directory / "disc_tmp",
            dbsize=l1,
            db_letters=disc_letters,
            query_letters=letter_total(queries, rest),
            tag=f"{workload} {mode} discovery",
        )
        timings.append({"step": "discovery", "wall_s": wall})
        subset_targets = targets_of(body, e1_ids)
    else:
        subset_targets = {}

    old_targets = targets_of(stock_old, None)
    u_q = build_u(queries, changed, e1_ids, old_targets, subset_targets, full_targets)
    groups = group_ranges(len(queries), G)
    replay_bodies: list[bytes] = []
    for group_index, (start, end) in enumerate(groups):
        members = set(range(start, end))
        query_idx = sorted(members | hq(len(queries), members))
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise Unresolved(sorted(unknown)[0])
        ref_idx = sorted(set(partition.index_new[subject] for subject in u_g) | set(
            fast_update.halo(
                e1,
                {partition.index_new[subject] for subject in u_g},
                BEFORE,
                AFTER,
            )
        )) if u_g else []
        group_dir = directory / f"g{group_index}"
        if not query_idx or not ref_idx:
            replay_bodies.append(b"")
            continue
        ref_letters = letter_total(e1, ref_idx)
        require_db_fence(ref_letters, f"{workload} {mode} g{group_index}")
        qfa = group_dir / "q.faa"
        rfa = group_dir / "r.faa"
        write_fasta(queries, query_idx, qfa)
        write_fasta(e1, ref_idx, rfa)
        rdb = group_dir / "db"
        wall_db = ensure_database(binary, rfa, rdb, group_dir / "makedb.log", db_cache)
        timings.append({"step": f"replay_{group_index}_makedb", "wall_s": wall_db})
        body, wall = search(
            binary,
            rdb,
            qfa,
            group_dir / "out.m8",
            group_dir / "tmp",
            dbsize=l1,
            db_letters=ref_letters,
            query_letters=letter_total(queries, query_idx),
            tag=f"{workload} {mode} g{group_index}",
        )
        timings.append({"step": f"replay_{group_index}", "wall_s": wall})
        replay_bodies.append(body)

    candidate, tau = candidate_bytes(replay_bodies, groups, queries, u_q)
    delta = compare.multiset_delta(stock_new, candidate)
    return {
        "mode": mode,
        "ordered_equal": compare.ordered_equal(stock_new, candidate),
        "tau": tau,
        "sum_q_abs_U": sum(len(targets) for targets in u_q.values()),
        "abs_E1": len(e1),
        "delta_minus": len(partition.delta_minus),
        "delta_plus": len(partition.delta_plus),
        "modified": len(partition.modified),
        "discovery_n": len(disc_idx),
        "wall": timings,
        **delta,
    }


def run(out: Path, binary: Path) -> int:
    checkout = Path(__file__).resolve().parents[2]
    if checkout == SHARED or (SHARED.exists() and checkout == SHARED.resolve()):
        print("refusing to run from the shared checkout", file=sys.stderr)
        return 2
    predictions = require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    if not binary.is_file():
        raise Invalid(f"binary missing: {binary}")
    found_sha = file_sha256(binary)
    if found_sha != BINARY_SHA256:
        raise Invalid(f"binary sha256 {found_sha} != {BINARY_SHA256}")

    out.mkdir(parents=True, exist_ok=True)
    e0, e1, l0, l1, workloads = prepare_inputs()
    true = Partition(e0, e1, modifications_are_retained=False)
    payload: dict = {
        "label": LABEL,
        "development_exact_is_o1": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "source_commit": SOURCE_COMMIT,
        "admission_file": ADMISSION_FILE,
        "admission_lines": ADMISSION_LINES,
        "admission_reads_L": False,
        "identity": "(accession, sha256(sequence bytes with newline bytes removed))",
        "g": G,
        "predictions": predictions,
        "counts": {
            "delta_minus": len(true.delta_minus),
            "delta_plus": len(true.delta_plus),
            "modified": len(true.modified),
            "n_e0": len(e0),
            "n_e1": len(e1),
            "L_e0": l0,
            "L_e1": l1,
        },
        "workloads": [],
    }
    db_root = out / "db"
    db_root.mkdir(parents=True, exist_ok=True)
    db_cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    e1_db = db_root / "e1"
    require_db_fence(l0, "E0")
    require_db_fence(l1, "E1")
    ensure_database(binary, E0_PATH, e0_db, db_root / "e0_makedb.log", db_cache)
    ensure_database(binary, E1_PATH, e1_db, db_root / "e1_makedb.log", db_cache)

    outcome = "exact"
    for name, query_path, queries in workloads:
        q_letters = letter_total(queries)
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
            e0=e0,
            e1=e1,
            queries=queries,
            l1=l1,
            e1_db=e1_db,
            stock_old=stock_old,
            stock_new=stock_new,
            db_cache=db_cache,
        )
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
        for mode, key in (("no_deletion", "C_no_deletion"), ("no_modified", "C_no_modified")):
            cell = one_cell(
                binary=binary,
                out=out,
                workload=name,
                mode=mode,
                e0=e0,
                e1=e1,
                queries=queries,
                l1=l1,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )
            predicted_yes = predictions[key] == "yes"
            cell["predicted_d_gt_0"] = predicted_yes
            cell["prediction_holds"] = (cell["d"] > 0) == predicted_yes
            workload_row["cells"].append(cell)
            if not cell["prediction_holds"]:
                outcome = "finding"
            print(f"{name} {key} d={cell['d']} predicted_d>0={predicted_yes}")
        write_result(out / "result.json", payload)
    payload["outcome"] = outcome
    write_result(out / "result.json", payload)
    print(f"outcome={outcome}")
    return 0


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
    except Invalid as error:
        print(f"INVALID_INPUT: {error}", file=sys.stderr)
        if out.exists():
            write_result(out / "result.json", {"label": LABEL, "outcome": "invalid_input", "reason": str(error)})
        return 2
    except (Execution, Unresolved, contract.ContractError) as error:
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
