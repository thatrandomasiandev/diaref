#!/usr/bin/env python3
"""Query-context diagnostic on development data.

Four W1 pairs, six reference/query cells, two replicates, then ddmin only
when (S(e), W_cell) loses (q, e) and (S(e), {q}) keeps it. Not O1, not S3,
and not a speed claim. H_Q is a record window. H_E is one letter-halo call.

Usage:
  python3 -I carc/qcontext/driver.py --self-check
  python3 -I carc/qcontext/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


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
from carc.shard.split import group_ranges  # noqa: E402

HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
PROTOCOL_PATH = ROOT / "carc" / "mp" / "PROTOCOL.md"
CUTS_PATH = ROOT / "carc" / "shard" / "cuts.json"
REGISTERED_PATH = ROOT / "carc" / "shard" / "REGISTERED.json"

LABEL = "exploratory"
REPLICATE_BUDGET = 48
DDMIN_CAP = 64
DDMIN_JOB_CAP = 4 * 64
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
HALO_BEFORE = 16
HALO_AFTER = 32
RECORD_BEFORE = 16
RECORD_AFTER = 32
GROUP_G = 4
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
W1 = Path(
    "/scratch1/jjt_373/halo-carc/transfer_20261116/files/"
    "pilots/pilot4b_two_axis/work/q1000.faa"
)
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"
)
STOCK_SHA256 = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
ABLATION = Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248")
ABLATION_LOGS = (
    Path("/scratch1/jjt_373/halo-carc/logs/ablation-14370248.out"),
    Path("/scratch1/jjt_373/halo-carc/logs/ablation-14370248.err"),
)

THETA_NR = [
    "--min-score", "40",
    "-k", "0",
    "--motif-masking", "0",
    "-b", "2.0",
    "--comp-based-stats", "1",
    "--threads", "2",
    "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
    "--no-ranking",
]

# Cuts pins. The search reloads dependency.sides and dependency.ranges and
# refuses a disagreement. Natural k=8 is not consulted by that loader.
EXPECTED = (
    {"name": "CAIB_SHIFL", "workload": "W1", "q": "WP_000106759.1", "e": "sp|P59394|CAIB_SHIFL", "i": 52798, "start": 34511, "end": 52799},
    {"name": "ATP6_ARTS2", "workload": "W1", "q": "WP_000135625.1", "e": "sp|A0JY70|ATP6_ARTS2", "i": 34442, "start": 34442, "end": 34443},
    {"name": "ATP6_CERS5", "workload": "W1", "q": "WP_000135625.1", "e": "sp|A4WNY6|ATP6_CERS5", "i": 34510, "start": 34510, "end": 34511},
    {"name": "COX3_MYTED", "workload": "W1", "q": "WP_000179819.1", "e": "sp|P41775|COX3_MYTED", "i": 79092, "start": 64317, "end": 79093},
)

CELLS = (
    ("S", "q"),
    ("S", "G"),
    ("S", "W"),
    ("SH", "q"),
    ("SH", "G"),
    ("SH", "W"),
)
REF_NAME = {"S": "S(e)", "SH": "S(e)+H_E"}
QUERY_NAME = {"q": "{q}", "G": "G+H_Q", "W": "W_cell"}

REQUIRED = (
    "A replicate difference is nondeterminism under --threads 2.",
    "The driver writes that difference and stops before any later cell.",
    "A loss only under W_cell is the trigger for ddmin.",
)
REFUSALS = {"PREDICTION", "CHECKOUT", "BUDGET", "PIN", "PAIRS", "GROUP", "THETA", "STOCK", "FASTA"}


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


class CapHit(Exception):
    """The next ddmin blastp would be run 65 on this pair."""


class DiamondFailure(Exception):
    def __init__(self, code: int, tail: str):
        super().__init__(f"diamond exit {code}")
        self.code = code
        self.tail = tail


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def digest(path: Path, algo: str) -> str:
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def checkout_refused(realpath: str) -> bool:
    return realpath == SHARED_CHECKOUT


def require_prediction_text(text: str) -> None:
    missing = [sentence for sentence in REQUIRED if sentence not in text]
    if missing:
        raise Stop("PREDICTION", f"PREDICTION.md is missing {missing[0]}")


def require_prediction(path: Path = PREDICTION_PATH) -> None:
    if not path.is_file():
        raise Stop("PREDICTION", "PREDICTION.md is missing")
    require_prediction_text(path.read_text(encoding="utf-8"))


def load_theta(path: Path = PROTOCOL_PATH) -> list[str]:
    text = path.read_text(encoding="utf-8")
    marker = text.find("```json")
    if marker < 0:
        raise Stop("THETA", "carc/mp/PROTOCOL.md has no JSON list")
    start = text.find("\n", marker) + 1
    end = text.find("```", start)
    loaded = json.loads(text[start:end])
    if loaded != THETA_NR:
        raise Stop("THETA", "THETA_NR differs from carc/mp/PROTOCOL.md")
    if loaded[-1] != "--no-ranking" or "--dbsize" in loaded:
        raise Stop("THETA", "THETA_NR list is not the protocol list")
    return list(loaded)


def plan_budget(n_pairs: int, n_cells: int, reps: int, ddmin_each: int) -> None:
    replicates = n_pairs * n_cells * reps
    ddmin_total = n_pairs * ddmin_each
    if replicates > REPLICATE_BUDGET or ddmin_total > DDMIN_JOB_CAP or ddmin_each > DDMIN_CAP:
        raise Stop(
            "BUDGET",
            f"plan replicates={replicates} ddmin={ddmin_total} per pair={ddmin_each} "
            "exceeds 48 plus 4*64",
        )


def admit_ddmin_run(used: int) -> None:
    """Refuse before a 65th ddmin blastp. ``used`` is how many have already run."""
    if used >= DDMIN_CAP:
        raise CapHit(f"refusing ddmin run {used + 1} on one pair; cap is {DDMIN_CAP}")


def blast_argv(binary: Path, database: Path, query: Path, out: Path) -> list[str]:
    argv = [
        str(binary), "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        *THETA_NR,
        "--dbsize", str(DBSIZE),
    ]
    if argv.count("--dbsize") != 1 or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("THETA", "blastp is missing --dbsize 209017843")
    if "--tmpdir" in argv or "makedb" in argv:
        raise Stop("THETA", "blastp argv is not theta_nr plus --dbsize")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "--dbsize" in argv:
        raise Stop("THETA", "makedb carries --dbsize")
    return argv


def call_names(function) -> set[str]:
    tree = ast.parse(inspect.getsource(function))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                names.add(func.id)
            elif isinstance(func, ast.Attribute):
                names.add(func.attr)
    return names


def range_containing(index: int, ranges) -> tuple[int, int]:
    hits = [(int(start), int(end)) for start, end in ranges if start <= index < end]
    if len(hits) != 1:
        raise Stop("PAIRS", f"index {index} is in {len(hits)} ranges")
    return hits[0]


def load_dependency(path: Path = CUTS_PATH) -> list[dict]:
    """S(e) from dependency.ranges. The k=8 letter partition is not read here."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the reference pin")
    dependency = payload["dependency"]
    sides = {(row["workload"], row["q"], row["e"]): row for row in dependency["sides"]}
    loaded = []
    for spec in EXPECTED:
        key = (spec["workload"], spec["q"], spec["e"])
        row = sides.get(key)
        if row is None:
            raise Stop("PAIRS", f"{spec['name']} is not in dependency.sides")
        if row["i"] != spec["i"]:
            raise Stop("PAIRS", f"{spec['name']} cuts index {row['i']} != {spec['i']}")
        span = range_containing(spec["i"], dependency["ranges"])
        if span != (spec["start"], spec["end"]):
            raise Stop("PAIRS", f"{spec['name']} range {span} is not the dependency pin")
        loaded.append({**spec, "span": span})
    if len(loaded) != 4:
        raise Stop("PAIRS", f"{len(loaded)} pairs")
    return loaded


