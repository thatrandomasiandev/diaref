#!/usr/bin/env python3
"""Context diagnostic on development data.

Eleven pairs, nine contexts, an interior placement when the dependency shard
has at least three records, twenty edge controls, then ddmin only where C1
keeps (q, e) and C4 loses it. Not O1, not S3, and not a speed claim.

Usage:
  python3 -I carc/context/driver.py --self-check
  python3 -I carc/context/driver.py --list-edges OUT
  python3 -I carc/context/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import gzip
import hashlib
import importlib.util
import inspect
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
CUTS_PATH = ROOT / "carc" / "shard" / "cuts.json"
EXPLAIN_PATH = ROOT / "research" / "phase2" / "EXPLAIN.md"
PROTOCOL_PATH = ROOT / "carc" / "mp" / "PROTOCOL.md"
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"

LABEL = "exploratory"
MAIN_CAP = 611
CONTROL_CAP = 60
DDMIN_CAP = 64
LOST_PAIRS = 8
EDGE_DRAW = 20
EDGE_SEED = 20261121
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
HALO_BEFORE = 16
HALO_AFTER = 32
RECORD_BEFORE = 16
RECORD_AFTER = 32

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
ABLATION = Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248")

# theta_nr is the JSON list in carc/mp/PROTOCOL.md. --dbsize is added on blastp.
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

WORKLOADS = {
    "W1": {
        "path": Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
        "md5": "73885735a402007a416ddcc7ef8b694a",
        "sha256": "b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643",
        "stock": ABLATION / "W1" / "stock_F1" / "out.m8",
        "stock_sha256": "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857",
        "u_path": ABLATION / "W1" / "arms" / "U-E" / "P_rep.faa",
    },
    "TE": {
        "path": Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "sha256": "93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8",
        "stock": ABLATION / "TE" / "stock_F1" / "out.m8",
        "stock_sha256": "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a",
        "u_path": ABLATION / "TE" / "arms" / "U-E" / "P_rep.faa",
    },
}

# Names and accessions only. Indices are loaded from cuts.json.
REGISTERED = (
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|A9BCC5|CH10_PROM4", "name": "CH10_PROM4", "lost": False, "prior_present": True},
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|Q5GST6|CH10_WOLTR", "name": "CH10_WOLTR", "lost": False, "prior_present": True},
    {"workload": "W1", "q": "WP_000070491.1", "e": "sp|P26319|FIMZ_SALTY", "name": "FIMZ_SALTY", "lost": False, "prior_present": True},
    {"workload": "TE", "q": "WP_000107384.1", "e": "sp|Q00407|VHUA_METVO", "name": "VHUA_METVO", "lost": True, "prior_present": False},
    {"workload": "TE", "q": "WP_000137873.1", "e": "sp|Q31S42|RPAA_SYNE7", "name": "RPAA_SYNE7", "lost": True, "prior_present": False},
    {"workload": "TE", "q": "WP_000256438.1", "e": "sp|Q0WWW9|XYLL3_ARATH", "name": "XYLL3_ARATH", "lost": True, "prior_present": False},
    {"workload": "TE", "q": "WP_000493792.1", "e": "sp|Q39QB5|NUOI2_GEOMG", "name": "NUOI2_GEOMG", "lost": True, "prior_present": False},
    {"workload": "W1", "q": "WP_000106759.1", "e": "sp|P59394|CAIB_SHIFL", "name": "CAIB_SHIFL", "lost": True, "prior_present": False},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A0JY70|ATP6_ARTS2", "name": "ATP6_ARTS2", "lost": True, "prior_present": False},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A4WNY6|ATP6_CERS5", "name": "ATP6_CERS5", "lost": True, "prior_present": False},
    {"workload": "W1", "q": "WP_000179819.1", "e": "sp|P41775|COX3_MYTED", "name": "COX3_MYTED", "lost": True, "prior_present": False},
)

HYPOTHESES = (
    "H1 neighbor residues. C1 loses the 8 lost pairs, and C2 or C3 restores them.",
    "H2 co-resident interference. C1 keeps the 8, and C4 loses them. Some I subset of S(e) minus {e}, not necessarily adjacent to e, suppresses (q, e).",
    "H3 edge position. The outcome changes between C8, C9, and an interior placement of the same members.",
)
CONTEXTS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9")
CONTROL_CONTEXTS = ("C1", "C4", "C8")
NATURAL_K8 = (65382, 130897, 201251, 266811, 330723, 431110, 493577)

_FAST = None


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


class Disagreement(Stop):
    def __init__(self, reason: str):
        super().__init__("DISAGREEMENT", reason)


class DiamondFailure(Exception):
    def __init__(self, code: int, tail: str):
        super().__init__(f"diamond exit {code}")
        self.code = code
        self.tail = tail


class SearchBudget:
    """Main searches and control searches are separate counters."""

    def __init__(self, main_cap: int = MAIN_CAP, control_cap: int = CONTROL_CAP):
        self.main_cap = main_cap
        self.control_cap = control_cap
        self.main = 0
        self.control = 0

    def reserve_plan(self, main_planned: int, control_planned: int) -> None:
        if main_planned > self.main_cap:
            raise Stop("BUDGET", f"planned main searches {main_planned} exceed {self.main_cap}")
        if control_planned > self.control_cap:
            raise Stop("BUDGET", f"planned control searches {control_planned} exceed {self.control_cap}")

    def take(self, kind: str) -> None:
        if kind == "main":
            if self.main + 1 > self.main_cap:
                raise Stop("BUDGET", f"refusing main search {self.main + 1}; cap is {self.main_cap}")
            self.main += 1
            return
        if kind == "control":
            if self.control + 1 > self.control_cap:
                raise Stop("BUDGET", f"refusing control search {self.control + 1}; cap is {self.control_cap}")
            self.control += 1
            return
        raise Stop("BUDGET", f"unknown search kind {kind}")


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


def require_prediction_text(text: str) -> None:
    missing = [sentence for sentence in HYPOTHESES if sentence not in text]
    if missing:
        names = ", ".join(sentence.split(".", 1)[0] for sentence in missing)
        raise Stop("PREDICTION", f"PREDICTION.md is missing {names}")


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


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    argv = [
        str(binary), "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        "--tmpdir", str(tmp),
        *THETA_NR,
        "--dbsize", str(DBSIZE),
    ]
    if argv.count("--dbsize") != 1 or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("THETA", "blastp is missing --dbsize 209017843")
    if "blastp" != argv[1]:
        raise Stop("THETA", "command is not blastp")
    return argv


def explain_indices(text: str, mnemonic: str) -> list[int]:
    """Indices EXPLAIN.md states for this subject. An empty list means it states none."""
    found: list[int] = []
    start = 0
    pattern = re.escape(mnemonic) + r"`?\s*\((\d+)"
    while True:
        at = text.find(mnemonic, start)
        if at < 0:
            break
        line_end = text.find("\n", at)
        line = text[at: line_end if line_end >= 0 else len(text)]
        paren = re.match(pattern, line)
        if paren:
            found.append(int(paren.group(1)))
        else:
            cell = re.search(r"\|\s*(\d+)\s*\|", line)
            if cell:
                found.append(int(cell.group(1)))
        start = at + len(mnemonic)
    return found


def require_index_agreement(name: str, cuts_index: int, hits: list[int]) -> int:
    """Return the cuts.json index. A stated EXPLAIN.md index that differs stops the run."""
    if hits and set(hits) != {cuts_index}:
        raise Disagreement(
            f"{name}: cuts.json dependency.sides i={cuts_index}; "
            f"EXPLAIN.md states {sorted(set(hits))}. Neither index is selected."
        )
    return cuts_index


def load_cuts(path: Path = CUTS_PATH) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    dependency = payload["dependency"]
    natural = payload["natural"]["8"]["boundaries"]
    if tuple(natural) != NATURAL_K8:
        raise Disagreement(
            "natural k=8 boundaries in cuts.json are "
            f"{list(natural)}; the registered boundaries are {list(NATURAL_K8)}. "
            "Neither list is selected."
        )
    if dependency["M"] != 11 or len(dependency["sides"]) != 11:
        raise Stop("PAIRS", f"dependency M is {dependency['M']} with {len(dependency['sides'])} sides")
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the pinned reference")
    return payload


def load_pairs(cuts_path: Path = CUTS_PATH, explain_path: Path = EXPLAIN_PATH) -> tuple[list[dict], list[list[int]], int]:
    cuts = load_cuts(cuts_path)
    explain = explain_path.read_text(encoding="utf-8")
    sides = cuts["dependency"]["sides"]
    by_key = {(row["workload"], row["q"], row["e"]): row for row in sides}
    registered_keys = {(row["workload"], row["q"], row["e"]) for row in REGISTERED}
    side_keys = set(by_key)
    if registered_keys != side_keys:
        raise Disagreement(
            "dependency.sides and the registered 11 pairs name different (workload, q, e) keys. "
            "Neither set is selected."
        )
    ranges = cuts["dependency"]["ranges"]
    pairs = []
    problems = []
    for spec in REGISTERED:
        side = by_key[(spec["workload"], spec["q"], spec["e"])]
        index = side["i"]
        if type(index) is not int:
            raise Stop("PAIRS", f"{spec['name']} index is not an int")
        hits = explain_indices(explain, spec["name"])
        try:
            require_index_agreement(spec["name"], index, hits)
        except Disagreement as exc:
            problems.append(exc.reason)
        shard = shard_containing(index, ranges)
        members = tuple(range(shard[0], shard[1]))
        if index not in members:
            raise Stop("PAIRS", f"{spec['name']} index {index} is outside its shard")
        pairs.append({
            **spec,
            "i": index,
            "shard": [shard[0], shard[1]],
            "singleton": len(members) == 1,
            "e_position": e_position(members, index),
            "h3_testable": len(members) >= 3,
        })
    if problems:
        body = "\n".join(problems)
        raise Disagreement(
            "An index in EXPLAIN.md disagrees with cuts.json. Neither index is selected.\n" + body
        )
    return pairs, ranges, cuts["n"]


def shard_containing(index: int, ranges: list[list[int]]) -> tuple[int, int]:
    hits = [(start, end) for start, end in ranges if start <= index < end]
    if len(hits) != 1:
        raise Stop("PAIRS", f"index {index} is in {len(hits)} dependency ranges")
    return hits[0]


def e_position(members: tuple[int, ...] | list[int], index: int) -> str:
    if len(members) == 1:
        return "only"
    if members[0] == index:
        return "first"
    if members[-1] == index:
        return "last"
    return "interior"


def record_flanks(index: int, n: int, before: int = RECORD_BEFORE, after: int = RECORD_AFTER) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """N-(e) and N+(e): record counts in full E, clipped at the file ends."""
    neg = tuple(range(max(0, index - before), index))
    pos = tuple(range(index + 1, min(n, index + 1 + after)))
    return neg, pos


def interior_order(members: tuple[int, ...], index: int) -> tuple[int, ...] | None:
    if len(members) < 3:
        return None
    rest = [item for item in members if item != index]
    slot = len(members) // 2
    order = tuple(rest[:slot] + [index] + rest[slot:])
    if order[0] == index or order[-1] == index:
        raise Stop("INTERIOR", "interior placement put e on an end")
    if set(order) != set(members) or len(order) != len(members):
        raise Stop("INTERIOR", "interior placement changed the member set")
    return order


def context_orders(pair: dict, n: int) -> dict[str, tuple]:
    """Orders known without sequence lengths. C5, C6, and C7 are sentinels."""
    index = pair["i"]
    start, end = pair["shard"]
    members = tuple(range(start, end))
    neg, pos = record_flanks(index, n)
    c1 = (index,)
    orders: dict[str, tuple] = {
        "C1": c1,
        "C2": tuple(sorted(set(neg) | {index})),
        "C3": tuple(sorted(set(pos) | {index})),
        "C4": members,
        "C8": (index,) + tuple(item for item in members if item != index),
        "C9": tuple(item for item in members if item != index) + (index,),
        "C5": ("C5", index),
        "C6": ("C6", pair["workload"], pair["q"]),
        "C7": ("C7", pair["workload"], pair["q"]),
    }
    if len(members) >= 3:
        placed = interior_order(members, index)
        if placed is None:
            raise Stop("INTERIOR", f"{pair['name']} has no interior order")
        orders["interior"] = placed
    return orders


def planned_main_searches(pairs: list[dict], n: int) -> int:
    """Worst-case blastp count: duplicate orders share one search, and the three recorded {e} orders are not rerun."""
    total = 0
    for pair in pairs:
        seen: set[tuple] = set()
        for order in context_orders(pair, n).values():
            if order in seen:
                continue
            seen.add(order)
            if pair["prior_present"] and order == (pair["i"],):
                continue
            total += 1
    return total + LOST_PAIRS * DDMIN_CAP


def h2_pattern(c1_keeps: bool, c4_loses: bool) -> bool:
    return bool(c1_keeps) and bool(c4_loses)


def edge_indices(boundaries: tuple[int, ...] | list[int]) -> set[int]:
    found = set()
    for boundary in boundaries:
        if boundary <= 0:
            raise Stop("EDGES", f"boundary {boundary} has no predecessor")
        found.add(boundary - 1)
        found.add(boundary)
    return found


def edge_sort_key(pair: dict) -> tuple:
    return (pair["workload"], pair["q"], pair["e"], pair["i"])


def draw_edges(population: list[dict], n: int = EDGE_DRAW, seed: int = EDGE_SEED) -> dict:
    """Partial Fisher-Yates driven by random.Random(seed).randrange."""
    ordered = sorted(population, key=edge_sort_key)
    rng = random.Random(seed)
    shortfall = max(0, n - len(ordered))
    if len(ordered) <= n:
        chosen = list(ordered)
    else:
        pool = list(ordered)
        picked = []
        for _ in range(n):
            slot = rng.randrange(len(pool))
            picked.append(pool.pop(slot))
        chosen = sorted(picked, key=edge_sort_key)
    return {
        "seed": seed,
        "generator": "random.Random(20261121).randrange partial Fisher-Yates",
        "population": len(ordered),
        "requested": n,
        "shortfall": shortfall,
        "pairs": chosen,
    }


def phase_rows(pairs: list[dict]) -> list[tuple]:
    rows = []
    for pair in pairs:
        for name in CONTEXTS:
            rows.append(("matrix", pair["name"], name))
        if pair["h3_testable"]:
            rows.append(("matrix", pair["name"], "interior"))
    return rows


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
    """Zeller ddmin. test(subset) -> (absent, blasted).

    full is S(e) without e and is already known to suppress the pair.
    The empty subset is already known to keep the pair. Neither is a new run.
    blasted counts toward cap. A cache hit does not.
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
        absent, blasted = test(subset)
        if blasted:
            runs += 1
            if runs > cap:
                raise Stop("BUDGET", "ddmin exceeded its cap")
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
        next_width = width
        for group in groups:
            group_set = set(group)
            complement = tuple(item for item in current if item not in group_set)
            outcome = check(complement)
            if outcome is None:
                reduced = None
                next_width = None
                break
            if outcome:
                reduced = complement
                next_width = max(width - 1, 2)
                break
        if next_width is None:
            complete = False
            break
        if reduced is not None:
            current = tuple(sorted(reduced))
            width = next_width
            continue
        for group in groups:
            outcome = check(tuple(group))
            if outcome is None:
                reduced = None
                next_width = None
                break
            if outcome:
                reduced = tuple(group)
                next_width = 2
                break
        if next_width is None:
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
    report_members = complete or len(current) <= 32
    return {
        "complete": complete,
        "runs": runs,
        "cap": cap,
        "I": list(current) if complete else None,
        "I_size": len(current) if complete else None,
        "failing_set": list(current) if report_members else None,
        "failing_set_size": len(current),
        "failing_set_sha256": order_sha(current),
    }


