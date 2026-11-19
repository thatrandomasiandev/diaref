#!/usr/bin/env python3
"""DIAMOND --multiprocessing with the registered block sizes.

Twelve cells: theta_nr and theta_def, W1 and TE, P in {2, 4, 8}.
Out_mp starts workers only when the align_todo line count equals c(b).
Durations are wall_s. This driver does not divide them.

Usage:
  python3 -I carc/mp_chunked/driver.py --self-check
  python3 -I carc/mp_chunked/driver.py OUT DIAMOND
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# carc/shard/compare.py is imported and is not edited. halo/contract.py is not imported.
from carc.shard import compare  # noqa: E402

LABEL = "MP_CHUNKED"
SOURCE_COMMIT = "6dc57174369ba131d35a21db9735a48ac01e6610"
COMPARATOR = "carc/shard/compare.py"
PREDICTION_PATH = Path(__file__).resolve().parent / "PREDICTION.md"

SENTENCE_NR = (
    "Under theta_nr, d(Out_mp, Out_single), d(Out_mp, Out_multi), "
    "and d(Out_mp run 1, Out_mp run 2) are 0."
)
SENTENCE_DEF = (
    "Under theta_def, d(Out_mp, Out_single) may be >0, and d(Out_mp, Out_multi) is 0."
)
SENTENCE_RUN = "The theta_def run-to-run distance is recorded and is not predicted."
PREDICTION_SENTENCES = (SENTENCE_NR, SENTENCE_DEF, SENTENCE_RUN)

HALO_ROOT = Path("/scratch1/jjt_373/halo-carc")
SHARED_CHECKOUT = Path("/scratch1/jjt_373/halo-carc/checkout")
EXPLORATORY = HALO_ROOT / "exploratory"

BINARY_PATH = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"

REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
REFERENCE_N = 575748
REFERENCE_L = 209017843

WORKLOADS = (
    (
        "W1",
        Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
        "73885735a402007a416ddcc7ef8b694a",
    ),
    (
        "TE",
        Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "a703200e3967517b57f8f7469bb1bd8c",
    ),
)

# halo/contract.py THETA plus --no-ranking. Copied, not imported.
THETA_NR = (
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
)
# --threads 2 plus the THETA --outfmt arguments only.
THETA_DEF = (
    "--threads", "2",
    "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
)
COMMANDS = (("theta_nr", THETA_NR), ("theta_def", THETA_DEF))
# P with the block size whose registered ceiling is at least P.
PAIRS = ((2, "0.1"), (4, "0.05"), (8, "0.025"))
BLOCK_LETTERS = {"0.1": 100_000_000, "0.05": 50_000_000, "0.025": 25_000_000}
REGISTERED_C = {"0.1": 3, "0.05": 5, "0.025": 9}
REPEATS = 2
OUTFMT = (
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
)
_FASTA_SUFFIXES = (
    ".fasta", ".faa", ".fa", ".fna", ".fas", ".fastq",
    ".fasta.gz", ".faa.gz", ".fa.gz", ".gz",
)

_LAYOUT = re.compile(r"^(Algorithm:|Block size =|Processing query block )")
_ALIGN = re.compile(r"^align_todo_(\d{6})$")
_IN_SELF_CHECK = False
_DIAMOND_CALLED = False
_FASTA_READ = False


class Stop(Exception):
    def __init__(self, outcome: str, reason: str, detail: dict | None = None):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason
        self.detail = detail or {}


def digest(path: Path, algo: str) -> str | None:
    global _FASTA_READ
    if _IN_SELF_CHECK:
        _FASTA_READ = True
        raise Stop("SELF_CHECK", "self-check hashed a file")
    if not path.is_file():
        return None
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def count_fasta_records(path: Path) -> int:
    global _FASTA_READ
    if _IN_SELF_CHECK:
        _FASTA_READ = True
        raise Stop("SELF_CHECK", "self-check read a FASTA")
    count = 0
    with path.open("rb") as handle:
        for line in handle:
            if line.startswith(b">"):
                count += 1
    return count


def write_json(path: Path, payload: dict) -> None:
    text = json.dumps(payload, indent=1, sort_keys=True) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def seconds_since(start: float) -> float:
    """Duration of one invocation. This is not a ratio of two runs."""
    return round(time.monotonic() - start, 3)


def c_b(block: str, length: int = REFERENCE_L) -> int:
    """ceil(L / (b * 1e9)) with the registered letter counts."""
    if block not in BLOCK_LETTERS:
        raise Stop("CHUNK_FORMULA", f"no registered c(b) for {block}")
    letters = BLOCK_LETTERS[block]
    if letters <= 0 or length <= 0:
        raise Stop("CHUNK_FORMULA", f"c({block}) is undefined")
    return (length + letters - 1) // letters


def check_registered_c() -> None:
    if [name for name, _flags in COMMANDS] != ["theta_nr", "theta_def"]:
        raise Stop("FLAG_LIST", "command order is not theta_nr then theta_def")
    if [name for name, _path, _md5 in WORKLOADS] != ["W1", "TE"]:
        raise Stop("FLAG_LIST", "workload order is not W1 then TE")
    if list(PAIRS) != [(2, "0.1"), (4, "0.05"), (8, "0.025")]:
        raise Stop("FLAG_LIST", "P, b pairs changed")
    for block, registered in REGISTERED_C.items():
        found = c_b(block, REFERENCE_L)
        if found != registered:
            raise Stop("CHUNK_FORMULA", f"c({block})={found} != {registered}")


def check_flag_lists() -> None:
    for name, flags in COMMANDS:
        threads = [flags[i + 1] for i, token in enumerate(flags) if token == "--threads"]
        if threads != ["2"]:
            raise Stop("FLAG_LIST", f"{name} --threads is {threads}")
        if flags[flags.index("--outfmt"):][:2] != ("--outfmt", "6"):
            raise Stop("FLAG_LIST", f"{name} outfmt is not 6")
        fields = flags[flags.index("qseqid"):flags.index("bitscore") + 1]
        if fields != OUTFMT:
            raise Stop("FLAG_LIST", f"{name} outfmt fields differ from THETA")
    if "--no-ranking" not in THETA_NR or "-b" not in THETA_NR or "-k" not in THETA_NR:
        raise Stop("FLAG_LIST", "theta_nr is missing a THETA_NR flag")
    if THETA_NR[THETA_NR.index("-b") + 1] != "2.0":
        raise Stop("FLAG_LIST", "theta_nr Out_single lost -b 2.0")
    for banned in ("--no-ranking", "-k", "-b", "--min-score", "--comp-based-stats", "--motif-masking"):
        if banned in THETA_DEF:
            raise Stop("FLAG_LIST", f"theta_def contains {banned}")


def block_value(flags: tuple[str, ...] | list[str]) -> str | None:
    items = list(flags)
    if "--block-size" in items:
        raise Stop("FLAG_LIST", "argv uses --block-size")
    if "-b" not in items:
        return None
    return items[items.index("-b") + 1]


def flags_for(command: str, block: str | None) -> tuple[str, ...]:
    """Out_single uses block None. Out_multi and Out_mp pass the cell b."""
    base = dict(COMMANDS)[command]
    if block is None:
        if command == "theta_nr" and block_value(base) != "2.0":
            raise Stop("FLAG_LIST", "theta_nr Out_single lost -b 2.0")
        if command == "theta_def" and block_value(base) is not None:
            raise Stop("FLAG_LIST", "theta_def Out_single gained -b")
        return tuple(base)
    if block not in BLOCK_LETTERS:
        raise Stop("FLAG_LIST", f"unregistered b {block}")
    items = list(base)
    if "-b" in items:
        items[items.index("-b") + 1] = block
    else:
        at = items.index("--threads")
        items[at:at] = ["-b", block]
    if block_value(items) != block:
        raise Stop("FLAG_LIST", "cell -b was not set")
    if items.count("-b") != 1:
        raise Stop("FLAG_LIST", "cell -b is not a single argument")
    threads = [items[i + 1] for i, token in enumerate(items) if token == "--threads"]
    if threads != ["2"]:
        raise Stop("FLAG_LIST", "--threads left 2")
    return tuple(items)


def refuse_fasta_database(db: Path) -> None:
    """blastp --db is the makedb prefix. Query FASTA is a different argument."""
    if str(db) == str(REFERENCE) or db.name.lower().endswith(_FASTA_SUFFIXES) or db.suffix.lower() == ".dmnd":
        raise Stop("FASTA_REFUSED", f"blastp --db is not the makedb prefix: {db}")


def assert_blast_db(argv: list[str], db: Path) -> None:
    if len(argv) < 2 or argv[1] != "blastp":
        raise Stop("FLAG_LIST", "not blastp")
    if "--db" not in argv:
        raise Stop("FASTA_REFUSED", "blastp has no --db")
    got = Path(argv[argv.index("--db") + 1])
    if str(got) != str(db):
        raise Stop("FASTA_REFUSED", "blastp --db is not the makedb prefix")
    refuse_fasta_database(got)
    if str(REFERENCE) in argv:
        raise Stop("FASTA_REFUSED", "blastp argv contains the reference FASTA")
    threads = [argv[i + 1] for i, token in enumerate(argv) if token == "--threads"]
    if threads != ["2"]:
        raise Stop("FLAG_LIST", f"blastp --threads is {threads}")


def assert_block(argv: list[str], expected: str | None) -> None:
    found = block_value(argv)
    if found != expected:
        raise Stop("FLAG_LIST", f"block {found} != {expected}")


def blast_argv(binary: Path, db: Path, query: Path, out: Path, flags: tuple[str, ...]) -> list[str]:
    argv = [str(binary), "blastp", "--db", str(db), "--query", str(query), "--out", str(out), *flags]
    assert_blast_db(argv, db)
    return argv


def stock_argv(binary: Path, db: Path, query: Path, out: Path, flags: tuple[str, ...]) -> list[str]:
    argv = blast_argv(binary, db, query, out, flags)
    for token in argv:
        if token in ("--multiprocessing", "--mp-init", "--parallel-tmpdir", "--mp-recover", "--mp-query-chunk"):
            raise Stop("FLAG_LIST", "stock argv gained a multiprocessing flag")
    return argv


def init_argv(binary: Path, db: Path, query: Path, out: Path, flags: tuple[str, ...], parallel: Path) -> list[str]:
    return blast_argv(binary, db, query, out, flags) + [
        "--multiprocessing", "--mp-init", "--parallel-tmpdir", str(parallel),
    ]


def worker_argv(binary: Path, db: Path, query: Path, out: Path, flags: tuple[str, ...], parallel: Path) -> list[str]:
    argv = blast_argv(binary, db, query, out, flags) + [
        "--multiprocessing", "--parallel-tmpdir", str(parallel),
    ]
    if "--mp-init" in argv or "--mp-recover" in argv or "--mp-query-chunk" in argv:
        raise Stop("FLAG_LIST", "worker argv carries init, recover, or mp-query-chunk")
    return argv


def makedb_argv(binary: Path, db_prefix: Path) -> list[str]:
    argv = [str(binary), "makedb", "--in", str(REFERENCE), "--db", str(db_prefix), "--threads", "2"]
    if "-b" in argv or "--block-size" in argv:
        raise Stop("FLAG_LIST", "makedb received a block size")
    return argv


def run_one(argv: list[str], log_path: Path, cwd: Path) -> dict:
    global _DIAMOND_CALLED
    if _IN_SELF_CHECK:
        _DIAMOND_CALLED = True
        raise Stop("SELF_CHECK", "self-check called DIAMOND")
    if (cwd / "stop").exists():
        raise Stop("STOP_FILE", f"{cwd} contains a file named stop")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with log_path.open("wb") as handle:
        proc = subprocess.run(argv, cwd=str(cwd), stdout=handle, stderr=subprocess.STDOUT, check=False)
    return {
        "argv": argv,
        "returncode": proc.returncode,
        "wall_s": seconds_since(start),
        "log": str(log_path),
        "layout_lines": layout_lines(log_path),
    }


def launch_and_wait(specs: list[tuple[list[str], Path]], cwd: Path) -> list[dict]:
    """Start every process, then wait. An empty work stack does not block."""
    global _DIAMOND_CALLED
    if _IN_SELF_CHECK:
        _DIAMOND_CALLED = True
        raise Stop("SELF_CHECK", "self-check called DIAMOND")
    if (cwd / "stop").exists():
        raise Stop("STOP_FILE", f"{cwd} contains a file named stop")
    handles: list = []
    procs: list[subprocess.Popen] = []
    started: list[float] = []
    try:
        for argv, log_path in specs:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            handle = log_path.open("wb")
            handles.append(handle)
            procs.append(subprocess.Popen(argv, cwd=str(cwd), stdout=handle, stderr=subprocess.STDOUT))
            started.append(time.monotonic())
        records = []
        for proc, handle, (argv, log_path), start in zip(procs, handles, specs, started):
            returncode = proc.wait()
            handle.close()
            records.append({
                "argv": argv,
                "returncode": returncode,
                "wall_s": seconds_since(start),
                "log": str(log_path),
                "layout_lines": layout_lines(log_path),
            })
        return records
    except Exception:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
        for proc in procs:
            proc.wait()
        raise
    finally:
        for handle in handles:
            if not handle.closed:
                handle.close()


def layout_lines(path: Path) -> list[str]:
    if not path.is_file():
        return []
    found = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            text = line.rstrip("\n")
            if _LAYOUT.match(text):
                found.append(text)
            if len(found) >= 200:
                break
    return found


def align_todo(parallel: Path) -> tuple[list[int], list[str]]:
    """Six-digit align_todo files, the same selection as carc/mp/driver.py."""
    indexes: list[int] = []
    other: list[str] = []
    if not parallel.is_dir():
        return indexes, other
    for path in sorted(parallel.iterdir()):
        match = _ALIGN.match(path.name)
        if match:
            indexes.append(int(match.group(1)))
        elif path.name.startswith("align_todo"):
            other.append(path.name)
    return sorted(indexes), other


def nonempty_lines(path: Path) -> int:
    count = 0
    with path.open("rb") as handle:
        for line in handle:
            if line.strip():
                count += 1
    return count


def proceed_to_workers(parallel: Path, block: str) -> dict:
    """Reference-chunk count is the shared nonempty line count, not the file count.

    b is the cell value. This function does not replace it.
    """
    indexes, other = align_todo(parallel)
    rows = []
    for index in indexes:
        path = parallel / f"align_todo_{index:06d}"
        rows.append({"query_chunk": index, "lines": nonempty_lines(path)})
    counts = [row["lines"] for row in rows]
    uniform = bool(counts) and not other and all(item == counts[0] for item in counts)
    observed: int | list[int] = counts[0] if uniform else counts
    expected = c_b(block)
    return {
        "b": block,
        "c_b": expected,
        "observed_reference_chunks": observed,
        "uniform": uniform,
        "start_workers": bool(uniform and observed == expected),
        "query_chunk_indexes": indexes,
        "unparsed_align_todo": other,
        "reference_chunk_lines": rows,
    }


def start_mp_workers(gate: dict, launch):
    """Call launch only when the line count equals c(b)."""
    if gate.get("start_workers") is not True:
        return []
    return launch()


def chunk_path(out_prefix: Path, index: int) -> Path:
    return Path(f"{out_prefix}_{index:06d}")


def assemble(out_prefix: Path, indexes: list[int]) -> tuple[bytes | None, list[str]]:
    missing = []
    parts: list[bytes] = []
    for index in indexes:
        path = chunk_path(out_prefix, index)
        if not path.is_file():
            missing.append(str(path))
            continue
        parts.append(path.read_bytes())
    if missing or not indexes:
        return None, missing
    return b"".join(parts), []


def comparison(left: bytes, right: bytes, n_query: int) -> dict:
    delta = compare.multiset_delta(left, right)
    scored = compare.phi(left, right, n_query)
    if scored["denominator"] != n_query:
        raise Stop("COMPARATOR", "phi denominator differs from n_query")
    return {
        "missing": delta["missing"],
        "extra": delta["extra"],
        "value_changed": delta["value_changed"],
        "reorder_only": delta["reorder_only"],
        "d": delta["d"],
        "nu": delta["nu"],
        "ordered_equal": compare.ordered_equal(left, right),
        "phi": scored["phi"],
        "phi_numerator": scored["numerator"],
        "phi_denominator": scored["denominator"],
    }


def score(left: bytes | None, right: bytes | None, n_query: int, left_name: str, right_name: str) -> dict:
    if left is None or right is None:
        return {
            "compared": False,
            "left": left_name,
            "right": right_name,
            "reason": "body missing",
        }
    report = comparison(left, right, n_query)
    report["compared"] = True
    report["left"] = left_name
    report["right"] = right_name
    return report


def require_prediction(path: Path = PREDICTION_PATH) -> dict[str, str]:
    if not path.is_file():
        raise Stop("PREDICTION", f"PREDICTION.md is missing: {path}")
    text = path.read_text(encoding="utf-8")
    if re.search(r"unknown", text, re.IGNORECASE):
        raise Stop("PREDICTION", "PREDICTION.md contains unknown")
    lines = text.splitlines()
    missing = [sentence for sentence in PREDICTION_SENTENCES if sentence not in lines]
    if missing:
        raise Stop("PREDICTION", f"PREDICTION.md is missing {missing}")
    return {
        "theta_nr": SENTENCE_NR,
        "theta_def": SENTENCE_DEF,
        "theta_def_run_to_run": "not predicted",
    }


def judge(command: str, d_single: int, d_multi: int, d_run: int) -> dict:
    """Return the three distances unchanged. A run-to-run value stays on its own key."""
    distances = {
        "d_mp_single": d_single,
        "d_mp_multi": d_multi,
        "d_mp_run_to_run": d_run,
    }
    if command == "theta_nr":
        holds = d_single == 0 and d_multi == 0 and d_run == 0
        return {
            **distances,
            "prediction_holds": holds,
            "finding": not holds,
            "run_to_run_prediction": 0,
        }
    if command == "theta_def":
        holds = d_multi == 0
        return {
            **distances,
            "prediction_holds": holds,
            "finding": not holds,
            "d_against_single_prediction": "may be >0",
            "run_to_run_prediction": "not predicted",
        }
    raise Stop("PREDICTION", f"no prediction for {command}")


def apply_prediction(cell: dict) -> None:
    single = cell["versus_single"]
    multi = cell["versus_multi"]
    rerun = cell["run_to_run"]
    if cell["command"] == "theta_def":
        cell["run_to_run_prediction"] = "not predicted"
        cell["d_against_single_prediction"] = "may be >0"
        cell["d_against_multi_prediction"] = 0
    else:
        cell["run_to_run_prediction"] = 0
        cell["d_against_single_prediction"] = 0
        cell["d_against_multi_prediction"] = 0
    if not all(item.get("compared") for item in (single, multi, rerun)):
        cell["prediction_holds"] = None
        cell["finding"] = False
        cell["prediction_reason"] = "body missing"
        return
    judged = judge(cell["command"], single["d"], multi["d"], rerun["d"])
    if (
        judged["d_mp_single"] != single["d"]
        or judged["d_mp_multi"] != multi["d"]
        or judged["d_mp_run_to_run"] != rerun["d"]
    ):
        raise Stop("PREDICTION", "a distance was relabeled")
    cell["prediction_holds"] = judged["prediction_holds"]
    cell["finding"] = judged["finding"]
    cell["run_to_run_prediction"] = judged["run_to_run_prediction"]


def same_checkout(left: Path, right: Path) -> bool:
    try:
        return left.exists() and right.exists() and left.resolve() == right.resolve()
    except OSError:
        return False


def refuse_early(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def finish(out: Path, doc: dict, code: int) -> int:
    doc["ended"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write_json(out / "result.json", doc)
    if doc.get("outcome") not in (None, "running", "measured"):
        print(doc.get("outcome"), doc.get("reason", ""), file=sys.stderr)
        if "observed_reference_chunks" in doc:
            print(
                f"observed_reference_chunks={doc['observed_reference_chunks']} c_b={doc.get('c_b')}",
                file=sys.stderr,
            )
    return code


def pin_inputs(binary: Path) -> dict:
    global _FASTA_READ
    if _IN_SELF_CHECK:
        _FASTA_READ = True
        raise Stop("SELF_CHECK", "self-check read a FASTA")
    found = {
        "binary": str(binary),
        "binary_sha256": digest(binary, "sha256"),
        "reference": str(REFERENCE),
        "reference_md5": digest(REFERENCE, "md5"),
        "reference_n": REFERENCE_N,
        "reference_L": REFERENCE_L,
        "workloads": {},
    }
    problems = []
    if str(binary) != str(BINARY_PATH):
        problems.append("binary path")
    if found["binary_sha256"] != BINARY_SHA256:
        problems.append("binary sha256")
    if found["reference_md5"] != REFERENCE_MD5:
        problems.append("reference md5")
    for name, path, md5 in WORKLOADS:
        observed = digest(path, "md5")
        records = count_fasta_records(path) if path.is_file() else 0
        found["workloads"][name] = {"path": str(path), "md5": observed, "n_query": records}
        if observed != md5:
            problems.append(f"{name} md5")
        if records <= 0:
            problems.append(f"{name} has no FASTA records")
    found["problems"] = problems
    return found


def makedb(binary: Path, db_prefix: Path, log_path: Path) -> dict:
    global _DIAMOND_CALLED
    if _IN_SELF_CHECK:
        _DIAMOND_CALLED = True
        raise Stop("SELF_CHECK", "self-check called DIAMOND")
    argv = makedb_argv(binary, db_prefix)
    record = run_one(argv, log_path, log_path.parent)
    dmnd = Path(str(db_prefix) + ".dmnd")
    record["dmnd"] = str(dmnd)
    record["dmnd_present"] = dmnd.is_file()
    record["dmnd_sha256"] = digest(dmnd, "sha256")
    record["dmnd_bytes"] = dmnd.stat().st_size if dmnd.is_file() else None
    return record


def measure_stock(
    binary: Path,
    db: Path,
    query: Path,
    flags: tuple[str, ...],
    run_dir: Path,
    n_query: int,
    expected_block: str | None,
) -> tuple[dict, bytes | None]:
    run_dir.mkdir(parents=True, exist_ok=True)
    out = run_dir / "out.m8"
    argv = stock_argv(binary, db, query, out, flags)
    assert_block(argv, expected_block)
    start = time.monotonic()
    proc = run_one(argv, run_dir / "diamond.log", run_dir)
    body = out.read_bytes() if out.is_file() and proc["returncode"] == 0 else None
    record = {
        "wall_s": seconds_since(start),
        "b": expected_block,
        "process": proc,
        "body": str(out) if body is not None else None,
        "body_sha256": digest(out, "sha256") if body is not None else None,
        "body_bytes": None if body is None else len(body),
        "n_query": n_query,
        "complete": body is not None,
    }
    return record, body


def measure_mp(
    binary: Path,
    db: Path,
    query: Path,
    flags: tuple[str, ...],
    run_dir: Path,
    processes: int,
    block: str,
) -> tuple[dict, bytes | None]:
    run_dir.mkdir(parents=True, exist_ok=True)
    out = run_dir / "out.m8"
    parallel = run_dir / "parallel"
    init_list = init_argv(binary, db, query, out, flags, parallel)
    assert_block(init_list, block)
    start = time.monotonic()
    init = run_one(init_list, run_dir / "init.log", run_dir)
    gate = proceed_to_workers(parallel, block)
    if gate["b"] != block:
        raise Stop("FLAG_LIST", "chunk gate changed b")
    workers: list[dict] = []
    workers_started = False
    if init["returncode"] == 0:
        def launch() -> list[dict]:
            one = worker_argv(binary, db, query, out, flags, parallel)
            assert_block(one, block)
            specs = [(list(one), run_dir / f"worker-{i}.log") for i in range(processes)]
            return launch_and_wait(specs, run_dir)

        workers = start_mp_workers(gate, launch)
        workers_started = gate["start_workers"] is True
    indexes = gate["query_chunk_indexes"]
    body, missing = assemble(out, indexes) if workers_started else (None, [])
    complete = workers_started and body is not None and not missing and bool(indexes)
    if complete and body is not None:
        body_path = run_dir / "body.m8"
        body_path.write_bytes(body)
    else:
        body_path = None
        body = None
    master = out if out.is_file() else None
    record = {
        "wall_s": seconds_since(start),
        "P": processes,
        "b": block,
        "c_b": gate["c_b"],
        "init": init,
        "workers": workers,
        "workers_started": workers_started,
        "gate": gate,
        "worker_returncodes": [item["returncode"] for item in workers],
        "worker_argv_identical": (
            all(item["argv"] == workers[0]["argv"] for item in workers) if workers else None
        ),
        "query_chunk_indexes": indexes,
        "unparsed_align_todo": gate["unparsed_align_todo"],
        "reference_chunk_lines": gate["reference_chunk_lines"],
        "observed_reference_chunks": gate["observed_reference_chunks"],
        "missing_chunk_files": missing,
        "complete": complete,
        "body": None if body_path is None else str(body_path),
        "body_sha256": None if body is None else hashlib.sha256(body).hexdigest(),
        "body_bytes": None if body is None else len(body),
        "master_out": None if master is None else str(master),
        "master_out_bytes": None if master is None else master.stat().st_size,
    }
    return record, body


def stop_for_gate(record: dict, block: str) -> Stop:
    gate = record["gate"]
    observed = gate["observed_reference_chunks"]
    expected = gate["c_b"]
    if record["init"]["returncode"] != 0:
        outcome = "INIT_FAILED"
        reason = (
            f"init exited {record['init']['returncode']}; "
            f"observed reference chunks {observed}; c({block})={expected}"
        )
    else:
        outcome = "CHUNK_COUNT"
        reason = f"observed reference chunks {observed} != c({block})={expected}"
    return Stop(outcome, reason, gate)


def run_grid(out: Path, binary: Path, doc: dict) -> None:
    db_prefix = out / "db" / "sprot"
    db_prefix.parent.mkdir(parents=True, exist_ok=True)
    made = makedb(binary, db_prefix, out / "makedb.log")
    doc["makedb"] = made
    write_json(out / "result.json", doc)
    if made["returncode"] != 0 or not made["dmnd_present"]:
        raise Stop("MAKEDB_FAILED", "makedb did not produce the DMND file")
    refuse_fasta_database(db_prefix)
    counts = {name: doc["identities"]["workloads"][name]["n_query"] for name, _, _ in WORKLOADS}
    doc["singles"] = {}
    doc["cells"] = []
    for command, _base in COMMANDS:
        doc["singles"][command] = {}
        single_flags = flags_for(command, None)
        single_block = "2.0" if command == "theta_nr" else None
        for name, query, _md5 in WORKLOADS:
            n_query = counts[name]
            print(f"start {command} {name} Out_single", flush=True)
            base = out / command / name
            single, single_body = measure_stock(
                binary, db_prefix, query, single_flags, base / "single", n_query, single_block,
            )
            doc["singles"][command][name] = single
            write_json(out / "result.json", doc)
            for processes, block in PAIRS:
                cell_flags = flags_for(command, block)
                cell = {
                    "command": command,
                    "workload": name,
                    "P": processes,
                    "b": block,
                    "c_b": c_b(block),
                    "n_query": n_query,
                }
                print(f"start {command} {name} P={processes} b={block} Out_multi", flush=True)
                multi, multi_body = measure_stock(
                    binary, db_prefix, query, cell_flags,
                    base / f"p{processes}" / "multi", n_query, block,
                )
                cell["multi"] = multi
                bodies = []
                for repeat in range(1, REPEATS + 1):
                    print(f"start {command} {name} P={processes} b={block} Out_mp run {repeat}", flush=True)
                    record, body = measure_mp(
                        binary, db_prefix, query, cell_flags,
                        base / f"p{processes}" / f"run{repeat}", processes, block,
                    )
                    cell[f"run{repeat}"] = record
                    if not record["workers_started"]:
                        doc["cells"].append(cell)
                        doc["observed_reference_chunks"] = record["observed_reference_chunks"]
                        doc["c_b"] = record["c_b"]
                        doc["b"] = block
                        write_json(out / "result.json", doc)
                        raise stop_for_gate(record, block)
                    bodies.append(body)
                    print(
                        f"{command} {name} P={processes} b={block} run {repeat} "
                        f"init={record['init']['returncode']} workers={record['worker_returncodes']} "
                        f"reference_chunks={record['observed_reference_chunks']} c_b={record['c_b']}",
                        flush=True,
                    )
                cell["versus_single"] = score(bodies[0], single_body, n_query, "mp_run1", "single")
                cell["versus_multi"] = score(bodies[0], multi_body, n_query, "mp_run1", "multi")
                cell["run_to_run"] = score(bodies[0], bodies[1], n_query, "mp_run1", "mp_run2")
                apply_prediction(cell)
                doc["cells"].append(cell)
                write_json(out / "result.json", doc)


def self_check() -> int:
    global _IN_SELF_CHECK, _DIAMOND_CALLED, _FASTA_READ
    _IN_SELF_CHECK = True
    _DIAMOND_CALLED = False
    _FASTA_READ = False
    try:
        check_registered_c()
        check_flag_lists()
        for block, registered in REGISTERED_C.items():
            if c_b(block, 209017843) != registered:
                raise Stop("CHUNK_FORMULA", f"c({block}) != {registered}")
            if math.ceil(209017843 / (float(block) * 1e9)) != registered:
                raise Stop("CHUNK_FORMULA", f"ceil formula c({block}) != {registered}")
        loaded = require_prediction()
        if loaded["theta_nr"] != SENTENCE_NR or loaded["theta_def"] != SENTENCE_DEF:
            raise Stop("PREDICTION", "theta_nr lost the three-zero sentence")
        if loaded["theta_def_run_to_run"] != "not predicted":
            raise Stop("PREDICTION", "theta_def run-to-run received a prediction")
        text = PREDICTION_PATH.read_text(encoding="utf-8")
        if "unknown" in text.lower():
            raise Stop("PREDICTION", "PREDICTION.md contains unknown")
        if text.count("are 0.") != 1:
            raise Stop("PREDICTION", "theta_nr is not the only three-zero sentence")

        zeros = judge("theta_nr", 0, 0, 0)
        if not (zeros["prediction_holds"] and zeros["d_mp_single"] == 0 and zeros["d_mp_multi"] == 0 and zeros["d_mp_run_to_run"] == 0):
            raise Stop("PREDICTION", "theta_nr did not keep the three-zero prediction")
        if zeros["run_to_run_prediction"] != 0:
            raise Stop("PREDICTION", "theta_nr dropped the run-to-run prediction")
        drifted = judge("theta_nr", 0, 0, 4)
        if drifted["finding"] is not True or drifted["d_mp_single"] != 0 or drifted["d_mp_multi"] != 0 or drifted["d_mp_run_to_run"] != 4:
            raise Stop("PREDICTION", "theta_nr run-to-run was relabeled")

        allowed = judge("theta_def", 5, 0, 9)
        if allowed["prediction_holds"] is not True or allowed["run_to_run_prediction"] != "not predicted":
            raise Stop("PREDICTION", "theta_def predicted run-to-run")
        if allowed["d_mp_single"] != 5 or allowed["d_mp_multi"] != 0 or allowed["d_mp_run_to_run"] != 9:
            raise Stop("PREDICTION", "theta_def distances were relabeled")
        same_sign = judge("theta_def", 5, 0, 0)
        if same_sign["prediction_holds"] is not True or same_sign["run_to_run_prediction"] != "not predicted":
            raise Stop("PREDICTION", "theta_def run-to-run changed the prediction")
        failed = judge("theta_def", 5, 3, 9)
        if failed["finding"] is not True or failed["d_mp_multi"] != 3 or failed["d_mp_single"] != 5:
            raise Stop("PREDICTION", "theta_def multi failure was relabeled")
        if failed["run_to_run_prediction"] != "not predicted":
            raise Stop("PREDICTION", "theta_def failure invented a run-to-run prediction")

        row = b"q\ts\t100\t1\t0\t0\t1\t1\t1\t1\t0.0\t40\n"
        other = b"q\ts\t100\t1\t0\t0\t1\t1\t1\t1\t0.0\t41\n"
        same = score(row, row, 1, "mp_run1", "single")
        changed = score(row, other, 1, "mp_run1", "mp_run2")
        if same["d"] != 0 or changed["d"] == 0:
            raise Stop("COMPARATOR", "compare.multiset_delta did not score the fixture")
        cell = {
            "command": "theta_nr",
            "versus_single": dict(same),
            "versus_multi": dict(same),
            "run_to_run": dict(changed),
        }
        apply_prediction(cell)
        if cell["versus_single"]["d"] != 0 or cell["versus_multi"]["d"] != 0 or cell["run_to_run"]["d"] != changed["d"]:
            raise Stop("PREDICTION", "apply_prediction relabeled a distance")
        if cell["finding"] is not True or cell["run_to_run_prediction"] != 0:
            raise Stop("PREDICTION", "theta_nr finding dropped the three-zero prediction")
        def_cell = {
            "command": "theta_def",
            "versus_single": dict(changed),
            "versus_multi": dict(same),
            "run_to_run": dict(changed),
        }
        apply_prediction(def_cell)
        if def_cell["prediction_holds"] is not True or def_cell["run_to_run_prediction"] != "not predicted":
            raise Stop("PREDICTION", "theta_def cell predicted run-to-run")
        if def_cell["versus_single"]["d"] != changed["d"] or def_cell["run_to_run"]["d"] != changed["d"]:
            raise Stop("PREDICTION", "theta_def cell relabeled run-to-run onto single")
        if "coupling_class" in def_cell or "coupling_class" in def_cell["run_to_run"]:
            raise Stop("PREDICTION", "run-to-run was relabeled with a coupling class")

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            parallel = Path(tmp)
            (parallel / "align_todo_000000").write_text("0\n", encoding="utf-8")
            gate = proceed_to_workers(parallel, "0.1")
            launched: list[str] = []

            def spy():
                launched.append("worker")
                return ["worker"]

            workers = start_mp_workers(gate, spy)
            if gate["observed_reference_chunks"] != 1 or gate["c_b"] != 3 or gate["b"] != "0.1":
                raise Stop("CHUNK_COUNT", "count of 1 at b=0.1 was not recorded with c(b)=3")
            if gate["start_workers"] or workers or launched:
                raise Stop("CHUNK_COUNT", "chunk count 1 at b=0.1 started workers")
            if flags_for("theta_nr", gate["b"])[THETA_NR.index("-b") + 1] != "0.1":
                raise Stop("FLAG_LIST", "b was changed after the mismatch")

            matched = Path(tmp) / "matched"
            matched.mkdir()
            (matched / "align_todo_000000").write_text("0\n1\n2\n", encoding="utf-8")
            (matched / "align_todo_000001").write_text("0\n1\n2\n", encoding="utf-8")
            agree = proceed_to_workers(matched, "0.1")
            started: list[str] = []
            start_mp_workers(agree, lambda: started.append("ok") or ["ok"])
            if agree["observed_reference_chunks"] != 3 or agree["c_b"] != 3 or started != ["ok"]:
                raise Stop("CHUNK_COUNT", "three lines in each align_todo file did not equal c(0.1)")

            split = Path(tmp) / "split"
            split.mkdir()
            (split / "align_todo_000000").write_text("0\n", encoding="utf-8")
            (split / "align_todo_000001").write_text("0\n1\n2\n3\n4\n", encoding="utf-8")
            mixed = proceed_to_workers(split, "0.1")
            if mixed["start_workers"] or mixed["observed_reference_chunks"] != [1, 5] or mixed["b"] != "0.1":
                raise Stop("CHUNK_COUNT", "unequal line counts were forced to c(b)")

        if flags_for("theta_nr", None) != THETA_NR:
            raise Stop("FLAG_LIST", "theta_nr Out_single is not the registered command")
        if flags_for("theta_def", None) != THETA_DEF:
            raise Stop("FLAG_LIST", "theta_def Out_single is not the registered command")
        if "-b" in flags_for("theta_def", None):
            raise Stop("FLAG_LIST", "theta_def Out_single gained -b")
        for processes, block in PAIRS:
            nr = flags_for("theta_nr", block)
            df = flags_for("theta_def", block)
            if block_value(nr) != block or block_value(df) != block:
                raise Stop("FLAG_LIST", f"cell b {block} was not copied")
            if "--no-ranking" not in nr or "--no-ranking" in df or "-k" in df:
                raise Stop("FLAG_LIST", "cell flags edited the command beyond -b")
            if c_b(block) < processes:
                raise Stop("CHUNK_FORMULA", f"c({block}) is below P={processes}")
        db = Path("/scratch1/jjt_373/halo-carc/exploratory/mp-chunked-self/db/sprot")
        query = WORKLOADS[0][1]
        single = stock_argv(BINARY_PATH, db, query, Path("/tmp/out.m8"), flags_for("theta_nr", None))
        assert_block(single, "2.0")
        multi = stock_argv(BINARY_PATH, db, query, Path("/tmp/out.m8"), flags_for("theta_def", "0.05"))
        assert_block(multi, "0.05")
        if any(token in multi for token in ("--multiprocessing", "--mp-init", "--parallel-tmpdir")):
            raise Stop("FLAG_LIST", "Out_multi gained a multiprocessing flag")
        worker = worker_argv(
            BINARY_PATH, db, query, Path("/tmp/out.m8"), flags_for("theta_nr", "0.025"), Path("/tmp/par"),
        )
        assert_block(worker, "0.025")
        if "--mp-init" in worker or worker[-2] != "--parallel-tmpdir":
            raise Stop("FLAG_LIST", "worker argv is not the registered shape")
        made = makedb_argv(BINARY_PATH, db)
        if "-b" in made or made[-2:] != ["--threads", "2"]:
            raise Stop("FLAG_LIST", "makedb argv changed")
        try:
            refuse_fasta_database(REFERENCE)
        except Stop as exc:
            if exc.outcome != "FASTA_REFUSED":
                raise
        else:
            raise Stop("FASTA_REFUSED", "reference FASTA was accepted as blastp --db")
        try:
            refuse_fasta_database(Path("/tmp/proteins.fasta"))
        except Stop as exc:
            if exc.outcome != "FASTA_REFUSED":
                raise
        else:
            raise Stop("FASTA_REFUSED", "a FASTA database was accepted")
        source = Path(__file__).read_text(encoding="utf-8")
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")) and ("halo" in stripped or "contract" in stripped):
                raise Stop("FLAG_LIST", "driver imports halo or contract")
        token = "launch_and_wait" + "("
        if source.count(token) != 2:
            raise Stop("CHUNK_COUNT", "workers can start outside the chunk gate")
        shell = {
            "timing_claim": False,
            "novelty_claim": False,
            "closes_o1": False,
            "s3": False,
            "seconds_are": "descriptive wall_s of one invocation. Durations are not divided.",
        }
        if "speed" in json.dumps(shell).lower():
            raise Stop("FLAG_LIST", "result shell carries a speed field")
        if _DIAMOND_CALLED or _FASTA_READ:
            raise Stop("SELF_CHECK", "self-check called DIAMOND or read a FASTA")
    except Stop as exc:
        print(f"self-check failed: {exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    print(
        "self-check ok "
        "c(0.1)=3 c(0.05)=5 c(0.025)=9 "
        "chunk-count 1 at b=0.1 stops before workers "
        "theta_nr three distances are 0 "
        "theta_def run-to-run is not predicted"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-check"]:
        return self_check()
    if len(argv) != 2:
        return refuse_early("usage: driver.py OUT DIAMOND | driver.py --self-check")
    out = Path(argv[0])
    binary = Path(argv[1])
    if same_checkout(ROOT, SHARED_CHECKOUT) or str(ROOT) == str(SHARED_CHECKOUT):
        return refuse_early("refusing to run from the shared checkout")
    job = os.environ.get("SLURM_JOB_ID")
    if not job or not job.isdigit():
        return refuse_early("SLURM_JOB_ID is missing")
    expected = EXPLORATORY / f"mp-chunked-{job}"
    try:
        ready = out.is_dir() and out.resolve() == expected.resolve() and not any(out.iterdir())
    except OSError:
        ready = False
    if not ready:
        return refuse_early("output directory must be an empty exploratory/mp-chunked-$SLURM_JOB_ID")
    try:
        check_flag_lists()
        check_registered_c()
        predictions = require_prediction()
    except Stop as exc:
        print(exc.reason, file=sys.stderr)
        return 2
    doc = {
        "label": LABEL,
        "outcome": "running",
        "branch": "p2-pilots",
        "source_commit": SOURCE_COMMIT,
        "prior_job": "14380066",
        "timing_claim": False,
        "novelty_claim": False,
        "closes_o1": False,
        "s3": False,
        "seconds_are": "descriptive wall_s of one invocation. Durations are not divided.",
        "predictions": predictions,
        "registered_c": REGISTERED_C,
        "pairs": [{"P": processes, "b": block, "c_b": c_b(block)} for processes, block in PAIRS],
        "job_id": job,
        "host": os.uname().nodename,
        "cpus_per_task": os.environ.get("SLURM_CPUS_PER_TASK"),
        "mem_per_node": os.environ.get("SLURM_MEM_PER_NODE"),
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "comparator": COMPARATOR,
        "comparator_sha256": digest(ROOT / COMPARATOR, "sha256"),
        "commands": {
            "theta_nr_single": list(flags_for("theta_nr", None)),
            "theta_def_single": list(flags_for("theta_def", None)),
            "cells": {
                f"P{processes}": {
                    "theta_nr": list(flags_for("theta_nr", block)),
                    "theta_def": list(flags_for("theta_def", block)),
                }
                for processes, block in PAIRS
            },
        },
        "cells": [],
        "singles": {},
    }
    write_json(out / "result.json", doc)
    try:
        doc["identities"] = pin_inputs(binary)
        if doc["identities"]["problems"]:
            doc["outcome"] = "IDENTITY_MISMATCH"
            doc["reason"] = ", ".join(doc["identities"]["problems"])
            return finish(out, doc, 2)
        run_grid(out, binary, doc)
    except Stop as exc:
        doc["outcome"] = exc.outcome
        doc["reason"] = exc.reason
        if exc.detail:
            doc["stop"] = exc.detail
            doc["observed_reference_chunks"] = exc.detail.get("observed_reference_chunks")
            doc["c_b"] = exc.detail.get("c_b")
            doc["b"] = exc.detail.get("b")
        return finish(out, doc, 2)
    except Exception:
        doc["outcome"] = "DRIVER_ERROR"
        doc["reason"] = traceback.format_exc()
        return finish(out, doc, 1)
    doc["outcome"] = "measured"
    doc["cell_count"] = len(doc["cells"])
    doc["finding_count"] = sum(1 for cell in doc["cells"] if cell.get("finding"))
    return finish(out, doc, 0)


if __name__ == "__main__":
    sys.exit(main())