def registered_g(path: Path = REGISTERED_PATH) -> tuple[int, ...]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    found = payload["g"]
    if found != [1, 4]:
        raise Stop("GROUP", f"registered g is {found}")
    return (1, 4)


def resolve_group(n_query: int, q_index: int) -> dict:
    """G is group_ranges(n, 4). g = 1 is the full workload, which is W_cell."""
    if not group_ranges.__code__.co_filename.endswith("carc/shard/split.py"):
        raise Stop("GROUP", "group_ranges is not carc/shard/split.py")
    registered_g()
    full = group_ranges(n_query, 1)
    if full != [(0, n_query)]:
        raise Stop("GROUP", "group_ranges(n, 1) is not the full workload")
    spans = group_ranges(n_query, GROUP_G)
    hits = [span for span in spans if span[0] <= q_index < span[1]]
    if len(hits) != 1:
        raise Stop("GROUP", f"q index {q_index} is in {len(hits)} groups at g=4")
    lo, hi = hits[0]
    return {
        "function": "carc/shard/split.py group_ranges",
        "registered_g": [1, 4],
        "g": GROUP_G,
        "g_1": [0, n_query],
        "g_1_is_full_workload": True,
        "original_u_e_query_file": "full workload",
        "original_u_e_had_query_group": False,
        "n_query": n_query,
        "ranges": [list(span) for span in spans],
        "q_index": q_index,
        "G": [lo, hi],
    }


