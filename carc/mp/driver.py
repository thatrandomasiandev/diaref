#!/usr/bin/env python3
"""DIAMOND --multiprocessing against single-block stock.

Twelve cells: theta_nr and theta_def, W1 and TE, P in {2, 4, 8}. Each cell
runs the source init, then P worker processes, twice. Stock runs twice per
command and workload. Durations are wall_s. This driver does not divide them.

Usage: python3 -I carc/mp/driver.py OUT DIAMOND
"""
from __future__ import annotations

import hashlib
import json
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

# carc/bench/compare.py is not in this tree. These fields live here.
from carc.shard import compare  # noqa: E402

LABEL = "MP_PILOT"
PARENT = "24d7858459338cd67475be91c34058f4cdc62b9e"
BRANCH = "p2-pilots"
SOURCE_COMMIT = "6dc57174369ba131d35a21db9735a48ac01e6610"
COMPARATOR = "carc/shard/compare.py"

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
P_VALUES = (2, 4, 8)
REPEATS = 2
OUTFMT = (
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
)

_LAYOUT = re.compile(r"^(Algorithm:|Block size =|Processing query block )")
_ALIGN = re.compile(r"^align_todo_(\d{6})$")


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


def digest(path: Path, algo: str) -> str | None:
    if not path.is_file():
        return None
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def count_fasta_records(path: Path) -> int:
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
    for banned in ("--no-ranking", "-k", "-b", "--min-score", "--comp-based-stats", "--motif-masking"):
        if banned in THETA_DEF:
            raise Stop("FLAG_LIST", f"theta_def contains {banned}")


def blast_argv(binary: Path, db: Path, query: Path, out: Path, flags: tuple[str, ...]) -> list[str]:
    return [str(binary), "blastp", "--db", str(db), "--query", str(query), "--out", str(out), *flags]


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


def run_one(argv: list[str], log_path: Path, cwd: Path) -> dict:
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


def with_coupling(report: dict) -> dict:
    """A nonzero run-to-run d is C4. The run is kept."""
    report = dict(report)
    report["coupling_class"] = "C4" if report["d"] != 0 else None
    return report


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
    return code


def pin_inputs(binary: Path) -> dict:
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
    argv = [str(binary), "makedb", "--in", str(REFERENCE), "--db", str(db_prefix), "--threads", "2"]
    if "-b" in argv or "--block-size" in argv:
        raise Stop("FLAG_LIST", "makedb received a block size")
    record = run_one(argv, log_path, log_path.parent)
    dmnd = Path(str(db_prefix) + ".dmnd")
    record["dmnd"] = str(dmnd)
    record["dmnd_present"] = dmnd.is_file()
    record["dmnd_sha256"] = digest(dmnd, "sha256")
    record["dmnd_bytes"] = dmnd.stat().st_size if dmnd.is_file() else None
    return record


def measure_stock(binary: Path, db: Path, query: Path, flags: tuple[str, ...], run_dir: Path, n_query: int) -> tuple[dict, bytes | None]:
    run_dir.mkdir(parents=True, exist_ok=True)
    out = run_dir / "out.m8"
    start = time.monotonic()
    proc = run_one(stock_argv(binary, db, query, out, flags), run_dir / "diamond.log", run_dir)
    body = out.read_bytes() if out.is_file() and proc["returncode"] == 0 else None
    record = {
        "wall_s": seconds_since(start),
        "process": proc,
        "body": str(out) if body is not None else None,
        "body_sha256": digest(out, "sha256") if body is not None else None,
        "body_bytes": None if body is None else len(body),
        "n_query": n_query,
        "complete": body is not None,
    }
    return record, body


def measure_mp(binary: Path, db: Path, query: Path, flags: tuple[str, ...], run_dir: Path, processes: int) -> tuple[dict, bytes | None]:
    run_dir.mkdir(parents=True, exist_ok=True)
    out = run_dir / "out.m8"
    parallel = run_dir / "parallel"
    start = time.monotonic()
    init = run_one(init_argv(binary, db, query, out, flags, parallel), run_dir / "init.log", run_dir)
    indexes, other = align_todo(parallel) if init["returncode"] == 0 else ([], [])
    chunk_lines = []
    for index in indexes:
        path = parallel / f"align_todo_{index:06d}"
        chunk_lines.append({"query_chunk": index, "lines": nonempty_lines(path)})
    workers: list[dict] = []
    if init["returncode"] == 0:
        one = worker_argv(binary, db, query, out, flags, parallel)
        specs = [(list(one), run_dir / f"worker-{i}.log") for i in range(processes)]
        workers = launch_and_wait(specs, run_dir)
    body, missing = assemble(out, indexes) if init["returncode"] == 0 else (None, [])
    complete = (
        init["returncode"] == 0
        and not other
        and bool(indexes)
        and body is not None
        and not missing
    )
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
        "init": init,
        "workers": workers,
        "worker_returncodes": [item["returncode"] for item in workers],
        "worker_argv_identical": (
            all(item["argv"] == workers[0]["argv"] for item in workers) if workers else None
        ),
        "query_chunk_indexes": indexes,
        "unparsed_align_todo": other,
        "reference_chunk_lines": chunk_lines,
        "missing_chunk_files": missing,
        "complete": complete,
        "body": None if body_path is None else str(body_path),
        "body_sha256": None if body is None else hashlib.sha256(body).hexdigest(),
        "body_bytes": None if body is None else len(body),
        "master_out": None if master is None else str(master),
        "master_out_bytes": None if master is None else master.stat().st_size,
    }
    return record, body


