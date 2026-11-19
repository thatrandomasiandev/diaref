#!/usr/bin/env python3
"""Letter-window diagnostic on development data.

W_bar is halo's outside indices plus the seed, in stream order. The radii
are letters passed to engineering/fast_update.py halo. Not O1, not S3, and
not a speed claim.

Usage:
  python3 -I carc/window2/driver.py --self-check
  python3 -I carc/window2/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import inspect
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
PROTOCOL_PATH = HERE / "PROTOCOL.md"
SBATCH_PATH = HERE / "window2.sbatch"
WINDOW_DRIVER_PATH = ROOT / "carc" / "window" / "driver.py"
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"
MP_PROTOCOL_PATH = ROOT / "carc" / "mp" / "PROTOCOL.md"

LABEL = "exploratory"
SELF_CHECK_ENV = "HALO_WINDOW2_SELF_CHECK"
SEED = 20261121
EMBED_OTHERS = 200
N_TARGETS = 11
PAIR_DRAW = 40
N_PAIRS = N_TARGETS + PAIR_DRAW
N_CONTEXTS = 5
REPLICATES = 2
PHASE_A_RUNS = 2
PHASE_B_RUNS = N_PAIRS * N_CONTEXTS * REPLICATES
N_CELLS = 25
PHASE_C_RUNS = N_CELLS * N_TARGETS * REPLICATES
PLAN = PHASE_A_RUNS + PHASE_B_RUNS + PHASE_C_RUNS
CAP = 1062
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
CH10_INDEX = 64097
QUERY = "WP_001026276.1"
SUBJECT = "sp|A9BCC5|CH10_PROM4"
PREDICTED_EVALUE = "4.32e-15"
PREDICTED_BITSCORE = "67.8"
FULL_BEFORE = 16
FULL_AFTER = 32

RADII = ((0, 0), (1, 1), (4, 8), (8, 16), (16, 32))
CELLS = tuple((reference, query) for reference in RADII for query in RADII)

P_WIN2 = (
    "P_win2: if W_bar_E(e) appears contiguously in reference context C "
    "and W_bar_Q(q) appears contiguously in query context Q', "
    "then line_q,e of Out_theta_nr(Q', C; L) equals the stock line."
)
PRED_A = (
    "Prediction: the stock line returns (4.32e-15, bitscore 67.8, "
    "query WP_001026276.1, subject sp|A9BCC5|CH10_PROM4)."
)
PRED_B = "Prediction: P_win2 holds in all 510."
REQUIRED_PREDICTIONS = (P_WIN2, PRED_A, PRED_B)

SAVED_CONTEXT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/window-14385119/embed/"
    "TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa"
)
SAVED_CONTEXT_SHA256 = "d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee"
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
PINNED_BINARY = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
FRESH_MARK = "workloads-20261120"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"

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

_FAST = None
_WINDOW = None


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
        if planned != self.cap:
            raise Stop("BUDGET", f"planned single-query runs {planned} are not {self.cap}")

    def take(self) -> None:
        if self.used + 1 > self.cap:
            raise Stop("BUDGET", f"refusing single-query run {self.used + 1}; cap is {self.cap}")
        self.used += 1


def planned_runs() -> int:
    return PHASE_A_RUNS + PHASE_B_RUNS + PHASE_C_RUNS


def expect(condition: bool, reason: str) -> None:
    if not condition:
        raise Stop("CHECK", reason)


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
        raise Stop("PREDICTION", "PREDICTION.md is missing a prediction sentence")


def require_prediction(path: Path = PREDICTION_PATH) -> None:
    if not path.is_file():
        raise Stop("PREDICTION", "PREDICTION.md is missing")
    require_prediction_text(path.read_text(encoding="utf-8"))


def load_mp_theta(path: Path = MP_PROTOCOL_PATH) -> list[str]:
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
    if loaded[loaded.index("--threads") + 1] != "2":
        raise Stop("THETA", "THETA_NR dropped --threads 2")
    if loaded[loaded.index("-k") + 1] != "0" or loaded[loaded.index("-b") + 1] != "2.0":
        raise Stop("THETA", "THETA_NR dropped -k 0 or -b 2.0")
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
    if argv[argv.index("-k") + 1] != "0" or argv[argv.index("-b") + 1] != "2.0":
        raise Stop("THETA", "blastp dropped -k 0 or -b 2.0")
    if argv[-2] != "--dbsize" and "--no-ranking" not in argv:
        raise Stop("THETA", "blastp dropped --no-ranking")
    if argv[1] != "blastp":
        raise Stop("THETA", "command is not blastp")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(fasta)
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "-b" in argv or "--dbsize" in argv or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "makedb argv changed --threads 2")
    return argv


def assert_search_allowed(action: str) -> None:
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("FASTA", f"self-check reached {action}")


def require_sha256(payload: bytes, expected: str, label: str) -> None:
    got = sha256_bytes(payload)
    if got != expected:
        raise Stop("PIN", f"{label} sha256 {got}")


def require_saved_context() -> bytes:
    assert_search_allowed("saved context")
    if not SAVED_CONTEXT.is_file():
        raise Stop("PIN", f"saved context missing: {SAVED_CONTEXT}")
    payload = SAVED_CONTEXT.read_bytes()
    require_sha256(payload, SAVED_CONTEXT_SHA256, "saved context")
    return payload


def load_fast_update():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("halo_window2_fast_update", FAST_UPDATE_PATH)
        if spec is None or spec.loader is None:
            raise Stop("HALO", "engineering/fast_update.py is missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FAST = module
    return _FAST


def load_halo():
    function = load_fast_update().halo
    filename = str(function.__code__.co_filename)
    if not filename.endswith("fast_update.py"):
        raise Stop("HALO", "halo is not engineering/fast_update.py halo")
    lines, start = inspect.getsourcelines(function)
    if start != 75 or start + len(lines) - 1 != 84:
        raise Stop("HALO", f"halo occupies lines {start}-{start + len(lines) - 1}")
    return function


def load_window():
    global _WINDOW
    if _WINDOW is None:
        spec = importlib.util.spec_from_file_location("halo_window_registered", WINDOW_DRIVER_PATH)
        if spec is None or spec.loader is None:
            raise Stop("PAIRS", "carc/window/driver.py is missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _WINDOW = module
    return _WINDOW


def translate_window(module, exc: Exception):
    if isinstance(exc, module.Disagreement):
        raise Disagreement(exc.reason) from exc
    if isinstance(exc, module.Stop):
        raise Stop(exc.outcome, exc.reason) from exc
    raise exc


def load_pairs() -> tuple[list[dict], int]:
    module = load_window()
    try:
        pairs, n_ref = module.load_target_pairs()
    except (module.Disagreement, module.Stop) as exc:
        translate_window(module, exc)
        raise
    if n_ref != REFERENCE_N or len(pairs) != N_TARGETS:
        raise Stop("PAIRS", "registered pair count changed")
    if [pair["name"] for pair in pairs] != [row["name"] for row in module.REGISTERED]:
        raise Stop("PAIRS", "pair order left the registered order")
    first = pairs[0]
    if first["name"] != "CH10_PROM4" or first["q"] != QUERY or first["e"] != SUBJECT or first["workload"] != "TE":
        raise Stop("PAIRS", "phase (a) is not CH10_PROM4")
    if first["i"] != CH10_INDEX:
        raise Disagreement(
            f"CH10_PROM4 index is {first['i']}; the saved context and EXPLAIN.md use {CH10_INDEX}. "
            "Neither index is selected."
        )
    return pairs, n_ref


def w_bar(entries, index: int, before: int, after: int) -> tuple[int, ...]:
    """Letter window. before and after are passed to halo."""
    if type(index) is not int or type(before) is not int or type(after) is not int:
        raise Stop("WINDOW", "letter radii are not ints")
    if (before, after) not in RADII:
        raise Stop("WINDOW", f"({before}, {after}) is not a letter radius of this experiment")
    n = len(entries)
    if n <= 0 or not 0 <= index < n:
        raise Stop("WINDOW", f"index {index} is outside the file")
    outside = load_halo()(entries, {index}, before, after)
    if not isinstance(outside, set) or index in outside:
        raise Stop("WINDOW", "halo returned the seed")
    if any(type(item) is not int or not 0 <= item < n for item in outside):
        raise Stop("WINDOW", "halo returned an index outside the file")
    ordered = tuple(sorted(outside | {index}))
    if ordered != tuple(range(ordered[0], ordered[-1] + 1)) or index not in ordered:
        raise Stop("WINDOW", "W_bar left stream order")
    return ordered


def embed_block(window: tuple[int, ...], n: int, rng: random.Random, others: int = EMBED_OTHERS) -> dict:
    module = load_window()
    try:
        return module.embed_window(tuple(window), n, rng, others)
    except (module.Disagreement, module.Stop) as exc:
        translate_window(module, exc)
        raise


def place_phase_a(window: tuple[int, ...], n: int, others: int = EMBED_OTHERS) -> dict:
    rng = random.Random(SEED)
    return embed_block(tuple(window), n, rng, others)


def iter_phase_b(prepared: list[dict], n_reference: int, n_contexts: int = N_CONTEXTS, others: int = EMBED_OTHERS):
    rng = random.Random(SEED)
    for item in prepared:
        for k in range(n_contexts):
            reference = embed_block(item["reference_window"], n_reference, rng, others)
            query = embed_block(item["query_window"], item["n_query"], rng, others)
            yield {
                "pair": item["pair"],
                "k": k,
                "reference": reference,
                "query": query,
                "q_index": item["q_index"],
            }


def phase_c_windows(reference, index_e: int, query_records, index_q: int, cell) -> tuple[tuple[int, ...], tuple[int, ...]]:
    (before_e, after_e), (before_q, after_q) = cell
    return (
        w_bar(reference, index_e, before_e, after_e),
        w_bar(query_records, index_q, before_q, after_q),
    )


def appears_once(context: tuple[int, ...], window: tuple[int, ...]) -> bool:
    window = tuple(window)
    context = tuple(context)
    width = len(window)
    if width == 0 or len(context) < width:
        return False
    found = 0
    for start in range(len(context) - width + 1):
        if context[start:start + width] == window:
            found += 1
    return found == 1


def windows_matched(step: dict) -> bool:
    reference = step["reference"]
    query = step["query"]
    return appears_once(reference["context"], reference["window"]) and appears_once(query["context"], query["window"])


def cell_le(left, right) -> bool:
    (before_e, after_e), (before_q, after_q) = left
    (before_e2, after_e2), (before_q2, after_q2) = right
    return before_e <= before_e2 and after_e <= after_e2 and before_q <= before_q2 and after_q <= after_q2


def minimal_windows(equals: dict) -> list[dict]:
    winners = [cell for cell, ok in equals.items() if ok]
    minimal = []
    for cell in winners:
        if any(other != cell and cell_le(other, cell) for other in winners):
            continue
        minimal.append(cell)
    minimal.sort(key=lambda cell: (RADII.index(cell[0]), RADII.index(cell[1])))
    return [
        {"reference": [cell[0][0], cell[0][1]], "query": [cell[1][0], cell[1][1]]}
        for cell in minimal
    ]


def smallest_windows(completed: list[dict]) -> list[dict]:
    if len(completed) != N_CELLS:
        raise Stop("RADIUS", "smallest window requested before the 25 cells finished")
    equals = {((item["a_E"], item["b_E"]), (item["a_Q"], item["b_Q"])): item["equal"] for item in completed}
    return minimal_windows(equals)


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


def is_predicted_stock_line(line: str) -> bool:
    fields = line.split("\t")
    return (
        len(fields) == 12
        and fields[0] == QUERY
        and fields[1] == SUBJECT
        and fields[10] == PREDICTED_EVALUE
        and fields[11] == PREDICTED_BITSCORE
    )


def classify_replicates(first: bytes, second: bytes) -> dict:
    if first != second:
        return {
            "nondeterminism": True,
            "compared_to_stock": False,
            "retried": False,
            "first": first,
            "second": second,
        }
    return {
        "nondeterminism": False,
        "compared_to_stock": False,
        "retried": False,
        "body": first,
    }


def guarded_replicates(read_context, run_once) -> dict:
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


def decide_phase_a(verdict: dict, relation: dict | None) -> dict:
    if verdict["nondeterminism"]:
        if relation is not None:
            raise Stop("REPLICATE", "nondeterminism was scored against stock")
        return {"continue_b": False, "prediction_holds": None, "compared_to_stock": False}
    if relation is None:
        raise Stop("REPLICATE", "a stable replicate was not scored")
    holds = bool(relation["equal"] and relation["relation"] == "twelve_fields")
    return {"continue_b": True, "prediction_holds": holds, "compared_to_stock": True}


def run_phase_b(steps, evaluate) -> dict:
    completed = []
    for step in steps:
        if not windows_matched(step):
            return {
                "stop": "embed",
                "step": step,
                "completed": completed,
                "outcome": {"both_matched": False, "searched": False, "nondeterminism": False},
                "start_c": False,
            }
        outcome = evaluate(step)
        if outcome.get("nondeterminism"):
            return {"stop": "nondeterminism", "step": step, "completed": completed, "outcome": outcome, "start_c": False}
        if not outcome.get("both_matched"):
            return {"stop": "embed", "step": step, "completed": completed, "outcome": outcome, "start_c": False}
        if not outcome.get("equal"):
            return {
                "stop": "counterexample",
                "step": step,
                "completed": completed,
                "outcome": outcome,
                "start_c": False,
            }
        completed.append(outcome)
    return {"stop": None, "step": None, "completed": completed, "outcome": None, "start_c": True}


def run_phase_c(cells, invoke) -> dict:
    completed = []
    for cell in cells:
        outcome = invoke(cell)
        if outcome.get("nondeterminism"):
            return {"nondeterminism": True, "cell": cell, "completed": completed, "outcome": outcome}
        completed.append(outcome)
    return {"nondeterminism": False, "cell": None, "completed": completed, "outcome": None}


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


def read_fasta(path: Path):
    assert_search_allowed(f"FASTA {path}")
    return load_fast_update().read_fasta_fast(path)


def write_indexed_fasta(records, indices, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index in indices:
            _ident, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def write_indices(path: Path, indices) -> None:
    path.write_text("".join(f"{index}\n" for index in indices), encoding="utf-8")


def written_matches(path: Path, records, indices) -> bool:
    parsed = read_fasta(path)
    if len(parsed) != len(tuple(indices)):
        return False
    for got, index in zip(parsed, indices):
        if got != records[index]:
            return False
    return True


def safe_id(pair: dict) -> str:
    raw = f"{pair['workload']}_{pair['q']}_{pair['e']}"
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in raw)


def record_index(records, ident: str) -> int:
    found = [index for index, record in enumerate(records) if record[0] == ident]
    if len(found) != 1:
        raise Stop("QUERY", f"{ident} occurred {len(found)} times")
    return found[0]


def prepare_tmpdir(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    if not tmp.is_dir():
        raise Stop("TMP", "--tmpdir was not created before blastp")


def run_proc(argv: list[str], log_path: Path) -> None:
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("DIAMOND", "self-check started a process")
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_makedb(binary: Path, fasta: Path, database: Path, log_path: Path) -> None:
    run_proc(makedb_argv(binary, fasta, database), log_path)


def run_counted_blastp(budget: SearchBudget, binary: Path, database: Path, query: Path, out: Path,
                       tmp: Path, log_path: Path, build_db=None) -> None:
    if build_db is not None:
        build_db()
    prepare_tmpdir(tmp)
    budget.take()
    run_proc(blast_argv(binary, database, query, out, tmp), log_path)


def load_reference_records():
    assert_search_allowed("reference FASTA")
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
    assert_search_allowed("query FASTA")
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


def draw_w1_pairs(stock_lines: list[str]) -> dict:
    module = load_window()
    population = module.w1_candidate_pairs(stock_lines, module.TARGET_SUBJECTS)
    try:
        drawn = module.partial_fisher(population, PAIR_DRAW, SEED)
        module.require_full_draw(drawn)
    except (module.Disagreement, module.Stop) as exc:
        translate_window(module, exc)
        raise
    return drawn


def attach_draw(drawn: dict, id_to_index: dict[str, int]) -> list[dict]:
    module = load_window()
    attached = []
    for pair in drawn["pairs"]:
        if pair["e"] in module.TARGET_SUBJECTS:
            raise Stop("PAIRS", "draw included a target subject")
        if pair["e"] not in id_to_index:
            raise Stop("INDEX", f"{pair['e']} is not in the reference")
        row = dict(pair)
        row["i"] = id_to_index[pair["e"]]
        if type(row["i"]) is not int:
            raise Stop("INDEX", f"{pair['e']} index is not an int")
        attached.append(row)
    return attached


def attach_stock(pairs: list[dict], stocks: dict[str, list[str]]) -> list[dict]:
    attached = []
    for pair in pairs:
        row = dict(pair)
        row["stock_lines"] = stock_lines_for(stocks[pair["workload"]], pair["q"], pair["e"])
        attached.append(row)
    return attached


def require_predicted_stock(line: str) -> None:
    if not is_predicted_stock_line(line):
        raise Stop(
            "STOCK",
            "CH10_PROM4 stock line is not evalue 4.32e-15, bitscore 67.8, "
            "query WP_001026276.1, subject sp|A9BCC5|CH10_PROM4",
        )


def prepare_letter_windows(pairs: list[dict], reference, queries: dict) -> list[dict]:
    prepared = []
    for pair in pairs:
        query_records = queries[pair["workload"]]
        q_index = record_index(query_records, pair["q"])
        prepared.append({
            "pair": pair,
            "reference_window": w_bar(reference, pair["i"], FULL_BEFORE, FULL_AFTER),
            "query_window": w_bar(query_records, q_index, FULL_BEFORE, FULL_AFTER),
            "n_query": len(query_records),
            "q_index": q_index,
        })
    return prepared


def base_document(theta: list[str]) -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "mechanism_claimed": False,
        "predictions": {"p_win2": P_WIN2, "phase_a": PRED_A, "phase_b": PRED_B},
        "theta_nr": theta,
        "dbsize": DBSIZE,
        "threads": 2,
        "b": "2.0",
        "k": "0",
        "plan": PLAN,
        "cap": CAP,
        "embed_others": EMBED_OTHERS,
        "letter_radii": [list(pair) for pair in RADII],
        "phase_a": None,
        "phase_b": [],
        "phase_c": [],
        "p_win2_holds": None,
        "outcome": "partial",
        "retried": False,
        "repaired": False,
        "flag_changed": False,
    }


def run_replicates(budget: SearchBudget, binary: Path, database: Path, query: Path, slot: Path,
                   reference_fasta: Path, read_snapshot) -> dict:
    baseline = read_snapshot()

    def run_once(replicate: int) -> bytes:
        if read_snapshot() != baseline:
            raise Stop("REPLICATE", "context bytes changed before blastp")
        out_path = slot / f"out.{replicate}.m8"
        tmp = slot / f"tmp{replicate}"

        def build_db() -> None:
            run_makedb(binary, reference_fasta, database, slot / "makedb.log")

        run_counted_blastp(
            budget, binary, database, query, out_path, tmp, slot / f"blastp.{replicate}.log",
            build_db=build_db if replicate == 1 else None,
        )
        if read_snapshot() != baseline:
            raise Stop("REPLICATE", "context bytes changed during blastp")
        if not out_path.is_file():
            raise Stop("M8", "blastp wrote no output")
        return out_path.read_bytes()

    return guarded_replicates(read_snapshot, run_once)


def public_pair(pair: dict) -> dict:
    return {
        "id": pair["id"],
        "name": pair["name"],
        "workload": pair["workload"],
        "q": pair["q"],
        "e": pair["e"],
        "i": pair["i"],
    }


def nondeterminism_payload(phase: str, verdict: dict, slot: Path, extra: dict) -> dict:
    return {
        "outcome": "nondeterminism",
        "phase": phase,
        "under": "--threads 2",
        "compared_to_stock": False,
        "retried": False,
        "repaired": False,
        "flag_changed": False,
        "later_phase_started": False,
        "replicate_sha256": [sha256_bytes(verdict["first"]), sha256_bytes(verdict["second"])],
        "out": [str(slot / "out.1.m8"), str(slot / "out.2.m8")],
        **extra,
    }


def run_phase_a(out: Path, binary: Path, budget: SearchBudget, te_records, pair: dict, document: dict) -> dict:
    saved = require_saved_context()
    q_index = record_index(te_records, pair["q"])
    window = w_bar(te_records, q_index, FULL_BEFORE, FULL_AFTER)
    placed = place_phase_a(window, len(te_records))
    if not appears_once(placed["context"], placed["window"]):
        raise Stop("EMBED", "phase (a) query window is not one contiguous block")
    slot = out / "a" / "CH10_PROM4"
    slot.mkdir(parents=True, exist_ok=True)
    query_path = slot / "query.faa"
    write_indexed_fasta(te_records, placed["context"], query_path)
    if not written_matches(query_path, te_records, placed["context"]):
        raise Stop("EMBED", "phase (a) query file does not match the index list")
    write_indices(slot / "query.indices", placed["context"])
    (slot / "query.window").write_text("".join(f"{index}\n" for index in window), encoding="utf-8")
    database = slot / "db"

    def read_snapshot():
        return (SAVED_CONTEXT.read_bytes(), query_path.read_bytes())

    if read_snapshot()[0] != saved:
        raise Stop("PIN", "saved context changed after the hash check")
    verdict = run_replicates(budget, binary, database, query_path, slot, SAVED_CONTEXT, read_snapshot)
    record = {
        "id": pair["id"],
        "name": pair["name"],
        "q": pair["q"],
        "e": pair["e"],
        "i": pair["i"],
        "q_index": q_index,
        "window": list(window),
        "offset": placed["offset"],
        "query_records": len(placed["context"]),
        "query_sha256": sha256_bytes(query_path.read_bytes()),
        "reference_sha256": SAVED_CONTEXT_SHA256,
        "reference_fasta": str(SAVED_CONTEXT),
        "query_fasta": str(query_path),
        "retried": False,
        "repaired": False,
        "flag_changed": False,
    }
    if verdict["nondeterminism"]:
        record["nondeterminism"] = True
        record["compared_to_stock"] = False
        decision = decide_phase_a(verdict, None)
        record.update(decision)
        write_json(out / "NONDETERMINISM.json", nondeterminism_payload("a", verdict, slot, record))
        document["phase_a"] = record
        document["outcome"] = "nondeterminism"
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
        print("nondeterminism phase=a")
        return decision
    relation = line_relation(lines_from_bytes(verdict["body"], pair["q"], pair["e"]), pair["stock_lines"])
    decision = decide_phase_a(verdict, relation)
    record.update(decision)
    record["nondeterminism"] = False
    record["equal"] = relation["equal"]
    record["relation"] = relation["relation"]
    record["observed_lines"] = relation["observed_lines"]
    record["stock_lines"] = relation["stock_lines"]
    document["phase_a"] = record
    document["phase"] = "a"
    document["diamond_runs"] = budget.used
    write_json(out / "result.json", document)
    print(f"phase_a prediction_holds={str(decision['prediction_holds']).lower()} continued=true")
    return decision


def finish_phase_b(out: Path, document: dict, budget: SearchBudget, stopped: dict) -> None:
    step = stopped["step"]
    outcome = stopped["outcome"]
    document["repaired"] = False
    document["flag_changed"] = False
    document["phase_c_started"] = False
    document["diamond_runs"] = budget.used
    if stopped["stop"] == "nondeterminism":
        document["outcome"] = "nondeterminism"
        document["p_win2_holds"] = None
        write_json(out / "NONDETERMINISM.json", nondeterminism_payload(
            "b", outcome["verdict"], Path(outcome["slot"]), {"id": step["pair"]["id"], "k": step["k"]},
        ))
        write_json(out / "result.json", document)
        print(f"nondeterminism phase=b {step['pair']['id']} context {step['k']}")
        return
    if stopped["stop"] == "embed":
        document["outcome"] = "embed_failure"
        document["p_win2_holds"] = None
        write_json(out / "EMBED_FAILURE.json", {
            "outcome": "embed_failure",
            "both_windows_matched": False,
            "falsifies_p_win2": False,
            "repaired": False,
            "phase_c_started": False,
            "id": step["pair"]["id"],
            "k": step["k"],
        })
        write_json(out / "result.json", document)
        print(f"embed_failure {step['pair']['id']} context {step['k']}")
        return
    document["outcome"] = "p_win2_counterexample"
    document["p_win2_holds"] = False
    write_json(out / "COUNTEREXAMPLE.json", {
        "outcome": "p_win2_counterexample",
        "falsifies_p_win2": True,
        "both_windows_matched": True,
        "repaired": False,
        "flag_changed": False,
        "phase_c_started": False,
        "retried": False,
        "id": step["pair"]["id"],
        "name": step["pair"]["name"],
        "k": step["k"],
        "relation": outcome["relation"],
        "observed_lines": outcome["observed_lines"],
        "stock_lines": outcome["stock_lines"],
        "reference_fasta": outcome["reference_fasta"],
        "query_fasta": outcome["query_fasta"],
        "reference_sha256": outcome["reference_sha256"],
        "query_sha256": outcome["query_sha256"],
        "reference_window": list(step["reference"]["window"]),
        "query_window": list(step["query"]["window"]),
        "reference_context": list(step["reference"]["context"]),
        "query_context": list(step["query"]["context"]),
        "reference_offset": step["reference"]["offset"],
        "query_offset": step["query"]["offset"],
        "threads": 2,
        "dbsize": DBSIZE,
    })
    write_json(out / "result.json", document)
    print(f"p_win2_counterexample {step['pair']['id']} context {step['k']}")


def run_phase_c_grid(out: Path, binary: Path, budget: SearchBudget, targets: list[dict], reference,
                     queries: dict, document: dict) -> bool:
    document["phase"] = "c"
    for pair in targets:
        query_records = queries[pair["workload"]]
        q_index = record_index(query_records, pair["q"])

        def invoke(cell, pair=pair, query_records=query_records, q_index=q_index):
            (before_e, after_e), (before_q, after_q) = cell
            reference_window, query_window = phase_c_windows(reference, pair["i"], query_records, q_index, cell)
            slot = out / "c" / safe_id(pair) / f"e{before_e}_{after_e}__q{before_q}_{after_q}"
            slot.mkdir(parents=True, exist_ok=True)
            reference_path = slot / "reference.faa"
            query_path = slot / "query.faa"
            write_indexed_fasta(reference, reference_window, reference_path)
            write_indexed_fasta(query_records, query_window, query_path)
            if not written_matches(reference_path, reference, reference_window):
                raise Stop("EMBED", "phase (c) reference window was not written")
            if not written_matches(query_path, query_records, query_window):
                raise Stop("EMBED", "phase (c) query window was not written")
            database = slot / "db"

            def read_snapshot():
                return (reference_path.read_bytes(), query_path.read_bytes())

            verdict = run_replicates(budget, binary, database, query_path, slot, reference_path, read_snapshot)
            if verdict["nondeterminism"]:
                return {
                    "nondeterminism": True,
                    "verdict": verdict,
                    "slot": str(slot),
                    "a_E": before_e,
                    "b_E": after_e,
                    "a_Q": before_q,
                    "b_Q": after_q,
                    "id": pair["id"],
                }
            relation = line_relation(lines_from_bytes(verdict["body"], pair["q"], pair["e"]), pair["stock_lines"])
            return {
                "nondeterminism": False,
                "a_E": before_e,
                "b_E": after_e,
                "a_Q": before_q,
                "b_Q": after_q,
                "equal": relation["equal"],
                "relation": relation["relation"],
                "reference_records": len(reference_window),
                "query_records": len(query_window),
                "reference_fasta": str(reference_path),
                "query_fasta": str(query_path),
                "reference_sha256": sha256_bytes(reference_path.read_bytes()),
                "query_sha256": sha256_bytes(query_path.read_bytes()),
                "observed_lines": relation["observed_lines"],
                "stock_lines": relation["stock_lines"],
                "retried": False,
                "repaired": False,
            }

        swept = run_phase_c(CELLS, invoke)
        if swept["nondeterminism"]:
            outcome = swept["outcome"]
            document["outcome"] = "nondeterminism"
            document["phase_c_partial"] = {
                "id": pair["id"],
                "a_E": outcome["a_E"],
                "b_E": outcome["b_E"],
                "a_Q": outcome["a_Q"],
                "b_Q": outcome["b_Q"],
                "completed": swept["completed"],
            }
            document["p_win2_holds"] = True
            document["diamond_runs"] = budget.used
            document["repaired"] = False
            write_json(out / "NONDETERMINISM.json", nondeterminism_payload(
                "c", outcome["verdict"], Path(outcome["slot"]),
                {
                    "id": pair["id"],
                    "a_E": outcome["a_E"],
                    "b_E": outcome["b_E"],
                    "a_Q": outcome["a_Q"],
                    "b_Q": outcome["b_Q"],
                },
            ))
            write_json(out / "result.json", document)
            print(f"nondeterminism phase=c {pair['id']} a_E={outcome['a_E']} b_E={outcome['b_E']} "
                  f"a_Q={outcome['a_Q']} b_Q={outcome['b_Q']}")
            return False
        summary = {
            **public_pair(pair),
            "cells": swept["completed"],
            "smallest": smallest_windows(swept["completed"]),
        }
        document["phase_c"].append(summary)
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
    return True


def execute(out: Path, binary: Path, targets: list[dict], document: dict, budget: SearchBudget) -> None:
    if binary.resolve() != PINNED_BINARY:
        raise Stop("PIN", f"binary {binary.resolve()} is not {PINNED_BINARY}")
    pin_file(binary, "sha256", BINARY_SHA256, "binary")
    require_saved_context()
    reference = load_reference_records()
    queries = load_queries()
    stocks = load_stocks()
    targets = attach_stock(targets, stocks)
    require_predicted_stock(targets[0]["stock_lines"][0])
    for pair in targets:
        if reference[pair["i"]][0] != pair["e"]:
            raise Stop("INDEX", f"index {pair['i']} is {reference[pair['i']][0]}, not {pair['e']}")
        if queries[pair["workload"] + ":counts"].get(pair["q"]) != 1:
            raise Stop("QUERY", f"{pair['q']} is not one record of {pair['workload']}")
    id_to_index = {record[0]: index for index, record in enumerate(reference)}
    drawn = draw_w1_pairs(stocks["W1"])
    extras = attach_draw(drawn, id_to_index)
    for pair in extras:
        if reference[pair["i"]][0] != pair["e"]:
            raise Stop("INDEX", f"drawn index {pair['i']} is not {pair['e']}")
        if queries["W1:counts"].get(pair["q"]) != 1:
            raise Stop("QUERY", f"{pair['q']} is not one record of W1")
    pairs = targets + extras
    if len(pairs) != N_PAIRS or len(targets) != N_TARGETS or len(extras) != PAIR_DRAW:
        raise Stop("PAIRS", "phase (b) is not 51 pairs")
    document["targets"] = [
        {**public_pair(pair), "source": pair["source"], "stock_lines": pair["stock_lines"]}
        for pair in targets
    ]
    document["drawn_ids"] = [pair["id"] for pair in extras]
    write_json(out / "result.json", document)

    decision = run_phase_a(out, binary, budget, queries["TE"], targets[0], document)
    if not decision["continue_b"]:
        return

    prepared = prepare_letter_windows(pairs, reference, queries)

    def evaluate(step: dict) -> dict:
        pair = step["pair"]
        slot = out / "b" / safe_id(pair) / f"c{step['k']}"
        slot.mkdir(parents=True, exist_ok=True)
        reference_path = slot / "reference.faa"
        query_path = slot / "query.faa"
        write_indexed_fasta(reference, step["reference"]["context"], reference_path)
        write_indexed_fasta(queries[pair["workload"]], step["query"]["context"], query_path)
        write_indices(slot / "reference.indices", step["reference"]["context"])
        write_indices(slot / "query.indices", step["query"]["context"])
        if not written_matches(reference_path, reference, step["reference"]["context"]):
            return {"nondeterminism": False, "both_matched": False, "equal": False, "searched": False}
        if not written_matches(query_path, queries[pair["workload"]], step["query"]["context"]):
            return {"nondeterminism": False, "both_matched": False, "equal": False, "searched": False}
        database = slot / "db"

        def read_snapshot():
            return (reference_path.read_bytes(), query_path.read_bytes())

        verdict = run_replicates(budget, binary, database, query_path, slot, reference_path, read_snapshot)
        if verdict["nondeterminism"]:
            return {
                "nondeterminism": True,
                "both_matched": True,
                "compared_to_stock": False,
                "verdict": verdict,
                "slot": str(slot),
                "searched": True,
            }
        relation = line_relation(lines_from_bytes(verdict["body"], pair["q"], pair["e"]), pair["stock_lines"])
        row = {
            "nondeterminism": False,
            "both_matched": True,
            "equal": relation["equal"],
            "relation": relation["relation"],
            "observed_lines": relation["observed_lines"],
            "stock_lines": relation["stock_lines"],
            "reference_fasta": str(reference_path),
            "query_fasta": str(query_path),
            "reference_sha256": sha256_bytes(reference_path.read_bytes()),
            "query_sha256": sha256_bytes(query_path.read_bytes()),
            "reference_offset": step["reference"]["offset"],
            "query_offset": step["query"]["offset"],
            "reference_window_records": len(step["reference"]["window"]),
            "query_window_records": len(step["query"]["window"]),
            "id": pair["id"],
            "name": pair["name"],
            "k": step["k"],
            "searched": True,
            "repaired": False,
        }
        document["phase_b"].append(row)
        document["phase"] = "b"
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
        return row

    stopped = run_phase_b(iter_phase_b(prepared, REFERENCE_N), evaluate)
    if not stopped["start_c"]:
        finish_phase_b(out, document, budget, stopped)
        return
    if len(document["phase_b"]) != N_PAIRS * N_CONTEXTS:
        raise Stop("EMBED", "phase (b) context count changed")
    document["p_win2_holds"] = True
    write_json(out / "result.json", document)
    finished = run_phase_c_grid(out, binary, budget, targets, reference, queries, document)
    if not finished:
        return
    if budget.used != CAP:
        raise Stop("BUDGET", f"completed run count {budget.used} is not {CAP}")
    document["outcome"] = "complete"
    document["diamond_runs"] = budget.used
    write_json(out / "result.json", document)
    print(
        f"complete phase_a_holds={document['phase_a']['prediction_holds']} "
        f"p_win2_holds=true runs={budget.used}"
    )


def run_experiment(out: Path, binary: Path) -> int:
    require_prediction()
    out.mkdir(parents=True, exist_ok=True)
    try:
        targets, _n_ref = load_pairs()
    except Disagreement as exc:
        (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        print(exc.reason, file=sys.stderr)
        return 2
    theta = load_mp_theta()
    budget = SearchBudget()
    try:
        budget.reserve(planned_runs())
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    document = base_document(theta)
    try:
        execute(out, binary, targets, document, budget)
    except DiamondFailure as exc:
        document["outcome"] = "execution_failure"
        document["diamond_exit"] = exc.code
        document["tail"] = exc.tail
        document["retried"] = False
        document["repaired"] = False
        document["flag_changed"] = False
        write_json(out / "result.json", document)
        print(f"execution_failure diamond exit {exc.code}", file=sys.stderr)
        return 1
    except (Stop, Disagreement) as exc:
        if exc.outcome == "DISAGREEMENT":
            (out / "DISAGREEMENT.md").write_text(exc.reason + "\n", encoding="utf-8")
        document["outcome"] = exc.outcome
        document["reason"] = exc.reason
        document["repaired"] = False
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
    """Local checks. No DIAMOND process and no FASTA read."""
    os.environ[SELF_CHECK_ENV] = "1"
    real_run = subprocess.run

    def banned_run(*_args, **_kwargs):
        raise Stop("DIAMOND", "self-check started a process")

    subprocess.run = banned_run
    try:
        module = load_fast_update()

        def banned_fasta(*_args, **_kwargs):
            raise Stop("FASTA", "self-check read a FASTA")

        module.read_fasta_fast = banned_fasta
        require_prediction()
        protocol = PROTOCOL_PATH.read_text(encoding="utf-8")
        sbatch = SBATCH_PATH.read_text(encoding="utf-8")
        for sentence in REQUIRED_PREDICTIONS:
            expect(sentence in protocol, "PROTOCOL.md dropped a prediction sentence")
            kept = "\n".join(item for item in REQUIRED_PREDICTIONS if item != sentence)
            try:
                require_prediction_text(kept)
            except Stop as exc:
                expect(exc.outcome == "PREDICTION", exc.reason)
            else:
                raise Stop("PREDICTION", "a file missing a required prediction was accepted")
        for sentence in (
            "One counterexample with both windows matched falsifies it.",
            "A replicate difference stops the job before (b).",
            "These radii are letters passed to halo, not record counts.",
            "Absence on both sides is equality.",
            SAVED_CONTEXT_SHA256,
            "209017843",
            "HALO_WINDOW2",
            "biyik_1165",
            "epyc-7513",
            "Do not repair.",
        ):
            expect(sentence in protocol, f"PROTOCOL.md is missing {sentence}")
        expect("HALO_WINDOW2" in sbatch, "sbatch does not take HALO_WINDOW2")
        expect("biyik_1165" in sbatch and "--partition=main" in sbatch, "sbatch account or partition changed")
        expect("--constraint=epyc-7513" in sbatch, "sbatch constraint changed")
        directives = [line for line in sbatch.splitlines() if line.startswith("#SBATCH")]
        expect(all("--exclusive" not in line for line in directives), "sbatch requests the node exclusively")
        expect("exploratory/window2-${SLURM_JOB_ID}" in sbatch, "sbatch output path changed")
        expect(SHARED_CHECKOUT in sbatch, "sbatch does not name the shared checkout")
        expect("Not O1" in sbatch and "not a speed claim" in sbatch.lower(), "sbatch dropped the label")
        driver_source = Path(__file__).read_text(encoding="utf-8")
        for function in (w_bar, phase_c_windows, prepare_letter_windows, place_phase_a, iter_phase_b, execute):
            body = inspect.getsource(function)
            expect("while " not in body and "len(entries[j][2])" not in body, "driver reimplemented the letter walk")
        expect(("SAVED_CONTEXT.write_" + "text") not in driver_source, "driver writes the saved context")
        expect(("SAVED_CONTEXT.write_" + "bytes") not in driver_source, "driver writes the saved context")
        phase_a_source = inspect.getsource(run_phase_a)
        expect(phase_a_source.find("require_saved_context") < phase_a_source.find("run_replicates"),
               "phase (a) searches before the hash check")
        execute_source = inspect.getsource(execute)
        expect(execute_source.find('if not decision["continue_b"]') < execute_source.find("run_phase_b"),
               "phase (b) starts after a replicate difference")
        expect(execute_source.find('if not stopped["start_c"]') < execute_source.find("run_phase_c_grid"),
               "phase (c) starts after a phase (b) counterexample")
        blast_source = inspect.getsource(run_counted_blastp)
        expect(blast_source.find("prepare_tmpdir") < blast_source.find("run_proc"),
               "--tmpdir is not created before the process")
        expect("load_halo" in calls_in(w_bar), "W_bar does not call halo")
        expect("halo" not in calls_in(place_phase_a), "the embedding reimplemented halo")

        theta = load_mp_theta()
        expect(theta == THETA_NR, "theta drifted")
        argv = blast_argv(Path("diamond"), Path("one-record"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        expect(argv[argv.index("--dbsize") + 1] == str(DBSIZE), "blastp dropped --dbsize")
        expect(argv[argv.index("--threads") + 1] == "2", "blastp dropped --threads 2")
        expect(argv[argv.index("-k") + 1] == "0" and argv[argv.index("-b") + 1] == "2.0", "blastp dropped -k 0 or -b 2.0")
        expect("--no-ranking" in argv and "--tmpdir" in argv, "blastp dropped --no-ranking or --tmpdir")
        made = makedb_argv(Path("diamond"), Path("context.faa"), Path("db"))
        expect(made[made.index("--threads") + 1] == "2" and "-b" not in made and "--dbsize" not in made, "makedb argv is wrong")
        try:
            blast_argv(
                Path("diamond"),
                Path("/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_protein.faa.gz"),
                Path("q.faa"), Path("out.m8"), Path("tmp"),
            )
        except Stop as exc:
            expect(exc.outcome == "FRESH", exc.reason)
        else:
            raise Stop("FRESH", "a fresh proteome database was accepted")
        for spec in WORKLOADS.values():
            refuse_fresh(spec["path"])
            refuse_fresh(REFERENCE)

        window = load_window()
        expect(window.REGISTERED[0]["name"] == "CH10_PROM4", "registered order changed")
        expect(window.THETA_NR == THETA_NR, "THETA_NR drifted from carc/window/driver.py")
        expect(window.DBSIZE == DBSIZE and window.SEED == SEED, "registered constants drifted")
        expect(window.WORKLOADS == WORKLOADS, "workload pins drifted")
        expect(window.REFERENCE_N == REFERENCE_N and window.REFERENCE_L == REFERENCE_L, "reference counts drifted")
        expect(window.BINARY_SHA256 == BINARY_SHA256 and window.REFERENCE_MD5 == REFERENCE_MD5, "pins drifted")

        halo = load_halo()
        long_entries = [(str(i), str(i), "M" * 500) for i in range(80)]
        expect(w_bar(long_entries, 40, 16, 32) == (39, 40, 41), "a long protein letter window is not the two neighbors")
        expect(w_bar(long_entries, 40, 1, 1) == (39, 40, 41), "letter radius 1 on a long protein dropped the neighbor")
        expect(w_bar(long_entries, 40, 0, 0) == (40,), "(0, 0) is not the seed alone")
        expect(halo(long_entries, {40}, 16, 32) == {39, 41}, "halo kept the seed or skipped the neighbor")
        expect(40 not in halo(long_entries, {40}, 16, 32), "halo returned the seed")
        record_window = tuple(range(40 - 16, 40 + 32 + 1))
        expect(len(record_window) == 49 and w_bar(long_entries, 40, 16, 32) != record_window,
               "W_bar matched the 16/32 record window")
        short_entries = [(str(i), str(i), "AAA") for i in range(40)]
        narrow = w_bar(short_entries, 20, 1, 1)
        wide = w_bar(short_entries, 20, 16, 32)
        expect(narrow != wide, "letter radii collapsed on short records")
        expect(narrow == tuple(sorted(set(halo(short_entries, {20}, 1, 1)) | {20})), "W_bar did not add the seed")
        expect(wide == tuple(sorted(set(halo(short_entries, {20}, 16, 32)) | {20})), "W_bar did not follow halo")
        try:
            w_bar(long_entries, 40, 16, 0)
        except Stop as exc:
            expect(exc.outcome == "WINDOW", exc.reason)
        else:
            raise Stop("WINDOW", "a split radius was accepted")

        seen = []
        for reference_radius, query_radius in CELLS:
            seen.append(reference_radius)
            seen.append(query_radius)
        expect(len(CELLS) == 25 and CELLS[0] == ((0, 0), (0, 0)) and CELLS[-1] == ((16, 32), (16, 32)),
               "the letter grid changed")
        expect(all(item in RADII for item in seen), "a cell radius is outside the letter set")
        built_e, built_q = phase_c_windows(short_entries, 20, short_entries, 20, ((4, 8), (8, 16)))
        expect(built_e == w_bar(short_entries, 20, 4, 8), "phase (c) did not pass the reference letters to halo")
        expect(built_q == w_bar(short_entries, 20, 8, 16), "phase (c) did not pass the query letters to halo")

        query_window = (10, 11, 12)
        manual = random.Random(SEED)
        first = embed_block(query_window, 400, manual, EMBED_OTHERS)
        second = embed_block((20, 21, 22), 250, manual, EMBED_OTHERS)
        expect(place_phase_a(query_window, 400)["context"] == first["context"], "phase (a) did not start from its own seed")
        prepared = [{
            "pair": {"id": "p", "q": "q", "e": "e", "name": "N", "workload": "W1", "i": 10},
            "reference_window": query_window,
            "query_window": (20, 21, 22),
            "n_query": 250,
            "q_index": 20,
        }]
        steps = list(iter_phase_b(prepared, 400, n_contexts=1))
        expect(steps[0]["reference"]["context"] == first["context"], "phase (b) did not start from its own seed")
        expect(steps[0]["query"]["context"] == second["context"], "phase (b) did not embed the query axis second")
        again = list(iter_phase_b(prepared, 400, n_contexts=1))
        expect(again[0]["reference"]["context"] == first["context"], "phase (b) was reseeded by another generator")
        shared = random.Random(SEED)
        shared.randrange(10)
        shifted = embed_block(query_window, 400, shared, EMBED_OTHERS)
        expect(shifted["context"] != first["context"], "a consumed generator reproduced the fresh embedding")
        expect(appears_once(first["context"], query_window), "the embedded window is not one contiguous block")
        outside = tuple(item for item in first["context"] if item not in set(query_window))
        expect(outside != tuple(sorted(outside)), "records outside the window were rewritten into index order")
        expect(inspect.signature(place_phase_a).parameters["others"].default == 200, "phase (a) outside count changed")
        expect(inspect.signature(iter_phase_b).parameters["others"].default == 200, "phase (b) outside count changed")

        calls = []

        def evaluate(step):
            calls.append(step["k"])
            if step["k"] == 1:
                return {"nondeterminism": False, "both_matched": True, "equal": False, "relation": "different_bytes"}
            return {"nondeterminism": False, "both_matched": True, "equal": True}

        synthetic = iter([
            {"k": 0, "reference": first, "query": second, "pair": {"id": "p"}},
            {"k": 1, "reference": first, "query": second, "pair": {"id": "p"}},
            {"k": 2, "reference": first, "query": second, "pair": {"id": "p"}},
        ])
        stopped = run_phase_b(synthetic, evaluate)
        expect(stopped["stop"] == "counterexample" and stopped["start_c"] is False and calls == [0, 1],
               "a matched counterexample started another context or phase (c)")
        embed_calls = []

        def embed_only(step):
            embed_calls.append(step["k"])
            return {"nondeterminism": False, "both_matched": True, "equal": True}

        broken = {"k": 0, "reference": {"context": (0, 2, 1), "window": (0, 1)}, "query": second, "pair": {"id": "p"}}
        missed = run_phase_b(iter([broken]), embed_only)
        expect(missed["stop"] == "embed" and missed["start_c"] is False and embed_calls == [],
               "an unmatched window was searched or falsified P_win2")
        noise = run_phase_b(
            iter([{"k": 0, "reference": first, "query": second, "pair": {"id": "p"}}]),
            lambda _step: {"nondeterminism": True, "compared_to_stock": False},
        )
        expect(noise["stop"] == "nondeterminism" and noise["start_c"] is False, "nondeterminism started phase (c)")
        held = run_phase_b(
            iter([{"k": 0, "reference": first, "query": second, "pair": {"id": "p"}}]),
            lambda _step: {"nondeterminism": False, "both_matched": True, "equal": True},
        )
        expect(held["start_c"] is True and held["stop"] is None, "a holding phase (b) refused phase (c)")

        miss = decide_phase_a(
            {"nondeterminism": False},
            {"equal": False, "relation": "present_versus_absent"},
        )
        hit = decide_phase_a(
            {"nondeterminism": False},
            {"equal": True, "relation": "twelve_fields"},
        )
        absent = decide_phase_a(
            {"nondeterminism": False},
            {"equal": True, "relation": "absent_both"},
        )
        expect(miss["continue_b"] and hit["continue_b"] and absent["continue_b"], "a recorded phase (a) stopped before (b)")
        expect(hit["prediction_holds"] is True and miss["prediction_holds"] is False and absent["prediction_holds"] is False,
               "phase (a) treated a miss as the stock line returning")
        stopped_a = decide_phase_a({"nondeterminism": True}, None)
        expect(stopped_a["continue_b"] is False and stopped_a["compared_to_stock"] is False,
               "a replicate difference continued or was scored")
        try:
            decide_phase_a({"nondeterminism": True}, {"equal": False})
        except Stop as exc:
            expect(exc.outcome == "REPLICATE", exc.reason)
        else:
            raise Stop("REPLICATE", "nondeterminism was scored against stock")

        c_calls = []

        def invoke_c(cell):
            c_calls.append(cell)
            if cell == "b":
                return {"nondeterminism": True}
            return {"nondeterminism": False, "equal": cell != "a"}

        swept = run_phase_c(["a", "b", "c"], invoke_c)
        expect(swept["nondeterminism"] and c_calls == ["a", "b"], "a replicate difference continued the letter grid")
        unequal = run_phase_c(["a", "c"], lambda cell: {"nondeterminism": False, "equal": False})
        expect(unequal["nondeterminism"] is False and len(unequal["completed"]) == 2,
               "an unequal letter cell stopped the grid")

        grid = []
        for reference_radius, query_radius in CELLS:
            equal = reference_radius == (0, 0) and query_radius == (1, 1)
            equal = equal or (reference_radius == (1, 1) and query_radius == (0, 0))
            equal = equal or (reference_radius != (0, 0) and query_radius != (0, 0) and reference_radius != (1, 1))
            grid.append({
                "a_E": reference_radius[0], "b_E": reference_radius[1],
                "a_Q": query_radius[0], "b_Q": query_radius[1],
                "equal": equal,
            })
        # Rebuild a readable Pareto example directly.
        equals = {cell: False for cell in CELLS}
        equals[((0, 0), (1, 1))] = True
        equals[((1, 1), (0, 0))] = True
        equals[((1, 1), (1, 1))] = True
        found = minimal_windows(equals)
        expect(found == [
            {"reference": [0, 0], "query": [1, 1]},
            {"reference": [1, 1], "query": [0, 0]},
        ], f"smallest windows were {found}")
        only = {cell: cell == ((16, 32), (16, 32)) for cell in CELLS}
        expect(minimal_windows(only) == [{"reference": [16, 32], "query": [16, 32]}], "the full cell was dropped")
        try:
            smallest_windows(grid[:-1])
        except Stop as exc:
            expect(exc.outcome == "RADIUS", exc.reason)
        else:
            raise Stop("RADIUS", "a partial grid reported a smallest window")

        absent_both = line_relation([], [])
        expect(absent_both["equal"] and absent_both["relation"] == "absent_both", "absence on both sides was not equality")
        fields = "\t".join([QUERY, SUBJECT, "43.0", "93", "52", "1", "3", "95", "11", "102", "4.32e-15", "67.8"])
        other = "\t".join([QUERY, SUBJECT, "43.0", "93", "52", "1", "3", "95", "11", "102", "4.32e-15", "67.9"])
        expect(is_predicted_stock_line(fields), "the predicted stock line was rejected")
        expect(not is_predicted_stock_line(other), "a different bitscore matched the prediction")
        expect(line_relation([], [fields])["relation"] == "present_versus_absent", "a missing line was accepted")
        expect(line_relation([other], [fields])["relation"] == "different_bytes", "different bytes matched the stock line")
        matched = line_relation([fields], [fields])
        expect(matched["equal"] and matched["relation"] == "twelve_fields", "the stock line was rejected")

        state = {"blob": b"CTX", "n": 0}

        def read_changed():
            return state["blob"]

        def change_once(_replicate: int) -> bytes:
            state["n"] += 1
            state["blob"] = b"CHANGED"
            return b"out"

        try:
            guarded_replicates(read_changed, change_once)
        except Stop as exc:
            expect(exc.outcome == "REPLICATE" and state["n"] == 1, exc.reason)
        else:
            raise Stop("REPLICATE", "a changed context started the second replicate")
        stable = {"blob": b"CTX", "n": 0}

        def read_stable():
            return stable["blob"]

        def differ(replicate: int) -> bytes:
            stable["n"] += 1
            return b"a" if replicate == 1 else b"b"

        differed = guarded_replicates(read_stable, differ)
        expect(differed["nondeterminism"] and stable["n"] == 2 and differed["retried"] is False,
               "a byte difference was retried")

        pairs, n_ref = load_pairs()
        expect(n_ref == REFERENCE_N and len(pairs) == 11, "registered pair count changed")
        expect(pairs[0]["i"] == CH10_INDEX and pairs[0]["name"] == "CH10_PROM4", "CH10_PROM4 index changed")
        expected = {
            "CH10_PROM4": 64097, "CH10_WOLTR": 64316, "FIMZ_SALTY": 138420,
            "VHUA_METVO": 526587, "RPAA_SYNE7": 408817, "XYLL3_ARATH": 534605,
            "NUOI2_GEOMG": 293939, "CAIB_SHIFL": 52798, "ATP6_ARTS2": 34442,
            "ATP6_CERS5": 34510, "COX3_MYTED": 79092,
        }
        expect({pair["name"]: pair["i"] for pair in pairs} == expected, "a loaded index disagrees with EXPLAIN.md or cuts.json")
        named = [pair["name"] for pair in pairs if pair["explain_named"]]
        expect(named == list(window.EXPLAIN_NAMED), "EXPLAIN.md names changed")
        expect({pair["name"] for pair in pairs if not pair["explain_named"]} == set(window.CUTS_ONLY),
               "a cuts-only index was taken from EXPLAIN.md")
        try:
            window.require_index_agreement("synthetic", 2, [1])
        except window.Disagreement:
            pass
        else:
            raise Stop("PAIRS", "a disagreement selected an index")
        expect(window.require_index_agreement("synthetic", 5, []) == 5, "an unstated EXPLAIN index replaced cuts.json")

        def twelve(query: str, subject: str, mark: str = "1") -> str:
            return "\t".join([query, subject, mark, "10", "0", "0", "1", "10", "1", "10", "1e-5", "40"])

        target = window.REGISTERED[0]["e"]
        population = window.w1_candidate_pairs([
            twelve("q1", "sp|A|KEEP1"),
            twelve("q1", "sp|A|KEEP1", "2"),
            twelve("q2", target),
            twelve("q3", "sp|B|KEEP2"),
            twelve("q4", "sp|C|KEEP3"),
        ], window.TARGET_SUBJECTS)
        ids = {pair["id"] for pair in population}
        expect(f"q2 {target}" not in ids and "q1 sp|A|KEEP1" not in ids, "the draw kept a target subject or a multi-line pair")
        expect("q3 sp|B|KEEP2" in ids and "q4 sp|C|KEEP3" in ids, "a single-line W1 pair was dropped")
        pool = [
            {"q": f"q{i:02d}", "e": f"sp|X|S{i:02d}", "id": f"q{i:02d} sp|X|S{i:02d}", "stock_lines": ["x"]}
            for i in range(50)
        ]
        drawn = window.partial_fisher(pool, PAIR_DRAW, SEED)
        repeat = window.partial_fisher(pool, PAIR_DRAW, SEED)
        expect(drawn["shortfall"] == 0 and drawn["ids"] == repeat["ids"] and len(drawn["ids"]) == PAIR_DRAW,
               "the 40-id draw was not stable")
        short = window.partial_fisher(pool[:5], PAIR_DRAW, SEED)
        expect(short["shortfall"] == 35, "shortfall was not recorded")
        try:
            window.require_full_draw(short)
        except window.Stop as exc:
            expect(exc.outcome == "PAIRS", exc.reason)
        else:
            raise Stop("PAIRS", "a short draw was accepted for search")
        list(iter_phase_b(prepared, 400, n_contexts=1))
        expect(window.partial_fisher(pool, PAIR_DRAW, SEED)["ids"] == drawn["ids"],
               "phase (b) advanced the pair-draw generator")

        expect(planned_runs() == CAP == 1062, f"plan {planned_runs()} is not 1062")
        expect(PHASE_A_RUNS == 2 and PHASE_B_RUNS == 510 and PHASE_C_RUNS == 550, "phase run counts changed")
        SearchBudget().reserve(planned_runs())
        try:
            SearchBudget().reserve(1063)
        except Stop as exc:
            expect(exc.outcome == "BUDGET" and "1063" in exc.reason, exc.reason)
        else:
            raise Stop("BUDGET", "1063 runs were accepted")
        counter = SearchBudget()
        for _ in range(CAP):
            counter.take()
        try:
            counter.take()
        except Stop as exc:
            expect(exc.outcome == "BUDGET" and "1063" in exc.reason, exc.reason)
        else:
            raise Stop("BUDGET", "single-query run 1063 was accepted")

        launched = {"yes": False}

        def launch() -> None:
            launched["yes"] = True

        try:
            require_sha256(b"not-the-context", SAVED_CONTEXT_SHA256, "saved context")
            launch()
        except Stop as exc:
            expect(exc.outcome == "PIN" and launched["yes"] is False, exc.reason)
        else:
            raise Stop("PIN", "a mismatched context hash was accepted")
        require_sha256(b"abc", sha256_bytes(b"abc"), "synthetic")

        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory) / "tmp1"
            order = []

            def mark() -> None:
                order.append(tmp.is_dir())

            prepare_tmpdir(tmp)
            mark()
            expect(order == [True] and tmp.is_dir(), "--tmpdir did not exist before the process")

        try:
            require_saved_context()
        except Stop as exc:
            expect(exc.outcome == "FASTA", exc.reason)
        else:
            raise Stop("FASTA", "self-check read the saved context")
        try:
            read_fasta(Path("synthetic.faa"))
        except Stop as exc:
            expect(exc.outcome == "FASTA", exc.reason)
        else:
            raise Stop("FASTA", "self-check read a FASTA")
        try:
            run_proc(["diamond", "blastp"], Path("log"))
        except Stop as exc:
            expect(exc.outcome == "DIAMOND", exc.reason)
        else:
            raise Stop("DIAMOND", "self-check started DIAMOND")

        print(f"self-check ok plan={planned_runs()} phase_a={PHASE_A_RUNS} phase_b={PHASE_B_RUNS} phase_c={PHASE_C_RUNS}")
        return 0
    except (Stop, Disagreement) as exc:
        print(f"self-check failed: {exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"self-check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        subprocess.run = real_run
        os.environ.pop(SELF_CHECK_ENV, None)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    try:
        require_prediction()
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    if len(argv) == 3:
        return run_experiment(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/window2/driver.py --self-check | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