def hq_records(n: int, seeds: set[int]) -> set[int]:
    """16 records before and 32 records after, excluding the seeds.

    Record counts. This is not fast_update.halo.
    """
    if n < 0:
        raise Stop("GROUP", f"n is {n}")
    out: set[int] = set()
    for index in seeds:
        if index < 0 or index >= n:
            raise Stop("GROUP", f"seed {index} outside 0..{n - 1}")
        out.update(range(max(0, index - RECORD_BEFORE), index))
        out.update(range(index + 1, min(n, index + 1 + RECORD_AFTER)))
    return out - set(seeds)


def shard_members(seeds: set[int]) -> tuple[int, ...]:
    return tuple(sorted(seeds))


def reference_members(records, seeds: set[int], halo_fn) -> tuple[int, ...]:
    """One halo call. Radii are letters. The return is out-keep, then union."""
    extra = halo_fn(records, set(seeds), HALO_BEFORE, HALO_AFTER)
    extra = set(extra)
    if extra & set(seeds):
        raise Stop("HALO", "H_E returned a seed index")
    return tuple(sorted(set(seeds) | extra))


def members_for_reference(kind: str, seeds: set[int], records, halo_fn) -> tuple[int, ...]:
    if kind == "S":
        return shard_members(seeds)
    if kind == "SH":
        return reference_members(records, seeds, halo_fn)
    raise Stop("CELL", f"unknown reference {kind}")


def query_members(kind: str, q_index: int, group: set[int], n: int) -> tuple[int, ...] | None:
    """None means the original workload path. H_Q is records."""
    if kind == "W":
        return None
    if kind == "q":
        return (q_index,)
    if kind == "G":
        return tuple(sorted(set(group) | hq_records(n, set(group))))
    raise Stop("CELL", f"unknown query {kind}")


def ddmin_trigger(w_absent: bool, q_absent: bool) -> bool:
    """Loss only under W_cell: W_cell loses and {q} keeps, both on S(e)."""
    return bool(w_absent) and not bool(q_absent)


def pair_lines(body: bytes, query: str, subject: str) -> list[str]:
    try:
        text = body.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("M8", "m8 is not utf-8") from exc
    found = []
    for line in text.splitlines():
        if not line:
            continue
        columns = line.split("\t")
        if len(columns) != 12:
            raise Stop("M8", "m8 line is not twelve fields")
        if columns[0] == query and columns[1] == subject:
            found.append(line)
    return found


def describe(body: bytes, query: str, subject: str, stock_line: str) -> dict:
    lines = pair_lines(body, query, subject)
    return {
        "sha256": hashlib.sha256(body).hexdigest(),
        "absent": len(lines) == 0,
        "pair_lines": lines,
        "line_equals_stock": lines == [stock_line],
    }


def run_cross(search, query: str, subject: str, stock_line: str, start_ddmin) -> dict:
    """Six cells, each twice. A byte difference returns before the next cell."""
    ran = []
    cells = []
    absent = {}
    for ref, kind in CELLS:
        first = search(ref, kind, 1)
        second = search(ref, kind, 2)
        ran.append((ref, kind))
        if first != second:
            return {
                "kind": "nondeterminism",
                "cell": {"reference": REF_NAME[ref], "query": QUERY_NAME[kind]},
                "ran": [{"reference": REF_NAME[a], "query": QUERY_NAME[b]} for a, b in ran],
                "sha256": [
                    hashlib.sha256(first).hexdigest(),
                    hashlib.sha256(second).hexdigest(),
                ],
            }
        record = describe(first, query, subject, stock_line)
        record["reference"] = REF_NAME[ref]
        record["query"] = QUERY_NAME[kind]
        cells.append(record)
        absent[(ref, kind)] = record["absent"]
    trigger = ddmin_trigger(absent[("S", "W")], absent[("S", "q")])
    report = start_ddmin() if trigger else None
    return {
        "kind": "cross",
        "trigger": trigger,
        "ran": [{"reference": REF_NAME[a], "query": QUERY_NAME[b]} for a, b in ran],
        "cells": cells,
        "outcomes": {f"{REF_NAME[a]}/{QUERY_NAME[b]}": absent[(a, b)] for a, b in CELLS},
        "ddmin": report,
    }


def classify(result: dict) -> str:
    if result["kind"] == "nondeterminism":
        return "nondeterminism"
    if result["trigger"]:
        report = result["ddmin"] or {}
        if report.get("complete"):
            return "ddmin"
        return "incomplete"
    if not any(result["outcomes"].values()):
        return "unexplained"
    return "matrix"


def should_read_recorded(statuses: list[str], stopped: bool) -> bool:
    if stopped:
        return False
    return "unexplained" in statuses


def split_tuple(items: tuple[int, ...], parts: int) -> list[tuple[int, ...]]:
    count = min(parts, len(items))
    if count <= 0:
        return []
    base, extra = divmod(len(items), count)
    groups = []
    start = 0
    for index in range(count):
        size = base + (1 if index < extra else 0)
        if size <= 0:
            continue
        groups.append(items[start:start + size])
        start += size
    return groups