def ddmin_queue(specs: list[dict], test_for, cap: int = DDMIN_CAP) -> tuple[list[dict], list[str]]:
    """One lost pair at a time. A pair starts only when C1 keeps and C4 loses."""
    log: list[str] = []
    results = []
    for spec in specs:
        if not h2_pattern(spec["c1_keeps"], spec["c4_loses"]):
            results.append({"name": spec["name"], "started": False, "runs": 0, "complete": None, "I": None})
            continue

        def _test(subset: tuple[int, ...], name: str = spec["name"]) -> tuple[bool, bool]:
            log.append(name)
            return test_for(name)(subset)

        found = ddmin(tuple(spec["full"]), _test, cap)
        found["name"] = spec["name"]
        found["started"] = True
        results.append(found)
    return results, log


def load_fast_update():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("context_fast_update", FAST_UPDATE_PATH)
        if spec is None or spec.loader is None:
            raise Stop("HALO", "engineering/fast_update.py is not loadable")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FAST = module
    return _FAST


def load_halo():
    module = load_fast_update()
    if not str(module.halo.__code__.co_filename).endswith("fast_update.py"):
        raise Stop("HALO", "halo is not engineering/fast_update.py halo")
    return module.halo


def halo_context(entries, seed: tuple[int, ...] | set[int], halo_fn) -> tuple[int, ...]:
    seed_set = set(seed)
    extra = halo_fn(entries, seed_set, HALO_BEFORE, HALO_AFTER)
    if set(extra) & seed_set:
        raise Stop("HALO", "H_E returned a seed index")
    return tuple(sorted(seed_set | set(extra)))


