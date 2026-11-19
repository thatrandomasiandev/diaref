#!/usr/bin/env python3
"""Window diagnostic on development data.

Record windows W_a,b, an embedding of W_16,32, a radius grid, and one
replicate of each radius cell. Not O1, not S3, and not a speed claim.

Usage:
  python3 -I carc/window/driver.py --self-check
  python3 -I carc/window/driver.py --list-pairs OUT
  python3 -I carc/window/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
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
CAP = 1179
N_TARGETS = 11
PAIR_DRAW = 40
N_EMBED_PAIRS = N_TARGETS + PAIR_DRAW
N_CONTEXTS = 5
REPLICATES = 2
EMBED_OTHERS = 2000
SEED = 20261121
FULL_A = 16
FULL_B = 32
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
A_VALUES = (0, 1, 2, 4, 8, 16)
B_VALUES = (0, 1, 2, 4, 8, 16, 32)
RADII = tuple((a, b) for a in A_VALUES for b in B_VALUES)

P_WIN = (
    "P_win: if W_16,32(e) appears contiguously in context C, "
    "then line_q,e(Out_theta_nr(q, C; L)) equals line_q,e(Out_theta_nr(q, E))."
)
PRED_EMBED = "P_win holds in all 51*5=255 runs."
PRED_RADIUS = "(16,32) equals stock for all 11."
REQUIRED_PREDICTIONS = (P_WIN, PRED_EMBED, PRED_RADIUS)

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
PINNED_BINARY = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
FRESH_MARK = "workloads-20261120"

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
        "stock": Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"),
        "stock_sha256": "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857",
    },
    "TE": {
        "path": Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "stock": Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8"),
        "stock_sha256": "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a",
    },
}

# Names and accessions only. Indices are loaded from cuts.json.
REGISTERED = (
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|A9BCC5|CH10_PROM4", "name": "CH10_PROM4"},
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|Q5GST6|CH10_WOLTR", "name": "CH10_WOLTR"},
    {"workload": "W1", "q": "WP_000070491.1", "e": "sp|P26319|FIMZ_SALTY", "name": "FIMZ_SALTY"},
    {"workload": "TE", "q": "WP_000107384.1", "e": "sp|Q00407|VHUA_METVO", "name": "VHUA_METVO"},
    {"workload": "TE", "q": "WP_000137873.1", "e": "sp|Q31S42|RPAA_SYNE7", "name": "RPAA_SYNE7"},
    {"workload": "TE", "q": "WP_000256438.1", "e": "sp|Q0WWW9|XYLL3_ARATH", "name": "XYLL3_ARATH"},
    {"workload": "TE", "q": "WP_000493792.1", "e": "sp|Q39QB5|NUOI2_GEOMG", "name": "NUOI2_GEOMG"},
    {"workload": "W1", "q": "WP_000106759.1", "e": "sp|P59394|CAIB_SHIFL", "name": "CAIB_SHIFL"},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A0JY70|ATP6_ARTS2", "name": "ATP6_ARTS2"},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A4WNY6|ATP6_CERS5", "name": "ATP6_CERS5"},
    {"workload": "W1", "q": "WP_000179819.1", "e": "sp|P41775|COX3_MYTED", "name": "COX3_MYTED"},
)
EXPLAIN_NAMED = (
    "CH10_PROM4", "CH10_WOLTR", "FIMZ_SALTY", "VHUA_METVO",
    "NUOI2_GEOMG", "ATP6_ARTS2", "ATP6_CERS5",
)
CUTS_ONLY = ("RPAA_SYNE7", "XYLL3_ARATH", "CAIB_SHIFL", "COX3_MYTED")
TARGET_SUBJECTS = {row["e"] for row in REGISTERED}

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
    def __init__(self, cap: int = CAP):
        self.cap = cap
        self.used = 0

    def reserve(self, planned: int) -> None:
        if planned > self.cap:
            raise Stop("BUDGET", f"planned single-query runs {planned} exceed {self.cap}")

    def take(self) -> None:
        if self.used + 1 > self.cap:
            raise Stop("BUDGET", f"refusing single-query run {self.used + 1}; cap is {self.cap}")
        self.used += 1


def planned_runs(
    n_embed_pairs: int = N_EMBED_PAIRS,
    n_contexts: int = N_CONTEXTS,
    n_radius_pairs: int = N_TARGETS,
    replicates: int = REPLICATES,
) -> int:
    return n_embed_pairs * n_contexts + replicates * n_radius_pairs * len(RADII)


def digest(path: Path, algo: str) -> str:
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def require_prediction_text(text: str) -> None:
    missing = [sentence for sentence in REQUIRED_PREDICTIONS if sentence not in text]
    if missing:
        raise Stop("PREDICTION", "PREDICTION.md is missing P_win or a numeric prediction")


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
    if loaded[loaded.index("--threads") + 1] != "2" or loaded[loaded.index("-b") + 1] != "2.0":
        raise Stop("THETA", "THETA_NR dropped --threads 2 or -b 2.0")
    return list(loaded)


def refuse_fresh(path: Path) -> None:
    text = str(path)
    name = Path(text).name
    if FRESH_MARK in text or (name.startswith("GCF_") and "protein.faa" in name):
        raise Stop("FRESH", f"fresh proteome workload is not called: {path}")


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for path in (database, query, out):
        refuse_fresh(Path(path))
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
    if argv[argv.index("--threads") + 1] != "2" or argv.count("--threads") != 1:
        raise Stop("THETA", "blastp dropped --threads 2")
    if argv[argv.index("-b") + 1] != "2.0":
        raise Stop("THETA", "blastp changed -b")
    if argv[1] != "blastp":
        raise Stop("THETA", "command is not blastp")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(fasta)
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "-b" in argv or "--dbsize" in argv or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "makedb argv changed --threads 2")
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
    if dependency["M"] != N_TARGETS or len(dependency["sides"]) != N_TARGETS:
        raise Stop("PAIRS", f"dependency M is {dependency['M']} with {len(dependency['sides'])} sides")
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the pinned reference")
    return payload


def load_target_pairs(cuts_path: Path = CUTS_PATH, explain_path: Path = EXPLAIN_PATH) -> tuple[list[dict], int]:
    cuts = load_cuts(cuts_path)
    explain = explain_path.read_text(encoding="utf-8")
    sides = cuts["dependency"]["sides"]
    by_key = {(row["workload"], row["q"], row["e"]): row for row in sides}
    registered_keys = {(row["workload"], row["q"], row["e"]) for row in REGISTERED}
    if registered_keys != set(by_key):
        raise Disagreement(
            "dependency.sides and the registered 11 pairs name different (workload, q, e) keys. "
            "Neither set is selected."
        )
    pairs = []
    problems = []
    for spec in REGISTERED:
        side = by_key[(spec["workload"], spec["q"], spec["e"])]
        index = side["i"]
        if type(index) is not int:
            raise Stop("PAIRS", f"{spec['name']} index is not an int")
        hits = explain_indices(explain, spec["name"])
        try:
            chosen = require_index_agreement(spec["name"], index, hits)
        except Disagreement as exc:
            problems.append(exc.reason)
            continue
        if not 0 <= chosen < cuts["n"]:
            raise Stop("PAIRS", f"{spec['name']} index {chosen} is outside E")
        pairs.append({
            **spec,
            "i": chosen,
            "id": f"{spec['q']} {spec['e']}",
            "source": "explain" if hits else "cuts.json",
            "explain_named": bool(hits),
        })
    if problems:
        body = "\n".join(problems)
        raise Disagreement(
            "An index in EXPLAIN.md disagrees with cuts.json. Neither index is selected.\n" + body
        )
    return pairs, cuts["n"]


def window_indices(index: int, a: int, b: int, n: int) -> tuple[int, ...]:
    """Record offsets in stock order, truncated at the ends of E."""
    if type(index) is not int or type(a) is not int or type(b) is not int or type(n) is not int:
        raise Stop("WINDOW", "window coordinates are not ints")
    if n <= 0 or not 0 <= index < n:
        raise Stop("WINDOW", f"index {index} is outside E")
    if a < 0 or b < 0 or a > FULL_A or b > FULL_B:
        raise Stop("WINDOW", f"(a,b)=({a},{b}) is outside (16,32)")
    start = index - a
    if start < 0:
        start = 0
    end = index + b
    if end > n - 1:
        end = n - 1
    return tuple(range(start, end + 1))


def is_full_window(index: int, n: int) -> bool:
    return window_indices(index, FULL_A, FULL_B, n) == tuple(range(index - FULL_A, index + FULL_B + 1))


def embedding_ok(context: tuple[int, ...], window: tuple[int, ...], others: int) -> bool:
    if not window or len(context) != len(window) + others or len(set(context)) != len(context):
        return False
    if window != tuple(range(window[0], window[-1] + 1)):
        return False
    width = len(window)
    found = 0
    for start in range(len(context) - width + 1):
        if context[start:start + width] == window:
            found += 1
    outside = [item for item in context if item not in set(window)]
    return found == 1 and len(outside) == others and set(outside).isdisjoint(window)


def draw_others(n: int, window: tuple[int, ...], others: int, rng: random.Random) -> list[int]:
    banned = set(window)
    pool = [item for item in range(n) if item not in banned]
    if others > len(pool):
        raise Stop("EMBED", f"cannot draw {others} other records from {len(pool)}")
    picked = []
    for _ in range(others):
        slot = rng.randrange(len(pool))
        picked.append(pool.pop(slot))
    return picked


def embed_window(window: tuple[int, ...], n: int, rng: random.Random, others: int) -> dict:
    """Place the stock-order window as one contiguous block among `others` records."""
    picked = draw_others(n, window, others, rng)
    offset = rng.randrange(others + 1)
    context = tuple(picked[:offset]) + tuple(window) + tuple(picked[offset:])
    if not embedding_ok(context, window, others):
        raise Stop("EMBED", "window is not contiguous and in stock order")
    return {"context": context, "offset": offset, "window": tuple(window)}


def embedding_steps(pairs: list[dict], n: int, seed: int = SEED, n_contexts: int = N_CONTEXTS, others: int = EMBED_OTHERS):
    rng = random.Random(seed)
    for pair in pairs:
        window = window_indices(pair["i"], FULL_A, FULL_B, n)
        for k in range(n_contexts):
            placed = embed_window(window, n, rng, others)
            yield {
                "pair": pair,
                "k": k,
                "window": window,
                "context": placed["context"],
                "offset": placed["offset"],
            }


def run_embedding_sequence(steps, evaluate) -> dict:
    """Pull the next embedding only after the current one equals stock."""
    completed = []
    for step in steps:
        relation = evaluate(step)
        if not relation["equal"]:
            return {
                "counterexample": True,
                "step": step,
                "relation": relation,
                "completed": completed,
            }
        completed.append(relation)
    return {"counterexample": False, "step": None, "relation": None, "completed": completed}


def line_relation(observed: list[str], stock: list[str]) -> dict:
    for line in observed + stock:
        if len(line.split("\t")) != 12:
            raise Stop("M8", "line is not twelve fields")
    if not observed and not stock:
        return {"equal": True, "relation": "absent_both", "counterexample": False, "observed_lines": [], "stock_lines": []}
    if not observed or not stock:
        return {
            "equal": False,
            "relation": "present_versus_absent",
            "counterexample": True,
            "observed_lines": observed,
            "stock_lines": stock,
        }
    if observed != stock:
        return {
            "equal": False,
            "relation": "different_bytes",
            "counterexample": True,
            "observed_lines": observed,
            "stock_lines": stock,
        }
    return {
        "equal": True,
        "relation": "twelve_fields",
        "counterexample": False,
        "observed_lines": observed,
        "stock_lines": stock,
    }


def classify_replicates(first: bytes, second: bytes) -> dict:
    if first != second:
        return {
            "nondeterminism": True,
            "outranks_p_win": True,
            "retried": False,
            "compared_to_stock": False,
            "first": first,
            "second": second,
        }
    return {
        "nondeterminism": False,
        "outranks_p_win": False,
        "retried": False,
        "compared_to_stock": False,
        "body": first,
    }


def guarded_replicates(read_context, run_once) -> dict:
    """Run two searches on one context snapshot. A changed snapshot stops before the second."""
    snapshot = read_context()
    first = run_once(1)
    if read_context() != snapshot:
        raise Stop("REPLICATE", "context bytes changed before the second replicate")
    second = run_once(2)
    if read_context() != snapshot:
        raise Stop("REPLICATE", "context bytes changed during the replicates")
    verdict = classify_replicates(first, second)
    verdict["context"] = snapshot
    return verdict


def finish_replicate(verdict: dict, query: str, subject: str, stock_lines: list[str]) -> dict:
    """A replicate difference is returned before any stock comparison."""
    if verdict["nondeterminism"]:
        verdict["compared_to_stock"] = False
        return verdict
    relation = line_relation(lines_from_bytes(verdict["body"], query, subject), stock_lines)
    relation["nondeterminism"] = False
    relation["compared_to_stock"] = True
    relation["retried"] = False
    relation["outranks_p_win"] = False
    relation["context"] = verdict["context"]
    return relation


def run_cells(cells, invoke) -> dict:
    """A nondeterministic cell returns before invoke is called on the next cell."""
    completed = []
    for cell in cells:
        outcome = invoke(cell)
        if outcome.get("nondeterminism"):
            return {"nondeterminism": True, "cell": cell, "completed": completed, "outcome": outcome}
        completed.append(outcome)
    return {"nondeterminism": False, "cell": None, "completed": completed, "outcome": None}


def minimal_set(equals: dict[tuple[int, int], bool]) -> list[list[int]]:
    winners = [(a, b) for (a, b), ok in equals.items() if ok]
    minimal = []
    for a, b in winners:
        if any((a2, b2) != (a, b) and a2 <= a and b2 <= b for a2, b2 in winners):
            continue
        minimal.append([a, b])
    minimal.sort()
    return minimal


def failure_while_full(index: int, n: int, equals: dict[tuple[int, int], bool]) -> bool:
    """True when a grid point fails and W_16,32 is the untruncated 49-record window."""
    if not is_full_window(index, n):
        return False
    return any(not ok for ok in equals.values())


def pair_sort_key(pair: dict) -> tuple:
    return (pair["q"], pair["e"])


def w1_candidate_pairs(lines: list[str], excluded: set[str]) -> list[dict]:
    grouped: dict[tuple[str, str], list[str]] = {}
    for line in lines:
        fields = line.split("\t")
        if len(fields) != 12:
            raise Stop("M8", "stock line is not twelve fields")
        grouped.setdefault((fields[0], fields[1]), []).append(line)
    population = []
    for (query, subject), stock_lines in grouped.items():
        if subject in excluded or len(stock_lines) != 1:
            continue
        population.append({
            "workload": "W1",
            "q": query,
            "e": subject,
            "name": subject.rsplit("|", 1)[-1],
            "id": f"{query} {subject}",
            "stock_lines": stock_lines,
            "source": "w1_draw",
            "explain_named": False,
        })
    return population


def partial_fisher(population: list[dict], n: int, seed: int = SEED) -> dict:
    """Partial Fisher-Yates driven by random.Random(seed).randrange."""
    ordered = sorted(population, key=pair_sort_key)
    rng = random.Random(seed)
    if len(ordered) <= n:
        chosen = list(ordered)
        shortfall = n - len(ordered)
    else:
        pool = list(ordered)
        picked = []
        for _ in range(n):
            slot = rng.randrange(len(pool))
            picked.append(pool.pop(slot))
        chosen = sorted(picked, key=pair_sort_key)
        shortfall = 0
    return {
        "seed": seed,
        "generator": "random.Random(20261121).randrange partial Fisher-Yates",
        "population": len(ordered),
        "requested": n,
        "shortfall": shortfall,
        "pairs": chosen,
        "ids": [pair["id"] for pair in chosen],
    }


def require_full_draw(drawn: dict) -> None:
    if drawn["shortfall"] != 0 or len(drawn["pairs"]) != drawn["requested"]:
        raise Stop("PAIRS", f"draw shortfall {drawn['shortfall']}; refusing the search")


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


def pin_file(path: Path, algo: str, expected: str, label: str) -> None:
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    got = digest(path, algo)
    if got != expected:
        raise Stop("PIN", f"{label} {algo} {got}")


def m8_lines(path: Path) -> list[str]:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("M8", f"{path} has a line that is not twelve fields")
        lines.append(line)
    return lines


def stock_lines_for(lines: list[str], query: str, subject: str) -> list[str]:
    matched = [line for line in lines if line.split("\t")[0] == query and line.split("\t")[1] == subject]
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched


def lines_from_bytes(body: bytes, query: str, subject: str) -> list[str]:
    matched = []
    for line in body.decode("utf-8").splitlines():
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


def load_fast_update():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("halo_window_fast_update", FAST_UPDATE_PATH)
        if spec is None or spec.loader is None:
            raise Stop("FASTA", "engineering/fast_update.py is missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FAST = module
    return _FAST


def load_halo():
    return load_fast_update().halo


def read_fasta(path: Path):
    return load_fast_update().read_fasta_fast(path)


def write_indexed_fasta(records, indices: tuple[int, ...] | list[int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index in indices:
            _ident, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def write_indices(path: Path, indices: tuple[int, ...]) -> None:
    path.write_text("".join(f"{index}\n" for index in indices), encoding="utf-8")


def write_one_record(record, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ident, header, sequence = record
    path.write_text(f">{header}\n{sequence}\n", encoding="utf-8")


def safe_id(pair: dict) -> str:
    raw = f"{pair['workload']}_{pair['q']}_{pair['e']}"
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in raw)


def run_proc(argv: list[str], log_path: Path) -> None:
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_makedb(binary: Path, fasta: Path, database: Path, log_path: Path) -> None:
    run_proc(makedb_argv(binary, fasta, database), log_path)


def run_counted_blastp(budget: SearchBudget, binary: Path, database: Path, query: Path, out: Path,
                       tmp: Path, log_path: Path, build_db=None, read_context=None, snapshot: bytes | None = None) -> None:
    budget.take()
    if build_db is not None:
        build_db()
    if read_context is not None and read_context() != snapshot:
        raise Stop("REPLICATE", "context bytes changed before blastp")
    tmp.mkdir(parents=True, exist_ok=True)
    run_proc(blast_argv(binary, database, query, out, tmp), log_path)


def load_reference_records():
    pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
    records = read_fasta(REFERENCE)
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
        refuse_fresh(spec["path"])
        pin_file(spec["path"], "md5", spec["md5"], f"{workload} query")
        records = read_fasta(spec["path"])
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


def ensure_query(records, query_id: str, path: Path) -> None:
    matched = [record for record in records if record[0] == query_id]
    if len(matched) != 1:
        raise Stop("QUERY", f"{query_id} occurred {len(matched)} times")
    if path.is_file():
        return
    write_one_record(matched[0], path)


def attach_stock(pairs: list[dict], stocks: dict[str, list[str]]) -> list[dict]:
    attached = []
    for pair in pairs:
        row = dict(pair)
        row["stock_lines"] = stock_lines_for(stocks[pair["workload"]], pair["q"], pair["e"])
        attached.append(row)
    return attached


def attach_draw_indices(drawn: dict, id_to_index: dict[str, int]) -> list[dict]:
    attached = []
    for pair in drawn["pairs"]:
        if pair["e"] not in id_to_index:
            raise Stop("INDEX", f"{pair['e']} is not in the reference")
        row = dict(pair)
        row["i"] = id_to_index[pair["e"]]
        attached.append(row)
    return attached


def base_document(theta: list[str], plan: int) -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "mechanism_claimed": False,
        "predictions": {"p_win": P_WIN, "embedding": PRED_EMBED, "radius": PRED_RADIUS},
        "theta_nr": theta,
        "dbsize": DBSIZE,
        "threads": 2,
        "b": "2.0",
        "plan": plan,
        "cap": CAP,
        "embedding": [],
        "radius": [],
        "p_win_embedding_holds": None,
        "radius_16_32_holds": None,
        "outcome": "partial",
        "retried": False,
        "flag_changed": False,
    }


def public_embedding(step: dict, relation: dict) -> dict:
    window = step["window"]
    return {
        "id": step["pair"]["id"],
        "name": step["pair"]["name"],
        "workload": step["pair"]["workload"],
        "q": step["pair"]["q"],
        "e": step["pair"]["e"],
        "i": step["pair"]["i"],
        "k": step["k"],
        "window_start": window[0],
        "window_end": window[-1],
        "window_records": len(window),
        "offset": step["offset"],
        "context_records": len(step["context"]),
        "equal": relation["equal"],
        "relation": relation["relation"],
        "context_fasta": relation.get("fasta"),
        "context_sha256": relation.get("context_sha256"),
        "observed_lines": relation.get("observed_lines", []),
        "stock_lines": relation.get("stock_lines", []),
    }


def summarize_radius(pair: dict, cells: list[dict], n: int) -> dict:
    equals = {(cell["a"], cell["b"]): cell["equal"] for cell in cells}
    cell_full = next(cell for cell in cells if cell["a"] == FULL_A and cell["b"] == FULL_B)
    return {
        "id": pair["id"],
        "name": pair["name"],
        "workload": pair["workload"],
        "q": pair["q"],
        "e": pair["e"],
        "i": pair["i"],
        "cells": cells,
        "minimal_set": minimal_set(equals),
        "window_16_32_full": is_full_window(pair["i"], n),
        "failure_while_full_window": failure_while_full(pair["i"], n, equals),
        "failures": [[a, b] for (a, b), ok in sorted(equals.items()) if not ok],
        "equals_16_32": cell_full["equal"],
    }


def list_pairs_mode(out: Path) -> int:
    """Write the 40 ids and return. This function does not search."""
    require_prediction()
    out.mkdir(parents=True, exist_ok=True)
    try:
        load_target_pairs()
    except Disagreement as exc:
        (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        raise
    spec = WORKLOADS["W1"]
    pin_file(spec["stock"], "sha256", spec["stock_sha256"], "W1 stock")
    population = w1_candidate_pairs(m8_lines(spec["stock"]), TARGET_SUBJECTS)
    drawn = partial_fisher(population, PAIR_DRAW, SEED)
    payload = {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "searched": False,
        "seed": drawn["seed"],
        "generator": drawn["generator"],
        "workload": "W1",
        "excluded_subjects": sorted(TARGET_SUBJECTS),
        "population": drawn["population"],
        "requested": drawn["requested"],
        "shortfall": drawn["shortfall"],
        "ids": drawn["ids"],
        "pairs": [
            {"id": pair["id"], "q": pair["q"], "e": pair["e"], "workload": "W1", "stock_line": pair["stock_lines"][0]}
            for pair in drawn["pairs"]
        ],
    }
    write_json(out / "pairs.json", payload)
    print(f"list-pairs ids={len(drawn['ids'])} shortfall={drawn['shortfall']} searched=false")
    require_full_draw(drawn)
    return 0


def execute(out: Path, binary: Path, targets: list[dict], document: dict, budget: SearchBudget) -> None:
    if binary.resolve() != PINNED_BINARY:
        raise Stop("PIN", f"binary {binary.resolve()} is not {PINNED_BINARY}")
    pin_file(binary, "sha256", BINARY_SHA256, "binary")
    records = load_reference_records()
    if len(records) != REFERENCE_N:
        raise Stop("PIN", "reference n changed after the pin")
    queries = load_queries()
    stocks = load_stocks()
    targets = attach_stock(targets, stocks)
    for pair in targets:
        if records[pair["i"]][0] != pair["e"]:
            raise Stop("INDEX", f"index {pair['i']} is {records[pair['i']][0]}, not {pair['e']}")
        if queries[pair["workload"] + ":counts"].get(pair["q"]) != 1:
            raise Stop("QUERY", f"{pair['q']} is not one record of {pair['workload']}")
    id_to_index = {record[0]: index for index, record in enumerate(records)}
    drawn = partial_fisher(w1_candidate_pairs(stocks["W1"], TARGET_SUBJECTS), PAIR_DRAW, SEED)
    require_full_draw(drawn)
    extras = attach_draw_indices(drawn, id_to_index)
    if any(pair["e"] in TARGET_SUBJECTS for pair in extras):
        raise Stop("PAIRS", "draw included a target subject")
    for pair in extras:
        if records[pair["i"]][0] != pair["e"]:
            raise Stop("INDEX", f"drawn index {pair['i']} is not {pair['e']}")
        if queries["W1:counts"].get(pair["q"]) != 1:
            raise Stop("QUERY", f"{pair['q']} is not one record of W1")
    embed_pairs = targets + extras
    plan = planned_runs(len(embed_pairs), N_CONTEXTS, len(targets))
    if plan != CAP or len(targets) != N_TARGETS or len(extras) != PAIR_DRAW:
        raise Stop("BUDGET", f"planned single-query runs {plan} are not {CAP}")
    document["drawn_ids"] = [pair["id"] for pair in extras]
    document["targets"] = [
        {"id": pair["id"], "name": pair["name"], "workload": pair["workload"], "q": pair["q"], "e": pair["e"],
         "i": pair["i"], "source": pair["source"], "stock_lines": pair["stock_lines"]}
        for pair in targets
    ]
    write_json(out / "result.json", document)

    def evaluate(step: dict) -> dict:
        pair = step["pair"]
        slot = out / "embed" / safe_id(pair) / f"c{step['k']}"
        slot.mkdir(parents=True, exist_ok=True)
        fasta = slot / "context.faa"
        write_indexed_fasta(records, step["context"], fasta)
        write_indices(slot / "context.indices", step["context"])
        snapshot = fasta.read_bytes()
        query_path = out / "queries" / pair["workload"] / f"{pair['q']}.faa"
        ensure_query(queries[pair["workload"]], pair["q"], query_path)
        database = slot / "db"

        def read_context() -> bytes:
            return fasta.read_bytes()

        def build_db() -> None:
            run_makedb(binary, fasta, database, slot / "makedb.log")

        run_counted_blastp(
            budget, binary, database, query_path, slot / "out.m8", slot / "tmp", slot / "blastp.log",
            build_db=build_db, read_context=read_context, snapshot=snapshot,
        )
        if read_context() != snapshot:
            raise Stop("EMBED", "context bytes changed")
        relation = line_relation(lines_from_bytes((slot / "out.m8").read_bytes(), pair["q"], pair["e"]), pair["stock_lines"])
        relation["fasta"] = str(fasta)
        relation["context_sha256"] = sha256_bytes(snapshot)
        relation["m8"] = str(slot / "out.m8")
        document["embedding"].append(public_embedding(step, relation))
        document["phase"] = "embedding"
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
        return relation

    document["phase"] = "embedding"
    embedding = run_embedding_sequence(embedding_steps(embed_pairs, REFERENCE_N), evaluate)
    if embedding["counterexample"]:
        step = embedding["step"]
        relation = embedding["relation"]
        payload = {
            "outcome": "p_win_counterexample",
            "outranks_p_win": False,
            "repaired": False,
            "flag_changed": False,
            "further_embeddings": False,
            "retried": False,
            "id": step["pair"]["id"],
            "name": step["pair"]["name"],
            "k": step["k"],
            "relation": relation["relation"],
            "observed_lines": relation["observed_lines"],
            "stock_lines": relation["stock_lines"],
            "context_fasta": relation["fasta"],
            "context_sha256": relation["context_sha256"],
            "window": list(step["window"]),
            "context": list(step["context"]),
            "offset": step["offset"],
            "threads": 2,
            "dbsize": DBSIZE,
        }
        write_json(out / "COUNTEREXAMPLE.json", payload)
        document["outcome"] = "p_win_counterexample"
        document["p_win_embedding_holds"] = False
        document["repaired"] = False
        document["flag_changed"] = False
        document["further_embeddings"] = False
        document["counterexample"] = public_embedding(step, relation)
        write_json(out / "result.json", document)
        print(f"p_win_counterexample {step['pair']['id']} context {step['k']}")
        return

    if len(document["embedding"]) != N_EMBED_PAIRS * N_CONTEXTS:
        raise Stop("EMBED", "embedding count changed")
    document["p_win_embedding_holds"] = True
    document["phase"] = "radius"
    write_json(out / "result.json", document)

    for pair in targets:
        def invoke(cell, pair=pair):
            window = window_indices(pair["i"], cell[0], cell[1], REFERENCE_N)
            slot = out / "radius" / safe_id(pair) / f"a{cell[0]}_b{cell[1]}"
            slot.mkdir(parents=True, exist_ok=True)
            fasta = slot / "context.faa"
            write_indexed_fasta(records, window, fasta)
            write_indices(slot / "context.indices", window)
            snapshot = fasta.read_bytes()
            query_path = out / "queries" / pair["workload"] / f"{pair['q']}.faa"
            ensure_query(queries[pair["workload"]], pair["q"], query_path)
            database = slot / "db"

            def read_context() -> bytes:
                return fasta.read_bytes()

            def run_once(replicate: int) -> bytes:
                out_path = slot / f"out.{replicate}.m8"

                def build_db() -> None:
                    run_makedb(binary, fasta, database, slot / "makedb.log")

                run_counted_blastp(
                    budget, binary, database, query_path, out_path, slot / f"tmp{replicate}",
                    slot / f"blastp.{replicate}.log",
                    build_db=build_db if replicate == 1 else None,
                    read_context=read_context, snapshot=snapshot,
                )
                if not out_path.is_file():
                    raise Stop("M8", "blastp wrote no output")
                return out_path.read_bytes()

            if read_context() != snapshot:
                raise Stop("REPLICATE", "context bytes changed before the replicates")
            finished = finish_replicate(
                guarded_replicates(read_context, run_once), pair["q"], pair["e"], pair["stock_lines"],
            )
            if finished["nondeterminism"]:
                return {
                    "nondeterminism": True,
                    "outranks_p_win": True,
                    "compared_to_stock": False,
                    "retried": False,
                    "a": cell[0],
                    "b": cell[1],
                    "id": pair["id"],
                    "name": pair["name"],
                    "threads": 2,
                    "context_fasta": str(fasta),
                    "context_sha256": sha256_bytes(finished["context"]),
                    "replicate_sha256": [sha256_bytes(finished["first"]), sha256_bytes(finished["second"])],
                    "out": [str(slot / "out.1.m8"), str(slot / "out.2.m8")],
                }
            return {
                "nondeterminism": False,
                "a": cell[0],
                "b": cell[1],
                "equal": finished["equal"],
                "relation": finished["relation"],
                "counterexample": finished["counterexample"],
                "window_records": len(window),
                "window_start": window[0],
                "window_end": window[-1],
                "context_fasta": str(fasta),
                "context_sha256": sha256_bytes(finished["context"]),
                "observed_lines": finished["observed_lines"],
                "stock_lines": finished["stock_lines"],
                "retried": False,
                "threads": 2,
            }

        swept = run_cells(list(RADII), invoke)
        if swept["nondeterminism"]:
            outcome = swept["outcome"]
            document["radius_partial"] = {"id": pair["id"], "completed": swept["completed"]}
            write_json(out / "NONDETERMINISM.json", {
                "outcome": "nondeterminism",
                "under": "--threads 2",
                "outranks_p_win": True,
                "compared_to_stock": False,
                "retried": False,
                "later_cell_started": False,
                **outcome,
            })
            document["outcome"] = "nondeterminism"
            document["nondeterminism"] = outcome
            document["radius_16_32_holds"] = None
            document["diamond_runs"] = budget.used
            write_json(out / "result.json", document)
            print(f"nondeterminism {outcome['id']} a={outcome['a']} b={outcome['b']}")
            return
        summary = summarize_radius(pair, swept["completed"], REFERENCE_N)
        document["radius"].append(summary)
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)

    if budget.used != CAP:
        raise Stop("BUDGET", f"completed run count {budget.used} is not {CAP}")
    document["radius_16_32_holds"] = all(block["equals_16_32"] for block in document["radius"])
    document["outcome"] = "complete"
    document["diamond_runs"] = budget.used
    write_json(out / "result.json", document)
    print(
        f"complete embedding_holds=true radius_16_32_holds={document['radius_16_32_holds']} "
        f"runs={budget.used}"
    )


def run_experiment(out: Path, binary: Path) -> int:
    require_prediction()
    out.mkdir(parents=True, exist_ok=True)
    try:
        targets, _n_ref = load_target_pairs()
    except Disagreement as exc:
        (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        print(exc.reason, file=sys.stderr)
        return 2
    theta = load_theta()
    plan = planned_runs()
    budget = SearchBudget()
    try:
        budget.reserve(plan)
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    document = base_document(theta, plan)
    try:
        execute(out, binary, targets, document, budget)
    except DiamondFailure as exc:
        document["outcome"] = "execution_failure"
        document["diamond_exit"] = exc.code
        document["tail"] = exc.tail
        document["retried"] = False
        document["flag_changed"] = False
        write_json(out / "result.json", document)
        print(f"execution_failure diamond exit {exc.code}", file=sys.stderr)
        return 1
    except Stop as exc:
        document["outcome"] = exc.outcome
        document["reason"] = exc.reason
        write_json(out / "result.json", document)
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    except Exception as exc:
        document["outcome"] = "DRIVER_ERROR"
        document["reason"] = f"{type(exc).__name__}: {exc}"
        write_json(out / "result.json", document)
        print(document["reason"], file=sys.stderr)
        return 1
    return 0


def self_check() -> int:
    """Local checks. No DIAMOND process and no reference FASTA."""
    try:
        require_prediction()
        for sentence in REQUIRED_PREDICTIONS:
            kept = "\n".join(item for item in REQUIRED_PREDICTIONS if item != sentence)
            try:
                require_prediction_text(kept)
            except Stop as exc:
                if exc.outcome != "PREDICTION":
                    raise
            else:
                raise Stop("PREDICTION", "a file missing a required prediction was accepted")
        theta = load_theta()
        if theta != THETA_NR or theta[theta.index("--threads") + 1] != "2":
            raise Stop("THETA", "theta drifted")
        argv = blast_argv(Path("diamond"), Path("one-record"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        if argv[argv.index("--dbsize") + 1] != str(DBSIZE):
            raise Stop("THETA", "blastp dropped --dbsize")
        if argv[argv.index("--threads") + 1] != "2" or argv[argv.index("-b") + 1] != "2.0":
            raise Stop("THETA", "blastp dropped --threads 2 or -b 2.0")
        made = makedb_argv(Path("diamond"), Path("context.faa"), Path("db"))
        if made[made.index("--threads") + 1] != "2" or "-b" in made or "--dbsize" in made:
            raise Stop("THETA", "makedb argv is wrong")
        try:
            blast_argv(
                Path("diamond"),
                Path("/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_protein.faa.gz"),
                Path("q.faa"), Path("out.m8"), Path("tmp"),
            )
            raise Stop("FRESH", "a fresh proteome database was accepted")
        except Stop as exc:
            if exc.outcome != "FRESH":
                raise
        for spec in WORKLOADS.values():
            refuse_fresh(spec["path"])
            refuse_fresh(REFERENCE)

        if list(inspect.signature(window_indices).parameters) != ["index", "a", "b", "n"]:
            raise Stop("WINDOW", "window coordinates include a sequence length")
        if calls_in(window_indices) & {"halo", "load_halo"} or calls_in(embed_window) & {"halo", "load_halo"}:
            raise Stop("WINDOW", "record window calls the letter halo")
        if calls_in(execute) & {"halo", "load_halo"}:
            raise Stop("WINDOW", "the search calls the letter halo")
        small = window_indices(10, 2, 1, 100)
        if small != (8, 9, 10, 11) or len(small) != 4:
            raise Stop("WINDOW", f"a 2/1 window is {small}")
        at_start = window_indices(0, FULL_A, FULL_B, REFERENCE_N)
        at_end = window_indices(REFERENCE_N - 1, FULL_A, FULL_B, REFERENCE_N)
        if at_start != tuple(range(0, FULL_B + 1)) or at_start[0] != 0 or -1 in at_start:
            raise Stop("WINDOW", "W_16,32 at index 0 was not truncated to the start of E")
        if at_end != tuple(range(REFERENCE_N - 1 - FULL_A, REFERENCE_N)) or at_end[-1] != REFERENCE_N - 1:
            raise Stop("WINDOW", "W_16,32 at index n-1 was not truncated to the end of E")
        if REFERENCE_N in at_end:
            raise Stop("WINDOW", "the end window stepped past n-1")
        interior = window_indices(1000, FULL_A, FULL_B, REFERENCE_N)
        if interior != tuple(range(1000 - FULL_A, 1000 + FULL_B + 1)) or len(interior) != 49:
            raise Stop("WINDOW", "an interior window is not 49 records")
        letter = load_halo()([(str(i), str(i), "M" * 500) for i in range(80)], {40}, 16, 32)
        record = set(window_indices(40, FULL_A, FULL_B, 80))
        if letter == record or letter == record - {40} or len(record) != 49 or 40 in letter:
            raise Stop("WINDOW", "the record window matched the letter halo")

        window = window_indices(20, FULL_A, FULL_B, 120)
        rng = random.Random(SEED)
        contexts = []
        outsides = []
        for _ in range(N_CONTEXTS):
            placed = embed_window(window, 120, rng, 30)
            context = placed["context"]
            if not embedding_ok(context, window, 30):
                raise Stop("EMBED", "embedding did not keep the window contiguous and in order")
            start = context.index(window[0])
            if context[start:start + len(window)] != window:
                raise Stop("EMBED", "window order changed inside the context")
            outside = tuple(item for item in context if item not in set(window))
            if outside == tuple(sorted(outside)):
                raise Stop("EMBED", "records outside the window were rewritten into index order")
            contexts.append(context)
            outsides.append(outside)
        if len(set(contexts)) != N_CONTEXTS:
            raise Stop("EMBED", "the five contexts were the same draw")
        if embed_window(window, 120, random.Random(SEED), 30)["context"] != contexts[0]:
            raise Stop("EMBED", "the embedding seed was not stable")
        edge_window = window_indices(0, FULL_A, FULL_B, 80)
        edge_context = embed_window(edge_window, 80, random.Random(SEED), 5)["context"]
        edge_at = edge_context.index(edge_window[0])
        if edge_context[edge_at:edge_at + len(edge_window)] != edge_window or edge_window[0] != 0:
            raise Stop("EMBED", "a truncated window at 0 was split")
        end_window = window_indices(79, FULL_A, FULL_B, 80)
        end_context = embed_window(end_window, 80, random.Random(SEED), 5)["context"]
        end_at = end_context.index(end_window[0])
        if end_context[end_at:end_at + len(end_window)] != end_window or end_window[-1] != 79:
            raise Stop("EMBED", "a truncated window at n-1 was split")

        pulls = {"n": 0}

        def fail_second(step):
            pulls["n"] += 1
            if pulls["n"] == 2:
                return {"equal": False, "relation": "different_bytes"}
            return {"equal": True, "relation": "twelve_fields"}

        synthetic_pairs = [{"i": 20, "id": "s", "name": "s"}]
        stopped = run_embedding_sequence(
            embedding_steps(synthetic_pairs, 120, SEED, N_CONTEXTS, 4), fail_second,
        )
        if not stopped["counterexample"] or pulls["n"] != 2:
            raise Stop("EMBED", "a counterexample started another embedding")

        state = {"blob": b"CTX", "n": 0}

        def read_changed() -> bytes:
            return state["blob"]

        def change_once(_replicate: int) -> bytes:
            state["n"] += 1
            state["blob"] = b"CHANGED"
            return b"out"

        try:
            guarded_replicates(read_changed, change_once)
            raise Stop("REPLICATE", "a changed context started the second replicate")
        except Stop as exc:
            if exc.outcome != "REPLICATE" or state["n"] != 1:
                raise
        calls = []

        def invoke(cell):
            calls.append(cell)
            if cell == "b":
                return {"nondeterminism": True, "compared_to_stock": False, "cell": cell}
            return {"nondeterminism": False, "cell": cell, "equal": True}

        swept = run_cells(["a", "b", "c"], invoke)
        if not swept["nondeterminism"] or swept["cell"] != "b" or calls != ["a", "b"]:
            raise Stop("REPLICATE", "a replicate difference continued to the next cell")
        scored = finish_replicate(
            classify_replicates(b"one", b"two"), "q", "e", ["stock"],
        )
        if scored["compared_to_stock"] or "relation" in scored or scored["retried"]:
            raise Stop("REPLICATE", "nondeterminism was scored against stock")
        stable = {"blob": b"CTX", "n": 0}

        def read_stable() -> bytes:
            return stable["blob"]

        def differ(replicate: int) -> bytes:
            stable["n"] += 1
            return b"a" if replicate == 1 else b"b"

        differed = guarded_replicates(read_stable, differ)
        if not differed["nondeterminism"] or stable["n"] != 2 or differed["retried"]:
            raise Stop("REPLICATE", "a byte difference was retried")

        absent = line_relation([], [])
        if not absent["equal"] or absent["relation"] != "absent_both":
            raise Stop("LINE", "absence on both sides was not equality")
        fields = "\t".join(["q", "e", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])
        other = "\t".join(["q", "e", "1", "2", "3", "4", "5", "6", "7", "8", "9", "11"])
        if line_relation([], [fields])["relation"] != "present_versus_absent":
            raise Stop("LINE", "a present-versus-absent difference was accepted")
        if line_relation([other], [fields])["relation"] != "different_bytes":
            raise Stop("LINE", "different bytes were accepted as the stock line")
        matched = line_relation([fields], [fields])
        if not matched["equal"] or matched["relation"] != "twelve_fields":
            raise Stop("LINE", "matching twelve fields were rejected")

        only_origin = {(0, 0): True, (2, 0): True, (0, 4): True, (2, 4): True}
        if minimal_set(only_origin) != [[0, 0]]:
            raise Stop("RADIUS", "a smaller grid point left a larger point in the minimal set")
        pareto = {(0, 0): False, (1, 0): False, (0, 1): False, (0, 2): False, (2, 0): True, (0, 4): True, (2, 4): True}
        if minimal_set(pareto) != [[0, 4], [2, 0]]:
            raise Stop("RADIUS", f"minimal set was {minimal_set(pareto)}")
        if failure_while_full(1000, REFERENCE_N, {(0, 0): False, (16, 32): True}) is not True:
            raise Stop("RADIUS", "a grid failure inside the full window was missed")
        if failure_while_full(0, REFERENCE_N, {(0, 0): False}):
            raise Stop("RADIUS", "a truncated window was recorded as the full window")
        if failure_while_full(1000, REFERENCE_N, {(0, 0): True, (16, 32): True}):
            raise Stop("RADIUS", "an equal grid was recorded as a failure")

        pairs, n_ref = load_target_pairs()
        if n_ref != REFERENCE_N or len(pairs) != N_TARGETS:
            raise Stop("PAIRS", "registered pair count changed")
        named = [pair for pair in pairs if pair["explain_named"]]
        cuts_only = [pair for pair in pairs if not pair["explain_named"]]
        if [pair["name"] for pair in named] != list(EXPLAIN_NAMED):
            raise Stop("PAIRS", "EXPLAIN.md names changed")
        if {pair["name"] for pair in cuts_only} != set(CUTS_ONLY):
            raise Stop("PAIRS", "a cuts-only index was taken from EXPLAIN.md")
        for pair in pairs:
            if not is_full_window(pair["i"], n_ref):
                raise Stop("WINDOW", f"{pair['name']} W_16,32 is truncated")
        try:
            require_index_agreement("synthetic", 2, [1])
            raise Stop("PAIRS", "a disagreement selected an index")
        except Disagreement:
            pass
        if require_index_agreement("synthetic", 5, []) != 5:
            raise Stop("PAIRS", "an unstated EXPLAIN index replaced cuts.json")

        def twelve(query: str, subject: str, mark: str = "1") -> str:
            return "\t".join([query, subject, mark, "10", "0", "0", "1", "10", "1", "10", "1e-5", "40"])

        target = REGISTERED[0]["e"]
        synthetic_lines = [
            twelve("q1", "sp|A|KEEP1"),
            twelve("q1", "sp|A|KEEP1", "2"),
            twelve("q2", target),
            twelve("q3", "sp|B|KEEP2"),
            twelve("q4", "sp|C|KEEP3"),
        ]
        population = w1_candidate_pairs(synthetic_lines, TARGET_SUBJECTS)
        ids = {pair["id"] for pair in population}
        if f"q2 {target}" in ids or "q1 sp|A|KEEP1" in ids:
            raise Stop("PAIRS", "the draw kept a target subject or a multi-line pair")
        if "q3 sp|B|KEEP2" not in ids or "q4 sp|C|KEEP3" not in ids:
            raise Stop("PAIRS", "a single-line W1 pair was dropped")
        pool = [
            {"q": f"q{i:02d}", "e": f"sp|X|S{i:02d}", "id": f"q{i:02d} sp|X|S{i:02d}", "stock_lines": ["x"]}
            for i in range(50)
        ]
        drawn = partial_fisher(pool, PAIR_DRAW, SEED)
        again = partial_fisher(pool, PAIR_DRAW, SEED)
        if drawn["shortfall"] != 0 or drawn["ids"] != again["ids"] or len(drawn["ids"]) != PAIR_DRAW:
            raise Stop("PAIRS", "the 40-id draw was not stable")
        short = partial_fisher(pool[:5], PAIR_DRAW, SEED)
        if short["shortfall"] != 35:
            raise Stop("PAIRS", "shortfall was not recorded")
        try:
            require_full_draw(short)
            raise Stop("PAIRS", "a short draw was accepted for search")
        except Stop as exc:
            if exc.outcome != "PAIRS":
                raise

        if planned_runs() != CAP or planned_runs() != 255 + 2 * 11 * 42 or len(RADII) != 42:
            raise Stop("BUDGET", f"plan {planned_runs()} is not 1179")
        SearchBudget().reserve(planned_runs())
        try:
            SearchBudget().reserve(1180)
            raise Stop("BUDGET", "1180 runs were accepted")
        except Stop as exc:
            if exc.outcome != "BUDGET" or "1180" not in exc.reason:
                raise
        counter = SearchBudget()
        for _ in range(CAP):
            counter.take()
        try:
            counter.take()
            raise Stop("BUDGET", "single-query run 1180 was accepted")
        except Stop as exc:
            if exc.outcome != "BUDGET" or "1180" not in exc.reason:
                raise

        banned = calls_in(list_pairs_mode) | calls_in(partial_fisher) | calls_in(w1_candidate_pairs)
        if banned & {"run_counted_blastp", "run_makedb", "run_proc", "Popen", "run", "execute", "run_experiment"}:
            raise Stop("PAIRS", "--list-pairs calls DIAMOND")
        print(f"self-check ok plan={planned_runs()} embeddings=255 radius_cells=462 replicates=924")
        return 0
    except (Stop, Disagreement) as exc:
        print(f"self-check failed: {exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"self-check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    try:
        require_prediction()
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    if len(argv) == 3 and argv[1] == "--list-pairs":
        try:
            return list_pairs_mode(Path(argv[2]))
        except (Stop, Disagreement) as exc:
            print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
            return 2
    if len(argv) == 3:
        return run_experiment(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/window/driver.py --self-check | "
        "--list-pairs OUT | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