def ddmin(full: tuple[int, ...], test, cap: int = DDMIN_CAP) -> dict:
    """1-minimal failing subset. test(subset) is True when (q, e) is absent.

    ``full`` is already known to fail and ``()`` is already known to pass.
    Neither is a new run. The cap refuses the next call before ``test``.
    """
    runs = 0
    cache: dict[tuple[int, ...], bool] = {tuple(sorted(full)): True, (): False}

    def check(subset: tuple[int, ...]) -> bool | None:
        nonlocal runs
        subset = tuple(sorted(subset))
        if subset in cache:
            return cache[subset]
        if runs >= cap:
            return None
        try:
            absent = test(subset)
        except CapHit:
            return None
        runs += 1
        cache[subset] = bool(absent)
        return bool(absent)

    current = tuple(sorted(full))
    width = 2
    complete = False
    while True:
        if len(current) <= 1:
            complete = True
            break
        groups = split_tuple(current, width)
        reduced = None
        stopped = False
        next_width = width
        for group in groups:
            group_set = set(group)
            complement = tuple(item for item in current if item not in group_set)
            outcome = check(complement)
            if outcome is None:
                stopped = True
                break
            if outcome:
                reduced = complement
                next_width = max(width - 1, 2)
                break
        if stopped:
            complete = False
            break
        if reduced is not None:
            current = tuple(sorted(reduced))
            width = next_width
            continue
        for group in groups:
            outcome = check(tuple(group))
            if outcome is None:
                stopped = True
                break
            if outcome:
                reduced = tuple(group)
                next_width = 2
                break
        if stopped:
            complete = False
            break
        if reduced is not None:
            current = tuple(sorted(reduced))
            width = next_width
            continue
        if width < len(current):
            width = min(len(current), width * 2)
            continue
        complete = True
        break
    if complete:
        witness = cache.get(tuple(sorted(current))) is True
        for item in current:
            rest = tuple(sorted(other for other in current if other != item))
            if cache.get(rest) is not False:
                witness = False
        if not witness:
            complete = False
    return {
        "complete": complete,
        "runs": runs,
        "cap": cap,
        "members": list(current) if complete else None,
        "failing_size": len(current),
    }


def position_rows(q_index: int, members: list[int]) -> list[dict]:
    rows = []
    for index in sorted(members):
        if index == q_index:
            raise Stop("DDMIN", "J contains q")
        rows.append({
            "index": index,
            "q_position": "before" if q_index < index else "after",
            "distance": abs(q_index - index),
        })
    return rows


def subset_of_hq(members: list[int], window: set[int]) -> bool:
    return set(members) <= window


def report_j(found: dict, q_index: int, queries, window: set[int]) -> dict:
    base = {
        "complete": bool(found["complete"]),
        "incomplete": not bool(found["complete"]),
        "runs": found["runs"],
        "cap": found["cap"],
        "failing_size": found["failing_size"],
        "J": None,
        "subset_of_hq": None,
    }
    if not found["complete"] or found["members"] is None:
        return base
    rows = position_rows(q_index, list(found["members"]))
    for row in rows:
        row["id"] = queries[row["index"]][0]
    base["J"] = rows
    base["subset_of_hq"] = subset_of_hq(list(found["members"]), window)
    return base


def scan_log(path: Path) -> dict:
    if not path.is_file():
        return {"path": str(path), "present": False, "node": None, "command_lines": []}
    node = None
    commands = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            text = raw.rstrip("\n")
            if node is None:
                host = re.search(r"\bhost=(\S+)", text)
                if host:
                    node = host.group(1)
                elif "SLURM_NODELIST" in text:
                    node = text.strip()[:300]
            if "blastp" in text or "qualify.py" in text:
                if len(commands) < 40:
                    commands.append(text[:500])
    return {"path": str(path), "present": True, "node": node, "command_lines": commands}


