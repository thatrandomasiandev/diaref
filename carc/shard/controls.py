#!/usr/bin/env python3
"""S2 controls. These are measurements.

A failed expectation is written into the result. The command is not changed
and the search is not repeated. Seconds are descriptive. There is no speed claim.

O1 stays open. O8 stays open. The undischarged global-dependency part of O6
stays open. Development data does not close O1.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parents[2]
_PATHS = [str(ROOT), str(ROOT / "engineering"), str(ROOT / "halo")]
for _entry in _PATHS:
    while _entry in sys.path:
        sys.path.remove(_entry)
sys.path[:0] = _PATHS

import fast_update as F  # noqa: E402
import contract  # noqa: E402
from carc.shard import compare, split  # noqa: E402

BEFORE = 16
AFTER = 32
KS = (2, 4, 8)
BLOCK_COUNTS = (2, 4, 8)
MODES = ("halo-off", "unpinned", "multiblock", "naive", "dependency")
WORKLOAD_ORDER = ("W1", "TE", "TQ")

BINARY = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"

REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
REFERENCE_N = 575748

WORKLOADS = {
    "W1": {
        "path": Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
        "md5": "73885735a402007a416ddcc7ef8b694a",
        "sha256": "b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643",
        "bytes": None,
    },
    "TE": {
        "path": Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "sha256": "93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8",
        "bytes": 114470,
    },
    "TQ": {
        "path": Path("/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa"),
        "md5": "32d2d414cc393336a9f1d05aff3f51c9",
        "sha256": "e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847",
        "bytes": None,
    },
}

FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}

WORKLOAD_ALIASES = {
    "W1": "W1",
    "W_1": "W1",
    "TE": "TE",
    "T_E": "TE",
    "TQ": "TQ",
    "T_Q": "TQ",
}

_BLOCK = re.compile(r"^Processing query block (\d+), reference block (\d+)/(\d+)")
M8_EVALUE = 10
M8_BITSCORE = 11
M8_WIDTH = 12


class Stop(Exception):
    """A control stops. ``document`` is written when an output directory exists."""

    def __init__(self, outcome: str, problem: str, code: int, document: dict | None = None) -> None:
        super().__init__(f"{outcome} {problem}")
        self.outcome = outcome
        self.problem = problem
        self.code = code
        self.document = document


class DiamondFailure(Exception):
    """The binary returned nonzero. The command is not rewritten."""

    def __init__(self, returncode: int, tail: str) -> None:
        super().__init__(f"diamond exited {returncode}: {tail}")
        self.returncode = returncode
        self.tail = tail


def file_digest(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1 << 20)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def check_frozen() -> dict[str, str]:
    """Hash the four protected sources. Mismatch is not an input pin."""
    observed: dict[str, str] = {}
    for relative, expected in FROZEN.items():
        path = ROOT / relative
        if not path.is_file():
            raise Stop("PROTECTED_HASH", relative, 1)
        try:
            observed[relative] = file_digest(path, "sha256")
        except OSError as exc:
            raise Stop("PROTECTED_HASH", relative, 1) from exc
        if observed[relative] != expected:
            raise Stop("PROTECTED_HASH", relative, 1)
    return observed


def base_document(mode: str) -> dict:
    return {
        "label": "S2_CONTROLS",
        "mode": mode,
        "outcome": None,
        "development_data": True,
        "exact_is_not_O1": True,
        "open": {
            "O1": "open",
            "O8": "open",
            "O6": "global dependency undischarged",
        },
        "workloads": {name: "development" for name in WORKLOAD_ORDER},
        "seconds": {},
        "cells": [],
        "stocks": [],
        "stop_reason": None,
        "note": (
            "Failed expectations are findings. The command was not changed and "
            "was not rerun. Seconds are descriptive."
        ),
    }


def write_result(out: Path, document: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(document, indent=2, sort_keys=True) + "\n"
    temporary = out / "result.json.tmp"
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(out / "result.json")


def prepare_output_dir(path: Path) -> Path:
    if path.exists():
        raise Stop("INVALID_INPUT", "output directory exists", 2)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.mkdir(exist_ok=False)
    return path


def require_file(path: Path, name: str) -> None:
    if not path.is_file():
        raise Stop("INVALID_INPUT", name, 2)
    try:
        path.stat()
    except OSError as exc:
        raise Stop("INVALID_INPUT", name, 2) from exc


def require_binary(argv_path: Path) -> None:
    require_file(argv_path, "binary")
    require_file(BINARY, "binary")
    try:
        if argv_path.resolve() != BINARY.resolve():
            raise Stop("INVALID_INPUT", "binary", 2)
        if file_digest(BINARY, "sha256") != BINARY_SHA256:
            raise Stop("INVALID_INPUT", "binary", 2)
    except OSError as exc:
        raise Stop("INVALID_INPUT", "binary", 2) from exc


def require_digest(path: Path, name: str, md5: str, sha256: str, nbytes: int | None) -> None:
    require_file(path, name)
    try:
        if nbytes is not None and path.stat().st_size != nbytes:
            raise Stop("INVALID_INPUT", name, 2)
        if file_digest(path, "md5") != md5:
            raise Stop("INVALID_INPUT", name, 2)
        if file_digest(path, "sha256") != sha256:
            raise Stop("INVALID_INPUT", name, 2)
    except OSError as exc:
        raise Stop("INVALID_INPUT", name, 2) from exc


def load_reference() -> list[tuple[str, str, str]]:
    require_file(REFERENCE, "reference")
    try:
        if file_digest(REFERENCE, "md5") != REFERENCE_MD5:
            raise Stop("INVALID_INPUT", "reference", 2)
    except OSError as exc:
        raise Stop("INVALID_INPUT", "reference", 2) from exc
    records = F.read_fasta_fast(REFERENCE)
    if len(records) != REFERENCE_N:
        raise Stop("INVALID_INPUT", "reference", 2)
    try:
        contract.check_records(records, "reference", hashes=True)
    except contract.ContractError as exc:
        raise Stop("INVALID_INPUT", "reference", 2) from exc
    return records


def load_query(name: str) -> list[tuple[str, str, str]]:
    spec = WORKLOADS[name]
    require_digest(spec["path"], name, spec["md5"], spec["sha256"], spec["bytes"])
    records = F.read_fasta_fast(spec["path"])
    if not records:
        raise Stop("INVALID_INPUT", name, 2)
    try:
        contract.check_records(records, name, hashes=False)
    except contract.ContractError as exc:
        raise Stop("INVALID_INPUT", name, 2) from exc
    return records


def load_cuts(path: Path) -> dict:
    if not path.is_file():
        raise Stop("INVALID_INPUT", "cuts", 2)
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Stop("INVALID_INPUT", "cuts", 2) from exc
    if not isinstance(document, dict) or document.get("outcome") != "cuts":
        raise Stop("INVALID_INPUT", "cuts", 2)
    return document


def cut_block(document: dict, rule: str, k: int) -> dict:
    table = document.get(rule)
    if not isinstance(table, dict):
        raise Stop("INVALID_INPUT", "cuts", 2)
    block = table.get(str(k))
    if not isinstance(block, dict):
        raise Stop("INVALID_INPUT", "cuts", 2)
    return block


def shard_ranges(block: dict, n: int, k: int) -> list[tuple[int, int]]:
    """Use the ranges stored with the cut. Do not choose another boundary."""
    raw = block.get("ranges")
    if not isinstance(raw, list) or len(raw) != k:
        raise Stop("INVALID_INPUT", "cuts", 2)
    ranges: list[tuple[int, int]] = []
    for item in raw:
        if (
            not isinstance(item, list)
            or len(item) != 2
            or type(item[0]) is not int
            or type(item[1]) is not int
        ):
            raise Stop("INVALID_INPUT", "cuts", 2)
        ranges.append((item[0], item[1]))
    if ranges[0][0] != 0 or ranges[-1][1] != n:
        raise Stop("INVALID_INPUT", "cuts", 2)
    for index, (start, end) in enumerate(ranges):
        if start >= end:
            raise Stop("INVALID_INPUT", "cuts", 2)
        if index and ranges[index - 1][1] != start:
            raise Stop("INVALID_INPUT", "cuts", 2)
    return ranges


def sum_h_of(block: dict) -> int:
    value = block.get("sum_h")
    if type(value) is not int or value < 0:
        raise Stop("INVALID_INPUT", "cuts", 2)
    return value


def letter_prefix(records: list[tuple[str, str, str]]) -> list[int]:
    prefix = [0]
    total = 0
    for record in records:
        length = len(record[2])
        if length <= 0:
            raise RuntimeError("block simulation saw an empty sequence")
        total += length
        prefix.append(total)
    if total != split.letter_total(records):
        raise RuntimeError("letter prefix does not match split.letter_total")
    return prefix


def simulated_blocks(prefix: list[int], max_letters: int) -> int:
    """SequenceFile::load_twopass: include the next record while letters < max_letters.

    ``max_letters`` is ``int(chunk_size * 1e9)``, the truncation the binary logs.
    A record that crosses the threshold ends the block and is included in it.
    """
    if max_letters <= 0:
        raise ValueError("max_letters must be positive")
    n = len(prefix) - 1
    index = 0
    blocks = 0
    while index < n:
        letters = 0
        start = index
        while index < n and letters < max_letters:
            letters += prefix[index + 1] - prefix[index]
            index += 1
        if index == start:
            raise RuntimeError("load_twopass made no progress")
        blocks += 1
    return blocks


def b_text_of(max_letters: int) -> str:
    return format(max_letters / 1e9, ".12g")


def round_trips(max_letters: int) -> bool:
    text = b_text_of(max_letters)
    return int(float(text) * 1e9) == max_letters


def choose_block(prefix: list[int], blocks: int) -> dict:
    """Search integer max_letters upward from L // (B + 1). Do not rerun DIAMOND.

    Among values whose simulated block count is ``blocks``, pick the one closest
    to ``L // blocks`` whose ``-b`` text round-trips.
    """
    total = prefix[-1]
    start = total // (blocks + 1)
    if start < 1:
        start = 1
    target = total // blocks
    if start > total or simulated_blocks(prefix, start) < blocks:
        return {"ok": False, "outcome": "no_block_size", "start": start, "target": target}

    def smallest_at_most() -> int | None:
        left, right = start, total
        found = None
        while left <= right:
            mid = (left + right) // 2
            if simulated_blocks(prefix, mid) <= blocks:
                found = mid
                right = mid - 1
            else:
                left = mid + 1
        return found

    def largest_at_least() -> int | None:
        left, right = start, total
        found = None
        while left <= right:
            mid = (left + right) // 2
            if simulated_blocks(prefix, mid) >= blocks:
                found = mid
                left = mid + 1
            else:
                right = mid - 1
        return found

    low = smallest_at_most()
    high = largest_at_least()
    if (
        low is None
        or high is None
        or low > high
        or simulated_blocks(prefix, low) != blocks
        or simulated_blocks(prefix, high) != blocks
        or simulated_blocks(prefix, (low + high) // 2) != blocks
    ):
        return {"ok": False, "outcome": "no_block_size", "start": start, "target": target}
    if target < low:
        origin = low
    elif target > high:
        origin = high
    else:
        origin = target
    span = max(origin - low, high - origin)
    chosen = None
    for distance in range(span + 1):
        picks = (origin,) if distance == 0 else (origin - distance, origin + distance)
        for candidate in picks:
            if low <= candidate <= high and round_trips(candidate):
                chosen = candidate
                break
        if chosen is not None:
            break
    if chosen is None or simulated_blocks(prefix, chosen) != blocks:
        return {"ok": False, "outcome": "no_block_size", "start": start, "target": target, "low": low, "high": high}
    text = b_text_of(chosen)
    if int(float(text) * 1e9) != chosen:
        return {"ok": False, "outcome": "no_block_size", "start": start, "target": target}
    return {
        "ok": True,
        "max_letters": chosen,
        "b": text,
        "target": target,
        "start": start,
        "low": low,
        "high": high,
    }


def replace_b(theta: list[str], text: str) -> list[str]:
    replaced = False
    out: list[str] = []
    index = 0
    while index < len(theta):
        if theta[index] == "-b":
            if index + 1 >= len(theta):
                raise RuntimeError("theta -b has no value")
            if not replaced:
                out.extend(["-b", text])
                replaced = True
            index += 2
            continue
        out.append(theta[index])
        index += 1
    if not replaced:
        out = ["-b", text, *out]
    return out


def command_theta(name: str, b_text: str | None, letters: int | None) -> list[str]:
    """Copy a command. ``letters`` is full-reference L, or None when --dbsize is omitted."""
    if name == "theta_nr":
        theta = list(contract.THETA_NR)
        if "--no-ranking" not in theta:
            raise RuntimeError("contract.THETA_NR has no --no-ranking")
        k_at = theta.index("-k")
        if theta[k_at + 1] != "0":
            raise RuntimeError("contract.THETA_NR -k is not 0")
    elif name == "theta_def":
        outfmt = contract.THETA.index("--outfmt")
        theta = ["--threads", "2", *contract.THETA[outfmt:]]
        if "--no-ranking" in theta or "-b" in theta or "-k" in theta:
            raise RuntimeError("theta_def picked up a flag it must not carry")
    else:
        raise ValueError(name)
    if b_text is not None:
        theta = replace_b(theta, b_text)
    elif name == "theta_def" and "-b" in theta:
        raise RuntimeError("theta_def single-block must not set -b")
    if letters is not None:
        theta = [*theta, "--dbsize", str(letters)]
    if name == "theta_def" and "--no-ranking" in theta:
        raise RuntimeError("theta_def must not include --no-ranking")
    return theta


def run_diamond(binary: Path, argv: list, log_path: Path | None) -> str:
    completed = subprocess.run(
        [str(binary), *[str(arg) for arg in argv]],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_bytes(completed.stderr)
    text = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode != 0:
        raise DiamondFailure(completed.returncode, text[-400:])
    return text


def makedb(binary: Path, fasta: Path, db_prefix: Path) -> float:
    db_prefix.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    run_diamond(
        binary,
        ["makedb", "--in", fasta, "--db", db_prefix, "--threads", "8"],
        db_prefix.parent / f"{db_prefix.name}.makedb.log",
    )
    return time.perf_counter() - started


def blast(binary: Path, db_prefix: Path, query: Path, out: Path, theta: list[str]) -> tuple[str, float]:
    out.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    log = run_diamond(
        binary,
        ["blastp", "--db", db_prefix, "--query", query, "--out", out, "--tmpdir", out.parent, *theta],
        out.with_suffix(".log"),
    )
    return log, time.perf_counter() - started


def parse_progress(log: str) -> dict:
    """``processed`` is the number of distinct reference-block indices. ``denominator`` is n."""
    seen: set[int] = set()
    ordered: list[int] = []
    denominators: list[int] = []
    sizes: list[str] = []
    for line in log.splitlines():
        match = _BLOCK.match(line)
        if match:
            index = int(match.group(2))
            denominators.append(int(match.group(3)))
            if index not in seen:
                seen.add(index)
                ordered.append(index)
        if line.startswith("Block size ="):
            sizes.append(line.split("=", 1)[1].strip())
    unique = sorted(set(denominators))
    if len(unique) == 1:
        denominator: int | list[int] | None = unique[0]
    elif unique:
        denominator = unique
    else:
        denominator = None
    return {
        "processed": len(seen),
        "processed_ids": ordered,
        "denominator": denominator,
        "block_size": sizes,
    }


def lines_to_body(lines: list[str]) -> bytes:
    if not lines:
        return b""
    return ("".join(f"{line}\n" for line in lines)).encode("utf-8")


def add_seconds(document: dict, stage: str, elapsed: float) -> None:
    seconds = document["seconds"]
    seconds[stage] = seconds.get(stage, 0.0) + elapsed


def reference_database(binary: Path, work: Path, document: dict) -> Path:
    prefix = work / "refdb"
    elapsed = makedb(binary, REFERENCE, prefix)
    add_seconds(document, "makedb", elapsed)
    return prefix


def stop_diamond(document: dict, record: dict, exc: DiamondFailure, collection: str) -> NoReturn:
    record["outcome"] = "EXECUTION_FAILURE"
    record["diamond_returncode"] = exc.returncode
    record["diamond_tail"] = exc.tail
    document[collection].append(record)
    document["outcome"] = "EXECUTION_FAILURE"
    document["stop_reason"] = "diamond"
    raise Stop("EXECUTION_FAILURE", "diamond", 1, document) from exc


def stop_m8(document: dict, record: dict, exc: ValueError) -> NoReturn:
    record["outcome"] = "EXECUTION_FAILURE"
    record["problem"] = str(exc)
    document["cells"].append(record)
    document["outcome"] = "EXECUTION_FAILURE"
    document["stop_reason"] = "m8"
    raise Stop("EXECUTION_FAILURE", "m8", 1, document) from exc


def stock_pair(
    *,
    binary: Path,
    db_prefix: Path,
    query: Path,
    work: Path,
    workload: str,
    theta_name: str,
    letters: int,
    query_letters: int,
    gate: bool,
    document: dict,
) -> tuple[bytes | None, dict]:
    """Run one single-block command twice. A nonzero ``d`` stops the mode.

    The single-block ``theta_nr`` command is gated by ``check_log``. A raise
    there is ``CONTRACT_REFUSAL``. ``theta_def`` keeps the body when ``check_log``
    raises. Neither case edits the command.
    """
    theta = command_theta(theta_name, None, letters)
    record: dict = {
        "workload": workload,
        "development": True,
        "theta": theta_name,
        "dbsize": letters,
        "gate": gate,
        "argv_theta": theta,
        "runs": [],
    }
    try:
        contract.check_preconditions(letters, query_letters, f"stock {workload} {theta_name}")
    except contract.ContractError as exc:
        if gate:
            record["outcome"] = "CONTRACT_REFUSAL"
            record["check_preconditions_error"] = str(exc)
            document["stocks"].append(record)
            return None, record
        record["check_preconditions_raised"] = True
        record["check_preconditions_error"] = str(exc)
    bodies: list[bytes] = []
    try:
        for replicate in (1, 2):
            out = work / f"run{replicate}.m8"
            log, elapsed = blast(binary, db_prefix, query, out, theta)
            add_seconds(document, "stock", elapsed)
            progress = parse_progress(log)
            run = {
                "path": str(out),
                "seconds": elapsed,
                "processed": progress["processed"],
                "denominator": progress["denominator"],
                "block_size": progress["block_size"],
            }
            if gate:
                try:
                    contract.check_log(log, f"stock {workload} {theta_name} replicate {replicate}")
                except contract.ContractError as exc:
                    run["check_log_raised"] = True
                    run["check_log_error"] = str(exc)
                    record["runs"].append(run)
                    record["outcome"] = "CONTRACT_REFUSAL"
                    record["check_log_error"] = str(exc)
                    if progress["processed"] != 1:
                        record["single_block_not_one"] = True
                    document["stocks"].append(record)
                    return None, record
                run["check_log_raised"] = False
            else:
                try:
                    contract.check_log(log, f"stock {workload} {theta_name} replicate {replicate}")
                    run["check_log_raised"] = False
                except contract.ContractError as exc:
                    run["check_log_raised"] = True
                    run["check_log_error"] = str(exc)
            record["runs"].append(run)
            bodies.append(out.read_bytes())
    except DiamondFailure as exc:
        stop_diamond(document, record, exc, "stocks")
    delta = compare.multiset_delta(bodies[0], bodies[1])
    equal = compare.ordered_equal(bodies[0], bodies[1])
    record["d"] = delta["d"]
    record["delta"] = delta
    record["ordered_equal"] = equal
    if delta["d"] != 0 or not equal:
        record["outcome"] = "DETERMINISM_FAILURE"
        document["stocks"].append(record)
        document["outcome"] = "DETERMINISM_FAILURE"
        document["stop_reason"] = "determinism"
        raise Stop("DETERMINISM_FAILURE", f"{workload} {theta_name}", 1, document)
    processed = [run["processed"] for run in record["runs"]]
    record["processed"] = processed
    if processed != [1, 1]:
        record["outcome"] = "single_block_not_one"
        document["stocks"].append(record)
        return None, record
    record["outcome"] = "baseline"
    record["stock_path"] = record["runs"][0]["path"]
    document["stocks"].append(record)
    return bodies[0], record


def discovery_indices(
    reference: list[tuple[str, str, str]],
    start: int,
    end: int,
    cut_halo: bool,
) -> list[int]:
    """Shard range, plus the cut halo when this control still uses one.

    Halo-off leaves the cut halo empty. It does not call ``F.halo`` here.
    """
    shard = set(range(start, end))
    if not cut_halo:
        return sorted(shard)
    return sorted(shard | F.halo(reference, shard, BEFORE, AFTER))


def absorb_hits(
    body: bytes,
    by_query: dict[str, set[str]],
    reference_ids: set[str],
) -> int:
    outside = 0
    for line in compare.lines_of(body):
        query_id, subject_id = compare.pair_of(line)
        if subject_id not in reference_ids:
            continue
        bucket = by_query.get(query_id)
        if bucket is None:
            outside += 1
            continue
        bucket.add(subject_id)
    return outside


def replay_at_g(
    *,
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: list[tuple[str, str, str]],
    by_query: dict[str, set[str]],
    ref_pos: dict[str, int],
    theta: list[str],
    workload: str,
    k: int,
    rule: str,
    work: Path,
    g: int,
) -> dict:
    """One group size. A group fence returns. A diamond failure propagates.

    Empty ``U_G`` writes no search and is not a fence. ``tau``, ``check_log``,
    and ``check_preconditions`` fail this size. The caller tries the next size.
    """
    grouping_started = time.perf_counter()
    groups = split.group_ranges(len(queries), g)
    cursor = 0
    for start, end in groups:
        if start != cursor:
            raise RuntimeError(f"group_ranges({len(queries)}, {g}) is not a contiguous cover")
        cursor = end
    if cursor != len(queries) or len(groups) != g:
        raise RuntimeError(f"group_ranges({len(queries)}, {g}) does not cover the queries")
    plans = []
    for index, (start, end) in enumerate(groups):
        group_index = set(range(start, end))
        u_g: set[str] = set()
        for query_index in range(start, end):
            u_g |= by_query[queries[query_index][0]]
        plans.append((index, start, end, group_index, u_g))
    grouping_seconds = time.perf_counter() - grouping_started
    rho: list[str] = []
    tau = 0
    replay_seconds = 0.0
    paths: list[str] = []

    def stopped(kind: str, refusal: str, check_log_raised: bool) -> dict:
        return {
            "passed": False,
            "kind": kind,
            "refusal": refusal,
            "tau": tau,
            "lines": rho,
            "replay_seconds": replay_seconds,
            "grouping_seconds": grouping_seconds,
            "replay_paths": paths,
            "check_log_raised": check_log_raised,
        }

    for index, _start, _end, group_index, u_g in plans:
        if not u_g:
            continue
        u_index = {ref_pos[subject_id] for subject_id in u_g}
        replay_index = sorted(u_index | F.halo(reference, u_index, BEFORE, AFTER))
        query_index = sorted(group_index | F.halo(queries, group_index, BEFORE, AFTER))
        stage = work / f"g{g}" / f"group{index}"
        try:
            contract.check_preconditions(
                split.replay_letters(reference, replay_index),
                split.replay_letters(queries, query_index),
                f"replay {workload} k={k} {rule} g={g} group={index}",
            )
        except contract.ContractError as exc:
            return stopped("preconditions", str(exc), False)
        group_ids = {queries[query_at][0] for query_at in group_index}
        try:
            prepare_output_dir(stage)
            ref_fasta = F.write_fasta([reference[at] for at in replay_index], stage / "ref.faa")
            query_fasta = F.write_fasta([queries[at] for at in query_index], stage / "query.faa")
            elapsed_db = makedb(binary, ref_fasta, stage / "db")
            out = stage / "out.m8"
            log, elapsed = blast(binary, stage / "db", query_fasta, out, theta)
            replay_seconds += elapsed_db + elapsed
            try:
                contract.check_log(log, f"replay {workload} k={k} {rule} g={g} group={index}")
            except contract.ContractError as exc:
                paths.append(str(out))
                return stopped("check_log", str(exc), True)
            group_tau = 0
            for line in compare.lines_of(out.read_bytes()):
                query_id, subject_id = compare.pair_of(line)
                if query_id in group_ids and subject_id in u_g:
                    rho.append(line)
                    if subject_id not in by_query[query_id]:
                        group_tau += 1
        except (DiamondFailure, ValueError):
            raise
        paths.append(str(out))
        tau += group_tau
        if group_tau > 0:
            return stopped("tau", "tau", False)
    return {
        "passed": True,
        "kind": None,
        "refusal": None,
        "tau": tau,
        "lines": rho,
        "replay_seconds": replay_seconds,
        "grouping_seconds": grouping_seconds,
        "replay_paths": paths,
        "check_log_raised": False,
    }


def run_sharded_cell(
    *,
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: list[tuple[str, str, str]],
    ranges: list[tuple[int, int]],
    workload: str,
    k: int,
    rule: str,
    letters: int,
    stock_body: bytes,
    work: Path,
    document: dict,
    cut_halo: bool,
    use_dbsize: bool,
    sum_h: int | None,
    expectation: str,
    requested_g: int = 1,
    cache: dict | None = None,
) -> dict:
    """Discovery once, then the requested group size.

    Requested ``g = 1`` tries ``g = 2, 3, ...`` after a group fence and keeps
    the smallest size on which every group passes. Requested ``g = 4`` does
    not fall forward. Discovery does not depend on ``g``. A cache hit reuses
    the discovery bodies and does not repeat that search.
    """
    ref_ids = {record[0] for record in reference}
    ref_pos = {record[0]: index for index, record in enumerate(reference)}
    query_ids = [record[0] for record in queries]
    by_query = {query_id: set() for query_id in query_ids}
    dbsize = letters if use_dbsize else None
    theta = command_theta("theta_nr", None, dbsize)
    cell: dict = {
        "workload": workload,
        "development": True,
        "k": k,
        "cut": rule,
        "requested_g": requested_g,
        "used_g": None,
        "dbsize": dbsize,
        "cut_halo": cut_halo,
        "argv_theta": theta,
        "seconds": {},
        "discovery": [],
        "discovery_paths": [],
    }
    if sum_h is not None:
        cell["sum_h"] = sum_h
        cell["exposure"] = sum_h
    discovery_bodies: list[bytes] = []
    discovery_seconds = 0.0
    cache_key = (workload, rule, k, cut_halo, use_dbsize)
    cached = None if cache is None else cache.get(cache_key)
    if cached is not None:
        by_query, discovery_bodies, cached_paths = cached
        cell["discovery"] = list(cached_paths)
        cell["discovery_paths"] = list(cached_paths)
        cell["discovery_reused"] = True
        cell["seconds"]["discovery"] = 0.0
    else:
        cached = None
    if cached is None:
        try:
            for shard, (start, end) in enumerate(ranges):
                stage = work / f"s{shard}"
                indices = discovery_indices(reference, start, end, cut_halo)
                prepare_output_dir(stage)
                fasta = F.write_fasta([reference[index] for index in indices], stage / "ref.faa")
                try:
                    contract.check_preconditions(
                        split.replay_letters(reference, indices),
                        split.letter_total(queries),
                        f"discovery {workload} k={k} {rule} s{shard}",
                    )
                except contract.ContractError as exc:
                    cell["outcome"] = "refusal"
                    cell["refusal"] = str(exc)
                    cell["seconds"]["discovery"] = discovery_seconds
                    add_seconds(document, "discovery", discovery_seconds)
                    return cell
                db_prefix = stage / "db"
                elapsed_db = makedb(binary, fasta, db_prefix)
                out = stage / "out.m8"
                log, elapsed = blast(binary, db_prefix, WORKLOADS[workload]["path"], out, theta)
                discovery_seconds += elapsed_db + elapsed
                try:
                    contract.check_log(log, f"discovery {workload} k={k} {rule} s{shard}")
                except contract.ContractError as exc:
                    cell["outcome"] = "refusal"
                    cell["refusal"] = str(exc)
                    cell["check_log_raised"] = True
                    cell["discovery"].append(str(out))
                    cell["discovery_paths"].append(str(out))
                    cell["seconds"]["discovery"] = discovery_seconds
                    add_seconds(document, "discovery", discovery_seconds)
                    return cell
                body = out.read_bytes()
                discovery_bodies.append(body)
                cell["discovery"].append(str(out))
                cell["discovery_paths"].append(str(out))
                cell["discovery_queries_outside_workload"] = cell.get(
                    "discovery_queries_outside_workload", 0
                ) + absorb_hits(body, by_query, ref_ids)
        except DiamondFailure as exc:
            cell["seconds"]["discovery"] = discovery_seconds
            add_seconds(document, "discovery", discovery_seconds)
            stop_diamond(document, cell, exc, "cells")
        except ValueError as exc:
            cell["seconds"]["discovery"] = discovery_seconds
            add_seconds(document, "discovery", discovery_seconds)
            stop_m8(document, cell, exc)
        if cache is not None:
            cache[cache_key] = (by_query, discovery_bodies, list(cell["discovery_paths"]))
        cell["seconds"]["discovery"] = discovery_seconds
        add_seconds(document, "discovery", discovery_seconds)

    attempts = []
    chosen = None
    chosen_g = None
    if requested_g == 1:
        sizes = range(1, len(queries) + 1)
    elif requested_g == 4:
        sizes = (4,)
    else:
        raise ValueError(requested_g)
    for g in sizes:
        try:
            attempt = replay_at_g(
                binary=binary,
                reference=reference,
                queries=queries,
                by_query=by_query,
                ref_pos=ref_pos,
                theta=theta,
                workload=workload,
                k=k,
                rule=rule,
                work=work,
                g=g,
            )
        except DiamondFailure as exc:
            stop_diamond(document, cell, exc, "cells")
        except ValueError as exc:
            stop_m8(document, cell, exc)
        attempts.append({"g": g, "passed": attempt["passed"], "refusal": attempt["refusal"]})
        add_seconds(document, "grouping", attempt["grouping_seconds"])
        add_seconds(document, "replay", attempt["replay_seconds"])
        cell["seconds"]["grouping"] = cell["seconds"].get("grouping", 0.0) + attempt["grouping_seconds"]
        cell["seconds"]["replay"] = cell["seconds"].get("replay", 0.0) + attempt["replay_seconds"]
        chosen = attempt
        chosen_g = g
        if attempt["passed"]:
            break
    cell["attempts"] = attempts
    cell["used_g"] = chosen_g
    cell["tau"] = chosen["tau"]
    if chosen["check_log_raised"]:
        cell["check_log_raised"] = True
    if chosen["replay_paths"]:
        cell["replay_paths"] = chosen["replay_paths"]
    fhat = lines_to_body(chosen["lines"]) if chosen["passed"] else b""
    fhat_path = work / "Fhat.m8"
    fhat_path.write_bytes(fhat)
    cell["Fhat"] = str(fhat_path)
    try:
        pairs = compare.miss_spur(stock_body, discovery_bodies)
    except ValueError as exc:
        stop_m8(document, cell, exc)
    cell.update(pairs)
    if not chosen["passed"]:
        cell["outcome"] = "refusal"
        cell["refusal"] = chosen["refusal"]
        return cell
    try:
        delta = compare.multiset_delta(stock_body, fhat)
        phi = compare.phi(fhat, stock_body, len(queries))
        equal = compare.ordered_equal(fhat, stock_body)
    except ValueError as exc:
        stop_m8(document, cell, exc)
    cell["delta"] = delta
    cell["d"] = delta["d"]
    cell["phi"] = phi
    cell["ordered_equal"] = equal
    cell["outcome"] = "measured"
    if expectation == "halo-off":
        if delta["d"] == 0:
            cell["label"] = "UNEXERCISED"
    elif expectation == "unpinned":
        cell["expectation_failed"] = delta["d"] == 0
    elif expectation == "dependency-exact":
        cell["exact"] = "pass" if equal else "fail"
        if not equal:
            cell["finding"] = "EXACT failure"
            document["stop_reason"] = "exact"
    elif expectation == "dependency-lb":
        cell["prediction"] = "miss>=1 on TE"
        cell["exposure"] = document.get("chi_cut")
        if delta["d"] == 0:
            cell["finding"] = "d=0 with chi_cut equal to |M|"
        if workload == "TE":
            cell["prediction_holds"] = pairs["miss"] >= 1
    else:
        raise ValueError(expectation)
    return cell


def finish(document: dict) -> dict:
    flags = [cell["expectation_failed"] for cell in document["cells"] if "expectation_failed" in cell]
    if flags:
        document["expectation_failed"] = any(flags)
    if document.get("outcome") is None:
        document["outcome"] = "complete"
    return document


def run_dependency(
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: dict[str, list[tuple[str, str, str]]],
    cuts: dict,
    out: Path,
    document: dict,
) -> dict:
    """Cut-halo replay, then the same cuts with the cut halo empty.

    Requested g is 1 and 4. An EXACT failure stops this mode. A zero distance
    on the halo-off side is a finding. The cuts are not moved.
    """
    block = cuts.get("dependency")
    if not isinstance(block, dict):
        raise Stop("INVALID_INPUT", "dependency cuts", 2)
    if block.get("chi_cut") != block.get("M") or block.get("unrecovered"):
        raise Stop("INVALID_INPUT", "dependency cuts", 2)
    k = block.get("k_dep")
    if type(k) is not int:
        raise Stop("INVALID_INPUT", "dependency cuts", 2)
    shard_letters = block.get("shard_letters")
    if (
        not isinstance(shard_letters, list)
        or len(shard_letters) != k
        or any(type(item) is not int or item <= 0 for item in shard_letters)
        or max(shard_letters) >= 268435456
    ):
        raise Stop("INVALID_INPUT", "dependency fence", 2)
    ranges = shard_ranges(block, document["n"], k)
    document["M"] = block["M"]
    document["chi_cut"] = block["chi_cut"]
    document["k_dep"] = k
    letters = document["L"]
    stocks: dict[str, bytes] = {}
    for workload in ("TE", "W1"):
        records = queries[workload]
        work = out / "work" / workload
        database = reference_database(binary, work, document)
        stock_body, info = stock_pair(
            binary=binary,
            db_prefix=database,
            query=WORKLOADS[workload]["path"],
            work=work / "stock_theta_nr",
            workload=workload,
            theta_name="theta_nr",
            letters=letters,
            query_letters=split.letter_total(records),
            gate=True,
            document=document,
        )
        if stock_body is None:
            document["outcome"] = info["outcome"]
            document["stop_reason"] = info["outcome"]
            return finish(document)
        stocks[workload] = stock_body
    for cut_halo, expectation, label in (
        (True, "dependency-exact", "exact"),
        (False, "dependency-lb", "lb"),
    ):
        cache: dict = {}
        for workload in ("TE", "W1"):
            records = queries[workload]
            for requested in (1, 4):
                cell = run_sharded_cell(
                    binary=binary,
                    reference=reference,
                    queries=records,
                    ranges=ranges,
                    workload=workload,
                    k=k,
                    rule="dependency",
                    letters=letters,
                    stock_body=stocks[workload],
                    work=out / "work" / workload / label / f"g{requested}",
                    document=document,
                    cut_halo=cut_halo,
                    use_dbsize=True,
                    sum_h=None,
                    expectation=expectation,
                    requested_g=requested,
                    cache=cache,
                )
                cell["exposure"] = block["chi_cut"]
                document["cells"].append(cell)
                if document.get("stop_reason") == "exact":
                    return finish(document)
    return finish(document)


def run_halo_off(
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: dict[str, list[tuple[str, str, str]]],
    cuts: dict,
    out: Path,
    document: dict,
) -> dict:
    """Natural and targeted cuts, TE and W1, requested g=1. Cut halo stays empty."""
    letters = document["L"]
    for workload in ("TE", "W1"):
        records = queries[workload]
        work = out / "work" / workload
        database = reference_database(binary, work, document)
        stock_body, info = stock_pair(
            binary=binary,
            db_prefix=database,
            query=WORKLOADS[workload]["path"],
            work=work / "stock_theta_nr",
            workload=workload,
            theta_name="theta_nr",
            letters=letters,
            query_letters=split.letter_total(records),
            gate=True,
            document=document,
        )
        if stock_body is None:
            document["outcome"] = info["outcome"]
            document["stop_reason"] = info["outcome"]
            return finish(document)
        for rule in ("natural", "targeted"):
            for k in KS:
                block = cut_block(cuts, rule, k)
                cell = run_sharded_cell(
                    binary=binary,
                    reference=reference,
                    queries=records,
                    ranges=shard_ranges(block, document["n"], k),
                    workload=workload,
                    k=k,
                    rule=rule,
                    letters=letters,
                    stock_body=stock_body,
                    work=work / f"k{k}" / rule,
                    document=document,
                    cut_halo=False,
                    use_dbsize=True,
                    sum_h=sum_h_of(block),
                    expectation="halo-off",
                )
                document["cells"].append(cell)
    return finish(document)


def run_unpinned(
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: dict[str, list[tuple[str, str, str]]],
    cuts: dict,
    out: Path,
    document: dict,
) -> dict:
    """Natural k=4, requested g=1, W1. Discovery and replay omit --dbsize."""
    letters = document["L"]
    for workload in ("W1",):
        records = queries[workload]
        work = out / "work" / workload
        database = reference_database(binary, work, document)
        stock_body, info = stock_pair(
            binary=binary,
            db_prefix=database,
            query=WORKLOADS[workload]["path"],
            work=work / "stock_theta_nr",
            workload=workload,
            theta_name="theta_nr",
            letters=letters,
            query_letters=split.letter_total(records),
            gate=True,
            document=document,
        )
        if stock_body is None:
            document["cells"].append({
                "workload": workload,
                "development": True,
                "k": 4,
                "cut": "natural",
                "requested_g": 1,
                "outcome": "no_baseline",
                "baseline_outcome": info["outcome"],
            })
            continue
        block = cut_block(cuts, "natural", 4)
        cell = run_sharded_cell(
            binary=binary,
            reference=reference,
            queries=records,
            ranges=shard_ranges(block, document["n"], 4),
            workload=workload,
            k=4,
            rule="natural",
            letters=letters,
            stock_body=stock_body,
            work=work / "k4" / "natural",
            document=document,
            cut_halo=True,
            use_dbsize=False,
            sum_h=None,
            expectation="unpinned",
        )
        document["cells"].append(cell)
    return finish(document)


def run_blocked_search(
    *,
    binary: Path,
    db_prefix: Path,
    query: Path,
    work: Path,
    workload: str,
    theta_name: str,
    blocks: int,
    choice: dict,
    letters: int,
    query_letters: int,
    n_query: int,
    stock_body: bytes,
    document: dict,
) -> dict:
    """One ``-b``. A mismatched progress count is the cell outcome. No second ``-b``."""
    text = choice["b"]
    max_letters = choice["max_letters"]
    cell: dict = {
        "workload": workload,
        "development": True,
        "theta": theta_name,
        "B": blocks,
        "b": text,
        "max_letters": max_letters,
        "target_letters": choice["target"],
        "dbsize": letters,
        "simulated_blocks": blocks,
    }
    if int(float(text) * 1e9) != max_letters:
        cell["outcome"] = "no_block_size"
        cell["problem"] = "b text does not round-trip"
        return cell
    theta = command_theta(theta_name, text, letters)
    cell["argv_theta"] = theta
    try:
        contract.check_preconditions(letters, query_letters, f"multiblock {workload} {theta_name} B={blocks}")
    except contract.ContractError as exc:
        cell["check_preconditions_raised"] = True
        cell["check_preconditions_error"] = str(exc)
    out = work / "out.m8"
    try:
        log, elapsed = blast(binary, db_prefix, query, out, theta)
    except DiamondFailure as exc:
        cell["seconds"] = {"search": 0.0}
        stop_diamond(document, cell, exc, "cells")
    add_seconds(document, "search", elapsed)
    cell["seconds"] = {"search": elapsed}
    cell["path"] = str(out)
    progress = parse_progress(log)
    cell["processed"] = progress["processed"]
    cell["denominator"] = progress["denominator"]
    cell["block_size"] = progress["block_size"]
    cell["processed_ids"] = progress["processed_ids"]
    try:
        contract.check_log(log, f"multiblock {workload} {theta_name} B={blocks}")
        cell["check_log_raised"] = False
    except contract.ContractError as exc:
        cell["check_log_raised"] = True
        cell["check_log_error"] = str(exc)
    body = out.read_bytes()
    delta = compare.multiset_delta(stock_body, body)
    cell["delta"] = delta
    cell["d"] = delta["d"]
    cell["phi"] = compare.phi(body, stock_body, n_query)
    cell["ordered_equal"] = compare.ordered_equal(body, stock_body)
    if progress["processed"] != blocks:
        cell["outcome"] = "block_count_mismatch"
        return cell
    cell["outcome"] = "measured"
    return cell


def run_multiblock(
    binary: Path,
    reference: list[tuple[str, str, str]],
    queries: dict[str, list[tuple[str, str, str]]],
    out: Path,
    document: dict,
) -> dict:
    """Stock ``-b`` against the same command's single-block run. Both sides use --dbsize L."""
    letters = document["L"]
    prefix = letter_prefix(reference)
    for workload in ("W1", "TE"):
        records = queries[workload]
        query_letters = split.letter_total(records)
        n_query = len(records)
        work = out / "work" / workload
        database = reference_database(binary, work, document)
        baselines: dict[str, bytes | None] = {}
        baseline_outcome: dict[str, str] = {}
        for theta_name, gate in (("theta_nr", True), ("theta_def", False)):
            body, info = stock_pair(
                binary=binary,
                db_prefix=database,
                query=WORKLOADS[workload]["path"],
                work=work / f"stock_{theta_name}",
                workload=workload,
                theta_name=theta_name,
                letters=letters,
                query_letters=query_letters,
                gate=gate,
                document=document,
            )
            baselines[theta_name] = body
            baseline_outcome[theta_name] = info["outcome"]
        for theta_name in ("theta_nr", "theta_def"):
            for blocks in BLOCK_COUNTS:
                choice = choose_block(prefix, blocks)
                if not choice["ok"]:
                    document["cells"].append({
                        "workload": workload,
                        "development": True,
                        "theta": theta_name,
                        "B": blocks,
                        "outcome": "no_block_size",
                        "dbsize": letters,
                        "choice": {key: value for key, value in choice.items() if key != "ok"},
                    })
                    continue
                baseline = baselines[theta_name]
                if baseline is None:
                    document["cells"].append({
                        "workload": workload,
                        "development": True,
                        "theta": theta_name,
                        "B": blocks,
                        "outcome": "no_baseline",
                        "baseline_outcome": baseline_outcome[theta_name],
                        "dbsize": letters,
                    })
                    continue
                cell = run_blocked_search(
                    binary=binary,
                    db_prefix=database,
                    query=WORKLOADS[workload]["path"],
                    work=work / theta_name / f"B{blocks}",
                    workload=workload,
                    theta_name=theta_name,
                    blocks=blocks,
                    choice=choice,
                    letters=letters,
                    query_letters=query_letters,
                    n_query=n_query,
                    stock_body=baseline,
                    document=document,
                )
                document["cells"].append(cell)
    return finish(document)


