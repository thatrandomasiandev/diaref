#!/usr/bin/env python3
"""Two more searches of one saved window context.

The context hash and the window serialization were checked before this
driver. This driver pins that file, records the saved out.m8, and runs
blastp twice. Not O1, not S3, and not a speed claim.

Usage:
  python3 -I carc/window/confirm/driver.py --self-check
  python3 -I carc/window/confirm/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

HERE = Path(__file__).resolve().parent
WINDOW_DRIVER = HERE.parent / "driver.py"
PROTOCOL_PATH = HERE / "PROTOCOL.md"
MP_PROTOCOL = HERE.parent.parent / "mp" / "PROTOCOL.md"

LABEL = "exploratory"
REPLICATES = 2
DBSIZE = 209017843
CONTEXT_RECORDS = 2049
WINDOW_START = 1795
WINDOW_END = 1844
REFERENCE_START = 64081
REFERENCE_END = 64129
QUERY = "WP_001026276.1"
SUBJECT = "sp|A9BCC5|CH10_PROM4"
SUBJECT_INDEX = 64097

CONTEXT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/window-14385119/embed/"
    "TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa"
)
CONTEXT_SHA256 = "d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee"
ORIGINAL_M8 = CONTEXT.parent / "out.m8"
PINNED_BINARY = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
TE_QUERY = Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa")
TE_MD5 = "a703200e3967517b57f8f7469bb1bd8c"
STOCK_M8 = Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8")
STOCK_SHA256 = "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a"
FRESH_MARK = "workloads-20261120"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"

EXPECTED_THETA = [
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

REQUIRED = (
    "Not O1, not S3, and not a speed claim.",
    "A difference between the two new outputs is nondeterminism and stops before any other conclusion.",
    "The driver does not edit the context, does not change a flag, and does not start another embedding.",
    "The driver does not rerun the 255 embeddings and does not run the radius sweep.",
    "P_win is recorded false only when the two new outputs match the saved out.m8 and line_q,e of that file is not the one stock line.",
    CONTEXT_SHA256,
)

CLUSTER_PINS = (
    "window-14385119/embed/TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa",
    "window-14385119/embed/TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/out.m8",
    "inputs/s0_te_q300_20261119.faa",
    "ablation-14370248/TE/stock_F1/out.m8",
    "build/diamond-14307442/diamond/build/diamond",
    "inputs/uniprot_sprot_2026_03.fasta",
)


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


class DiamondFailure(Exception):
    def __init__(self, code: int, tail: str):
        super().__init__(f"diamond exit {code}")
        self.code = code
        self.tail = tail


class SearchBudget:
    def __init__(self, cap: int = REPLICATES):
        self.cap = cap
        self.used = 0

    def take(self) -> None:
        if self.used + 1 > self.cap:
            raise Stop("BUDGET", f"refusing blastp {self.used + 1}; cap is {self.cap}")
        self.used += 1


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


def is_cluster_pin(path: Path) -> bool:
    text = str(path)
    return any(needle in text for needle in CLUSTER_PINS)


def require_protocol_text(text: str) -> None:
    missing = [sentence for sentence in REQUIRED if sentence not in text]
    if missing:
        raise Stop("PROTOCOL", "PROTOCOL.md is missing a required sentence")


def require_protocol(path: Path = PROTOCOL_PATH) -> None:
    if not path.is_file():
        raise Stop("PROTOCOL", "PROTOCOL.md is missing")
    require_protocol_text(path.read_text(encoding="utf-8"))


def load_assign(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise Stop("THETA", f"{path.name} has no {name}")


def load_mp_theta(path: Path = MP_PROTOCOL) -> list[str]:
    text = path.read_text(encoding="utf-8")
    marker = text.find("```json")
    if marker < 0:
        raise Stop("THETA", "carc/mp/PROTOCOL.md has no JSON list")
    start = text.find("\n", marker) + 1
    end = text.find("```", start)
    loaded = json.loads(text[start:end])
    if not isinstance(loaded, list) or not all(isinstance(item, str) for item in loaded):
        raise Stop("THETA", "carc/mp/PROTOCOL.md JSON is not a list of strings")
    return loaded


def theta_nr() -> list[str]:
    loaded = load_assign(WINDOW_DRIVER, "THETA_NR")
    if not isinstance(loaded, list) or not all(isinstance(item, str) for item in loaded):
        raise Stop("THETA", "THETA_NR is not a list of strings")
    if loaded != EXPECTED_THETA or load_mp_theta() != EXPECTED_THETA:
        raise Stop("THETA", "THETA_NR differs from carc/window/driver.py or carc/mp/PROTOCOL.md")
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


def refuse_overlap(out: Path) -> None:
    saved = str(CONTEXT.parent)
    target = str(out)
    if target == saved or target.startswith(saved + os.sep):
        raise Stop("OUT", "output directory overlaps the saved context")
    if target not in ("", os.sep) and saved.startswith(target.rstrip(os.sep) + os.sep):
        raise Stop("OUT", "output directory contains the saved context")


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for path in (database, query, out, tmp):
        refuse_fresh(Path(path))
    argv = [
        str(binary), "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        "--tmpdir", str(tmp),
        *EXPECTED_THETA,
        "--dbsize", str(DBSIZE),
    ]
    if argv.count("--dbsize") != 1 or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("THETA", "blastp is missing --dbsize 209017843")
    if argv.count("--threads") != 1 or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "blastp dropped --threads 2")
    if argv[argv.index("-b") + 1] != "2.0" or argv[1] != "blastp":
        raise Stop("THETA", "blastp changed -b or the command")
    if argv.count("--tmpdir") != 1:
        raise Stop("TMP", "blastp dropped --tmpdir")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(Path(fasta))
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "-b" in argv or "--dbsize" in argv or argv.count("--threads") != 1:
        raise Stop("THETA", "makedb argv changed --threads 2")
    if argv[argv.index("--threads") + 1] != "2" or argv[1] != "makedb":
        raise Stop("THETA", "makedb argv changed --threads 2")
    return argv


def require_tmpdir(argv: list[str]) -> Path:
    if argv.count("--tmpdir") != 1:
        raise Stop("TMP", "blastp has no --tmpdir")
    tmp = Path(argv[argv.index("--tmpdir") + 1])
    if not tmp.is_dir():
        raise Stop("TMP", "tmpdir does not exist before the process")
    return tmp


def pin_file(path: Path, algo: str, expected: str, label: str) -> str:
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    got = digest(path, algo)
    if got != expected:
        raise Stop("PIN", f"{label} {algo} {got}")
    return got


def m8_lines(body: bytes) -> list[str]:
    lines = []
    for line in body.decode("utf-8").splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("M8", "line is not twelve fields")
        lines.append(line)
    return lines


def pair_lines(lines: list[str], query: str = QUERY, subject: str = SUBJECT) -> list[str]:
    return [line for line in lines if line.split("\t")[0] == query and line.split("\t")[1] == subject]


def one_stock_line(lines: list[str], query: str = QUERY, subject: str = SUBJECT) -> str:
    matched = pair_lines(lines, query, subject)
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched[0]


def contains_stock_line(lines: list[str], stock: str) -> bool:
    return stock in lines


def pair_relation(observed: list[str], stock: str) -> str:
    if observed == [stock]:
        return "twelve_fields"
    if not observed:
        return "present_versus_absent"
    return "different_bytes"


def conclude(first: bytes, second: bytes, original: bytes, observed: list[str], stock: str) -> dict:
    """A difference between the two new outputs returns before any comparison."""
    verdict = {
        "retried": False,
        "flag_changed": False,
        "further_embeddings": False,
        "context_edited": False,
        "radius_started": False,
        "embeddings_rerun": False,
        "replicate_sha256": [sha256_bytes(first), sha256_bytes(second)],
        "speed_claim": False,
        "S3": False,
        "O1": "open",
    }
    if first != second:
        verdict.update({
            "outcome": "nondeterminism",
            "nondeterminism": True,
            "outranks_p_win": True,
            "compared_to_original": False,
            "equals_original": None,
            "relation": None,
            "counterexample_stands": None,
            "p_win": None,
        })
        return verdict
    relation = pair_relation(observed, stock)
    equals = first == original
    verdict.update({
        "nondeterminism": False,
        "outranks_p_win": False,
        "compared_to_original": True,
        "equals_original": equals,
        "relation": relation,
        "contains_stock_line": stock in observed,
    })
    if not equals:
        verdict["outcome"] = "not_reproduced"
        verdict["counterexample_stands"] = None
        verdict["p_win"] = None
        return verdict
    if relation == "twelve_fields":
        verdict["outcome"] = "retracted"
        verdict["counterexample_stands"] = False
        verdict["p_win"] = None
        return verdict
    verdict["outcome"] = "counterexample_stands"
    verdict["counterexample_stands"] = True
    verdict["p_win"] = False
    return verdict


def finish(first: bytes, second: bytes, original: bytes, stock: str) -> dict:
    """Parse an output only after the two new outputs agree."""
    if first != second:
        return conclude(first, second, original, [], stock)
    lines = m8_lines(first)
    observed = pair_lines(lines)
    verdict = conclude(first, second, original, observed, stock)
    verdict["new_line_count"] = len(lines)
    verdict["new_pair_lines"] = observed
    verdict["new_contains_stock_line"] = contains_stock_line(lines, stock)
    return verdict


def search_twice(pinned: bool, unchanged, makedb, blast):
    """makedb once, then two blastp calls. A changed context stops first."""
    if not pinned:
        raise Stop("PIN", "context sha256 differs")
    makedb()
    if not unchanged():
        raise Stop("CONTEXT", "context bytes changed after makedb")
    first = blast(1)
    if not unchanged():
        raise Stop("CONTEXT", "context bytes changed before the second replicate")
    second = blast(2)
    if not unchanged():
        raise Stop("CONTEXT", "context bytes changed during the replicates")
    return first, second


def read_fasta(path: Path) -> list[tuple[str, str, str]]:
    text = path.read_text(encoding="utf-8")
    records = []
    for chunk in text.split("\n>"):
        if not chunk:
            continue
        if chunk[0] == ">":
            chunk = chunk[1:]
        head, _, rest = chunk.partition("\n")
        records.append((head.split()[0], head, rest.replace("\n", "")))
    return records


def write_one_record(record: tuple[str, str, str], path: Path) -> None:
    ident, header, sequence = record
    if not ident or not sequence:
        raise Stop("QUERY", "query record has an empty id or sequence")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f">{header}\n{sequence}\n", encoding="utf-8")


def extract_query(records, query_id: str = QUERY):
    matched = [record for record in records if record[0] == query_id]
    if len(matched) != 1:
        raise Stop("QUERY", f"{query_id} occurred {len(matched)} times")
    return matched[0]


def replicate_paths(out: Path, replicate: int) -> tuple[Path, Path, Path]:
    if replicate not in (1, 2):
        raise Stop("BUDGET", f"replicate {replicate} is outside the two searches")
    return out / f"out.{replicate}.m8", out / f"tmp{replicate}", out / f"blastp.{replicate}.log"


def run_proc(argv: list[str], log_path: Path) -> None:
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_makedb(binary: Path, fasta: Path, database: Path, log_path: Path) -> None:
    run_proc(makedb_argv(binary, fasta, database), log_path)


def run_blast(budget: SearchBudget, binary: Path, database: Path, query: Path, out_path: Path,
              tmp: Path, log_path: Path) -> bytes:
    budget.take()
    tmp.mkdir(parents=True, exist_ok=True)
    argv = blast_argv(binary, database, query, out_path, tmp)
    require_tmpdir(argv)
    run_proc(argv, log_path)
    if not out_path.is_file():
        raise Stop("M8", "blastp wrote no output")
    return out_path.read_bytes()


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


def base_document() -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "S3": False,
        "mechanism_claimed": False,
        "saved_job": "14385119",
        "context": str(CONTEXT),
        "context_sha256_expected": CONTEXT_SHA256,
        "context_records_checked": CONTEXT_RECORDS,
        "window_slice": [WINDOW_START, WINDOW_END],
        "reference_inclusive": [REFERENCE_START, REFERENCE_END],
        "window_record_16": SUBJECT,
        "reference_index_of_record_16": SUBJECT_INDEX,
        "mismatches_checked": 0,
        "already_checked": True,
        "repeated_window_check": False,
        "query": QUERY,
        "subject": SUBJECT,
        "dbsize": DBSIZE,
        "threads": 2,
        "replicates": REPLICATES,
        "makedb_once": True,
        "further_embeddings": False,
        "radius_started": False,
        "embeddings_rerun": False,
        "flag_changed": False,
        "retried": False,
        "context_edited": False,
        "p_win": None,
        "counterexample_stands": None,
        "outcome": "partial",
    }


def execute(out: Path, binary: Path, document: dict) -> None:
    require_protocol()
    theta = theta_nr()
    document["theta_nr"] = theta
    binary = Path(binary)
    if binary.resolve() != PINNED_BINARY:
        raise Stop("PIN", f"binary {binary.resolve()} is not {PINNED_BINARY}")
    pin_file(binary, "sha256", BINARY_SHA256, "binary")
    pin_file(TE_QUERY, "md5", TE_MD5, "TE query")
    got = digest(CONTEXT, "sha256")
    document["context_sha256"] = got
    if got != CONTEXT_SHA256:
        raise Stop("PIN", f"context sha256 {got}")
    pin_file(STOCK_M8, "sha256", STOCK_SHA256, "TE stock")
    stock = one_stock_line(m8_lines(STOCK_M8.read_bytes()))
    document["stock_line"] = stock
    if not ORIGINAL_M8.is_file():
        raise Stop("M8", f"saved out.m8 missing: {ORIGINAL_M8}")
    original = ORIGINAL_M8.read_bytes()
    original_lines = m8_lines(original)
    observed = pair_lines(original_lines)
    document["original_m8"] = str(ORIGINAL_M8)
    document["original_sha256"] = sha256_bytes(original)
    document["original_line_count"] = len(original_lines)
    document["original_pair_lines"] = observed
    document["original_contains_stock_line"] = contains_stock_line(original_lines, stock)
    query_path = out / "query.faa"
    database = out / "db"
    document["blast_argv"] = blast_argv(binary, database, query_path, out / "out.1.m8", out / "tmp1")
    document["makedb_argv"] = makedb_argv(binary, CONTEXT, database)
    write_json(out / "result.json", document)

    records = read_fasta(TE_QUERY)
    write_one_record(extract_query(records), query_path)
    budget = SearchBudget()

    def unchanged() -> bool:
        return digest(CONTEXT, "sha256") == CONTEXT_SHA256

    def makedb() -> None:
        run_makedb(binary, CONTEXT, database, out / "makedb.log")

    def blast(replicate: int) -> bytes:
        out_path, tmp, log_path = replicate_paths(out, replicate)
        return run_blast(budget, binary, database, query_path, out_path, tmp, log_path)

    first, second = search_twice(True, unchanged, makedb, blast)
    if budget.used != REPLICATES:
        raise Stop("BUDGET", f"completed blastp count {budget.used} is not {REPLICATES}")
    verdict = finish(first, second, original, stock)
    if verdict["nondeterminism"]:
        if verdict["relation"] is not None or verdict["p_win"] is not None or verdict["compared_to_original"]:
            raise Stop("REPLICATE", "nondeterminism carried a conclusion")
        document.update(verdict)
        document["diamond_runs"] = budget.used
        document["makedb_calls"] = 1
        write_json(out / "NONDETERMINISM.json", {
            "outcome": "nondeterminism",
            "under": "--threads 2",
            "outranks_p_win": True,
            "compared_to_original": False,
            "equals_original": None,
            "relation": None,
            "counterexample_stands": None,
            "p_win": None,
            "retried": False,
            "flag_changed": False,
            "further_embeddings": False,
            "context_edited": False,
            "radius_started": False,
            "embeddings_rerun": False,
            "replicate_sha256": verdict["replicate_sha256"],
            "out": [str(out / "out.1.m8"), str(out / "out.2.m8")],
            "threads": 2,
            "dbsize": DBSIZE,
        })
        write_json(out / "result.json", document)
        print("nondeterminism")
        return
    document.update(verdict)
    document["diamond_runs"] = budget.used
    document["makedb_calls"] = 1
    document["agreed_sha256"] = sha256_bytes(first)
    write_json(out / "result.json", document)
    print(
        f"{verdict['outcome']} compared_to_original=true "
        f"equals_original={str(verdict['equals_original']).lower()} relation={verdict['relation']}"
    )


def run_confirmation(out: Path, binary: Path) -> int:
    try:
        refuse_overlap(out)
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    document = base_document()
    try:
        execute(out, binary, document)
    except DiamondFailure as exc:
        document["outcome"] = "execution_failure"
        document["diamond_exit"] = exc.code
        document["tail"] = exc.tail
        document["retried"] = False
        document["flag_changed"] = False
        document["further_embeddings"] = False
        document["p_win"] = None
        document["counterexample_stands"] = None
        write_json(out / "result.json", document)
        print(f"execution_failure diamond exit {exc.code}", file=sys.stderr)
        return 1
    except Stop as exc:
        document["outcome"] = exc.outcome
        document["reason"] = exc.reason
        document["retried"] = False
        document["flag_changed"] = False
        document["further_embeddings"] = False
        document["p_win"] = None
        document["counterexample_stands"] = None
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


def expect_stop(outcome: str, fn) -> Stop:
    try:
        fn()
    except Stop as exc:
        if exc.outcome != outcome:
            raise Stop("SELF", f"expected {outcome}, got {exc.outcome}: {exc.reason}") from exc
        return exc
    raise Stop("SELF", f"expected {outcome}")


def self_check() -> int:
    """Local checks. No context FASTA and no DIAMOND process."""
    state = {"context": 0, "diamond": 0}
    real_open = Path.open
    real_run = subprocess.run
    real_popen = subprocess.Popen

    def guard_open(self, *args, **kwargs):
        if is_cluster_pin(self):
            if str(self).endswith("context.faa"):
                state["context"] += 1
            raise Stop("SELF", f"self-check opened {self}")
        return real_open(self, *args, **kwargs)

    def guard_process(*args, **kwargs):
        state["diamond"] += 1
        raise Stop("SELF", "self-check started a process")

    Path.open = guard_open
    subprocess.run = guard_process
    subprocess.Popen = guard_process
    try:
        require_protocol()
        protocol = PROTOCOL_PATH.read_text(encoding="utf-8")
        for sentence in REQUIRED:
            kept = "\n".join(item for item in REQUIRED if item != sentence)
            try:
                require_protocol_text(kept)
            except Stop as exc:
                if exc.outcome != "PROTOCOL":
                    raise
            else:
                raise Stop("PROTOCOL", "a file missing a required sentence was accepted")
        for token in (
            CONTEXT_SHA256, BINARY_SHA256, TE_MD5, STOCK_SHA256, str(DBSIZE),
            "2049", "1795", "1843", "1844", "64081", "64129", "64097",
            QUERY, SUBJECT, "biyik_1165", "epyc-7513", "16G", "01:00:00",
            "HALO_WINDOW_CONFIRM", SHARED_CHECKOUT, "window-confirm-${SLURM_JOB_ID}",
        ):
            if token not in protocol:
                raise Stop("PROTOCOL", f"PROTOCOL.md is missing {token}")
        source = Path(__file__).read_text(encoding="utf-8")
        writes_context = ("CONTEXT" + ".write") in source
        writes_context = writes_context or ("write_text(" + "CONTEXT") in source
        writes_context = writes_context or ("write_bytes(" + "CONTEXT") in source
        if writes_context:
            raise Stop("CONTEXT", "the driver writes the context")
        if calls_in(self_check) & {"run_proc", "execute", "run_confirmation", "Popen", "run"}:
            raise Stop("SELF", "self-check calls DIAMOND")
        if calls_in(execute) & {"embed_window", "run_embedding_sequence", "write_indexed_fasta", "run_cells"}:
            raise Stop("EMBED", "the confirmation starts another embedding")
        if "take" in calls_in(run_makedb) or "take" not in calls_in(run_blast):
            raise Stop("BUDGET", "makedb consumes a blastp run or blastp is uncounted")
        blast_source = inspect.getsource(run_blast)
        if blast_source.find("mkdir") > blast_source.find("run_proc"):
            raise Stop("TMP", "tmpdir is created after the process")
        if blast_source.find("require_tmpdir") > blast_source.find("run_proc"):
            raise Stop("TMP", "tmpdir is checked after the process")

        if WINDOW_END - WINDOW_START != 49 or REFERENCE_END - REFERENCE_START + 1 != 49:
            raise Stop("WINDOW", "the checked window is not 49 records")
        if REFERENCE_START + 16 != SUBJECT_INDEX or CONTEXT_RECORDS != 2049:
            raise Stop("WINDOW", "record 16 is not reference index 64097")
        theta = theta_nr()
        if theta != EXPECTED_THETA or "--dbsize" in theta or theta[theta.index("--threads") + 1] != "2":
            raise Stop("THETA", "theta drifted")
        argv = blast_argv(Path("diamond"), Path("db"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        theta_at = argv.index("--tmpdir") + 2
        if argv[theta_at:argv.index("--dbsize")] != theta:
            raise Stop("THETA", "blastp argv is not THETA_NR plus --dbsize and --tmpdir")
        if argv[argv.index("--dbsize") + 1] != str(DBSIZE) or argv.count("--threads") != 1:
            raise Stop("THETA", "blastp dropped --dbsize 209017843 or --threads 2")
        made = makedb_argv(Path("diamond"), Path("saved-context.faa"), Path("db"))
        if made != ["diamond", "makedb", "--in", "saved-context.faa", "--db", "db", "--threads", "2"]:
            raise Stop("THETA", "makedb argv is wrong")
        if "--dbsize" in made or "-b" in made:
            raise Stop("THETA", "makedb carries --dbsize or -b")
        fresh = Path(
            "/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_protein.faa.gz"
        )
        expect_stop("FRESH", lambda: blast_argv(Path("diamond"), fresh, Path("q.faa"), Path("out.m8"), Path("tmp")))
        expect_stop("FRESH", lambda: makedb_argv(Path("diamond"), fresh, Path("db")))

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = root / "sample.bin"
            sample.write_bytes(b"abc")
            if digest(sample, "sha256") != "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad":
                raise Stop("PIN", "sha256 of abc drifted")
            if digest(sample, "md5") != "900150983cd24fb0d6963f7d28e17f72":
                raise Stop("PIN", "md5 of abc drifted")
            pin_file(sample, "sha256", digest(sample, "sha256"), "temp")
            expect_stop("PIN", lambda: pin_file(sample, "sha256", "0" * 64, "temp"))
            missing = root / "absent-tmp"
            expect_stop(
                "TMP",
                lambda: require_tmpdir(["diamond", "blastp", "--tmpdir", str(missing)]),
            )
            present = root / "present-tmp"
            present.mkdir()
            if require_tmpdir(["diamond", "blastp", "--tmpdir", str(present)]) != present:
                raise Stop("TMP", "an existing tmpdir was rejected")
            fasta = root / "queries.faa"
            fasta.write_text(">WP_001026276.1 chaperonin\nMABC\nDEF\n>WP_OTHER x\nMMM\n", encoding="utf-8")
            records = read_fasta(fasta)
            if records[0] != ("WP_001026276.1", "WP_001026276.1 chaperonin", "MABCDEF"):
                raise Stop("QUERY", "the TE record parser changed the header or sequence")
            query = extract_query(records)
            written = root / "query.faa"
            write_one_record(query, written)
            if read_fasta(written) != [query]:
                raise Stop("QUERY", "the written query record changed")
            expect_stop("QUERY", lambda: extract_query(records + records))
            expect_stop("QUERY", lambda: extract_query([]))
            expect_stop("QUERY", lambda: write_one_record(("id", "id", ""), root / "empty.faa"))
            expect_stop("OUT", lambda: refuse_overlap(CONTEXT.parent))
            expect_stop("OUT", lambda: refuse_overlap(CONTEXT.parent / "nested"))
            refuse_overlap(root / "window-confirm-self-check")
            expect_stop("BUDGET", lambda: replicate_paths(root, 3))
            first_paths = replicate_paths(root, 1)
            second_paths = replicate_paths(root, 2)
            if first_paths == second_paths or first_paths[1] == second_paths[1]:
                raise Stop("REPLICATE", "the two searches share a tmpdir")

        stock = "\t".join([QUERY, SUBJECT, "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])
        other = "\t".join([QUERY, "sp|Q5GST6|CH10_WOLTR", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])
        lines = m8_lines((other + "\n").encode())
        if contains_stock_line(lines, stock) or pair_lines(lines):
            raise Stop("STOCK", "an absent stock line was accepted")
        both = m8_lines((other + "\n" + stock + "\n").encode())
        if not contains_stock_line(both, stock) or pair_lines(both) != [stock]:
            raise Stop("STOCK", "the stock line was missed")
        if one_stock_line(both) != stock:
            raise Stop("STOCK", "the single stock line changed")
        expect_stop("STOCK", lambda: one_stock_line(lines))
        expect_stop("STOCK", lambda: one_stock_line(both + [stock]))
        expect_stop("M8", lambda: m8_lines(b"short\n"))
        if pair_relation([], stock) != "present_versus_absent":
            raise Stop("LINE", "absence was not present_versus_absent")
        if pair_relation([stock], stock) != "twelve_fields" or pair_relation([other], stock) != "different_bytes":
            raise Stop("LINE", "pair equality changed")

        differed = finish(b"a\n", b"b\n", b"a\n", stock)
        if (
            differed["outcome"] != "nondeterminism"
            or differed["compared_to_original"]
            or differed["equals_original"] is not None
            or differed["relation"] is not None
            or differed["p_win"] is not None
            or differed["counterexample_stands"] is not None
            or differed["retried"]
            or differed["flag_changed"]
            or differed["further_embeddings"]
            or "new_pair_lines" in differed
        ):
            raise Stop("REPLICATE", "nondeterminism was scored against the saved out.m8")
        absent_body = (other + "\n").encode()
        stood = finish(absent_body, absent_body, absent_body, stock)
        if (
            not stood["counterexample_stands"]
            or stood["p_win"] is not False
            or stood["relation"] != "present_versus_absent"
            or stood["equals_original"] is not True
            or stood["contains_stock_line"]
        ):
            raise Stop("LINE", "a reproduced absence did not record P_win false")
        present_body = (stock + "\n").encode()
        retracted = finish(present_body, present_body, present_body, stock)
        if retracted["counterexample_stands"] or retracted["p_win"] is not None or retracted["outcome"] != "retracted":
            raise Stop("LINE", "a reproduced stock line was treated as the counterexample")
        changed = (other + "\n").encode()
        original = (stock + "\n").encode()
        missed = finish(changed, changed, original, stock)
        if (
            missed["outcome"] != "not_reproduced"
            or missed["p_win"] is not None
            or missed["counterexample_stands"] is not None
            or missed["equals_original"] is not False
            or missed["compared_to_original"] is not True
        ):
            raise Stop("LINE", "a disagreement with the saved out.m8 recorded P_win")
        different_line = "\t".join([QUERY, SUBJECT, "9", "2", "3", "4", "5", "6", "7", "8", "9", "10"])
        different_body = (different_line + "\n").encode()
        other_bytes = finish(different_body, different_body, different_body, stock)
        if other_bytes["relation"] != "different_bytes" or other_bytes["p_win"] is not False:
            raise Stop("LINE", "a different pair line was accepted as the stock line")

        calls = {"m": 0, "b": 0}

        def makedb() -> None:
            calls["m"] += 1

        def blast(replicate: int) -> bytes:
            calls["b"] += 1
            return b"out"

        expect_stop("PIN", lambda: search_twice(False, lambda: True, makedb, blast))
        if calls["m"] or calls["b"]:
            raise Stop("PIN", "a context hash mismatch started a search")
        calls["m"] = calls["b"] = 0
        expect_stop("CONTEXT", lambda: search_twice(True, lambda: False, makedb, blast))
        if calls["m"] != 1 or calls["b"] != 0:
            raise Stop("CONTEXT", "a changed context started blastp")
        calls["m"] = calls["b"] = 0
        answers = iter((True, False))
        expect_stop("CONTEXT", lambda: search_twice(True, lambda: next(answers), makedb, blast))
        if calls["m"] != 1 or calls["b"] != 1:
            raise Stop("CONTEXT", "a changed context started the second replicate")
        calls["m"] = calls["b"] = 0
        search_twice(True, lambda: True, makedb, lambda replicate: b"same")
        if calls["m"] != 1:
            raise Stop("EMBED", "makedb did not run once")
        budget = SearchBudget()
        budget.take()
        budget.take()
        stopped = expect_stop("BUDGET", budget.take)
        if stopped.reason != "refusing blastp 3; cap is 2":
            raise Stop("BUDGET", "blastp 3 was accepted")

        if state["context"] != 0 or state["diamond"] != 0:
            raise Stop("SELF", f"context_fasta_reads={state['context']} diamond={state['diamond']}")
        print(
            f"self-check ok replicates=2 context_fasta_reads={state['context']} diamond={state['diamond']}"
        )
        return 0
    except Stop as exc:
        print(f"self-check failed: {exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"self-check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        Path.open = real_open
        subprocess.run = real_run
        subprocess.Popen = real_popen


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    if len(argv) == 3:
        return run_confirmation(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/window/confirm/driver.py --self-check | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