def read_recorded_halo_off(base: Path, logs: tuple[Path, ...]) -> dict:
    """Read the recorded cell. Do not invent a blastp line. Do not resubmit."""
    doc = {
        "job": 14370248,
        "resubmit": False,
        "base": str(base),
        "command_line": None,
        "node": None,
        "input_hashes": {},
        "files": {},
        "note": (
            "Recorded lines only. A missing blastp argv is not reconstructed. "
            "Job 14370248 is not resubmitted."
        ),
    }
    result_path = base / "result.json"
    doc["files"][str(result_path)] = result_path.is_file()
    if result_path.is_file():
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        doc["input_hashes"] = {
            "input_md5": payload.get("input_md5"),
            "input_sha256": payload.get("input_sha256"),
            "binary_sha256": payload.get("binary_sha256"),
            "old_sha256": payload.get("old_sha256"),
        }
        doc["result_outcome"] = payload.get("outcome")
        workload = (payload.get("workloads") or {}).get("W1") or {}
        doc["w1_query_argument"] = workload.get("query")
    commands = []
    node = None
    for log in logs:
        scanned = scan_log(log)
        doc["files"][str(log)] = scanned["present"]
        if node is None and scanned["node"]:
            node = scanned["node"]
        commands.extend(scanned["command_lines"])
    arm = base / "W1" / "arms" / "U-E"
    for name in ("P_q.faa", "P_rep.faa", "P_rep.m8", "update_output.m8", "status.json"):
        path = arm / name
        doc["files"][str(path)] = path.is_file()
        if not path.is_file():
            continue
        if name == "status.json":
            status = json.loads(path.read_text(encoding="utf-8"))
            doc["u_e_status"] = {
                "status": status.get("status"),
                "output": status.get("output"),
                "output_sha256": status.get("output_sha256"),
            }
            continue
        doc["input_hashes"][name] = {
            "md5": digest(path, "md5"),
            "sha256": digest(path, "sha256"),
        }
    doc["node"] = node
    doc["command_line"] = commands or None
    return doc


def read_records(path: Path):
    if os.environ.get("HALO_QCONTEXT_SELF_CHECK") == "1":
        raise Stop("SELF_CHECK", f"FASTA opened during self-check: {path}")
    return list(fast_update.read_fasta_fast(path))


def pin_file(path: Path, algo: str, expected: str, label: str) -> None:
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    found = digest(path, algo)
    if found != expected:
        raise Stop("PIN", f"{label} {algo} {found}")


def index_ids(records, label: str) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for index, record in enumerate(records):
        ident = record[0]
        if ident in mapping:
            raise Stop("FASTA", f"duplicate {label} id {ident}")
        mapping[ident] = index
    return mapping