def is_listed_path(value: object) -> bool:
    return isinstance(value, str) and ("/" in value or value.endswith(".m8"))


def path_list(value: object) -> list[str] | None:
    if not isinstance(value, list) or not value:
        return None
    paths: list[str] = []
    for item in value:
        if is_listed_path(item):
            paths.append(item)
            continue
        if isinstance(item, dict):
            found = None
            for key in ("path", "m8", "body"):
                if is_listed_path(item.get(key)):
                    found = item[key]
                    break
            if found is None:
                return None
            paths.append(found)
            continue
        return None
    return paths


def stock_path_of(document: dict, cell: dict, workload: str) -> str | None:
    for key in ("stock_path", "stock_body", "stock_m8", "F_path", "F"):
        if is_listed_path(cell.get(key)):
            return cell[key]
    if is_listed_path(cell.get("stock")):
        return cell["stock"]
    nested = cell.get("paths")
    if isinstance(nested, dict):
        for key in ("stock", "stock_path", "F", "body"):
            if is_listed_path(nested.get(key)):
                return nested[key]
    for key in ("stock_paths", "stock_bodies", "stocks", "F", "F_paths"):
        table = document.get(key)
        if isinstance(table, dict):
            value = table.get(workload)
            if is_listed_path(value):
                return value
            if isinstance(value, dict):
                for inner in ("path", "m8", "stock_path", "body", "F"):
                    if is_listed_path(value.get(inner)):
                        return value[inner]
            continue
        if not isinstance(table, list):
            continue
        for item in table:
            if not isinstance(item, dict):
                continue
            named = item.get("workload")
            item_workload = WORKLOAD_ALIASES.get(named) if isinstance(named, str) else None
            if item_workload != workload:
                continue
            for inner in ("stock_path", "path", "m8", "body", "F"):
                if is_listed_path(item.get(inner)):
                    return item[inner]
    workloads = document.get("workloads")
    if isinstance(workloads, dict):
        value = workloads.get(workload)
        if isinstance(value, dict):
            for inner in ("stock_path", "stock", "F", "body", "m8"):
                if is_listed_path(value.get(inner)):
                    return value[inner]
    return None