def calls_in(function) -> set[str]:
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


def open_text(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open("r", encoding="utf-8")


def header_index(path: Path) -> dict[str, int]:
    mapping: dict[str, int] = {}
    index = 0
    with open_text(path) as handle:
        for line in handle:
            if not line.startswith(">"):
                continue
            token = line[1:].split()
            if not token:
                raise Stop("FASTA", f"empty header at record {index}")
            ident = token[0]
            if ident in mapping:
                raise Stop("FASTA", f"duplicate reference id {ident}")
            mapping[ident] = index
            index += 1
    return mapping


def m8_lines(path: Path) -> list[str]:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        columns = line.split("\t")
        if len(columns) != 12:
            raise Stop("M8", f"{path} has a line that is not twelve fields")
        lines.append(line)
    return lines


def stock_line_for(lines: list[str], query: str, subject: str) -> str:
    matched = [line for line in lines if line.split("\t")[0] == query and line.split("\t")[1] == subject]
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched[0]


def eligible_edge_pairs(stock_lines: dict[str, list[str]], id_to_index: dict[str, int], edges: set[int]) -> list[dict]:
    found: dict[tuple, dict] = {}
    for workload, lines in stock_lines.items():
        for line in lines:
            query, subject = line.split("\t")[:2]
            if subject not in id_to_index:
                raise Stop("EDGES", f"stock subject {subject} is not in the reference")
            index = id_to_index[subject]
            if index not in edges:
                continue
            key = (workload, query, subject, index)
            if key in found:
                continue
            found[key] = {
                "workload": workload,
                "q": query,
                "e": subject,
                "i": index,
                "name": subject.rsplit("|", 1)[-1],
                "lost": False,
                "prior_present": False,
            }
    return list(found.values())


def pin_file(path: Path, algo: str, expected: str, label: str) -> None:
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    got = digest(path, algo)
    if got != expected:
        raise Stop("PIN", f"{label} {algo} {got}")


def write_indexed_fasta(records, indices: tuple[int, ...] | list[int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index in indices:
            _ident, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def write_one_record(record, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ident, header, sequence = record
    path.write_text(f">{header}\n{sequence}\n", encoding="utf-8")


def run_proc(argv: list[str], log_path: Path) -> None:
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_makedb(binary: Path, fasta: Path, database: Path, log_path: Path) -> None:
    run_proc(
        [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"],
        log_path,
    )


def run_blastp(binary: Path, database: Path, query: Path, out: Path, tmp: Path, log_path: Path) -> None:
    run_proc(blast_argv(binary, database, query, out, tmp), log_path)


def order_sha(indices: tuple[int, ...] | list[int]) -> str:
    payload = "\n".join(str(index) for index in indices).encode()
    return hashlib.sha256(payload).hexdigest()


def row_shell(pair: dict, context: str, indices, shared_with: str | None) -> dict:
    listed = tuple(indices)
    return {
        "context": context,
        "workload": pair["workload"],
        "q": pair["q"],
        "e": pair["e"],
        "i": pair["i"],
        "members": len(listed),
        "first": listed[0] if listed else None,
        "last": listed[-1] if listed else None,
        "order_sha256": order_sha(listed),
        "shared_with": shared_with,
        "dbsize": DBSIZE,
    }


def self_check() -> int:
    """Local checks. No DIAMOND process and no reference FASTA."""
    try:
        require_prediction()
        try:
            require_prediction_text("H1 is softened.\n")
            raise Stop("PREDICTION", "a file missing H2 and H3 was accepted")
        except Stop as exc:
            if exc.outcome != "PREDICTION":
                raise
        theta = load_theta()
        if theta != THETA_NR:
            raise Stop("THETA", "theta drifted")
        argv = blast_argv(Path("diamond"), Path("one-record"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        if argv[argv.index("--dbsize") + 1] != str(DBSIZE):
            raise Stop("THETA", "one-record blastp dropped --dbsize")
        if "makedb" in argv or "--multiprocessing" in argv:
            raise Stop("THETA", "blastp argv gained another command")

        neg, pos = record_flanks(100, 200)
        if len(neg) != 16 or list(neg) != list(range(84, 100)):
            raise Stop("FLANK", f"N- is {len(neg)} records")
        if len(pos) != 32 or list(pos) != list(range(101, 133)):
            raise Stop("FLANK", f"N+ is {len(pos)} records")

        synthetic_ranges = [[0, 10], [10, 11], [11, 30]]
        shard = shard_containing(10, synthetic_ranges)
        c1 = {10}
        c4 = set(range(shard[0], shard[1]))
        if c1 != c4:
            raise Stop("SINGLETON", "a one-record shard did not make C1 and C4 the same set")

        halo = load_halo()
        long_entries = [(str(i), str(i), "A" * 100) for i in range(80)]
        got = halo(long_entries, {40}, 16, 32)
        window = set(range(24, 40)) | set(range(41, 73))
        if got != {39, 41} or got == window or got & {40}:
            raise Stop("HALO", "H_E matched the 16/32 record window")
        short_entries = [(str(i), str(i), "AAA") for i in range(40)]
        spanned = halo(short_entries, {20}, 16, 32)
        record_window = set(range(4, 20)) | set(range(21, 53))
        if spanned == record_window or len(spanned & set(range(20))) == 16:
            raise Stop("HALO", "letter walk collapsed to the record window")

        pairs, _ranges, n_ref = load_pairs()
        if n_ref != REFERENCE_N or len(pairs) != 11:
            raise Stop("PAIRS", "registered pair count changed")
        singletons = [pair for pair in pairs if pair["singleton"]]
        large = [pair for pair in pairs if pair["h3_testable"]]
        if len(singletons) != 7 or len(large) != 4:
            raise Stop("PAIRS", f"singletons={len(singletons)} large={len(large)}")
        for pair in pairs:
            before, after = record_flanks(pair["i"], n_ref)
            if len(before) != 16 or len(after) != 32:
                raise Stop("FLANK", f"{pair['name']} N-={len(before)} N+={len(after)}")
            orders = context_orders(pair, n_ref)
            if pair["singleton"]:
                if orders["C1"] != orders["C4"] or orders["C1"] != (pair["i"],):
                    raise Stop("SINGLETON", f"{pair['name']} C1 and C4 differ")
                if "interior" in orders:
                    raise Stop("INTERIOR", f"{pair['name']} invented an interior placement")
            else:
                if orders["C1"] == orders["C4"]:
                    raise Stop("SINGLETON", f"{pair['name']} was treated as a singleton")
                placed = orders["interior"]
                if placed[0] == pair["i"] or placed[-1] == pair["i"]:
                    raise Stop("INTERIOR", f"{pair['name']} interior left e on an end")
                if set(placed) != set(orders["C4"]) or len(placed) != len(orders["C4"]):
                    raise Stop("INTERIOR", f"{pair['name']} interior added or dropped a record")
            if pair["e_position"] == "interior":
                raise Stop("PAIRS", f"{pair['name']} is interior in the dependency order")
        explain = EXPLAIN_PATH.read_text(encoding="utf-8")
        for name in ("CH10_PROM4", "CH10_WOLTR", "FIMZ_SALTY", "VHUA_METVO", "NUOI2_GEOMG", "ATP6_ARTS2", "ATP6_CERS5"):
            if not explain_indices(explain, name):
                raise Stop("PAIRS", f"EXPLAIN.md index for {name} was not read")
        for name in ("RPAA_SYNE7", "XYLL3_ARATH", "CAIB_SHIFL", "COX3_MYTED"):
            if explain_indices(explain, name):
                raise Stop("PAIRS", f"EXPLAIN.md unexpectedly states an index for {name}")
        try:
            require_index_agreement("synthetic", 2, [1])
            raise Stop("PAIRS", "a disagreement selected an index")
        except Disagreement:
            pass
        if require_index_agreement("synthetic", 5, []) != 5:
            raise Stop("PAIRS", "an unstated EXPLAIN index replaced cuts.json")

        plan = planned_main_searches(pairs, n_ref)
        if plan != 75 + LOST_PAIRS * DDMIN_CAP:
            raise Stop("BUDGET", f"planned main searches {plan} are not 75 matrix/interior plus 512 ddmin")
        budget = SearchBudget()
        try:
            budget.reserve_plan(612, 0)
            raise Stop("BUDGET", "612 main searches were accepted")
        except Stop as exc:
            if exc.outcome != "BUDGET":
                raise
        budget.reserve_plan(plan, CONTROL_CAP)
        try:
            budget.reserve_plan(plan, 61)
            raise Stop("BUDGET", "61 control searches were accepted")
        except Stop as exc:
            if exc.outcome != "BUDGET":
                raise
        counter = SearchBudget()
        for _ in range(MAIN_CAP):
            counter.take("main")
        try:
            counter.take("main")
            raise Stop("BUDGET", "main search 612 was accepted")
        except Stop as exc:
            if "612" not in exc.reason and "612" not in str(MAIN_CAP + 1):
                if exc.outcome != "BUDGET":
                    raise

        phases = phase_rows(pairs)
        matrix = [row for row in phases if row[0] == "matrix" and row[2] in CONTEXTS]
        if len(matrix) != 11 * 9:
            raise Stop("PHASE", f"matrix rows {len(matrix)}")
        if any(row[2] == "interior" for row in phases[:9]):
            raise Stop("PHASE", "interior replaced one of the nine contexts")
        if [row[2] for row in phases if row[1] == pairs[0]["name"]][:9] != list(CONTEXTS):
            raise Stop("PHASE", "context order changed")
        if sum(1 for row in phases if row[2] == "interior") != 4:
            raise Stop("PHASE", "interior row count is not the four large shards")

        skipped, skipped_log = ddmin_queue(
            [{"name": "no", "c1_keeps": False, "c4_loses": True, "full": (1,)}],
            lambda _name: (_ for _ in ()).throw(Stop("DDMIN", "ddmin started")),
        )
        if skipped_log or skipped[0]["started"]:
            raise Stop("DDMIN", "ddmin started although C1 lost the pair")
        kept, _kept_log = ddmin_queue(
            [{"name": "both", "c1_keeps": True, "c4_loses": False, "full": (1, 2)}],
            lambda _name: (_ for _ in ()).throw(Stop("DDMIN", "ddmin started")),
        )
        if kept[0]["started"]:
            raise Stop("DDMIN", "ddmin started although C4 kept the pair")

        def witness_test(subset: tuple[int, ...]) -> tuple[bool, bool]:
            return set(subset) == {1, 2}, True

        witness = ddmin((1, 2), witness_test, DDMIN_CAP)
        if not witness["complete"] or witness["I"] != [1, 2]:
            raise Stop("DDMIN", f"witness was {witness}")

        calls = {"n": 0}

        def always_full(subset: tuple[int, ...]) -> tuple[bool, bool]:
            calls["n"] += 1
            if calls["n"] > DDMIN_CAP:
                raise Stop("DDMIN", "ddmin made a 65th run")
            return set(subset) == set(range(80)), True

        capped = ddmin(tuple(range(80)), always_full, DDMIN_CAP)
        if capped["complete"] or capped["runs"] != DDMIN_CAP or calls["n"] != DDMIN_CAP:
            raise Stop("DDMIN", f"cap result {capped['complete']} runs={capped['runs']} calls={calls['n']}")

        def named_test(name: str):
            def _test(subset: tuple[int, ...]) -> tuple[bool, bool]:
                return set(subset) == {1, 2}, True
            return _test

        _queued, log = ddmin_queue(
            [
                {"name": "A", "c1_keeps": True, "c4_loses": True, "full": (1, 2)},
                {"name": "skip", "c1_keeps": True, "c4_loses": False, "full": (1, 2)},
                {"name": "B", "c1_keeps": True, "c4_loses": True, "full": (1, 2)},
            ],
            named_test,
        )
        if not log or log[0] != "A" or "B" not in log or log.index("B") != log.count("A"):
            raise Stop("DDMIN", "a later pair started before the earlier ddmin finished")

        edges = edge_indices(NATURAL_K8)
        if len(edges) != 14 or 65380 in edges or 65381 not in edges or 65382 not in edges:
            raise Stop("EDGES", "edge indices are not b-1 and b")
        synthetic = [
            {"workload": "TE", "q": f"q{i:02d}", "e": f"e{i:02d}", "i": i}
            for i in range(25)
        ]
        drawn = draw_edges(synthetic)
        again = draw_edges(synthetic)
        if drawn["shortfall"] != 0 or len(drawn["pairs"]) != 20 or drawn != again:
            raise Stop("EDGES", "draw of 20 was not stable")
        short = draw_edges(synthetic[:5])
        if short["shortfall"] != 15 or len(short["pairs"]) != 5:
            raise Stop("EDGES", "shortfall was not recorded")
        banned = calls_in(list_edges_mode) | calls_in(draw_edges)
        if "run_blastp" in banned or "run_makedb" in banned or "Popen" in banned:
            raise Stop("EDGES", "--list-edges calls DIAMOND")
        print(f"self-check ok planned_main={plan} singletons=7 interior=4")
        return 0
    except (Stop, Disagreement) as exc:
        print(f"self-check failed: {exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"self-check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


def list_edges_mode(out: Path) -> int:
    """Write the drawn edge pairs and return. This function does not search."""
    require_prediction()
    _pairs, _ranges, _n = load_pairs()
    cuts = load_cuts()
    boundaries = cuts["natural"]["8"]["boundaries"]
    edges = edge_indices(boundaries)
    if not REFERENCE.is_file():
        raise Stop("PIN", f"reference missing: {REFERENCE}")
    pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
    id_to_index = header_index(REFERENCE)
    if len(id_to_index) != REFERENCE_N:
        raise Stop("PIN", f"reference records {len(id_to_index)}")
    stocks = {}
    for workload, spec in WORKLOADS.items():
        pin_file(spec["stock"], "sha256", spec["stock_sha256"], f"{workload} stock")
        stocks[workload] = m8_lines(spec["stock"])
    population = eligible_edge_pairs(stocks, id_to_index, edges)
    drawn = draw_edges(population)
    drawn["boundaries"] = list(boundaries)
    drawn["label"] = LABEL
    drawn["development_data"] = True
    drawn["exact_is_not_O1"] = True
    drawn["speed_claim"] = False
    write_json(out / "edges.json", drawn)
    print(
        f"edges population={drawn['population']} drawn={len(drawn['pairs'])} "
        f"shortfall={drawn['shortfall']}"
    )
    return 0


def load_reference_records():
    pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
    records = load_fast_update().read_fasta_fast(REFERENCE)
    if len(records) != REFERENCE_N:
        raise Stop("PIN", f"reference records {len(records)}")
    letters = sum(len(record[2]) for record in records)
    if letters != REFERENCE_L:
        raise Stop("PIN", f"reference letters {letters}")
    seen = set()
    for ident, _header, _sequence in records:
        if ident in seen:
            raise Stop("PIN", f"duplicate reference id {ident}")
        seen.add(ident)
    return records


def load_queries() -> dict[str, list]:
    loaded = {}
    for workload, spec in WORKLOADS.items():
        pin_file(spec["path"], "md5", spec["md5"], f"{workload} query")
        pin_file(spec["path"], "sha256", spec["sha256"], f"{workload} query")
        records = load_fast_update().read_fasta_fast(spec["path"])
        counts: dict[str, int] = {}
        for ident, _header, _sequence in records:
            counts[ident] = counts.get(ident, 0) + 1
        loaded[workload] = records
        loaded[workload + ":counts"] = counts
    return loaded


def load_stocks() -> dict[str, list[str]]:
    stocks = {}
    for workload, spec in WORKLOADS.items():
        pin_file(spec["stock"], "sha256", spec["stock_sha256"], f"{workload} stock")
        stocks[workload] = m8_lines(spec["stock"])
    return stocks


def load_u(records) -> dict[str, tuple[int, ...]]:
    id_to_index = {record[0]: index for index, record in enumerate(records)}
    found = {}
    for workload, spec in WORKLOADS.items():
        path = spec["u_path"]
        if not path.is_file():
            raise Stop("U_Q", f"{workload} U set missing: {path}")
        members = []
        for ident, _header, _sequence in load_fast_update().read_fasta_fast(path):
            if ident not in id_to_index:
                raise Stop("U_Q", f"{ident} from {path} is not a reference id")
            members.append(id_to_index[ident])
        if len(members) != len(set(members)):
            raise Stop("U_Q", f"{workload} U set has a duplicate record")
        found[workload] = tuple(sorted(members))
    return found


def pair_lines(path: Path, query: str, subject: str) -> list[str]:
    matched = []
    if not path.is_file():
        raise Stop("M8", f"missing output {path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        columns = line.split("\t")
        if len(columns) < 2:
            raise Stop("M8", "m8 line has no subject")
        if columns[0] == query and columns[1] == subject:
            if len(columns) != 12:
                raise Stop("M8", "pair line is not twelve fields")
            matched.append(line)
    return matched


def ensure_database(binary: Path, records, indices: tuple[int, ...], root: Path) -> Path:
    slot = root / "databases" / order_sha(indices)[:24]
    database = slot / "db"
    if (slot / "db.dmnd").is_file():
        return database
    slot.mkdir(parents=True, exist_ok=True)
    fasta = slot / "ref.faa"
    write_indexed_fasta(records, indices, fasta)
    run_makedb(binary, fasta, database, slot / "makedb.log")
    return database


def ensure_query(records, query_id: str, path: Path) -> None:
    matched = [record for record in records if record[0] == query_id]
    if len(matched) != 1:
        raise Stop("QUERY", f"{query_id} occurred {len(matched)} times")
    if path.is_file():
        return
    write_one_record(matched[0], path)


def concrete_orders(pair: dict, records, u_sets: dict[str, tuple[int, ...]], halo_fn, n: int, halo_cache: dict) -> dict[str, tuple[int, ...]]:
    """C6 and C7 are the workload member set. They are not required to contain e."""
    orders = context_orders(pair, n)
    members = orders["C4"]
    u_set = u_sets[pair["workload"]]
    resolved = {name: order for name, order in orders.items() if name not in {"C5", "C6", "C7"}}
    shard_key = ("S", pair["shard"][0], pair["shard"][1])
    if shard_key not in halo_cache:
        halo_cache[shard_key] = halo_context(records, members, halo_fn)
    u_key = ("U", pair["workload"])
    if u_key not in halo_cache:
        halo_cache[u_key] = halo_context(records, u_set, halo_fn)
    resolved["C5"] = halo_cache[shard_key]
    resolved["C6"] = u_set
    resolved["C7"] = halo_cache[u_key]
    for name in ("C1", "C2", "C3", "C4", "C5", "C8", "C9", "interior"):
        order = resolved.get(name)
        if order is None:
            continue
        if pair["i"] not in order:
            raise Stop("CONTEXT", f"{pair['name']} {name} dropped e")
    if set(resolved["C4"]) != set(resolved["C8"]) or set(resolved["C4"]) != set(resolved["C9"]):
        raise Stop("CONTEXT", f"{pair['name']} C8 or C9 changed members")
    if "interior" in resolved and set(resolved["interior"]) != set(resolved["C4"]):
        raise Stop("CONTEXT", f"{pair['name']} interior changed members")
    return resolved


def finish_row(base: dict, outcome: dict) -> dict:
    merged = dict(base)
    merged.update(outcome)
    return merged


def run_experiment(out: Path, binary: Path) -> int:
    require_prediction()
    out.mkdir(parents=True, exist_ok=True)
    try:
        pairs, _ranges, n_ref = load_pairs()
    except Disagreement as exc:
        (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        print(exc.reason, file=sys.stderr)
        return 2
    theta = load_theta()
    plan = planned_main_searches(pairs, n_ref)
    budget = SearchBudget()
    budget.reserve_plan(plan, CONTROL_CAP)
    document = {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "mechanism_claimed": False,
        "hypotheses": list(HYPOTHESES),
        "theta_nr": theta,
        "dbsize": DBSIZE,
        "planned_main": plan,
        "main_cap": MAIN_CAP,
        "control_cap": CONTROL_CAP,
        "ddmin_cap": DDMIN_CAP,
        "u_q": {
            workload: {"path": str(spec["u_path"]), "scope": "one reference member set for the workload"}
            for workload, spec in WORKLOADS.items()
        },
        "pairs": [],
        "controls": None,
        "ddmin": [],
        "outcome": "partial",
    }
    failures = False
    try:
        pin_file(binary, "sha256", BINARY_SHA256, "binary")
        records = load_reference_records()
        queries = load_queries()
        stocks = load_stocks()
        u_sets = load_u(records)
        halo_fn = load_halo()
        for workload, order in u_sets.items():
            document["u_q"][workload]["members"] = len(order)
            document["u_q"][workload]["order_sha256"] = order_sha(order)
        for pair in pairs:
            ident = records[pair["i"]][0]
            if ident != pair["e"]:
                raise Stop("INDEX", f"index {pair['i']} is {ident}, not {pair['e']}")
            if queries[pair["workload"] + ":counts"].get(pair["q"]) != 1:
                raise Stop("QUERY", f"{pair['q']} is not one record in {pair['workload']}")
        search_cache: dict[tuple, dict] = {}
        db_root = out / "work"

        def remember(pair: dict, indices: tuple[int, ...], outcome: dict) -> None:
            search_cache[(pair["workload"], pair["q"], tuple(indices))] = outcome

        def cached(pair: dict, indices: tuple[int, ...]) -> dict | None:
            return search_cache.get((pair["workload"], pair["q"], tuple(indices)))

        def search(pair: dict, indices: tuple[int, ...], kind: str, work: Path) -> tuple[dict, str]:
            """Return the outcome and how it was obtained: blast, cache, or prior."""
            indices = tuple(indices)
            hit = cached(pair, indices)
            if hit is not None:
                return hit, "cache"
            if pair["prior_present"] and indices == (pair["i"],):
                line = stock_line_for(stocks[pair["workload"]], pair["q"], pair["e"])
                outcome = {
                    "present": True,
                    "line_equals_stock": True,
                    "n_pair_lines": 1,
                    "printed_lines": [line],
                    "stock_line": line,
                    "blastp": False,
                    "source": "job 14379673",
                    "observed_in_this_job": False,
                    "not_a_new_claim": True,
                    "outcome": "present",
                }
                remember(pair, indices, outcome)
                return outcome, "prior"
            work.mkdir(parents=True, exist_ok=True)
            query_path = out / "queries" / pair["workload"] / f"{pair['q']}.faa"
            ensure_query(queries[pair["workload"]], pair["q"], query_path)
            blasted = False
            try:
                database = ensure_database(binary, records, indices, db_root)
                budget.take(kind)
                blasted = True
                m8 = work / "out.m8"
                run_blastp(binary, database, query_path, m8, work, work / "blastp.log")
                matched = pair_lines(m8, pair["q"], pair["e"])
                line = stock_line_for(stocks[pair["workload"]], pair["q"], pair["e"])
                present = len(matched) > 0
                outcome = {
                    "present": present,
                    "line_equals_stock": matched == [line],
                    "n_pair_lines": len(matched),
                    "printed_lines": matched[:5],
                    "stock_line": line,
                    "blastp": True,
                    "source": "this_job",
                    "observed_in_this_job": True,
                    "not_a_new_claim": bool(pair["prior_present"] and indices == (pair["i"],)),
                    "outcome": "present" if present else "absent",
                    "m8": str(m8),
                }
            except DiamondFailure as exc:
                outcome = {
                    "present": None,
                    "line_equals_stock": None,
                    "blastp": blasted,
                    "source": "this_job",
                    "outcome": "execution_failure",
                    "diamond_exit": exc.code,
                    "tail": exc.tail,
                }
            remember(pair, indices, outcome)
            return outcome, "blast" if blasted else "failed"

        halo_cache: dict = {}
        for pair in pairs:
            orders = concrete_orders(pair, records, u_sets, halo_fn, n_ref, halo_cache)
            contexts = []
            seen: dict[tuple[int, ...], str] = {}
            names = list(CONTEXTS)
            if pair["h3_testable"]:
                names.append("interior")
            for name in names:
                indices = orders[name]
                if pair["singleton"] and name in {"C1", "C4"} and indices != orders["C1"]:
                    raise Stop("SINGLETON", f"{pair['name']} C1 and C4 diverged")
                shared = seen.get(indices)
                base = row_shell(pair, name, indices, shared)
                base["contains_e"] = pair["i"] in set(indices)
                base["same_member_set_as_C1"] = set(indices) == set(orders["C1"])
                base["same_member_set_as_C4"] = set(indices) == set(orders["C4"])
                if shared is None:
                    cell = work_dir(out, "matrix", pair, name)
                    outcome, how = search(pair, indices, "main", cell)
                    seen[indices] = name
                    if how == "cache":
                        outcome = dict(outcome)
                        outcome["blastp"] = False
                        outcome["shared_with"] = "earlier_search"
                else:
                    outcome = dict(cached(pair, indices) or {})
                    outcome["blastp"] = False
                    outcome["shared_with"] = shared
                contexts.append(finish_row(base, outcome))
                if contexts[-1].get("outcome") == "execution_failure":
                    failures = True
            c1 = next(row for row in contexts if row["context"] == "C1")
            c4 = next(row for row in contexts if row["context"] == "C4")
            block = {
                "name": pair["name"],
                "workload": pair["workload"],
                "q": pair["q"],
                "e": pair["e"],
                "i": pair["i"],
                "shard": pair["shard"],
                "singleton": pair["singleton"],
                "e_position": pair["e_position"],
                "h3_testable": pair["h3_testable"],
                "c1_c4_same_member_set": pair["singleton"],
                "lost": pair["lost"],
                "prior_present": pair["prior_present"],
                "u_path": str(WORKLOADS[pair["workload"]]["u_path"]),
                "contexts": contexts,
                "h2_pattern": h2_pattern(c1.get("present") is True, c4.get("present") is False),
            }
            if pair["h3_testable"]:
                block["h3_outcome_changes"] = outcome_changes(contexts, ("C8", "C9", "interior"))
            else:
                block["h3_outcome_changes"] = None
                block["h3_reason"] = "|S(e)|<3"
            document["pairs"].append(block)
            document["diamond_main"] = budget.main
            write_json(out / "result.json", document)

        document["pattern"] = matrix_pattern(document["pairs"])
        drawn = draw_control_pairs(records, stocks)
        drawn_path = out / "controls" / "edges.json"
        write_json(drawn_path, drawn)
        control_rows = []
        for edge in drawn["pairs"]:
            edge_pair = with_shard(edge, _ranges)
            # C1, C4, and C8 only. S(e) is the dependency shard. No halo context.
            control_orders = context_orders(edge_pair, n_ref)
            seen = {}
            for name in CONTROL_CONTEXTS:
                indices = control_orders[name]
                shared = seen.get(tuple(indices))
                base = row_shell(edge_pair, name, indices, shared)
                base["contains_e"] = edge_pair["i"] in set(indices)
                if shared is None:
                    outcome, how = search(edge_pair, indices, "control", work_dir(out, "controls", edge_pair, name))
                    seen[tuple(indices)] = name
                    if how == "cache":
                        outcome = dict(outcome)
                        outcome["blastp"] = False
                        outcome["shared_with"] = "earlier_search"
                    if outcome.get("outcome") == "execution_failure":
                        failures = True
                else:
                    outcome = dict(cached(edge_pair, indices) or {})
                    outcome["blastp"] = False
                    outcome["shared_with"] = shared
                control_rows.append(finish_row(base, outcome))
        document["controls"] = {
            "population": drawn["population"],
            "shortfall": drawn["shortfall"],
            "seed": drawn["seed"],
            "rows": control_rows,
        }
        document["diamond_control"] = budget.control
        document["diamond_main"] = budget.main
        write_json(out / "result.json", document)

        ddmin_results = []
        for block in document["pairs"]:
            if not block["lost"]:
                continue
            if not block["h2_pattern"]:
                ddmin_results.append({
                    "name": block["name"],
                    "started": False,
                    "runs": 0,
                    "complete": None,
                    "I": None,
                })
                continue
            full = tuple(index for index in range(block["shard"][0], block["shard"][1]) if index != block["i"])
            pair = next(item for item in pairs if item["name"] == block["name"] and item["q"] == block["q"])

            def test(subset: tuple[int, ...], pair=pair) -> tuple[bool, bool]:
                indices = tuple(sorted(subset + (pair["i"],)))
                outcome, how = search(
                    pair, indices, "main",
                    work_dir(out, "ddmin", pair, order_sha(indices)[:24]),
                )
                if outcome.get("present") is None:
                    raise DiamondFailure(outcome.get("diamond_exit") or 1, outcome.get("tail") or "")
                return outcome["present"] is False, how == "blast"

            try:
                found = ddmin(full, test, DDMIN_CAP)
            except DiamondFailure as exc:
                failures = True
                found = {
                    "complete": False,
                    "runs": None,
                    "cap": DDMIN_CAP,
                    "I": None,
                    "outcome": "execution_failure",
                    "diamond_exit": exc.code,
                    "tail": exc.tail,
                }
            found["name"] = block["name"]
            found["q"] = block["q"]
            found["e"] = block["e"]
            found["started"] = True
            if found.get("complete") and found.get("I") is not None and block["i"] in found["I"]:
                raise Stop("DDMIN", "witness contains e")
            ddmin_results.append(found)
            document["ddmin"] = ddmin_results
            document["diamond_main"] = budget.main
            write_json(out / "result.json", document)
        document["ddmin"] = ddmin_results
        document["diamond_main"] = budget.main
        document["diamond_control"] = budget.control
        document["outcome"] = "execution_failure" if failures else "recorded"
        write_json(out / "result.json", document)
        print(
            f"exploratory recorded main={budget.main} control={budget.control} "
            f"failures={failures}"
        )
        return 1 if failures else 0
    except Disagreement as exc:
        (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        document["outcome"] = "DISAGREEMENT"
        document["problem"] = exc.reason
        write_json(out / "result.json", document)
        print(exc.reason, file=sys.stderr)
        return 2
    except Stop as exc:
        document["outcome"] = exc.outcome
        document["problem"] = exc.reason
        document["diamond_main"] = budget.main
        document["diamond_control"] = budget.control
        try:
            write_json(out / "result.json", document)
        except OSError:
            pass
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2


def work_dir(out: Path, phase: str, pair: dict, name: str) -> Path:
    safe = name.replace("|", "_")
    return out / phase / pair["workload"] / pair["name"] / safe


def outcome_changes(contexts: list[dict], names: tuple[str, ...]) -> bool | None:
    selected = []
    for name in names:
        row = next(item for item in contexts if item["context"] == name)
        if row.get("present") is None:
            return None
        selected.append((row["present"], row["line_equals_stock"]))
    return len(set(selected)) > 1


def matrix_pattern(blocks: list[dict]) -> dict:
    lost = [block for block in blocks if block["lost"]]
    def present(block, context):
        row = next(item for item in block["contexts"] if item["context"] == context)
        return row.get("present")

    known = all(present(block, "C1") is not None and present(block, "C2") is not None and present(block, "C3") is not None and present(block, "C4") is not None for block in lost)
    h1 = None
    h2 = None
    if known:
        h1 = all(present(block, "C1") is False for block in lost) and all(
            present(block, "C2") is True or present(block, "C3") is True for block in lost
        )
        h2 = all(present(block, "C1") is True and present(block, "C4") is False for block in lost)
    return {
        "h1_pattern": h1,
        "h2_pattern_all_eight": h2,
        "mechanism_claimed": False,
    }


def with_shard(edge: dict, ranges: list[list[int]]) -> dict:
    """S(e) for a control is the dependency range that contains the subject index."""
    shard = shard_containing(edge["i"], ranges)
    members = tuple(range(shard[0], shard[1]))
    pair = dict(edge)
    pair["shard"] = [shard[0], shard[1]]
    pair["singleton"] = len(members) == 1
    pair["e_position"] = e_position(members, edge["i"])
    pair["h3_testable"] = len(members) >= 3
    pair["lost"] = False
    pair["prior_present"] = False
    return pair


def draw_control_pairs(records, stocks: dict[str, list[str]]) -> dict:
    id_to_index = {record[0]: index for index, record in enumerate(records)}
    edges = edge_indices(NATURAL_K8)
    population = eligible_edge_pairs(stocks, id_to_index, edges)
    drawn = draw_edges(population)
    drawn["boundaries"] = list(NATURAL_K8)
    drawn["label"] = LABEL
    return drawn


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    try:
        require_prediction()
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    if len(argv) == 3 and argv[1] == "--list-edges":
        try:
            return list_edges_mode(Path(argv[2]))
        except (Stop, Disagreement) as exc:
            print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
            return 2
    if len(argv) == 3:
        return run_experiment(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/context/driver.py --self-check | "
        "--list-edges OUT | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