def write_indexed_fasta(records, indices: tuple[int, ...] | list[int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index in indices:
            _ident, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def run_proc(argv: list[str], log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def load_stock_lines(path: Path) -> list[str]:
    pin_file(path, "sha256", STOCK_SHA256, "W1 stock")
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("STOCK", "stock line is not twelve fields")
        lines.append(line)
    return lines


def stock_line_for(lines: list[str], query: str, subject: str) -> str:
    matched = [
        line for line in lines
        if line.split("\t")[0] == query and line.split("\t")[1] == subject
    ]
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched[0]


def shell(out: Path) -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "not_S3": True,
        "open": {"O1": "open", "O8": "open", "O6_global_dependency": "open"},
        "outcome": "running",
        "reason": None,
        "output": str(out),
        "budget": {
            "replicates": REPLICATE_BUDGET,
            "ddmin_per_pair": DDMIN_CAP,
            "ddmin_total": DDMIN_JOB_CAP,
        },
        "pairs": [],
    }


def search(out: Path, binary: Path) -> int:
    require_prediction()
    if checkout_refused(os.path.realpath(ROOT)):
        raise Stop("CHECKOUT", "checkout realpath is /scratch1/jjt_373/halo-carc/checkout")
    load_theta()
    specs = load_dependency()
    plan_budget(len(specs), len(CELLS), 2, DDMIN_CAP)
    out.mkdir(parents=True, exist_ok=True)
    doc = shell(out)
    result_path = out / "result.json"

    def save() -> None:
        write_json(result_path, doc)

    save()
    try:
        pin_file(binary, "sha256", BINARY_SHA256, "binary")
        pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
        pin_file(W1, "md5", W1_MD5, "W1 query")
        reference = read_records(REFERENCE)
        queries = read_records(W1)
        letters = sum(len(record[2]) for record in reference)
        if len(reference) != REFERENCE_N or letters != REFERENCE_L:
            raise Stop("PIN", f"parsed reference n={len(reference)} L={letters}")
        if not queries:
            raise Stop("FASTA", "W1 has no records")
        ref_at = index_ids(reference, "reference")
        query_at = index_ids(queries, "query")
        stock_lines = load_stock_lines(STOCK)
        for spec in specs:
            if spec["e"] not in ref_at or spec["q"] not in query_at:
                raise Stop("FASTA", f"{spec['name']} id is not in the pinned file")
            if ref_at[spec["e"]] != spec["i"]:
                raise Stop(
                    "PAIRS",
                    f"{spec['name']} header is at {ref_at[spec['e']]}, cuts index is {spec['i']}",
                )
            stock_line_for(stock_lines, spec["q"], spec["e"])
        replicate_runs = {"n": 0}
        statuses = []
        for spec in specs:
            q_index = query_at[spec["q"]]
            group_info = resolve_group(len(queries), q_index)
            lo, hi = group_info["G"]
            group = set(range(lo, hi))
            if q_index not in group:
                raise Stop("GROUP", f"{spec['name']} is outside its group")
            seeds = set(range(spec["start"], spec["end"]))
            if spec["i"] not in seeds:
                raise Stop("PAIRS", f"{spec['name']} is outside S(e)")
            stock_line = stock_line_for(stock_lines, spec["q"], spec["e"])
            databases: dict[str, Path] = {}

            def ensure_db(kind: str, members: tuple[int, ...], spec=spec) -> Path:
                if kind in databases:
                    return databases[kind]
                directory = out / spec["name"] / kind
                fasta = directory / "ref.faa"
                database = directory / "db"
                write_indexed_fasta(reference, members, fasta)
                run_proc(
                    makedb_argv(binary, fasta, database),
                    directory / "makedb.log",
                )
                databases[kind] = database
                return database

            s_members = members_for_reference("S", seeds, reference, fast_update.halo)
            sh_members = members_for_reference("SH", seeds, reference, fast_update.halo)

            def search_cell(ref_key: str, query_key: str, rep: int, spec=spec) -> bytes:
                if replicate_runs["n"] >= REPLICATE_BUDGET:
                    raise Stop("BUDGET", "refusing replicate blastp beyond 48")
                members = s_members if ref_key == "S" else sh_members
                database = ensure_db(ref_key, members)
                cell = out / spec["name"] / f"{ref_key}_{query_key}" / f"rep{rep}"
                query_path: Path
                selected = query_members(query_key, q_index, group, len(queries))
                if selected is None:
                    query_path = W1
                else:
                    query_path = cell / "query.faa"
                    write_indexed_fasta(queries, selected, query_path)
                out_m8 = cell / "out.m8"
                replicate_runs["n"] += 1
                run_proc(
                    blast_argv(binary, database, query_path, out_m8),
                    cell / "blastp.log",
                )
                return out_m8.read_bytes()

            def start_ddmin(spec=spec):
                database = ensure_db("S", s_members)
                counter = {"n": 0}
                window = hq_records(len(queries), {q_index})

                def test(subset: tuple[int, ...]) -> bool:
                    admit_ddmin_run(counter["n"])
                    counter["n"] += 1
                    members = tuple(sorted(set(subset) | {q_index}))
                    cell = out / spec["name"] / "ddmin" / f"{counter['n']:03d}"
                    query_path = cell / "query.faa"
                    write_indexed_fasta(queries, members, query_path)
                    out_m8 = cell / "out.m8"
                    run_proc(
                        blast_argv(binary, database, query_path, out_m8),
                        cell / "blastp.log",
                    )
                    return len(pair_lines(out_m8.read_bytes(), spec["q"], spec["e"])) == 0

                universe = tuple(index for index in range(len(queries)) if index != q_index)
                found = ddmin(universe, test, DDMIN_CAP)
                reported = report_j(found, q_index, queries, window)
                reported["q_index"] = q_index
                return reported

            cross = run_cross(search_cell, spec["q"], spec["e"], stock_line, start_ddmin)
            status = classify(cross)
            statuses.append(status)
            doc["pairs"].append({
                "name": spec["name"],
                "q": spec["q"],
                "e": spec["e"],
                "i": spec["i"],
                "S": [spec["start"], spec["end"]],
                "group": group_info,
                "status": status,
                "cross": {key: value for key, value in cross.items() if key != "kind"},
            })
            save()
            if status == "nondeterminism":
                doc["outcome"] = "nondeterminism"
                doc["reason"] = "replicate difference under --threads 2"
                save()
                return 0
        if should_read_recorded(statuses, stopped=False):
            doc["recorded_halo_off"] = read_recorded_halo_off(ABLATION, ABLATION_LOGS)
        doc["outcome"] = "recorded"
        doc["reason"] = None
        save()
        return 0
    except Stop as exc:
        doc["outcome"] = exc.outcome
        doc["reason"] = exc.reason
        save()
        raise
    except DiamondFailure as exc:
        doc["outcome"] = "execution_failure"
        doc["reason"] = f"diamond exit {exc.code}"
        doc["tail"] = exc.tail
        save()
        raise


def self_check() -> None:
    """No FASTA and no DIAMOND."""
    os.environ["HALO_QCONTEXT_SELF_CHECK"] = "1"
    calls = []
    real_run = subprocess.run

    def wrapped(*args, **kwargs):
        calls.append(args)
        raise AssertionError("subprocess during self-check")

    subprocess.run = wrapped
    try:
        require_prediction()
        try:
            require_prediction_text("A replicate difference is nondeterminism under --threads 2.\n")
            raise AssertionError("a file missing the ddmin sentence was accepted")
        except Stop as exc:
            expect(exc.outcome == "PREDICTION", exc.reason)
        try:
            require_prediction_text("A loss only under W_cell is the trigger for ddmin.\n")
            raise AssertionError("a file missing the replicate rule was accepted")
        except Stop as exc:
            expect(exc.outcome == "PREDICTION", exc.reason)

        theta = load_theta()
        expect(theta == THETA_NR, "theta drifted")
        argv = blast_argv(Path("diamond"), Path("db"), Path("q.faa"), Path("out.m8"))
        expect(argv[argv.index("--dbsize") + 1] == str(DBSIZE), "dbsize")
        expect("--tmpdir" not in argv, "tmpdir")
        made = makedb_argv(Path("diamond"), Path("in.faa"), Path("db"))
        expect("--dbsize" not in made and made[1] == "makedb", "makedb")

        expect(checkout_refused(SHARED_CHECKOUT), "shared checkout was allowed")
        expect(not checkout_refused(os.path.realpath(ROOT)), "this checkout was treated as shared")

        launched = {"yes": False}

        def mark_launched() -> None:
            launched["yes"] = True

        try:
            plan_budget(4, 6, 2, 65)
            mark_launched()
            raise AssertionError("a 65-run ddmin plan was accepted")
        except Stop as exc:
            expect(exc.outcome == "BUDGET", exc.reason)
        expect(launched["yes"] is False, "the refused plan launched work")
        plan_budget(4, 6, 2, 64)
        try:
            plan_budget(5, 6, 2, 64)
            raise AssertionError("five pairs were accepted")
        except Stop as exc:
            expect(exc.outcome == "BUDGET", exc.reason)

        window = hq_records(200, {100})
        before = set(range(84, 100))
        after = set(range(101, 133))
        expect(window == before | after, "H_Q is not 16 records before and 32 after")
        expect(len(before) == 16 and len(after) == 32, "record counts")
        expect("halo" not in call_names(hq_records), "H_Q calls the letter walk")
        long_entries = [(str(i), str(i), "A" * 100) for i in range(80)]
        letter = set(fast_update.halo(long_entries, {40}, 16, 32))
        expect(letter == {39, 41}, f"letter halo is {sorted(letter)}")
        expect(letter != hq_records(80, {40}), "H_E matched the record window")
        expect(letter.isdisjoint({40}), "H_E kept a seed")

        seen = []

        def counting(entries, keep, before_radius, after_radius):
            seen.append((before_radius, after_radius, set(keep)))
            return fast_update.halo(entries, keep, before_radius, after_radius)

        reference_members(long_entries, {40, 50}, counting)
        expect(len(seen) == 1, "H_E was not one call")
        expect(seen[0][0] == 16 and seen[0][1] == 32, "H_E radii")
        expect(seen[0][2] == {40, 50}, "H_E seeds")

        def boom(*_args, **_kwargs):
            raise AssertionError("H_E called for S(e)")

        members_for_reference("S", {3, 4}, [], boom)

        specs = load_dependency()
        expect(len(specs) == 4, "pair count")
        expect("natural" not in inspect.getsource(load_dependency), "loader reads natural k=8")
        cuts = json.loads(CUTS_PATH.read_text(encoding="utf-8"))
        natural = range_containing(34442, cuts["natural"]["8"]["ranges"])
        expect(specs[1]["span"] == (34442, 34443), "ATP6_ARTS2 shard")
        expect(specs[1]["span"] != natural, "S(e) fell through to natural k=8")
        expect(specs[2]["i"] == 34510 and specs[2]["span"] == (34510, 34511), "ATP6_CERS5")

        expect(group_ranges.__code__.co_filename.endswith("carc/shard/split.py"), "group_ranges source")
        expect(registered_g() == (1, 4), "registered g")
        info = resolve_group(1000, 250)
        expect(info["g"] == 4, "G did not use g=4")
        expect(info["G"] == [250, 500], "group of index 250")
        expect(info["g_1"] == [0, 1000], "g=1")
        expect(info["original_u_e_query_file"] == "full workload", "original query file")
        expect(info["original_u_e_had_query_group"] is False, "invented a group")
        expect(resolve_group(1000, 0)["G"] == [0, 250], "first group")
        expect(resolve_group(1000, 999)["G"] == [750, 1000], "last group")
        expect(group_ranges(1000, 4) == [(0, 250), (250, 500), (500, 750), (750, 1000)], "ranges")

        rows = position_rows(100, [90, 110])
        expect(rows[0]["q_position"] == "after" and rows[0]["distance"] == 10, "q after j")
        expect(rows[1]["q_position"] == "before" and rows[1]["distance"] == 10, "q before j")
        expect(subset_of_hq([101, 102], {101, 102, 103}), "subset")
        expect(not subset_of_hq([90, 101], {101, 102}), "not a subset")

        query, subject = "Q", "E"
        keep = ("\t".join([query, subject, *["0"] * 10]) + "\n").encode()
        stock = keep.decode().rstrip("\n")

        def gate(builder):
            started = {"yes": False}
            seen_calls = []

            def search_one(ref, kind, rep):
                seen_calls.append((ref, kind, rep))
                return builder(ref, kind, rep)

            def start():
                started["yes"] = True
                return {"complete": True, "runs": 0, "cap": DDMIN_CAP}

            result = run_cross(search_one, query, subject, stock, start)
            return result, started["yes"], seen_calls

        disagreed, started, seen_calls = gate(lambda _ref, _kind, rep: b"a" if rep == 1 else b"b")
        expect(disagreed["kind"] == "nondeterminism", "replicate difference did not stop")
        expect(started is False, "ddmin started after a replicate difference")
        expect(len(seen_calls) == 2, "a later cell ran after the replicate difference")
        expect(classify(disagreed) == "nondeterminism", "classify")

        def keep_except(lost):
            def build(ref, kind, _rep):
                if (ref, kind) in lost:
                    return b""
                return keep
            return build

        triggered, started, seen_calls = gate(keep_except({("S", "W")}))
        expect(started is True, "ddmin did not start when W_cell lost and {q} kept")
        expect(len(seen_calls) == 12, "the six cells were not each run twice")
        expect(classify(triggered) == "ddmin", "trigger classify")

        _kept, started, _seen = gate(keep_except(set()))
        expect(started is False, "ddmin started when every cell kept the pair")
        expect(classify(_kept) == "unexplained", "all-keep classify")

        both, started, _seen = gate(keep_except({("S", "W"), ("S", "q")}))
        expect(started is False, "ddmin started when {q} also lost the pair")
        expect(classify(both) == "matrix", "both-loss classify")

        only_q, started, _seen = gate(keep_except({("S", "q")}))
        expect(started is False, "ddmin started when only {q} lost the pair")
        expect(classify(only_q) == "matrix", "singleton-loss classify")

        halo_only, started, _seen = gate(keep_except({("SH", "W")}))
        expect(started is False, "ddmin started from the halo reference")
        expect(classify(halo_only) == "matrix", "halo-loss classify")

        expect(should_read_recorded(["matrix", "ddmin"], stopped=False) is False, "read after a loss")
        expect(should_read_recorded(["unexplained"], stopped=True) is False, "read after nondeterminism")
        expect(should_read_recorded(["unexplained"], stopped=False) is True, "unexplained read")

        diamond = {"called": False}

        def sixty_fifth():
            admit_ddmin_run(DDMIN_CAP)
            diamond["called"] = True

        try:
            sixty_fifth()
            raise AssertionError("the 65th ddmin run was admitted")
        except CapHit:
            pass
        expect(diamond["called"] is False, "the 65th ddmin run called DIAMOND")

        blasts = {"n": 0}

        def always_keep(subset: tuple[int, ...]) -> bool:
            admit_ddmin_run(blasts["n"])
            blasts["n"] += 1
            expect(blasts["n"] <= DDMIN_CAP, "ddmin called a 65th run")
            return False

        found = ddmin(tuple(range(40)), always_keep, DDMIN_CAP)
        expect(found["complete"] is False, "cap hit was marked complete")
        expect(found["runs"] == DDMIN_CAP, f"ddmin runs {found['runs']}")
        expect(blasts["n"] == DDMIN_CAP, "blast count")
        expect(found["members"] is None, "incomplete witness")

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "result.json").write_text(
                json.dumps({"input_md5": {"W1_query": "abc"}, "outcome": "COMPLETED"}),
                encoding="utf-8",
            )
            log = root / "job.out"
            log.write_text("host=nodeA\nno argv in this log\n", encoding="utf-8")
            recorded = read_recorded_halo_off(root, (log,))
            expect(recorded["resubmit"] is False, "resubmit")
            expect(recorded["node"] == "nodeA", "node")
            expect(recorded["command_line"] is None, "invented a command line")
            expect(recorded["input_hashes"]["input_md5"]["W1_query"] == "abc", "hash")

        expect(calls == [], "self-check invoked a process")
    finally:
        subprocess.run = real_run
        os.environ.pop("HALO_QCONTEXT_SELF_CHECK", None)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        try:
            self_check()
        except (Stop, AssertionError, CapHit) as exc:
            print(f"self-check failed: {exc}", file=sys.stderr)
            return 1
        print("self-check ok")
        return 0
    if len(argv) != 3:
        print(
            "usage: python3 -I carc/qcontext/driver.py --self-check\n"
            "       python3 -I carc/qcontext/driver.py OUT DIAMOND",
            file=sys.stderr,
        )
        return 2
    try:
        return search(Path(argv[1]), Path(argv[2]))
    except Stop as exc:
        print(f"{exc.outcome}: {exc.reason}", file=sys.stderr)
        return 2 if exc.outcome in REFUSALS else 1
    except DiamondFailure as exc:
        print(f"diamond exit {exc.code}: {exc.tail}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
