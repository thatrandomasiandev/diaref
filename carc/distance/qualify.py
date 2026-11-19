#!/usr/bin/env python3
"""S0 command distance. Stock blastp only. Not a Halo update and not a speedup.

Exit 2 with no result.json: missing or unreadable REGISTERED.json, the shared
checkout, a missing job id, or an output directory that is not a fresh
exploratory/distance-$SLURM_JOB_ID. Exit 2 with result.json and no DIAMOND:
registration hash mismatch or a binary, database, or W1 identity mismatch.
Exit 0: the measurements were written. Exit 1: an uncaught exception after
those refusals.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))

import contract as C  # noqa: E402

HALO_ROOT = "/scratch1/jjt_373/halo-carc"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
EXPLORATORY = "/scratch1/jjt_373/halo-carc/exploratory"
BINARY_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
DB_FASTA = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
DB_MD5 = "bc9d398533e6df582b563c6c03093bd0"
W1_QUERY = Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa")
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
TE_MD5_PREFIX = "a703200e"
TE_HASH_MAX = 5_000_000
TE_NAMED_HASH_MAX = 50_000_000
SKIP_DIR_NAMES = {".git", "diamond-src", "diamond-build"}
REGISTERED_FILES = (
    "carc/distance/PROTOCOL.md",
    "carc/distance/qualify.py",
    "carc/distance/distance.sbatch",
)
OUTFMT = (
    "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
)
THETA_NR = (
    "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", *OUTFMT, "--no-ranking",
)
THETA_NR_25 = (
    "--min-score", "40", "-k", "25", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", *OUTFMT, "--no-ranking",
)
THETA_25 = (
    "--min-score", "40", "-k", "25", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", *OUTFMT,
)
THETA_DEF = ("--threads", "2", *OUTFMT)
COMMANDS = (
    ("theta_nr", THETA_NR),
    ("theta_nr_25", THETA_NR_25),
    ("theta_25", THETA_25),
    ("theta_def", THETA_DEF),
)
PAIRS = (
    ("theta_nr", "theta_nr_25"),
    ("theta_nr_25", "theta_25"),
    ("theta_25", "theta_def"),
)
PREFIX_N = 25
ID_DELIMITERS = " \a\b\f\n\r\t\v\x01"
_BLOCK = re.compile(r"^Processing query block (\d+), reference block (\d+)/(\d+), shape (\d+)/(\d+)")
ASSUMPTIONS = {
    "O1": "open",
    "O8": "finite tests only",
    "O6": "global dependency undischarged",
    "claim": "measurement; not a speedup",
    "update": "halo.update is not called",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def diamond_id(header: str) -> str:
    for i, char in enumerate(header):
        if char in ID_DELIMITERS:
            return header[:i]
    return header


def write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def refuse(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def same_checkout(path: Path, shared: Path) -> bool:
    try:
        return path.resolve() == shared.resolve()
    except OSError:
        return str(path) == str(shared)


def query_ids(path: Path) -> tuple[list[str], bool]:
    ids: list[str] = []
    matches = True
    opener = gzip_open(path)
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.startswith(">"):
                continue
            header = line[1:].rstrip("\r\n")
            ident = diamond_id(header)
            ids.append(ident)
            if C.diamond_id(header) != ident:
                matches = False
    return ids, matches


def gzip_open(path: Path):
    if path.name.endswith(".gz"):
        return gzip.open
    return open


def coordinate_key(line: str):
    fields = line.split("\t")
    if len(fields) < 10:
        return None
    return (fields[0], fields[1], fields[6], fields[7], fields[8], fields[9])


def excess(left: Counter, right: Counter) -> list[str]:
    out: list[str] = []
    for line, count in left.items():
        extra = count - right.get(line, 0)
        if extra > 0:
            out.extend([line] * extra)
    return out


def write_text(path: Path, payload: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return sha256_bytes(payload)


def classify(left_lines: list[str], right_lines: list[str], dest: Path, out: Path) -> dict:
    left_counts, right_counts = Counter(left_lines), Counter(right_lines)
    multiset_equal = left_counts == right_counts
    order_equal = left_lines == right_lines
    record = {
        "multiset_equal": multiset_equal,
        "order_equal": order_equal,
        "reorder_only": multiset_equal and not order_equal,
        "missing_n": 0,
        "extra_n": 0,
        "value_changed_n": 0,
        "raw_missing_n": 0,
        "raw_extra_n": 0,
        "missing_path": None,
        "extra_path": None,
        "value_changed_path": None,
        "missing_sha256": None,
        "extra_sha256": None,
        "value_changed_sha256": None,
    }
    if multiset_equal:
        return record
    missing_pool = excess(left_counts, right_counts)
    extra_pool = excess(right_counts, left_counts)
    extra_by = defaultdict(list)
    unkeyed: list[str] = []
    for line in extra_pool:
        key = coordinate_key(line)
        if key is None:
            unkeyed.append(line)
        else:
            extra_by[key].append(line)
    for bucket in extra_by.values():
        bucket.sort()
    changed: list[tuple[str, str]] = []
    missing: list[str] = []
    for line in sorted(missing_pool):
        key = coordinate_key(line)
        bucket = extra_by.get(key) if key is not None else None
        if bucket:
            changed.append((line, bucket.pop(0)))
        else:
            missing.append(line)
    extra = sorted(unkeyed + [line for bucket in extra_by.values() for line in bucket])
    if len(missing) + len(changed) != len(missing_pool) or len(extra) + len(changed) != len(extra_pool):
        raise RuntimeError("pairing did not partition the multiset excess")
    record["raw_missing_n"] = len(missing_pool)
    record["raw_extra_n"] = len(extra_pool)
    record["missing_n"] = len(missing)
    record["extra_n"] = len(extra)
    record["value_changed_n"] = len(changed)
    dest.mkdir(parents=True, exist_ok=True)
    if missing:
        path = dest / "missing.txt"
        record["missing_sha256"] = write_text(path, ("".join(line + "\n" for line in missing)).encode())
        record["missing_path"] = str(path.resolve().relative_to(out.resolve()))
    if extra:
        path = dest / "extra.txt"
        record["extra_sha256"] = write_text(path, ("".join(line + "\n" for line in extra)).encode())
        record["extra_path"] = str(path.resolve().relative_to(out.resolve()))
    if changed:
        path = dest / "value_changed.jsonl"
        body = "".join(
            json.dumps({"left": left, "right": right, "key": list(coordinate_key(left) or ())}) + "\n"
            for left, right in changed
        )
        record["value_changed_sha256"] = write_text(path, body.encode())
        record["value_changed_path"] = str(path.resolve().relative_to(out.resolve()))
    return record


def rows_by_query(lines: list[str]) -> dict[str, list[str]]:
    grouped = defaultdict(list)
    for line in lines:
        grouped[line.split("\t", 1)[0]].append(line)
    return grouped


def distinct_ids(ids: list[str]) -> list[str]:
    return list(dict.fromkeys(ids))


def phi_report(ids: list[str], left_lines: list[str], right_lines: list[str]) -> dict:
    left, right = rows_by_query(left_lines), rows_by_query(right_lines)
    queries = distinct_ids(ids)
    known = set(queries)
    differ = [query for query in queries if left.get(query, []) != right.get(query, [])]
    denominator = len(queries)
    return {
        "numerator": len(differ),
        "denominator": denominator,
        "phi": (len(differ) / denominator) if denominator else None,
        "differ_ids": differ,
        "orphan_qseqids": sorted((set(left) | set(right)) - known),
        "duplicate_query_ids": sorted(query for query, count in Counter(ids).items() if count > 1),
        "query_records": len(ids),
    }


def prefix_report(ids: list[str], nr_lines: list[str], capped_lines: list[str]) -> dict:
    left, right = rows_by_query(nr_lines), rows_by_query(capped_lines)
    queries = distinct_ids(ids)
    known = set(queries)
    fail: list[str] = []
    shorter = 0
    for query in queries:
        full = left.get(query, [])
        got = right.get(query, [])
        if len(full) < PREFIX_N:
            shorter += 1
            expect = full
        else:
            expect = full[:PREFIX_N]
        if got != expect:
            fail.append(query)
    orphan_fail = []
    for query in sorted((set(left) | set(right)) - known):
        full = left.get(query, [])
        got = right.get(query, [])
        expect = full if len(full) < PREFIX_N else full[:PREFIX_N]
        if got != expect:
            orphan_fail.append(query)
    return {
        "fail_n": len(fail),
        "tested_n": len(queries),
        "shorter_than_25_n": shorter,
        "fail_ids": fail,
        "orphan_fail_n": len(orphan_fail),
        "orphan_fail_ids": orphan_fail,
    }


def load_m8(path: Path):
    if not path.is_file():
        return None
    text = path.read_bytes().decode("utf-8", "replace")
    return [line for line in text.splitlines() if line != ""]


def observe_log(log: str) -> dict:
    lines = log.splitlines()
    blocks = [tuple(map(int, match.groups())) for match in map(_BLOCK.match, lines) if match]
    return {
        "algorithm": sorted({line.split(":", 1)[1].strip() for line in lines if line.startswith("Algorithm:")}),
        "block_size": sorted({line.split("=", 1)[1].strip() for line in lines if line.startswith("Block size =")}),
        "targets": sorted({line.split(":", 1)[1].strip() for line in lines if line.startswith("#Target sequences to report")}),
        "query_blocks": sorted({block[0] for block in blocks}),
        "ref_blocks": [list(pair) for pair in sorted({(block[1], block[2]) for block in blocks})],
        "progress_lines": len(blocks),
    }


def check_log_verdict(log: str, tag: str) -> dict:
    observed = observe_log(log)
    try:
        facts = dict(C.check_log(log, tag))
    except C.ContractError as exc:
        return {"raised": True, "error": str(exc), "observed": observed}
    except Exception as exc:  # noqa: BLE001 — the verdict is the record
        return {"raised": True, "error": f"{type(exc).__name__}: {exc}", "observed": observed}
    facts["ref_blocks"] = [list(pair) for pair in facts.get("ref_blocks", [])]
    return {"raised": False, "facts": facts, "observed": observed}


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> dict:
    started = time.perf_counter()
    proc = subprocess.run([str(binary), *argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    elapsed = time.perf_counter() - started
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(proc.stderr)
    log = proc.stderr.decode("utf-8", "replace")
    record = {
        "argv": [str(binary), *argv],
        "returncode": proc.returncode,
        "seconds": elapsed,
        "log_path": str(log_path),
    }
    if proc.returncode != 0:
        record["stderr_tail"] = log[-400:]
    return record


def te_candidate(path: Path) -> dict | None:
    try:
        if not path.is_file():
            return None
        size = path.stat().st_size
    except OSError as exc:
        return {"error": f"{path}: {exc}"}
    named = path.name == "e1_q.faa"
    hashable = path.name.endswith((".faa", ".fasta", ".faa.gz", ".fasta.gz")) and size <= TE_HASH_MAX
    if not named and not hashable:
        return None
    digest = None
    if size <= TE_NAMED_HASH_MAX or hashable:
        try:
            digest = md5_file(path)
        except OSError as exc:
            return {"error": f"{path}: {exc}"}
    if named or (digest is not None and digest.startswith(TE_MD5_PREFIX)):
        try:
            resolved = str(path.resolve())
        except OSError:
            resolved = str(path)
        return {
            "path": resolved,
            "name": path.name,
            "size": size,
            "md5": digest,
            "by_name": named,
            "by_md5": bool(digest and digest.startswith(TE_MD5_PREFIX)),
        }
    return None


def find_te(root: Path) -> dict:
    if not root.is_dir():
        return {"status": "INPUT_ABSENT", "reason": "halo root is not a directory", "candidates": []}
    build = root / "build"
    found: dict[str, dict] = {}
    errors: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        try:
            if current.resolve() == build.resolve():
                dirnames[:] = []
                continue
        except OSError:
            dirnames[:] = []
            continue
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIR_NAMES]
        for name in filenames:
            item = te_candidate(current / name)
            if item is None:
                continue
            if "error" in item:
                errors.append(item["error"])
                continue
            found.setdefault(item["path"], item)
    candidates = [found[key] for key in sorted(found)]
    if not candidates:
        status = "INPUT_ABSENT"
    elif len(candidates) == 1:
        status = "PRESENT"
    else:
        status = "AMBIGUOUS"
    return {"status": status, "candidates": candidates, "walk_errors": errors}


def contract_record() -> dict:
    protocol_nr = list(THETA_NR)
    protocol_theta = [
        "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
        "--comp-based-stats", "1", "--threads", "2", *OUTFMT,
    ]
    return {
        "protocol_theta_nr": protocol_nr,
        "contract_THETA_NR": list(C.THETA_NR),
        "contract_THETA": list(C.THETA),
        "theta_nr_matches": list(C.THETA_NR) == protocol_nr,
        "theta_matches": list(C.THETA) == protocol_theta,
        "id_delimiters_match": C.ID_DELIMITERS == ID_DELIMITERS,
        "configs": sorted(C.CONFIGS),
    }


def registration(out: Path, doc: dict) -> int | None:
    path = ROOT / "carc/distance/REGISTERED.json"
    if not path.is_file():
        return refuse("carc/distance/REGISTERED.json is missing")
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return refuse(f"carc/distance/REGISTERED.json is unreadable: {exc}")
    if type(recorded) is not dict or type(recorded.get("sha256")) is not dict:
        doc["outcome"] = "REGISTRATION_MISMATCH"
        doc["error"] = "REGISTERED.json has no sha256 object"
        write_json(out / "result.json", doc)
        print(doc["error"], file=sys.stderr)
        return 2
    table = recorded["sha256"]
    missing = [rel for rel in REGISTERED_FILES if rel not in table]
    mismatched = []
    for rel, digest in table.items():
        file_path = ROOT / rel
        if not isinstance(digest, str) or not file_path.is_file() or sha256_file(file_path) != digest:
            mismatched.append(rel)
    if recorded.get("label") != "REGISTERED_DISTANCE" or missing or mismatched:
        doc["outcome"] = "REGISTRATION_MISMATCH"
        doc["error"] = {
            "label": recorded.get("label"),
            "missing": missing,
            "mismatched": mismatched,
        }
        doc["registration"] = {"label": recorded.get("label")}
        write_json(out / "result.json", doc)
        print("registration mismatch", file=sys.stderr)
        return 2
    doc["registration"] = {"label": recorded["label"], "sha256": table}
    return None


def identity(binary: Path) -> dict:
    found = {
        "binary": str(binary),
        "binary_sha256": sha256_file(binary) if binary.is_file() else None,
        "database": str(DB_FASTA),
        "database_md5": md5_file(DB_FASTA) if DB_FASTA.is_file() else None,
        "w1_query": str(W1_QUERY),
        "w1_md5": md5_file(W1_QUERY) if W1_QUERY.is_file() else None,
    }
    problems = []
    if found["binary_sha256"] != BINARY_SHA:
        problems.append("binary sha256")
    if found["database_md5"] != DB_MD5:
        problems.append("database md5")
    if found["w1_md5"] != W1_MD5:
        problems.append("W1 query md5")
    found["problems"] = problems
    return found


def blast_argv(db: Path, query: Path, m8: Path, tmp: Path, options: tuple[str, ...]) -> list[str]:
    return ["blastp", "--db", str(db), "--query", str(query), "--out", str(m8), "--tmpdir", str(tmp), *options]


def measure_workload(name: str, query: Path, binary: Path, out: Path, doc: dict) -> dict:
    work = out / name
    work.mkdir(parents=True)
    db = work / "db"
    record = {"query": str(query), "makedb": None, "commands": {}, "pairs": []}
    ids, id_match = query_ids(query)
    record["query_ids_match_contract"] = id_match
    record["query_records"] = len(ids)
    record["distinct_query_ids"] = len(distinct_ids(ids))
    makedb_argv = ["makedb", "--in", str(DB_FASTA), "--db", str(db), "--threads", "8"]
    makedb = run_diamond(binary, makedb_argv, work / "makedb.log")
    dmnd = work / "db.dmnd"
    makedb["dmnd_present"] = dmnd.is_file()
    if dmnd.is_file():
        makedb["dmnd_bytes"] = dmnd.stat().st_size
        makedb["dmnd_sha256"] = sha256_file(dmnd)
    record["makedb"] = makedb
    doc["workloads"][name] = record
    write_json(out / "result.json", doc)
    if makedb["returncode"] != 0 or not dmnd.is_file():
        record["searches"] = "not started"
        record["reason"] = "makedb did not produce db.dmnd"
        for left, right in PAIRS:
            record["pairs"].append({
                "left": left, "right": right, "compared": False, "reason": "makedb did not produce db.dmnd",
            })
        doc["workloads"][name] = record
        write_json(out / "result.json", doc)
        return record
    lines = {}
    for command, options in COMMANDS:
        m8 = work / f"{command}.m8"
        tmp = work / "tmp" / command
        tmp.mkdir(parents=True)
        argv = blast_argv(db, query, m8, tmp, options)
        ran = run_diamond(binary, argv, work / f"{command}.log")
        ran["check_log"] = check_log_verdict(
            (work / f"{command}.log").read_text(encoding="utf-8", errors="replace"), command,
        )
        parsed = load_m8(m8)
        ran["m8_present"] = parsed is not None
        ran["m8_lines"] = None if parsed is None else len(parsed)
        if parsed is not None:
            ran["m8_sha256"] = sha256_file(m8)
        lines[command] = parsed
        record["commands"][command] = ran
        doc["workloads"][name] = record
        write_json(out / "result.json", doc)
    for left_name, right_name in PAIRS:
        pair = {"left": left_name, "right": right_name}
        left_lines, right_lines = lines[left_name], lines[right_name]
        if left_lines is None or right_lines is None:
            pair["compared"] = False
            pair["reason"] = "missing m8"
        else:
            pair["compared"] = True
            pair["delta"] = classify(left_lines, right_lines, work / "delta" / f"{left_name}__{right_name}", out)
            pair["phi"] = phi_report(ids, left_lines, right_lines)
            if (left_name, right_name) == ("theta_nr", "theta_nr_25"):
                pair["prefix25"] = prefix_report(ids, left_lines, right_lines)
        record["pairs"].append(pair)
        doc["workloads"][name] = record
        write_json(out / "result.json", doc)
    return record


def instantiated_argv(query: Path, work: Path) -> dict:
    db = work / "db"
    commands = {}
    for command, options in COMMANDS:
        commands[command] = blast_argv(db, query, work / f"{command}.m8", work / "tmp" / command, options)
    return {
        "makedb": ["makedb", "--in", str(DB_FASTA), "--db", str(db), "--threads", "8"],
        "blastp": commands,
    }


def main() -> int:
    if len(sys.argv) != 3:
        return refuse("usage: qualify.py OUT DIAMOND")
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    if same_checkout(ROOT, Path(SHARED_CHECKOUT)):
        return refuse("refusing to run from the shared checkout")
    job = os.environ.get("SLURM_JOB_ID")
    if not job or not job.isdigit():
        return refuse("SLURM_JOB_ID is missing")
    if os.environ.get("HALO_ROOT") != HALO_ROOT:
        return refuse(f"HALO_ROOT must be {HALO_ROOT}")
    expected = Path(EXPLORATORY) / f"distance-{job}"
    try:
        ready = out.is_dir() and out.resolve() == expected.resolve() and not any(out.iterdir())
    except OSError:
        ready = False
    if not ready:
        return refuse("output directory must be an empty exploratory/distance-$SLURM_JOB_ID")
    doc = {
        "label": "COMMAND_DISTANCE",
        "outcome": None,
        "assumptions": ASSUMPTIONS,
        "seconds_are": "descriptive single-run walls. Not a speedup.",
        "job_id": job,
        "host": os.uname().nodename,
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "workloads": {},
    }
    stopped = registration(out, doc)
    if stopped is not None:
        return stopped
    doc["contract"] = contract_record()
    doc["identities"] = identity(binary)
    if doc["identities"]["problems"]:
        doc["outcome"] = "IDENTITY_MISMATCH"
        doc["te_search"] = find_te(Path(HALO_ROOT))
        write_json(out / "result.json", doc)
        print("identity mismatch: " + ", ".join(doc["identities"]["problems"]), file=sys.stderr)
        return 2
    doc["te_search"] = find_te(Path(HALO_ROOT))
    workloads = [("W1", W1_QUERY)]
    te_status = doc["te_search"]["status"]
    if te_status == "PRESENT":
        workloads.append(("TE", Path(doc["te_search"]["candidates"][0]["path"])))
    argv_doc = {
        "binary": str(binary),
        "workloads": {name: instantiated_argv(query, out / name) for name, query in workloads},
        "te_status": te_status,
    }
    write_json(out / "argv.json", argv_doc)
    doc["argv_json"] = "argv.json"
    write_json(out / "result.json", doc)
    try:
        for name, query in workloads:
            measure_workload(name, query, binary, out, doc)
        if te_status != "PRESENT":
            doc["workloads"]["TE"] = {"status": te_status, "candidates": doc["te_search"]["candidates"]}
        doc["outcome"] = "measured"
        write_json(out / "result.json", doc)
    except Exception:
        doc["outcome"] = "exception"
        doc["error"] = traceback.format_exc()
        try:
            write_json(out / "result.json", doc)
        except OSError:
            print(doc["error"], file=sys.stderr)
            return 1
        print(doc["error"], file=sys.stderr)
        return 1
    print("measured", te_status)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