def cell_identity(cell: dict) -> tuple[str, int, str] | None:
    workload = WORKLOAD_ALIASES.get(cell.get("workload")) if isinstance(cell.get("workload"), str) else None
    raw_k = cell.get("k")
    if type(raw_k) is int and raw_k in KS:
        k = raw_k
    elif type(raw_k) is str and raw_k in {"2", "4", "8"}:
        k = int(raw_k)
    else:
        return None
    rule = None
    for key in ("cut", "rule", "cut_rule"):
        if cell.get(key) in ("natural", "targeted"):
            rule = cell[key]
            break
    if workload is None or rule is None:
        return None
    return workload, k, rule


def read_listed(path_text: str, problem: str) -> bytes:
    path = Path(path_text)
    if not path.is_file():
        raise Stop("INVALID_INPUT", problem, 2)
    try:
        return path.read_bytes()
    except OSError as exc:
        raise Stop("INVALID_INPUT", problem, 2) from exc


def naive_body(bodies: list[bytes], query_ids: list[str]) -> tuple[bytes, list[str]]:
    """Sort printed e-value and bitscore. Do not recompute an e-value."""
    buckets: dict[str, list[tuple]] = {}
    for shard, body in enumerate(bodies):
        try:
            lines = compare.lines_of(body)
        except ValueError as exc:
            raise Stop("INVALID_INPUT", "grid m8 encoding", 2) from exc
        for line_index, line in enumerate(lines):
            columns = line.split("\t")
            if len(columns) < M8_WIDTH:
                raise Stop("INVALID_INPUT", "grid m8 columns", 2)
            try:
                evalue = float(columns[M8_EVALUE])
                bitscore = float(columns[M8_BITSCORE])
            except ValueError as exc:
                raise Stop("INVALID_INPUT", "grid m8 columns", 2) from exc
            buckets.setdefault(columns[0], []).append((evalue, -bitscore, shard, line_index, line))
    merged: list[str] = []
    seen: set[str] = set()
    for query_id in query_ids:
        rows = buckets.get(query_id)
        if not rows:
            continue
        rows.sort()
        merged.extend(row[4] for row in rows)
        seen.add(query_id)
    outside = [query_id for query_id in buckets if query_id not in seen]
    for query_id in outside:
        rows = buckets[query_id]
        rows.sort()
        merged.extend(row[4] for row in rows)
    return lines_to_body(merged), outside