def score(left: bytes | None, right: bytes | None, n_query: int, left_name: str, right_name: str, coupling: bool) -> dict:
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
    if coupling:
        report = with_coupling(report)
    return report


def run_grid(out: Path, binary: Path, doc: dict) -> None:
    db_prefix = out / "db" / "sprot"
    db_prefix.parent.mkdir(parents=True, exist_ok=True)
    made = makedb(binary, db_prefix, out / "makedb.log")
    doc["makedb"] = made
    write_json(out / "result.json", doc)
    if made["returncode"] != 0 or not made["dmnd_present"]:
        raise Stop("MAKEDB_FAILED", "makedb did not produce the DMND file")
    counts = {name: doc["identities"]["workloads"][name]["n_query"] for name, _, _ in WORKLOADS}
    doc["stocks"] = {}
    doc["cells"] = []
    for command, flags in COMMANDS:
        doc["stocks"][command] = {}
        for name, query, _md5 in WORKLOADS:
            n_query = counts[name]
            print(f"start {command} {name} stock", flush=True)
            base = out / command / name
            run1, body1 = measure_stock(binary, db_prefix, query, flags, base / "stock" / "run1", n_query)
            run2, body2 = measure_stock(binary, db_prefix, query, flags, base / "stock" / "run2", n_query)
            pair = score(body1, body2, n_query, "stock_run1", "stock_run2", False)
            if pair.get("compared") and pair.get("d", 0) != 0:
                pair["determinism"] = "DETERMINISM_FAILURE"
            else:
                pair["determinism"] = None
            doc["stocks"][command][name] = {
                "n_query": n_query,
                "run1": run1,
                "run2": run2,
                "stock_vs_stock": pair,
            }
            write_json(out / "result.json", doc)
            print(
                f"{command} {name} stock returncodes={run1['process']['returncode']},{run2['process']['returncode']}",
                flush=True,
            )
            for processes in P_VALUES:
                cell = {
                    "command": command,
                    "workload": name,
                    "P": processes,
                    "n_query": n_query,
                }
                bodies = []
                for repeat in range(1, REPEATS + 1):
                    print(f"start {command} {name} P={processes} run {repeat}", flush=True)
                    record, body = measure_mp(
                        binary, db_prefix, query, flags,
                        base / f"p{processes}" / f"run{repeat}", processes,
                    )
                    cell[f"run{repeat}"] = record
                    bodies.append(body)
                    print(
                        f"{command} {name} P={processes} run {repeat} "
                        f"init={record['init']['returncode']} workers={record['worker_returncodes']}",
                        flush=True,
                    )
                cell["versus_stock"] = score(body1, bodies[0], n_query, "stock_run1", "mp_run1", False)
                cell["versus_stock_run2"] = score(body1, bodies[1], n_query, "stock_run1", "mp_run2", False)
                cell["run_to_run"] = score(bodies[0], bodies[1], n_query, "mp_run1", "mp_run2", True)
                doc["cells"].append(cell)
                write_json(out / "result.json", doc)


def main() -> int:
    if len(sys.argv) != 3:
        return refuse_early("usage: driver.py OUT DIAMOND")
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    if same_checkout(ROOT, SHARED_CHECKOUT) or str(ROOT) == str(SHARED_CHECKOUT):
        return refuse_early("refusing to run from the shared checkout")
    job = os.environ.get("SLURM_JOB_ID")
    if not job or not job.isdigit():
        return refuse_early("SLURM_JOB_ID is missing")
    expected = EXPLORATORY / f"mp-{job}"
    try:
        ready = out.is_dir() and out.resolve() == expected.resolve() and not any(out.iterdir())
    except OSError:
        ready = False
    if not ready:
        return refuse_early("output directory must be an empty exploratory/mp-$SLURM_JOB_ID")
    try:
        check_flag_lists()
    except Stop as exc:
        print(exc.reason, file=sys.stderr)
        return 2
    doc = {
        "label": LABEL,
        "outcome": "running",
        "registration_parent": PARENT,
        "branch": BRANCH,
        "source_commit": SOURCE_COMMIT,
        "timing_claim": False,
        "seconds_are": "descriptive wall_s of one invocation. Durations are not divided.",
        "job_id": job,
        "host": os.uname().nodename,
        "cpus_per_task": os.environ.get("SLURM_CPUS_PER_TASK"),
        "mem_per_node": os.environ.get("SLURM_MEM_PER_NODE"),
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "comparator": COMPARATOR,
        "comparator_sha256": digest(ROOT / COMPARATOR, "sha256"),
        "commands": {name: list(flags) for name, flags in COMMANDS},
        "cells": [],
        "stocks": {},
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
        return finish(out, doc, 2)
    except Exception:
        doc["outcome"] = "DRIVER_ERROR"
        doc["reason"] = traceback.format_exc()
        return finish(out, doc, 1)
    doc["outcome"] = "measured"
    doc["cell_count"] = len(doc["cells"])
    return finish(out, doc, 0)


if __name__ == "__main__":
    sys.exit(main())
