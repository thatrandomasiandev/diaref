#!/usr/bin/env python3
"""BLAST+ 2.14.1 sharding pilot.

Development data. EXACT is ordered byte equality with one safe
single-database stock. It is not O1 and it is not a speed claim.
The procedure is carc/blast_shard/PROTOCOL.md.

Usage:
  python3 -I carc/blast_shard/driver.py OUT
  python3 -I carc/blast_shard/driver.py --array-task INDEX OUT
  python3 -I carc/blast_shard/driver.py --self-check
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import shlex
import subprocess
import sys
from collections import Counter
from pathlib import Path


# Frozen cell inventory. Order matches run() and CELLS.md. Do not reorder.
REGISTERED_CELLS: tuple[dict, ...] = (
    {"index": 0, "kind": "determinism", "workload": "TE", "k": None, "g": None},
    {"index": 1, "kind": "determinism", "workload": "W1", "k": None, "g": None},
    {"index": 2, "kind": "halo_empty", "workload": "TE", "k": 2, "g": 1},
    {"index": 3, "kind": "halo_empty", "workload": "W1", "k": 2, "g": 1},
    {"index": 4, "kind": "halo_empty", "workload": "TE", "k": 4, "g": 1},
    {"index": 5, "kind": "halo_empty", "workload": "W1", "k": 4, "g": 1},
    {"index": 6, "kind": "halo_empty", "workload": "TE", "k": 8, "g": 1},
    {"index": 7, "kind": "halo_empty", "workload": "W1", "k": 8, "g": 1},
    {"index": 8, "kind": "unpinned", "workload": "TE", "k": 4, "g": 1},
    {"index": 9, "kind": "unpinned", "workload": "W1", "k": 4, "g": 1},
    {"index": 10, "kind": "default_max_target_seqs", "workload": "TE", "k": None, "g": None},
    {"index": 11, "kind": "default_max_target_seqs", "workload": "W1", "k": None, "g": None},
    {"index": 12, "kind": "multivolume", "workload": "TE", "k": None, "g": None},
    {"index": 13, "kind": "multivolume", "workload": "W1", "k": None, "g": None},
    {"index": 14, "kind": "grid", "workload": "TE", "k": 2, "g": 1},
    {"index": 15, "kind": "grid", "workload": "W1", "k": 2, "g": 1},
    {"index": 16, "kind": "grid", "workload": "TE", "k": 2, "g": 4},
    {"index": 17, "kind": "grid", "workload": "W1", "k": 2, "g": 4},
    {"index": 18, "kind": "grid", "workload": "TE", "k": 4, "g": 1},
    {"index": 19, "kind": "grid", "workload": "W1", "k": 4, "g": 1},
    {"index": 20, "kind": "grid", "workload": "TE", "k": 4, "g": 4},
    {"index": 21, "kind": "grid", "workload": "W1", "k": 4, "g": 4},
    {"index": 22, "kind": "grid", "workload": "TE", "k": 8, "g": 1},
    {"index": 23, "kind": "grid", "workload": "W1", "k": 8, "g": 1},
    {"index": 24, "kind": "grid", "workload": "TE", "k": 8, "g": 4},
    {"index": 25, "kind": "grid", "workload": "W1", "k": 8, "g": 4},
)


PARENT = "24d7858459338cd67475be91c34058f4cdc62b9e"
BRANCH = "p2-pilots"
LABEL = "BLAST_SHARD"
NSEQ = 575748
LETTERS = 209017843
DBSIZE = "209017843"
MAX_TARGET = "575748"
SINGLE_CAP = "3GB"
MULTI_CAP = "100MB"
BEFORE = 16
AFTER = 32
SHARED = "/scratch1/jjt_373/halo-carc/checkout"
PREDICTION_C0 = (
    "If BLAST has no neighbor coupling (class C0), "
    "the H_E-empty control has d = 0."
)
OUTFMT = (
    "6 qseqid sseqid pident length mismatch gapopen "
    "qstart qend sstart send evalue bitscore"
)
NATURAL_BOUNDARIES = {
    2: (266811,),
    4: (130897, 266811, 431110),
    8: (65382, 130897, 201251, 266811, 330723, 431110, 493577),
}
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
WORKLOADS = (
    {
        "name": "TE",
        "path": "/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa",
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "sha256": "93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8",
        "bytes": 114470,
    },
    {
        "name": "W1",
        "path": "/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa",
        "md5": "73885735a402007a416ddcc7ef8b694a",
        "sha256": "b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643",
        "bytes": None,
    },
)


class Invalid(Exception):
    """A pinned input failed. No search is a result."""


class Execution(Exception):
    """makeblastdb, blastp, or the tabular file failed."""


class Unresolved(Exception):
    """A printed id is not a record id of the file that produced it."""

    def __init__(self, printed: str) -> None:
        super().__init__(printed)
        self.printed = printed


def install_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    for entry in (root, root / "engineering", root / "halo"):
        text = str(entry)
        while text in sys.path:
            sys.path.remove(text)
        sys.path.insert(0, text)
    return root


ROOT = install_path()

from carc.shard.split import group_ranges  # noqa: E402
from carc.shard import compare  # noqa: E402
import fast_update  # noqa: E402


def file_digests(path: Path) -> tuple[str, str, int]:
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
            size += len(chunk)
    return md5.hexdigest(), sha.hexdigest(), size


def read_fasta(path: Path) -> list[tuple[str, str, str]]:
    """Same record split as engineering/fast_update.py read_fasta_fast.

    Lengths are sums of those sequences. A second strip would disagree with L.
    """
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if path.name.endswith(".gz") else raw).decode("utf-8")
    records = []
    for chunk in text.split("\n>"):
        if not chunk:
            continue
        if chunk[0] == ">":
            chunk = chunk[1:]
        head, _, rest = chunk.partition("\n")
        records.append((head.split()[0], head, rest.replace("\n", "")))
    return records


def write_fasta(records, indices, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for index in indices:
            _rec_id, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def alias_text(volumes: list[str], *, statistics: bool, min_length: int | None) -> str:
    """Safe aliases pin STATS_NSEQ and the full-E minimum. The unpinned alias is DBLIST only."""
    if not volumes:
        raise Execution("alias DBLIST is empty")
    lines = ["DBLIST " + " ".join(volumes)]
    if statistics:
        if type(min_length) is not int or min_length < 1:
            raise Execution(f"MIN_SEQ_LENGTH {min_length!r} is not a positive integer")
        lines.insert(0, "# MIN_SEQ_LENGTH is the minimum length of the full reference E, not of this subset.")
        lines.append(f"STATS_NSEQ {NSEQ}")
        lines.append(f"MIN_SEQ_LENGTH {min_length}")
    elif min_length is not None:
        raise Execution("unpinned alias does not carry MIN_SEQ_LENGTH")
    return "\n".join(lines) + "\n"


def alias_keys(text: str) -> list[str]:
    keys = []
    for line in text.splitlines():
        if not line or line[0] == "#":
            continue
        keys.append(line.split()[0])
    return keys


def volume_names(stem: Path) -> list[str]:
    parent = stem.parent
    name = stem.name
    numbered = []
    for path in parent.glob(f"{name}.*.pin"):
        middle = path.name[len(name) + 1 : -4]
        if middle.isdigit():
            numbered.append((int(middle), path.name[:-4]))
    if numbered:
        numbered.sort()
        return [base for _number, base in numbered]
    if (parent / f"{name}.pin").is_file():
        return [name]
    raise Execution(f"no protein volume for {stem}")


def blast_env() -> dict[str, str]:
    env = os.environ.copy()
    env["BATCH_SIZE"] = "1"
    env.pop("ADAPTIVE_CBS", None)
    env.pop("OLD_FSC", None)
    env.pop("BLAST_MT_QUERY_BATCH_SIZE", None)
    return env


def blast_argv(db: Path, query: Path, out: Path, *, dbsize: bool, max_target: bool) -> list[str]:
    argv = [
        "blastp",
        "-db", str(db),
        "-query", str(query),
        "-out", str(out),
        "-outfmt", OUTFMT,
        "-num_threads", "1",
    ]
    if dbsize:
        argv.extend(["-dbsize", DBSIZE])
    if max_target:
        argv.extend(["-max_target_seqs", MAX_TARGET])
    return argv


def assert_blast_argv(argv: list[str], *, dbsize: bool, max_target: bool) -> None:
    if "-comp_based_stats" in argv or "-searchsp" in argv or "-parse_seqids" in argv:
        raise Execution(f"forbidden flag in {argv}")
    if argv.count("-num_threads") != 1 or argv[argv.index("-num_threads") + 1] != "1":
        raise Execution("num_threads is not 1")
    if dbsize:
        slot = argv.index("-dbsize")
        if argv[slot + 1] != DBSIZE:
            raise Execution("dbsize is not the full reference length")
    elif "-dbsize" in argv:
        raise Execution("-dbsize was passed to an unpinned search")
    if max_target:
        slot = argv.index("-max_target_seqs")
        if argv[slot + 1] != MAX_TARGET:
            raise Execution("max_target_seqs is not n(E)")
    elif "-max_target_seqs" in argv:
        raise Execution("-max_target_seqs was passed to the default-heap search")


def run_cmd(argv: list[str], cwd: Path, log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "command.txt").write_text(shlex.join(argv) + "\n", encoding="utf-8")
    proc = subprocess.run(
        argv,
        cwd=cwd,
        env=blast_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    (log_dir / "stdout.txt").write_bytes(proc.stdout)
    (log_dir / "stderr.txt").write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr[-2000:].decode("utf-8", "replace")
        raise Execution(f"{argv[0]} exited {proc.returncode}: {tail}")


def build_db(
    fasta: Path,
    directory: Path,
    stem: str,
    cap: str,
    statistics: bool,
    min_length: int | None,
) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    out_stem = directory / stem
    argv = [
        "makeblastdb",
        "-in", str(fasta),
        "-dbtype", "prot",
        "-out", str(out_stem),
        "-max_file_sz", cap,
    ]
    if "-parse_seqids" in argv:
        raise Execution("parse_seqids was passed")
    run_cmd(argv, directory, directory)
    volumes = volume_names(out_stem)
    if cap == SINGLE_CAP and len(volumes) != 1:
        raise Execution(f"single-volume build produced {len(volumes)} volumes")
    if cap == MULTI_CAP and len(volumes) < 2:
        raise Execution("multi-volume build produced fewer than 2 volumes")
    text = alias_text(volumes, statistics=statistics, min_length=min_length)
    keys = alias_keys(text)
    if statistics:
        if keys != ["DBLIST", "STATS_NSEQ", "MIN_SEQ_LENGTH"]:
            raise Execution(f"safe alias keys {keys}")
        if f"MIN_SEQ_LENGTH {min_length}" not in text.splitlines():
            raise Execution("MIN_SEQ_LENGTH was not the full-E integer")
    elif keys != ["DBLIST"]:
        raise Execution(f"unpinned alias keys {keys}")
    alias = directory / f"{stem}.pal"
    alias.write_text(text, encoding="utf-8", newline="\n")
    if alias.read_text(encoding="utf-8") != text:
        raise Execution("alias reread disagrees")
    return out_stem


def tool_version(binary: str) -> str:
    proc = subprocess.run(
        [binary, "-version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=blast_env(),
        check=False,
    )
    text = proc.stdout.decode("utf-8", "replace")
    if proc.returncode != 0 or "2.14.1" not in text:
        raise Invalid(f"{binary} is not BLAST+ 2.14.1: {text[:400]}")
    return text.splitlines()[0].strip()


def join_lines(lines: list[str]) -> bytes:
    if not lines:
        return b""
    return "".join(f"{line}\n" for line in lines).encode("utf-8")


def require_canonical(data: bytes, label: str) -> None:
    try:
        lines = compare.lines_of(data)
    except (TypeError, ValueError) as exc:
        raise Execution(f"{label}: {exc}") from exc
    if data != join_lines(lines):
        raise Execution(f"{label}: output is not canonical tabular lines")


def id_index(records) -> dict[str, int]:
    index: dict[str, int] = {}
    for position, (rec_id, _header, sequence) in enumerate(records):
        if not rec_id or not sequence:
            raise Invalid("empty id or sequence")
        if rec_id in index:
            raise Invalid(f"duplicate id {rec_id}")
        index[rec_id] = position
    return index


def resolve(printed: str, index: dict[str, int]) -> str:
    if printed in index:
        return printed
    if printed.startswith("lcl|") and printed[4:] in index:
        return printed[4:]
    raise Unresolved(printed)


def groups_of(n_query: int, g: int) -> list[tuple[int, int]]:
    raw = group_ranges(n_query, g)
    groups: list[tuple[int, int]] = []
    cursor = 0
    for item in raw:
        lo, hi = int(item[0]), int(item[1])
        if lo != cursor or hi < lo or hi > n_query:
            raise Execution(f"group_ranges({n_query}, {g}) is not a contiguous cover")
        groups.append((lo, hi))
        cursor = hi
    if cursor != n_query or len(groups) != g:
        raise Execution(f"group_ranges({n_query}, {g}) does not cover {n_query}")
    widths = [hi - lo for lo, hi in groups]
    if widths and (max(widths) - min(widths) > 1 or any(widths[i] < widths[i + 1] for i in range(len(widths) - 1))):
        raise Execution("group widths are not the registered shape")
    return groups


def partitions(bounds: tuple[int, ...], n: int) -> list[tuple[int, int]]:
    edges = (0,) + tuple(bounds) + (n,)
    return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]


def load_natural(path: Path, n: int) -> dict[int, list[tuple[int, int]]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Invalid(f"cuts: {exc}") from exc
    if not isinstance(raw, dict) or raw.get("outcome") != "cuts":
        raise Invalid("cuts outcome is not cuts")
    if raw.get("n") != n or raw.get("L") != LETTERS or raw.get("reference_md5") != REFERENCE_MD5:
        raise Invalid("cuts n, L, or reference md5 disagrees with the pins")
    natural = raw.get("natural")
    if not isinstance(natural, dict):
        raise Invalid("cuts natural block is missing")
    ranges: dict[int, list[tuple[int, int]]] = {}
    for k, bounds in NATURAL_BOUNDARIES.items():
        entry = natural.get(str(k))
        if not isinstance(entry, dict):
            raise Invalid(f"natural k={k} is missing")
        got = entry.get("boundaries")
        if tuple(got) != bounds:
            raise Invalid(f"natural k={k} boundaries are not the registered indices")
        expect = partitions(bounds, n)
        file_ranges = entry.get("ranges")
        if file_ranges != [list(item) for item in expect]:
            raise Invalid(f"natural k={k} ranges are not the partition of the registered boundaries")
        ranges[k] = expect
    return ranges


def neighbor_ids(records, bounds: tuple[int, ...]) -> set[str]:
    n = len(records)
    indices: set[int] = set()
    for boundary in bounds:
        if boundary <= 0 or boundary >= n:
            raise Invalid(f"boundary {boundary} is outside 1..{n - 1}")
        indices |= fast_update.halo(records, {boundary - 1, boundary}, BEFORE, AFTER)
    return {records[index][0] for index in indices}


def load_reference():
    if not REFERENCE.is_file():
        raise Invalid(f"reference missing: {REFERENCE}")
    md5, _sha, _size = file_digests(REFERENCE)
    if md5 != REFERENCE_MD5:
        raise Invalid("reference md5 mismatch")
    try:
        records = read_fasta(REFERENCE)
    except (OSError, UnicodeError, gzip.BadGzipFile) as exc:
        raise Invalid(f"reference unreadable: {exc}") from exc
    if len(records) != NSEQ:
        raise Invalid(f"reference n {len(records)} != {NSEQ}")
    letters = sum(len(sequence) for _rec_id, _header, sequence in records)
    if letters != LETTERS:
        raise Invalid(f"reference L {letters} != {LETTERS}")
    id_index(records)
    minimum = min(len(sequence) for _rec_id, _header, sequence in records)
    if type(minimum) is not int or minimum < 1:
        raise Invalid("minimum length is not a positive integer")
    return records, minimum


def load_workload(spec: dict) -> dict:
    path = Path(spec["path"])
    if not path.is_file():
        raise Invalid(f"{spec['name']} missing: {path}")
    try:
        md5, sha, size = file_digests(path)
    except OSError as exc:
        raise Invalid(f"{spec['name']}: {exc}") from exc
    if md5 != spec["md5"] or sha != spec["sha256"]:
        raise Invalid(f"{spec['name']} digest mismatch")
    if spec["bytes"] is not None and size != spec["bytes"]:
        raise Invalid(f"{spec['name']} byte count {size} != {spec['bytes']}")
    try:
        records = read_fasta(path)
    except (OSError, UnicodeError) as exc:
        raise Invalid(f"{spec['name']} unreadable: {exc}") from exc
    if not records:
        raise Invalid(f"{spec['name']} has no records")
    return {
        "name": spec["name"],
        "path": str(path),
        "records": records,
        "index": id_index(records),
        "n": len(records),
    }


def write_result(out: Path, result: dict) -> None:
    path = out / "result.json"
    tmp = out / "result.json.tmp"
    payload = (json.dumps(result, indent=2) + "\n").encode("utf-8")
    with tmp.open("wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def is_shared_checkout(root: Path) -> bool:
    try:
        resolved = root.resolve()
    except OSError:
        return False
    shared = Path(SHARED)
    try:
        if shared.exists() and resolved == shared.resolve():
            return True
    except OSError:
        return False
    return str(resolved) == SHARED


def blast_search(db: Path, query: Path, out: Path, log_dir: Path, *, dbsize: bool, max_target: bool) -> bytes:
    out.parent.mkdir(parents=True, exist_ok=True)
    argv = blast_argv(db, query, out, dbsize=dbsize, max_target=max_target)
    assert_blast_argv(argv, dbsize=dbsize, max_target=max_target)
    run_cmd(argv, db.parent, log_dir)
    try:
        data = out.read_bytes()
    except OSError as exc:
        raise Execution(f"unreadable blast output: {exc}") from exc
    require_canonical(data, str(out))
    return data


def ingest(body: bytes, found: list[set[int]], query_index: dict[str, int], ref_index: dict[str, int]) -> None:
    n = len(found)
    for line in compare.lines_of(body):
        query, subject = compare.pair_of(line)
        qi = query_index[resolve(query, query_index)]
        si = ref_index[resolve(subject, ref_index)]
        if qi < 0 or qi >= n:
            raise Unresolved(query)
        found[qi].add(si)


def discover(world: dict, kind: str, workload: dict, k: int, *, halo_on: bool, statistics: bool, dbsize: bool) -> dict:
    key = (kind, workload["name"], k, halo_on, statistics, dbsize)
    cache = world["cache"]
    if key in cache:
        cached = cache[key]
        cached["reused"] = True
        return cached
    found: list[set[int]] = [set() for _ in workload["records"]]
    paths: list[Path] = []
    root = world["out"] / "work" / kind / workload["name"] / f"k{k}" / "discovery"
    reference = world["reference"]
    for shard, (lo, hi) in enumerate(world["ranges"][k]):
        keep = set(range(lo, hi))
        extra = fast_update.halo(reference, keep, BEFORE, AFTER) if halo_on else set()
        order = sorted(keep | extra)
        stage = root / f"s{shard}"
        fasta = stage / "ref.faa"
        write_fasta(reference, order, fasta)
        db = build_db(
            fasta, stage / "db", "shard", SINGLE_CAP, statistics,
            world["min_length"] if statistics else None,
        )
        out = stage / "out.m8"
        print(f"search {kind} {workload['name']} k={k} shard={shard} queries={workload['n']}", flush=True)
        body = blast_search(
            db, Path(workload["path"]), out, stage, dbsize=dbsize, max_target=True,
        )
        ingest(body, found, workload["index"], world["ref_index"])
        paths.append(out)
    payload = {"found": found, "paths": paths, "reused": False}
    cache[key] = payload
    return payload


def filter_kept(
    body: bytes,
    members: set[int],
    u_g: set[int],
    found: list[set[int]],
    query_index: dict[str, int],
    ref_index: dict[str, int],
) -> tuple[list[str], int]:
    kept: list[str] = []
    tau = 0
    for line in compare.lines_of(body):
        query, subject = compare.pair_of(line)
        qi = query_index[resolve(query, query_index)]
        si = ref_index[resolve(subject, ref_index)]
        if qi not in members or si not in u_g:
            continue
        kept.append(line)
        if si not in found[qi]:
            tau += 1
    return kept, tau


def replay(
    world: dict,
    kind: str,
    workload: dict,
    k: int,
    g: int,
    found: list[set[int]],
    *,
    halo_on: bool,
    statistics: bool,
    dbsize: bool,
) -> tuple[bytes, str, list[dict]]:
    groups = groups_of(workload["n"], g)
    lines: list[str] = []
    rows = []
    root = world["out"] / "work" / kind / workload["name"] / f"k{k}" / f"g{g}"
    reference = world["reference"]
    for index, (lo, hi) in enumerate(groups):
        members = set(range(lo, hi))
        u_g: set[int] = set()
        for qi in range(lo, hi):
            u_g |= found[qi]
        if not u_g:
            rows.append({
                "index": index, "range": [lo, hi], "u_g": 0, "subset_n": 0,
                "halo_n": 0, "rows": 0, "tau": 0, "empty": True,
            })
            continue
        extra = fast_update.halo(reference, u_g, BEFORE, AFTER) if halo_on else set()
        order = sorted(u_g | extra)
        stage = root / f"group{index}"
        write_fasta(reference, order, stage / "ref.faa")
        write_fasta(workload["records"], range(lo, hi), stage / "query.faa")
        db = build_db(
            stage / "ref.faa", stage / "db", "replay", SINGLE_CAP, statistics,
            world["min_length"] if statistics else None,
        )
        out = stage / "out.m8"
        print(
            f"search {kind} {workload['name']} k={k} g={g} group={index} queries={hi - lo}",
            flush=True,
        )
        body = blast_search(db, stage / "query.faa", out, stage, dbsize=dbsize, max_target=True)
        kept, tau = filter_kept(body, members, u_g, found, workload["index"], world["ref_index"])
        lines.extend(kept)
        rows.append({
            "index": index,
            "range": [lo, hi],
            "u_g": len(u_g),
            "subset_n": len(order),
            "halo_n": len(extra),
            "rows": len(kept),
            "tau": tau,
            "empty": False,
        })
    fhat = join_lines(lines)
    path = world["out"] / "fhat" / kind / workload["name"] / f"k{k}" / f"g{g}" / "fhat.m8"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fhat)
    return fhat, str(path), rows


def fill_delta(cell: dict, stock: bytes, other: bytes, n_query: int) -> None:
    delta = compare.multiset_delta(stock, other)
    cell.update(delta)
    cell["ordered_equal"] = compare.ordered_equal(stock, other)
    cell["exact"] = compare.cell_outcome(cell["ordered_equal"], False)
    cell["phi"] = compare.phi(stock, other, n_query)
    if cell["ordered_equal"] and cell["d"] != 0:
        raise Execution("ordered equality with nonzero d")
    if not cell["ordered_equal"] and cell["d"] == 0 and not cell["reorder_only"]:
        raise Execution("byte difference is neither a multiset change nor a reorder")


def differing_subjects(stock: bytes, other: bytes, ref_index: dict[str, int]) -> set[str]:
    left = Counter(compare.lines_of(stock))
    right = Counter(compare.lines_of(other))
    subjects: set[str] = set()

    def take(line: str) -> None:
        _query, subject = compare.pair_of(line)
        subjects.add(resolve(subject, ref_index))

    for line, count in left.items():
        if count > right.get(line, 0):
            take(line)
    for line, count in right.items():
        if count > left.get(line, 0):
            take(line)
    return subjects


def base_cell(kind: str, workload: str, k, g) -> dict:
    return {
        "kind": kind,
        "workload": workload,
        "data": "development",
        "k": k,
        "g": g,
        "d": None,
        "ordered_equal": None,
        "exact": None,
        "mechanism": None,
        "expectation_failed": False,
        "stop": False,
    }


def miss_fields(cell: dict, stock: bytes, paths: list[Path]) -> None:
    bodies = [path.read_bytes() for path in paths]
    scored = compare.miss_spur(stock, bodies)
    cell["miss"] = scored["miss"]
    cell["spur"] = scored["spur"]


def run_determinism(world: dict, workload: dict) -> tuple[dict, str | None]:
    cell = base_cell("determinism", workload["name"], None, None)
    try:
        bodies = []
        paths = []
        for run in (1, 2):
            stage = world["out"] / "stock" / workload["name"] / f"run{run}"
            out = stage / "out.m8"
            print(f"search determinism {workload['name']} run={run}", flush=True)
            bodies.append(blast_search(
                world["stock_db"], Path(workload["path"]), out, stage, dbsize=True, max_target=True,
            ))
            paths.append(str(out))
        fill_delta(cell, bodies[0], bodies[1], workload["n"])
        cell["run1"] = paths[0]
        cell["run2"] = paths[1]
    except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
        return caught(cell, exc)
    if cell["d"] != 0 or not cell["ordered_equal"]:
        cell["stop"] = True
        return cell, "determinism"
    world["stock_path"][workload["name"]] = paths[0]
    return cell, None


def stock_bytes(world: dict, name: str) -> bytes:
    return Path(world["stock_path"][name]).read_bytes()


def run_pipeline(
    world: dict,
    kind: str,
    workload: dict,
    k: int,
    g: int,
    *,
    halo_on: bool,
    statistics: bool,
    dbsize: bool,
) -> tuple[dict, str | None]:
    cell = base_cell(kind, workload["name"], k, g)
    cell["halo"] = halo_on
    cell["stats_nseq"] = statistics
    cell["dbsize"] = dbsize
    try:
        disc = discover(
            world, kind, workload, k, halo_on=halo_on, statistics=statistics, dbsize=dbsize,
        )
        cell["discovery_reused"] = disc["reused"]
        cell["discovery"] = [str(path) for path in disc["paths"]]
        fhat, path, rows = replay(
            world, kind, workload, k, g, disc["found"],
            halo_on=halo_on, statistics=statistics, dbsize=dbsize,
        )
        cell["fhat"] = path
        cell["groups"] = rows
        cell["tau"] = sum(row["tau"] for row in rows)
        stock = stock_bytes(world, workload["name"])
        fill_delta(cell, stock, fhat, workload["n"])
        miss_fields(cell, stock, disc["paths"])
    except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
        return caught(cell, exc)
    return cell, None


def name_or_stop(cell: dict, subjects: set[str], neighbor: set[str], mechanism: str) -> str | None:
    cell["differing_subject_n"] = len(subjects)
    cell["neighbor_subject_n"] = len(subjects & neighbor)
    if cell["ordered_equal"]:
        return None
    if cell["d"] > 0 and subjects and subjects <= neighbor:
        cell["mechanism"] = mechanism
        return None
    cell["stop"] = True
    cell["outside_sample"] = sorted(subjects - neighbor)[:20]
    return "unexplained"


def caught(cell: dict, exc: Exception) -> tuple[dict, str]:
    cell["stop"] = True
    if isinstance(exc, Unresolved):
        cell["error"] = exc.printed
        return cell, "id_unresolved"
    cell["error"] = str(exc)
    return cell, "execution"


def run_halo_empty(world: dict, workload: dict, k: int) -> tuple[dict, str | None]:
    cell, reason = run_pipeline(
        world, "halo_empty", workload, k, 1,
        halo_on=False, statistics=True, dbsize=True,
    )
    if reason:
        return cell, reason
    neighbor = world["neighbors"][k]
    cell["neighbor_n"] = len(neighbor)
    if cell["ordered_equal"]:
        return cell, None
    if cell["d"] == 0:
        cell["stop"] = True
        return cell, "unexplained"
    try:
        subjects = differing_subjects(
            stock_bytes(world, workload["name"]), Path(cell["fhat"]).read_bytes(), world["ref_index"],
        )
    except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
        return caught(cell, exc)
    return cell, name_or_stop(cell, subjects, neighbor, "C0 neighbor")


def run_unpinned(world: dict, workload: dict) -> tuple[dict, str | None]:
    cell, reason = run_pipeline(
        world, "unpinned", workload, 4, 1,
        halo_on=True, statistics=False, dbsize=False,
    )
    if reason:
        return cell, reason
    if cell["ordered_equal"]:
        cell["expectation_failed"] = True
        return cell, None
    if cell["d"] > 0:
        cell["mechanism"] = "unpinned"
        return cell, None
    cell["stop"] = True
    return cell, "unexplained"


def run_default_heap(world: dict, workload: dict) -> tuple[dict, str | None]:
    cell = base_cell("default_max_target_seqs", workload["name"], None, None)
    stage = world["out"] / "work" / "default_max_target_seqs" / workload["name"]
    out = stage / "out.m8"
    print(f"search default_max_target_seqs {workload['name']}", flush=True)
    try:
        body = blast_search(
            world["stock_db"], Path(workload["path"]), out, stage, dbsize=True, max_target=False,
        )
        stock = stock_bytes(world, workload["name"])
        fill_delta(cell, stock, body, workload["n"])
    except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
        return caught(cell, exc)
    cell["out"] = str(out)
    if cell["d"] > 0 and cell["nu"] >= 1:
        cell["mechanism"] = "default max_target_seqs heap cut"
        return cell, None
    if cell["ordered_equal"]:
        return cell, None
    cell["stop"] = True
    return cell, "unexplained"


def run_multivolume(world: dict, workload: dict) -> tuple[dict, str | None]:
    cell = base_cell("multivolume", workload["name"], None, None)
    stage = world["out"] / "work" / "multivolume" / workload["name"]
    out = stage / "out.m8"
    print(f"search multivolume {workload['name']}", flush=True)
    try:
        body = blast_search(
            world["multi_db"], Path(workload["path"]), out, stage, dbsize=True, max_target=True,
        )
        stock = stock_bytes(world, workload["name"])
        fill_delta(cell, stock, body, workload["n"])
    except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
        return caught(cell, exc)
    cell["out"] = str(out)
    cell["volumes"] = world["multi_volumes"]
    if cell["ordered_equal"]:
        return cell, None
    if cell["d"] == 0 and cell["reorder_only"]:
        cell["mechanism"] = "multi-volume ordinal order"
        return cell, None
    cell["stop"] = True
    return cell, "unexplained"


def c0_active(cells: list[dict], workload: str, k: int) -> bool:
    for cell in cells:
        if cell["kind"] == "halo_empty" and cell["workload"] == workload and cell["k"] == k:
            return cell.get("mechanism") == "C0 neighbor"
    return False


def run_grid(world: dict, cells: list[dict], workload: dict, k: int, g: int) -> tuple[dict, str | None]:
    cell, reason = run_pipeline(
        world, "grid", workload, k, g,
        halo_on=True, statistics=True, dbsize=True,
    )
    cell["requested_g"] = g
    cell["used_g"] = g
    if reason:
        return cell, reason
    if cell["ordered_equal"]:
        return cell, None
    neighbor = world["neighbors"][k]
    subjects: set[str] = set()
    if cell["d"] > 0:
        try:
            subjects = differing_subjects(
                stock_bytes(world, workload["name"]), Path(cell["fhat"]).read_bytes(), world["ref_index"],
            )
        except (Execution, Unresolved, OSError, ValueError, UnicodeError) as exc:
            return caught(cell, exc)
    if c0_active(cells, workload["name"], k):
        named = name_or_stop(cell, subjects, neighbor, "C0 neighbor")
        return cell, named
    cell["stop"] = True
    cell["differing_subject_n"] = len(subjects)
    cell["neighbor_subject_n"] = len(subjects & neighbor)
    cell["outside_sample"] = sorted(subjects - neighbor)[:20]
    return cell, "unexplained"


def report(cell: dict, reason: str | None) -> None:
    print(
        f"kind={cell['kind']} workload={cell['workload']} k={cell['k']} g={cell['g']} "
        f"exact={cell['exact']} d={cell['d']} mechanism={cell['mechanism']} stop={reason or ''}",
        flush=True,
    )


def emit(world: dict, cell: dict, reason: str | None) -> str | None:
    world["result"]["cells"].append(cell)
    heap_expectation(world["result"])
    if reason:
        world["result"]["outcome"] = "stopped"
        world["result"]["stop_reason"] = reason
    write_result(world["out"], world["result"])
    report(cell, reason)
    return reason


def exit_for(reason: str) -> int:
    if reason in ("determinism", "unexplained"):
        return 0
    return 1


def guard(fn):
    try:
        return fn()
    except Execution as exc:
        cell = base_cell("execution", "", None, None)
        cell["stop"] = True
        cell["error"] = str(exc)
        return cell, "execution"
    except Unresolved as exc:
        cell = base_cell("id_unresolved", "", None, None)
        cell["stop"] = True
        cell["error"] = exc.printed
        return cell, "id_unresolved"
    except (OSError, ValueError, UnicodeError) as exc:
        cell = base_cell("execution", "", None, None)
        cell["stop"] = True
        cell["error"] = f"{type(exc).__name__}: {exc}"
        return cell, "execution"


def heap_expectation(result: dict) -> None:
    rows = [cell for cell in result["cells"] if cell["kind"] == "default_max_target_seqs"]
    if len(rows) != len(WORKLOADS):
        return
    result["default_max_target_seqs_expectation_failed"] = all(
        cell.get("ordered_equal") is True for cell in rows
    )


def run(out: Path) -> int:
    if is_shared_checkout(ROOT):
        print("checkout is the shared tree", flush=True)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    result: dict = {
        "label": LABEL,
        "parent": PARENT,
        "branch": BRANCH,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "K_blast": "RESTRICTED",
        "outcome": "in_progress",
        "stop_reason": None,
        "n": NSEQ,
        "L": LETTERS,
        "dbsize": LETTERS,
        "max_target_seqs": NSEQ,
        "min_seq_length": None,
        "min_seq_length_scope": "full E, not the subset",
        "natural_boundaries": {str(k): list(v) for k, v in NATURAL_BOUNDARIES.items()},
        "prediction_c0": PREDICTION_C0,
        "cells": [],
    }
    write_result(out, result)
    try:
        result["blastp_version"] = tool_version("blastp")
        result["makeblastdb_version"] = tool_version("makeblastdb")
        reference, minimum = load_reference()
        result["min_seq_length"] = minimum
        ranges = load_natural(ROOT / "carc" / "shard" / "cuts.json", len(reference))
        workloads = [load_workload(spec) for spec in WORKLOADS]
    except Invalid as exc:
        result["outcome"] = "invalid_input"
        result["problem"] = str(exc)
        write_result(out, result)
        print(f"invalid_input {exc}", flush=True)
        return 2
    print(f"min_seq_length={minimum} scope=full_E", flush=True)
    ref_fasta = out / "reference" / "E.faa"
    write_fasta(reference, range(len(reference)), ref_fasta)
    try:
        stock_db = build_db(ref_fasta, out / "db" / "single", "E", SINGLE_CAP, True, minimum)
        multi_db = build_db(ref_fasta, out / "db" / "multi", "E", MULTI_CAP, True, minimum)
    except (Execution, OSError) as exc:
        result["outcome"] = "stopped"
        result["stop_reason"] = "execution"
        result["problem"] = str(exc)
        write_result(out, result)
        print(f"execution {exc}", flush=True)
        return 1
    world = {
        "out": out,
        "result": result,
        "reference": reference,
        "ref_index": id_index(reference),
        "min_length": minimum,
        "ranges": ranges,
        "neighbors": {k: neighbor_ids(reference, bounds) for k, bounds in NATURAL_BOUNDARIES.items()},
        "stock_db": stock_db,
        "multi_db": multi_db,
        "multi_volumes": volume_names(multi_db),
        "stock_path": {},
        "cache": {},
    }
    result["multi_volumes"] = world["multi_volumes"]
    result["stock_alias"] = (stock_db.parent / "E.pal").read_text(encoding="utf-8")
    result["multi_alias"] = (multi_db.parent / "E.pal").read_text(encoding="utf-8")
    write_result(out, result)

    def step(producer) -> int | None:
        cell, reason = guard(producer)
        if emit(world, cell, reason):
            return exit_for(reason)
        return None

    for workload in workloads:
        code = step(lambda workload=workload: run_determinism(world, workload))
        if code is not None:
            return code
    for k in (2, 4, 8):
        for workload in workloads:
            code = step(lambda workload=workload, k=k: run_halo_empty(world, workload, k))
            if code is not None:
                return code
    for workload in workloads:
        code = step(lambda workload=workload: run_unpinned(world, workload))
        if code is not None:
            return code
    for workload in workloads:
        code = step(lambda workload=workload: run_default_heap(world, workload))
        if code is not None:
            return code
    heap_expectation(result)
    write_result(out, result)
    for workload in workloads:
        code = step(lambda workload=workload: run_multivolume(world, workload))
        if code is not None:
            return code
    for k in (2, 4, 8):
        for g in (1, 4):
            for workload in workloads:
                code = step(lambda workload=workload, k=k, g=g: run_grid(world, result["cells"], workload, k, g))
                if code is not None:
                    return code
    result["outcome"] = "completed"
    result["stop_reason"] = None
    write_result(out, result)
    print("outcome=completed", flush=True)
    return 0


def registered_cell_specs() -> list[dict]:
    """The sequential run() cell order, used to prove the array set matches."""
    specs: list[dict] = []
    for workload in WORKLOADS:
        specs.append({"kind": "determinism", "workload": workload["name"], "k": None, "g": None})
    for k in (2, 4, 8):
        for workload in WORKLOADS:
            specs.append({"kind": "halo_empty", "workload": workload["name"], "k": k, "g": 1})
    for workload in WORKLOADS:
        specs.append({"kind": "unpinned", "workload": workload["name"], "k": 4, "g": 1})
    for workload in WORKLOADS:
        specs.append({"kind": "default_max_target_seqs", "workload": workload["name"], "k": None, "g": None})
    for workload in WORKLOADS:
        specs.append({"kind": "multivolume", "workload": workload["name"], "k": None, "g": None})
    for k in (2, 4, 8):
        for g in (1, 4):
            for workload in WORKLOADS:
                specs.append({"kind": "grid", "workload": workload["name"], "k": k, "g": g})
    return specs


def ensure_stock(world: dict, workload: dict) -> None:
    """Build Out for one workload when an array task needs it and does not own determinism."""
    if workload["name"] in world["stock_path"]:
        return
    _cell, reason = guard(lambda: run_determinism(world, workload))
    if reason is not None:
        raise Execution(f"stock setup failed: {reason}")
    if workload["name"] not in world["stock_path"]:
        raise Execution("stock setup produced no Out path")


def run_array_task(out: Path, task: int) -> int:
    """Run exactly one registered cell. Predictions and cell definitions are unchanged."""
    if is_shared_checkout(ROOT):
        print("checkout is the shared tree", flush=True)
        return 2
    if not 0 <= task < len(REGISTERED_CELLS):
        print(f"array task {task} is outside 0..{len(REGISTERED_CELLS) - 1}", flush=True)
        return 2
    spec = REGISTERED_CELLS[task]
    expected = registered_cell_specs()
    if len(expected) != len(REGISTERED_CELLS):
        print("REGISTERED_CELLS length drifted from run()", flush=True)
        return 2
    for index, (frozen, live) in enumerate(zip(REGISTERED_CELLS, expected)):
        if (
            frozen["kind"] != live["kind"]
            or frozen["workload"] != live["workload"]
            or frozen["k"] != live["k"]
            or frozen["g"] != live["g"]
            or frozen["index"] != index
        ):
            print(f"REGISTERED_CELLS[{index}] drifted from run()", flush=True)
            return 2
    out.mkdir(parents=True, exist_ok=True)
    result: dict = {
        "label": LABEL,
        "parent": PARENT,
        "branch": BRANCH,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "K_blast": "RESTRICTED",
        "outcome": "in_progress",
        "stop_reason": None,
        "array_task": task,
        "array_cell": dict(spec),
        "n": NSEQ,
        "L": LETTERS,
        "dbsize": LETTERS,
        "max_target_seqs": NSEQ,
        "min_seq_length": None,
        "min_seq_length_scope": "full E, not the subset",
        "natural_boundaries": {str(k): list(v) for k, v in NATURAL_BOUNDARIES.items()},
        "prediction_c0": PREDICTION_C0,
        "registered_cell_count": len(REGISTERED_CELLS),
        "cells": [],
    }
    write_result(out, result)
    try:
        result["blastp_version"] = tool_version("blastp")
        result["makeblastdb_version"] = tool_version("makeblastdb")
        reference, minimum = load_reference()
        result["min_seq_length"] = minimum
        ranges = load_natural(ROOT / "carc" / "shard" / "cuts.json", len(reference))
        workloads = {row["name"]: load_workload(row) for row in WORKLOADS}
    except Invalid as exc:
        result["outcome"] = "invalid_input"
        result["problem"] = str(exc)
        write_result(out, result)
        print(f"invalid_input {exc}", flush=True)
        return 2
    print(f"min_seq_length={minimum} scope=full_E array_task={task}", flush=True)
    ref_fasta = out / "reference" / "E.faa"
    write_fasta(reference, range(len(reference)), ref_fasta)
    try:
        stock_db = build_db(ref_fasta, out / "db" / "single", "E", SINGLE_CAP, True, minimum)
        multi_db = build_db(ref_fasta, out / "db" / "multi", "E", MULTI_CAP, True, minimum)
    except (Execution, OSError) as exc:
        result["outcome"] = "stopped"
        result["stop_reason"] = "execution"
        result["problem"] = str(exc)
        write_result(out, result)
        print(f"execution {exc}", flush=True)
        return 1
    world = {
        "out": out,
        "result": result,
        "reference": reference,
        "ref_index": id_index(reference),
        "min_length": minimum,
        "ranges": ranges,
        "neighbors": {k: neighbor_ids(reference, bounds) for k, bounds in NATURAL_BOUNDARIES.items()},
        "stock_db": stock_db,
        "multi_db": multi_db,
        "multi_volumes": volume_names(multi_db),
        "stock_path": {},
        "cache": {},
    }
    result["multi_volumes"] = world["multi_volumes"]
    result["stock_alias"] = (stock_db.parent / "E.pal").read_text(encoding="utf-8")
    result["multi_alias"] = (multi_db.parent / "E.pal").read_text(encoding="utf-8")
    write_result(out, result)
    workload = workloads[spec["workload"]]

    def step(producer) -> int | None:
        cell, reason = guard(producer)
        if emit(world, cell, reason):
            return exit_for(reason)
        return None

    kind = spec["kind"]
    if kind == "determinism":
        code = step(lambda: run_determinism(world, workload))
    else:
        # Non-determinism cells need Out. Build it here; it is setup, not a reported cell.
        try:
            ensure_stock(world, workload)
        except (Execution, OSError) as exc:
            result["outcome"] = "stopped"
            result["stop_reason"] = "execution"
            result["problem"] = str(exc)
            write_result(out, result)
            print(f"execution {exc}", flush=True)
            return 1
        if kind == "halo_empty":
            code = step(lambda: run_halo_empty(world, workload, spec["k"]))
        elif kind == "unpinned":
            code = step(lambda: run_unpinned(world, workload))
        elif kind == "default_max_target_seqs":
            code = step(lambda: run_default_heap(world, workload))
        elif kind == "multivolume":
            code = step(lambda: run_multivolume(world, workload))
        elif kind == "grid":
            # C0 naming needs the matching halo_empty finding in result["cells"].
            prior, prior_reason = guard(lambda: run_halo_empty(world, workload, spec["k"]))
            if prior_reason is not None:
                if emit(world, prior, prior_reason):
                    return exit_for(prior_reason)
            result["cells"].append(prior)
            write_result(out, result)
            code = step(lambda: run_grid(world, result["cells"], workload, spec["k"], spec["g"]))
            # Drop the prerequisite so this task reports one registered cell.
            result["cells"] = [cell for cell in result["cells"] if cell.get("kind") == "grid"]
            write_result(out, result)
        else:
            print(f"unknown kind {kind}", flush=True)
            return 2
    if code is not None:
        return code
    if len(result["cells"]) != 1:
        result["outcome"] = "stopped"
        result["stop_reason"] = "execution"
        result["problem"] = f"array task reported {len(result['cells'])} cells"
        write_result(out, result)
        print(result["problem"], flush=True)
        return 1
    result["outcome"] = "completed"
    result["stop_reason"] = None
    write_result(out, result)
    print(f"outcome=completed array_task={task} kind={kind}", flush=True)
    return 0


def self_check() -> None:
    cuts = load_natural(ROOT / "carc" / "shard" / "cuts.json", NSEQ)
    for k, bounds in NATURAL_BOUNDARIES.items():
        if cuts[k] != partitions(bounds, NSEQ):
            raise AssertionError(f"k={k} partition")
    groups = groups_of(10, 4)
    if groups != [(0, 3), (3, 6), (6, 8), (8, 10)]:
        raise AssertionError(groups)
    if groups_of(300, 1) != [(0, 300)] or groups_of(1000, 4) != [(0, 250), (250, 500), (500, 750), (750, 1000)]:
        raise AssertionError("workload groups")
    pinned = alias_text(["E"], statistics=True, min_length=7)
    if alias_keys(pinned) != ["DBLIST", "STATS_NSEQ", "MIN_SEQ_LENGTH"]:
        raise AssertionError(pinned)
    if "STATS_NSEQ 575748" not in pinned or "MIN_SEQ_LENGTH 7" not in pinned:
        raise AssertionError("pinned values")
    bare = alias_text(["shard.00", "shard.01"], statistics=False, min_length=None)
    if alias_keys(bare) != ["DBLIST"]:
        raise AssertionError(bare)
    if any(key.startswith("STATS_") or key == "MIN_SEQ_LENGTH" for key in alias_keys(bare)):
        raise AssertionError("unpinned statistics")
    argv = blast_argv(Path("db"), Path("q.faa"), Path("out.m8"), dbsize=True, max_target=True)
    assert_blast_argv(argv, dbsize=True, max_target=True)
    bare_argv = blast_argv(Path("db"), Path("q.faa"), Path("out.m8"), dbsize=False, max_target=True)
    assert_blast_argv(bare_argv, dbsize=False, max_target=True)
    heap_argv = blast_argv(Path("db"), Path("q.faa"), Path("out.m8"), dbsize=True, max_target=False)
    assert_blast_argv(heap_argv, dbsize=True, max_target=False)
    records = [("a", "a", "A" * 10), ("b", "b", "B" * 10), ("c", "c", "C" * 10), ("d", "d", "D" * 10)]
    if fast_update.halo(records, {1}, BEFORE, AFTER) != {0, 2, 3}:
        raise AssertionError(fast_update.halo(records, {1}, BEFORE, AFTER))
    if neighbor_ids(records, (2,)) != {"a", "d"}:
        raise AssertionError(neighbor_ids(records, (2,)))
    index = {"sA": 0, "sB": 1}
    stock = b"q\tsA\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\n"
    other = b"q\tsB\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\n"
    subjects = differing_subjects(stock, other, index)
    if subjects != {"sA", "sB"}:
        raise AssertionError(subjects)
    cell = {"ordered_equal": False, "d": 2, "stop": False, "mechanism": None}
    if name_or_stop(cell, subjects, {"sA", "sB"}, "C0 neighbor") is not None:
        raise AssertionError("neighbor evidence should be named")
    if cell["mechanism"] != "C0 neighbor":
        raise AssertionError(cell)
    cell = {"ordered_equal": False, "d": 2, "stop": False, "mechanism": None}
    if name_or_stop(cell, subjects, {"sB"}, "C0 neighbor") != "unexplained":
        raise AssertionError("a non-neighbor subject must stop")
    same = b"q\tsA\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\n"
    delta = compare.multiset_delta(same, same)
    if delta["d"] != 0 or not compare.ordered_equal(same, same):
        raise AssertionError(delta)
    reordered = b"q\tsB\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\nq\tsA\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\n"
    original = b"q\tsA\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\nq\tsB\t1\t2\t0\t0\t1\t2\t1\t2\t1\t9\n"
    moved = compare.multiset_delta(original, reordered)
    if not (moved["d"] == 0 and moved["reorder_only"] and not compare.ordered_equal(original, reordered)):
        raise AssertionError(moved)
    both_equal = {"cells": [
        {"kind": "default_max_target_seqs", "ordered_equal": True, "mechanism": None},
        {"kind": "default_max_target_seqs", "ordered_equal": True, "mechanism": None},
    ]}
    heap_expectation(both_equal)
    if both_equal.get("default_max_target_seqs_expectation_failed") is not True:
        raise AssertionError(both_equal)
    mixed = {"cells": [
        {"kind": "default_max_target_seqs", "ordered_equal": True, "mechanism": None},
        {"kind": "default_max_target_seqs", "ordered_equal": False, "mechanism": None},
    ]}
    heap_expectation(mixed)
    if mixed.get("default_max_target_seqs_expectation_failed") is not False:
        raise AssertionError(mixed)
    live = registered_cell_specs()
    if len(REGISTERED_CELLS) != 26 or len(live) != 26:
        raise AssertionError((len(REGISTERED_CELLS), len(live)))
    for index, (frozen, row) in enumerate(zip(REGISTERED_CELLS, live)):
        if frozen["index"] != index:
            raise AssertionError(frozen)
        if (
            frozen["kind"] != row["kind"]
            or frozen["workload"] != row["workload"]
            or frozen["k"] != row["k"]
            or frozen["g"] != row["g"]
        ):
            raise AssertionError((frozen, row))
    print("self-check ok", flush=True)


def main(argv: list[str]) -> int:
    if argv[1:] == ["--self-check"]:
        self_check()
        return 0
    if len(argv) == 4 and argv[1] == "--array-task":
        try:
            task = int(argv[2])
        except ValueError:
            print("array task must be an integer", file=sys.stderr)
            return 2
        return run_array_task(Path(argv[3]).resolve(), task)
    if len(argv) != 2:
        print(
            "usage: driver.py OUT | driver.py --array-task INDEX OUT | driver.py --self-check",
            file=sys.stderr,
        )
        return 2
    return run(Path(argv[1]).resolve())


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except BrokenPipeError:
        sys.exit(0)