def grid_result_path(grid: Path) -> Path:
    if grid.is_file() and grid.name == "result.json":
        return grid
    if grid.is_dir():
        return grid / "result.json"
    raise Stop("INVALID_INPUT", "grid discovery paths missing", 2)


def run_naive(
    grid: Path,
    queries: dict[str, list[tuple[str, str, str]]],
    document: dict,
) -> dict:
    """Descriptive merge of stored discovery rows. No DIAMOND, and no path search."""
    result_path = grid_result_path(grid)
    if not result_path.is_file():
        raise Stop("INVALID_INPUT", "grid discovery paths missing", 2)
    try:
        grid_document = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Stop("INVALID_INPUT", "grid discovery paths missing", 2) from exc
    if not isinstance(grid_document, dict) or not isinstance(grid_document.get("cells"), list):
        raise Stop("INVALID_INPUT", "grid discovery paths missing", 2)
    grouped: dict[tuple[str, int, str], dict] = {}
    saw_paths = False
    for cell in grid_document["cells"]:
        if not isinstance(cell, dict):
            continue
        paths = path_list(cell.get("discovery"))
        if paths is None:
            paths = path_list(cell.get("discovery_paths"))
        if paths is None:
            continue
        saw_paths = True
        identity = cell_identity(cell)
        if identity is None:
            raise Stop("INVALID_INPUT", "grid cell keys", 2)
        if identity[0] not in ("W1", "TE") or identity[1] not in KS:
            continue
        stock = stock_path_of(grid_document, cell, identity[0])
        previous = grouped.get(identity)
        if previous is None:
            grouped[identity] = {"paths": paths, "stock": stock}
            continue
        if previous["paths"] != paths:
            raise Stop("INVALID_INPUT", "grid discovery paths disagree", 2)
        if stock is not None and previous["stock"] is None:
            previous["stock"] = stock
        elif stock is not None and previous["stock"] is not None and stock != previous["stock"]:
            raise Stop("INVALID_INPUT", "grid stock path disagree", 2)
    if not saw_paths:
        raise Stop("INVALID_INPUT", "grid discovery paths missing", 2)
    started = time.perf_counter()
    for (workload, k, rule), item in grouped.items():
        if item["stock"] is None:
            raise Stop("INVALID_INPUT", "grid stock path missing", 2)
        bodies = [read_listed(path, "grid m8 missing") for path in item["paths"]]
        stock = read_listed(item["stock"], "grid stock m8 missing")
        records = queries[workload]
        merged, outside = naive_body(bodies, [record[0] for record in records])
        delta = compare.multiset_delta(stock, merged)
        phi = compare.phi(merged, stock, len(records))
        document["cells"].append({
            "workload": workload,
            "development": True,
            "k": k,
            "cut": rule,
            "discovery": list(item["paths"]),
            "discovery_paths": list(item["paths"]),
            "stock_path": item["stock"],
            "d": delta["d"],
            "delta": delta,
            "phi": phi,
            "ordered_equal": compare.ordered_equal(merged, stock),
            "queries_outside_workload": outside,
            "outcome": "described",
            "merge": "printed evalue ascending, bitscore descending, shard index, line index",
        })
    add_seconds(document, "merge", time.perf_counter() - started)
    document["note"] = (
        "Naive merge sorts the printed e-value and bitscore. It does not recompute "
        "an e-value. This is the merge K_Q2 merge killed. It is descriptive. "
        "Seconds are descriptive."
    )
    return finish(document)


def parse_args(argv: list[str]) -> tuple[str, Path, Path, Path, Path | None]:
    if len(argv) not in (5, 6):
        raise Stop("INVALID_INPUT", "argv", 2)
    mode = argv[1]
    if mode not in MODES:
        raise Stop("INVALID_INPUT", "mode", 2)
    if mode == "naive" and len(argv) != 6:
        raise Stop("INVALID_INPUT", "grid", 2)
    if mode != "naive" and len(argv) != 5:
        raise Stop("INVALID_INPUT", "argv", 2)
    grid = Path(argv[5]) if len(argv) == 6 else None
    return mode, Path(argv[2]), Path(argv[3]), Path(argv[4]), grid


def main(argv: list[str]) -> int:
    out: Path | None = None
    mode = "unparsed"
    try:
        mode, out, diamond, cuts_path, grid = parse_args(argv)
        observed = check_frozen()
        require_binary(diamond)
        reference = load_reference()
        queries = {name: load_query(name) for name in WORKLOAD_ORDER}
        document = base_document(mode)
        document["frozen_hashes"] = observed
        document["n"] = len(reference)
        document["L"] = split.letter_total(reference)
        if mode == "naive":
            if grid is None:
                raise Stop("INVALID_INPUT", "grid", 2)
            document = run_naive(grid, queries, document)
        else:
            cuts = load_cuts(cuts_path)
            if cuts.get("n") != document["n"] or cuts.get("L") != document["L"]:
                raise Stop("INVALID_INPUT", "cuts", 2, document)
            if mode == "dependency":
                document = run_dependency(diamond, reference, queries, cuts, out, document)
            elif mode == "halo-off":
                document = run_halo_off(diamond, reference, queries, cuts, out, document)
            elif mode == "unpinned":
                document = run_unpinned(diamond, reference, queries, cuts, out, document)
            else:
                document = run_multiblock(diamond, reference, queries, out, document)
        ended = check_frozen()
        if ended != observed:
            changed = next(name for name in FROZEN if ended[name] != observed[name])
            document["outcome"] = "PROTECTED_HASH"
            document["problem"] = changed
            document["frozen_hashes_end"] = ended
            write_result(out, document)
            print(f"PROTECTED_HASH {changed}", file=sys.stderr)
            return 1
        write_result(out, document)
        if document["outcome"] in ("DETERMINISM_FAILURE", "EXECUTION_FAILURE", "PROTECTED_HASH"):
            print(f"{document['outcome']} {document.get('problem', '')}".rstrip(), file=sys.stderr)
            return 1
        if document.get("stop_reason") == "exact":
            print("EXACT failure", file=sys.stderr)
            return 3
        return 0
    except Stop as exc:
        if out is not None:
            document = exc.document if exc.document is not None else base_document(mode if mode in MODES else "unparsed")
            document["outcome"] = exc.outcome
            document["problem"] = exc.problem
            if mode in MODES:
                document["mode"] = mode
            try:
                write_result(out, document)
            except OSError as write_error:
                print(f"{exc.outcome} {exc.problem}", file=sys.stderr)
                print(str(write_error), file=sys.stderr)
                return exc.code
        print(f"{exc.outcome} {exc.problem}", file=sys.stderr)
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
