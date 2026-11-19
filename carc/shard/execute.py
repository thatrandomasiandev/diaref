#!/usr/bin/env python3
"""S2 exact path: sharded discovery plus one replay per query group.

Development data. This is not a production executor and not a speed claim.
An EXACT pass is ordered equality with one single-block stock. It is not O1.
O1 stays open, O8 stays open, and the global-dependency part of O6 stays
undischarged. Naive merge is not computed here.

Usage: python3 -I carc/shard/execute.py OUT DIAMOND CUTS_JSON
"""
from __future__ import annotations

import hashlib
import json
import operator
import subprocess
import sys
import time
from pathlib import Path


LABEL = "S2_EXACT"
REFERENCE_N = 575748
REFERENCE_PATH = "/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz"
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
BINARY_PATH = "/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond"
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
BEFORE = 16
AFTER = 32
KS = (2, 4, 8)
RULES = ("natural", "targeted")
REQUESTED_G = (1, 4)

FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}

WORKLOADS = (
    {
        "name": "W1",
        "path": "/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa",
        "md5": "73885735a402007a416ddcc7ef8b694a",
        "sha256": "b8b053fac41849b65542804de4d1ae45396211498300c42e01d9140a11ef8643",
        "bytes": None,
    },
    {
        "name": "TE",
        "path": "/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa",
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "sha256": "93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8",
        "bytes": 114470,
    },
    {
        "name": "TQ",
        "path": "/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa",
        "md5": "32d2d414cc393336a9f1d05aff3f51c9",
        "sha256": "e3f8bed805c2de85e20a8b380d909be6a7da37d2b50598087bcac289a4e71847",
        "bytes": None,
    },
)


class PinError(Exception):
    def __init__(self, pin: str, problem: str):
        super().__init__(f"{pin}: {problem}")
        self.pin = pin
        self.problem = problem


class CutsError(PinError):
    def __init__(self, problem: str):
        super().__init__("cuts", problem)


class DiamondError(Exception):
    def __init__(self, returncode: int, stderr: bytes):
        self.returncode = returncode
        self.stderr = stderr
        super().__init__(f"diamond exited {returncode}")


class DeterminismError(Exception):
    def __init__(self, first: Path, second: Path):
        super().__init__("stock bodies differ")
        self.first = first
        self.second = second


class OracleRefusal(Exception):
    """Stock check_preconditions or check_log refused the oracle."""

    def __init__(self, kind: str, detail: str):
        super().__init__(detail)
        self.kind = kind


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def index_value(value, label: str, error: type[Exception]) -> int:
    if isinstance(value, bool):
        raise error(f"{label} is not an integer")
    try:
        return operator.index(value)
    except TypeError as exc:
        raise error(f"{label} is not an integer") from exc


def as_index(value, label: str) -> int:
    return index_value(value, label, CutsError)


def observe_frozen(root: Path) -> dict:
    observed = {}
    for rel, expected in FROZEN.items():
        path = root / rel
        try:
            got = sha256_file(path)
        except OSError as exc:
            got = None
            problem = f"{type(exc).__name__}: {exc}"
        else:
            problem = None
        observed[rel] = {"expected": expected, "observed": got, "problem": problem}
    return observed


def frozen_mismatch(observed: dict) -> str | None:
    for rel, row in observed.items():
        if row["observed"] != row["expected"]:
            return rel
    return None


def theta_holds(contract) -> bool:
    theta = contract.THETA_NR
    if not theta or theta[-1] != "--no-ranking":
        return False
    try:
        index = theta.index("-k")
    except ValueError:
        return False
    return index + 1 < len(theta) and theta[index + 1] == "0"


def blank_result(observed: dict) -> dict:
    return {
        "label": LABEL,
        "outcome": None,
        "development_data": True,
        "exact_is_not_O1": True,
        "open": {
            "O1": "open",
            "O8": "open",
            "O6": "global dependency undischarged",
        },
        "L": None,
        "n": None,
        "cells": [],
        "stop_reason": None,
        "frozen_hashes": {"start": observed, "end": None},
    }


def write_result(out: Path, result: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, indent=2) + "\n"
    (out / "result.json").write_bytes(text.encode("utf-8"))


def stderr_tail(data: bytes) -> str:
    return data[-500:].decode("latin-1")


def run_tool(binary: Path, argv: list, log_path: Path) -> str:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(binary), *map(str, argv)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    log_path.write_bytes(proc.stderr)
    if proc.returncode != 0:
        raise DiamondError(proc.returncode, proc.stderr)
    try:
        return proc.stderr.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError(f"{log_path.name} is not utf-8") from exc


def makedb(binary: Path, fasta: Path, db: Path, log_path: Path) -> None:
    run_tool(binary, ["makedb", "--in", fasta, "--db", db, "--threads", "8"], log_path)


def blastp_pinned(binary, contract, db: Path, query: Path, out_m8: Path, tmpdir: Path, dbsize: int) -> str:
    """One blastp. --dbsize is the full-reference letter total, once."""
    argv = [
        "blastp",
        "--db", db,
        "--query", query,
        "--out", out_m8,
        "--tmpdir", tmpdir,
        *contract.THETA_NR,
        "--dbsize", str(dbsize),
    ]
    if argv.count("--dbsize") != 1:
        raise RuntimeError("blastp must pass --dbsize exactly once")
    tmpdir.mkdir(parents=True, exist_ok=True)
    return run_tool(binary, argv, tmpdir / "diamond.log")


def load_cuts(path: Path, n: int, L: int) -> dict[tuple[str, int], list[tuple[int, int]]]:
    """Read registered ranges. Do not recompute a targeted boundary."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise CutsError(f"{type(exc).__name__}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise CutsError(f"not json: {exc}") from exc
    except UnicodeError as exc:
        raise CutsError(f"not utf-8: {exc}") from exc
    if not isinstance(raw, dict):
        raise CutsError("cuts file is not an object")
    if raw.get("outcome") != "cuts":
        raise CutsError(f"outcome is {raw.get('outcome')!r}")
    if as_index(raw.get("n"), "n") != n:
        raise CutsError(f"n {raw.get('n')!r} disagrees with the reference count {n}")
    if as_index(raw.get("L"), "L") != L:
        raise CutsError(f"L {raw.get('L')!r} disagrees with the recomputed letter total {L}")
    digest = raw.get("reference_md5")
    if digest is not None and digest != REFERENCE_MD5:
        raise CutsError("reference_md5 disagrees with the pinned reference")
    ranges: dict[tuple[str, int], list[tuple[int, int]]] = {}
    for rule in RULES:
        block = raw.get(rule)
        if not isinstance(block, dict):
            raise CutsError(f"missing rule {rule}")
        for k in KS:
            entry = block.get(str(k))
            if not isinstance(entry, dict):
                raise CutsError(f"missing {rule} k={k}")
            ranges[(rule, k)] = _ranges_of(entry, n, k, f"{rule} k={k}")
    return ranges


def _ranges_of(entry: dict, n: int, k: int, label: str) -> list[tuple[int, int]]:
    raw_ranges = entry.get("ranges")
    raw_bounds = entry.get("boundaries")
    if not isinstance(raw_ranges, list) or len(raw_ranges) != k:
        raise CutsError(f"{label} ranges are not {k} intervals")
    if not isinstance(raw_bounds, list) or len(raw_bounds) != k - 1:
        raise CutsError(f"{label} boundaries are not {k - 1} indices")
    bounds = [as_index(b, f"{label} boundary") for b in raw_bounds]
    parsed: list[tuple[int, int]] = []
    cursor = 0
    for item in raw_ranges:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise CutsError(f"{label} range is not a pair")
        lo = as_index(item[0], f"{label} range")
        hi = as_index(item[1], f"{label} range")
        if lo != cursor or hi <= lo or hi > n:
            raise CutsError(f"{label} ranges do not partition [0, {n})")
        parsed.append((lo, hi))
        cursor = hi
    if cursor != n:
        raise CutsError(f"{label} ranges do not partition [0, {n})")
    if bounds != [lo for lo, _hi in parsed[1:]]:
        raise CutsError(f"{label} boundaries do not match ranges")
    return parsed


def query_groups(split, n_query: int, g: int) -> list[tuple[int, int]]:
    raw = split.group_ranges(n_query, g)
    groups: list[tuple[int, int]] = []
    cursor = 0
    for item in raw:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError(f"group_ranges({n_query}, {g}) item is not a pair")
        lo = index_value(item[0], "group bound", ValueError)
        hi = index_value(item[1], "group bound", ValueError)
        if lo != cursor or hi < lo or hi > n_query:
            raise ValueError(f"group_ranges({n_query}, {g}) is not a contiguous cover")
        groups.append((lo, hi))
        cursor = hi
    if cursor != n_query or len(groups) != g:
        raise ValueError(f"group_ranges({n_query}, {g}) does not cover the queries in {g} groups")
    return groups


def indexed_letters(records, indices) -> int:
    return sum(len(records[i][2]) for i in indices)


def parse_discovery(compare, body: bytes, found: list[set[str]], q_pos: dict[str, int], e_ids: set[str]) -> None:
    for line in compare.lines_of(body):
        query, subject = compare.pair_of(line)
        qi = q_pos.get(query)
        if qi is None:
            raise ValueError(f"discovery qseqid {query!r} is not in the workload")
        if subject in e_ids:
            found[qi].add(subject)


def rho_tau(compare, body: bytes, group_ids: set[str], u_g: set[str], u_q: list[set[str]], q_pos: dict[str, int]) -> tuple[list[str], int]:
    kept: list[str] = []
    tau = 0
    for line in compare.lines_of(body):
        query, subject = compare.pair_of(line)
        if query not in group_ids or subject not in u_g:
            continue
        kept.append(line)
        if subject not in u_q[q_pos[query]]:
            tau += 1
    return kept, tau


def join_lines(lines: list[str]) -> bytes:
    if not lines:
        return b""
    return b"".join(line.encode("utf-8") + b"\n" for line in lines)


def install_path(root: Path) -> None:
    for entry in (root, root / "engineering", root / "halo"):
        text = str(entry)
        while text in sys.path:
            sys.path.remove(text)
        sys.path.insert(0, text)


def pin_binary(given: Path) -> str:
    pinned = Path(BINARY_PATH)
    try:
        pinned_resolved = pinned.resolve()
        given_resolved = given.resolve()
    except OSError as exc:
        raise PinError("binary", f"{type(exc).__name__}: {exc}") from exc
    if not pinned.is_file():
        raise PinError("binary", "missing")
    if given_resolved != pinned_resolved:
        raise PinError("binary", "path is not the pinned binary")
    try:
        digest = sha256_file(pinned)
    except OSError as exc:
        raise PinError("binary", f"{type(exc).__name__}: {exc}") from exc
    if digest != BINARY_SHA256:
        raise PinError("binary", "sha256 mismatch")
    return digest


def pin_workload(spec: dict) -> None:
    path = Path(spec["path"])
    name = spec["name"]
    try:
        md5, sha, size = file_digests(path)
    except OSError as exc:
        raise PinError(name, f"{type(exc).__name__}: {exc}") from exc
    if md5 != spec["md5"]:
        raise PinError(name, "md5 mismatch")
    if sha != spec["sha256"]:
        raise PinError(name, "sha256 mismatch")
    if spec["bytes"] is not None and size != spec["bytes"]:
        raise PinError(name, f"byte count {size} != {spec['bytes']}")


def load_queries(F, contract, spec: dict):
    records = F.read_fasta_fast(Path(spec["path"]))
    try:
        contract.check_records(records, spec["name"], hashes=False)
    except contract.ContractError as exc:
        raise PinError(spec["name"], str(exc)) from exc
    q_pos = {record[0]: index for index, record in enumerate(records)}
    letters = sum(len(record[2]) for record in records)
    return records, q_pos, letters


def discover(world, workload, rule: str, k: int, ranges, cache: dict) -> tuple[dict, float, bool]:
    key = (workload["name"], rule, k)
    if key in cache:
        cached = cache[key]
        if "refusal" in cached:
            kind, detail = cached["refusal"]
            raise OracleRefusal(kind, detail)
        return cached, 0.0, True
    started = time.perf_counter()
    root = world["out"] / "discovery" / workload["name"] / f"k{k}" / rule
    found = [set() for _ in workload["records"]]
    paths: list[str] = []
    reference = world["reference"]
    contract = world["contract"]
    for shard, (lo, hi) in enumerate(ranges):
        stage = root / f"s{shard}"
        stage.mkdir(parents=True, exist_ok=True)
        indices = set(range(lo, hi))
        order = sorted(indices | world["F"].halo(reference, indices, BEFORE, AFTER))
        db_letters = sum(len(reference[i][2]) for i in order)
        tag = f"discovery {workload['name']} {rule} k={k} s{shard}"
        try:
            contract.check_preconditions(db_letters, workload["letters"], tag)
        except contract.ContractError as exc:
            cache[key] = {"refusal": ("preconditions", str(exc))}
            raise OracleRefusal("preconditions", str(exc)) from exc
        fasta = world["F"].write_fasta([reference[i] for i in order], stage / "ref.faa")
        makedb(world["binary"], fasta, stage / "db", stage / "makedb.log")
        log = blastp_pinned(
            world["binary"], world["contract"], stage / "db", Path(workload["path"]),
            stage / "out.m8", stage, world["L"],
        )
        try:
            contract.check_log(log, tag)
        except contract.ContractError as exc:
            cache[key] = {"refusal": ("check_log", str(exc))}
            raise OracleRefusal("check_log", str(exc)) from exc
        body = (stage / "out.m8").read_bytes()
        parse_discovery(world["compare"], body, found, workload["q_pos"], world["e_ids"])
        paths.append(str(stage / "out.m8"))
    cached = {"paths": paths, "u_q": found, "seconds": time.perf_counter() - started}
    cache[key] = cached
    return cached, cached["seconds"], False


def ensure_stock(world, workload, cache: dict) -> tuple[dict, float, bool]:
    name = workload["name"]
    if name in cache:
        cached = cache[name]
        if "refusal" in cached:
            kind, detail = cached["refusal"]
            raise OracleRefusal(kind, detail)
        return cached, 0.0, True
    started = time.perf_counter()
    root = world["out"] / "stock" / name
    root.mkdir(parents=True, exist_ok=True)
    query_letters = workload["letters"]
    try:
        world["contract"].check_preconditions(world["L"], query_letters, f"stock {name}")
    except world["contract"].ContractError as exc:
        cache[name] = {"refusal": ("preconditions", str(exc))}
        raise OracleRefusal("preconditions", str(exc)) from exc
    makedb(world["binary"], Path(REFERENCE_PATH), root / "db", root / "makedb.log")
    bodies = []
    paths = []
    for run in (1, 2):
        stage = root / f"run{run}"
        stage.mkdir(parents=True, exist_ok=True)
        out_m8 = stage / "out.m8"
        log = blastp_pinned(
            world["binary"], world["contract"], root / "db", Path(workload["path"]),
            out_m8, stage, world["L"],
        )
        try:
            world["contract"].check_log(log, f"stock {name} run{run}")
        except world["contract"].ContractError as exc:
            cache[name] = {"refusal": ("check_log", str(exc))}
            raise OracleRefusal("check_log", str(exc)) from exc
        bodies.append(out_m8.read_bytes())
        paths.append(out_m8)
    if bodies[0] != bodies[1]:
        raise DeterminismError(paths[0], paths[1])
    cached = {
        "body": bodies[0],
        "path": str(paths[0]),
        "repeat": str(paths[1]),
        "sha256": hashlib.sha256(bodies[0]).hexdigest(),
        "seconds": time.perf_counter() - started,
    }
    cache[name] = cached
    return cached, cached["seconds"], False


def plan_groups(world, workload, u_q, g: int):
    """Letter fences for every group. No search."""
    reference = world["reference"]
    queries = workload["records"]
    groups = query_groups(world["split"], len(queries), g)
    plans = []
    for index, (lo, hi) in enumerate(groups):
        group_index = set(range(lo, hi))
        u_g: set[str] = set()
        for qi in range(lo, hi):
            u_g |= u_q[qi]
        if not u_g:
            plans.append({
                "index": index, "range": [lo, hi], "u_g": u_g, "group_ids": set(),
                "ref_idx": [], "query_idx": [], "db_letters": 0, "query_letters": 0, "empty": True,
            })
            continue
        u_idx = {world["ref_pos"][subject] for subject in u_g}
        ref_idx = sorted(u_idx | world["F"].halo(reference, u_idx, BEFORE, AFTER))
        query_idx = sorted(group_index | world["F"].halo(queries, group_index, BEFORE, AFTER))
        db_letters = indexed_letters(reference, ref_idx)
        query_letters = indexed_letters(queries, query_idx)
        world["contract"].check_preconditions(
            db_letters, query_letters, f"{workload['name']} g={g} group={index}",
        )
        plans.append({
            "index": index,
            "range": [lo, hi],
            "u_g": u_g,
            "group_ids": {queries[i][0] for i in range(lo, hi)},
            "ref_idx": ref_idx,
            "query_idx": query_idx,
            "db_letters": db_letters,
            "query_letters": query_letters,
            "empty": False,
        })
    return plans


def replay_plan(world, workload, plan, g: int, requested: int, rule: str, k: int) -> tuple[bytes, str, str]:
    stage = (
        world["out"] / "replay" / workload["name"] / f"k{k}" / rule
        / f"req{requested}" / f"g{g}" / f"group{plan['index']}"
    )
    stage.mkdir(parents=True, exist_ok=True)
    if plan["empty"]:
        return b"", "", ""
    reference = world["reference"]
    queries = workload["records"]
    ref_fa = world["F"].write_fasta([reference[i] for i in plan["ref_idx"]], stage / "ref.faa")
    query_fa = world["F"].write_fasta([queries[i] for i in plan["query_idx"]], stage / "query.faa")
    makedb(world["binary"], ref_fa, stage / "db", stage / "makedb.log")
    log = blastp_pinned(
        world["binary"], world["contract"], stage / "db", query_fa,
        stage / "out.m8", stage, world["L"],
    )
    world["contract"].check_log(
        log, f"{workload['name']} {rule} k={k} g={g} group={plan['index']}",
    )
    return (stage / "out.m8").read_bytes(), str(stage / "out.m8"), log


def group_row(plan, rows: int, tau: int, empty_body: bool) -> dict:
    return {
        "index": plan["index"],
        "range": plan["range"],
        "u_g": len(plan["u_g"]),
        "db_letters": plan["db_letters"],
        "query_letters": plan["query_letters"],
        "rows": rows,
        "tau": tau,
        "empty": empty_body,
    }


def _attempt(g, passed, refusal, detail, lines, tau, groups, complete, replay_paths) -> dict:
    return {
        "g": g, "passed": passed, "refusal": refusal, "detail": detail, "lines": lines,
        "tau": tau, "groups": groups, "fhat_complete": complete, "replay_paths": replay_paths,
    }


def run_attempt(world, workload, u_q, g: int, requested: int, rule: str, k: int, clock: dict) -> dict:
    """One group size. A fence failure stops this size; the caller may try the next."""
    contract = world["contract"]
    started = time.perf_counter()
    try:
        plans = plan_groups(world, workload, u_q, g)
    except contract.ContractError as exc:
        clock["grouping"] += time.perf_counter() - started
        return _attempt(g, False, "preconditions", str(exc), [], 0, [], False, [])
    except (ValueError, TypeError):
        clock["grouping"] += time.perf_counter() - started
        raise
    clock["grouping"] += time.perf_counter() - started
    lines: list[str] = []
    groups = []
    tau = 0
    replay_paths = []
    for plan in plans:
        if plan["empty"]:
            groups.append(group_row(plan, 0, 0, True))
            continue
        try:
            contract.check_preconditions(
                plan["db_letters"], plan["query_letters"],
                f"{workload['name']} {rule} k={k} g={g} group={plan['index']}",
            )
        except contract.ContractError as exc:
            groups.append(group_row(plan, 0, 0, False))
            return _attempt(g, False, "preconditions", str(exc), lines, tau, groups, False, replay_paths)
        started = time.perf_counter()
        try:
            body, path, _log = replay_plan(world, workload, plan, g, requested, rule, k)
            kept, gtau = rho_tau(
                world["compare"], body, plan["group_ids"], plan["u_g"], u_q, workload["q_pos"],
            )
        except contract.ContractError as exc:
            clock["replay"] += time.perf_counter() - started
            groups.append(group_row(plan, 0, 0, False))
            return _attempt(g, False, "check_log", str(exc), lines, tau, groups, False, replay_paths)
        except (DiamondError, ValueError, OSError, UnicodeError):
            clock["replay"] += time.perf_counter() - started
            raise
        clock["replay"] += time.perf_counter() - started
        lines.extend(kept)
        tau += gtau
        if path:
            replay_paths.append(path)
        groups.append(group_row(plan, len(kept), gtau, False))
        if gtau > 0:
            complete = plan["index"] == len(plans) - 1
            return _attempt(g, False, "tau", f"tau={tau}", lines, tau, groups, complete, replay_paths)
    return _attempt(g, True, None, None, lines, tau, groups, True, replay_paths)


def candidate_sizes(requested: int, n_query: int) -> list[int]:
    if requested == 1:
        return list(range(1, n_query + 1))
    return [requested]


def assemble(world, workload, discovery, requested: int, rule: str, k: int, clock: dict):
    """Smallest passing g when requested g is 1. Requested g 4 does not fall forward."""
    attempts = []
    chosen = None
    u_q = discovery["u_q"]
    for g in candidate_sizes(requested, len(workload["records"])):
        attempt = run_attempt(world, workload, u_q, g, requested, rule, k, clock)
        attempts.append({
            "g": g,
            "passed": attempt["passed"],
            "refusal": attempt["refusal"],
            "detail": attempt["detail"],
        })
        chosen = attempt
        if attempt["passed"] or requested != 1:
            break
    if chosen is None:
        chosen = _attempt(None, False, "preconditions", "no g passed", [], 0, [], False, [])
    return chosen, attempts


def cell_base(workload, rule: str, k: int, requested: int) -> dict:
    return {
        "workload": workload["name"],
        "data": "development",
        "k": k,
        "rule": rule,
        "requested_g": requested,
        "used_g": None,
        "n_query": len(workload["records"]),
        "exact": None,
        "miss": None,
        "spur": None,
        "phi": None,
        "ordered_equal": None,
        "tau": None,
        "refusal": None,
        "fhat_complete": None,
        "seconds": {"discovery": 0.0, "grouping": 0.0, "replay": 0.0, "stock": 0.0},
        "discovery_reused": False,
        "stock_reused": False,
        "discovery_paths": [],
        "stock_path": None,
        "fhat_path": None,
    }


def execution_cell(cell: dict, stage: str, exc: Exception) -> dict:
    detail = {"stage": stage, "error": f"{type(exc).__name__}: {exc}"}
    if isinstance(exc, DiamondError):
        detail["returncode"] = exc.returncode
        detail["stderr_tail"] = stderr_tail(exc.stderr)
    cell["execution_failure"] = detail
    return cell


def compare_cell(world, cell, fhat: bytes, stock, discovery_paths: list[str], refused: bool) -> None:
    compare = world["compare"]
    bodies = [Path(path).read_bytes() for path in discovery_paths]
    scored = compare.miss_spur(stock["body"], bodies)
    cell["miss"] = scored["miss"]
    cell["spur"] = scored["spur"]
    cell["phi"] = compare.phi(fhat, stock["body"], cell["n_query"])
    equal = compare.ordered_equal(fhat, stock["body"])
    cell["ordered_equal"] = equal
    cell["exact"] = compare.cell_outcome(equal, refused)


def write_fhat(world, workload, rule, k, requested, fhat: bytes) -> str:
    path = world["out"] / "fhat" / workload["name"] / f"k{k}" / rule / f"req{requested}" / "fhat.m8"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fhat)
    return str(path)


def run_cell(world, workload, rule, k, requested, ranges, discovery_cache, stock_cache) -> tuple[dict, str | None]:
    cell = cell_base(workload, rule, k, requested)
    try:
        stock, stock_s, stock_reused = ensure_stock(world, workload, stock_cache)
    except DeterminismError as exc:
        cell["stock_path"] = str(exc.first)
        cell["stock_repeat_path"] = str(exc.second)
        cell["refusal"] = "determinism"
        return cell, "DETERMINISM_FAILURE"
    except OracleRefusal as exc:
        cell["exact"] = world["compare"].cell_outcome(False, True)
        cell["refusal"] = exc.kind
        cell["detail"] = str(exc)
        return cell, None
    except (DiamondError, ValueError, OSError, UnicodeError, TypeError) as exc:
        return execution_cell(cell, "stock", exc), "EXECUTION_FAILURE"
    cell["seconds"]["stock"] = stock_s
    cell["stock_reused"] = stock_reused
    cell["stock_path"] = stock["path"]
    cell["stock_sha256"] = stock["sha256"]
    try:
        discovery, disc_s, disc_reused = discover(world, workload, rule, k, ranges, discovery_cache)
    except OracleRefusal as exc:
        cell["exact"] = world["compare"].cell_outcome(False, True)
        cell["refusal"] = exc.kind
        cell["detail"] = str(exc)
        return cell, None
    except (DiamondError, ValueError, OSError, UnicodeError, TypeError) as exc:
        return execution_cell(cell, "discovery", exc), "EXECUTION_FAILURE"
    cell["seconds"]["discovery"] = disc_s
    cell["discovery_reused"] = disc_reused
    cell["discovery_paths"] = list(discovery["paths"])
    cell["discovery"] = list(discovery["paths"])
    clock = {"grouping": 0.0, "replay": 0.0}
    try:
        chosen, attempts = assemble(
            world, workload, discovery, requested, rule, k, clock,
        )
    except (DiamondError, ValueError, OSError, UnicodeError, TypeError) as exc:
        cell["seconds"]["grouping"] = clock["grouping"]
        cell["seconds"]["replay"] = clock["replay"]
        return execution_cell(cell, "replay", exc), "EXECUTION_FAILURE"
    cell["seconds"]["grouping"] = clock["grouping"]
    cell["seconds"]["replay"] = clock["replay"]
    cell["used_g"] = chosen["g"]
    cell["attempts"] = attempts
    cell["tau"] = chosen["tau"]
    cell["refusal"] = chosen["refusal"]
    cell["fhat_complete"] = chosen["fhat_complete"]
    cell["groups"] = chosen["groups"]
    if chosen.get("detail"):
        cell["detail"] = chosen["detail"]
    try:
        fhat = join_lines(chosen["lines"])
        cell["fhat_path"] = write_fhat(world, workload, rule, k, requested, fhat)
        refused = not chosen["passed"]
        compare_cell(world, cell, fhat, stock, discovery["paths"], refused)
    except (OSError, ValueError, UnicodeError, KeyError, TypeError) as exc:
        return execution_cell(cell, "compare", exc), "EXECUTION_FAILURE"
    if cell["miss"] > 0:
        return cell, "miss"
    return cell, None


def run_grid(out: Path, binary: Path, root: Path, F, contract, split, result: dict) -> int:
    from carc.shard import compare

    reference = F.read_fasta_fast(Path(REFERENCE_PATH))
    try:
        contract.check_records(reference, "reference", hashes=True)
    except contract.ContractError as exc:
        raise PinError("reference", str(exc)) from exc
    n = len(reference)
    if n != REFERENCE_N:
        raise PinError("reference", f"record count {n} != {REFERENCE_N}")
    L = sum(len(record[2]) for record in reference)
    result["n"] = n
    result["L"] = L
    result["dbsize"] = L
    result["theta"] = list(contract.THETA_NR)
    ranges = load_cuts(Path(result["cuts_path"]), n, L)
    e_ids = {record[0] for record in reference}
    ref_pos = {record[0]: index for index, record in enumerate(reference)}
    workloads = []
    for spec in WORKLOADS:
        records, q_pos, letters = load_queries(F, contract, spec)
        workloads.append({
            "name": spec["name"],
            "path": spec["path"],
            "records": records,
            "q_pos": q_pos,
            "letters": letters,
        })
    world = {
        "out": out,
        "binary": binary,
        "reference": reference,
        "ref_pos": ref_pos,
        "e_ids": e_ids,
        "L": L,
        "n": n,
        "F": F,
        "contract": contract,
        "split": split,
        "compare": compare,
        "root": root,
    }
    discovery_cache: dict = {}
    stock_cache: dict = {}
    result["stock_paths"] = {}
    for k in KS:
        for rule in RULES:
            for requested in REQUESTED_G:
                for workload in workloads:
                    cell, kind = run_cell(
                        world, workload, rule, k, requested, ranges[(rule, k)],
                        discovery_cache, stock_cache,
                    )
                    result["cells"].append(cell)
                    if workload["name"] in stock_cache:
                        result["stock_paths"][workload["name"]] = stock_cache[workload["name"]]["path"]
                    exact = cell.get("exact")
                    miss = cell.get("miss")
                    print(
                        f"{workload['name']} k={k} {rule} requested_g={requested} "
                        f"used_g={cell.get('used_g')} exact={exact} miss={miss} stop={kind}",
                        flush=True,
                    )
                    if kind == "miss":
                        result["outcome"] = "stopped"
                        result["stop_reason"] = "miss"
                        return 0
                    if kind:
                        result["outcome"] = kind
                        result["stop_reason"] = kind
                        return 1
    result["outcome"] = "completed"
    result["stop_reason"] = None
    return 0


def seal(root: Path, result: dict) -> bool:
    """Re-hash frozen sources. Return True when the end observation mismatches."""
    end = observe_frozen(root)
    result["frozen_hashes"]["end"] = end
    return frozen_mismatch(end) is not None


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[2]
    if len(argv) != 4:
        sys.stderr.write("usage: python3 -I carc/shard/execute.py OUT DIAMOND CUTS_JSON\n")
        if len(argv) >= 2:
            try:
                out = Path(argv[1])
                out.mkdir(parents=True, exist_ok=True)
                result = blank_result(observe_frozen(root))
                result["outcome"] = "INVALID_INPUT"
                result["stop_reason"] = "INVALID_INPUT"
                result["pin"] = "argv"
                result["problem"] = "expected OUT DIAMOND CUTS_JSON"
                if seal(root, result):
                    result["outcome"] = "PROTECTED_HASH"
                    result["stop_reason"] = "PROTECTED_HASH"
                    write_result(out, result)
                    return 1
                write_result(out, result)
            except OSError as exc:
                sys.stderr.write(f"{type(exc).__name__}: {exc}\n")
        return 2

    out = Path(argv[1])
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        sys.stderr.write(f"OUT: {type(exc).__name__}: {exc}\n")
        return 2

    start = observe_frozen(root)
    result = blank_result(start)
    result["cuts_path"] = str(Path(argv[3]))
    code = 1
    try:
        if frozen_mismatch(start):
            result["outcome"] = "PROTECTED_HASH"
            result["stop_reason"] = "PROTECTED_HASH"
            result["pin"] = frozen_mismatch(start)
            code = 1
        else:
            install_path(root)
            import fast_update as F
            import contract
            import carc.shard.split as split

            if not theta_holds(contract):
                result["outcome"] = "PROTECTED_HASH"
                result["stop_reason"] = "PROTECTED_HASH"
                result["problem"] = "THETA_NR is not --no-ranking with -k 0"
                code = 1
            else:
                assert contract.THETA_NR[-1] == "--no-ranking"
                assert contract.THETA_NR[contract.THETA_NR.index("-k") + 1] == "0"
                digest = pin_binary(Path(argv[2]))
                result["binary"] = {"path": BINARY_PATH, "sha256": digest}
                try:
                    ref_md5, _sha, _size = file_digests(Path(REFERENCE_PATH))
                except OSError as exc:
                    raise PinError("reference", f"{type(exc).__name__}: {exc}") from exc
                if ref_md5 != REFERENCE_MD5:
                    raise PinError("reference", "md5 mismatch")
                for spec in WORKLOADS:
                    pin_workload(spec)
                code = run_grid(out, Path(argv[2]), root, F, contract, split, result)
    except PinError as exc:
        result["outcome"] = "INVALID_INPUT"
        result["stop_reason"] = "INVALID_INPUT"
        result["pin"] = exc.pin
        result["problem"] = exc.problem
        code = 2
    except Exception as exc:
        if result.get("outcome") is None:
            result["outcome"] = "EXECUTION_FAILURE"
            result["stop_reason"] = "EXECUTION_FAILURE"
            result["error"] = f"{type(exc).__name__}: {exc}"
        code = 1
    changed = seal(root, result)
    if changed:
        result["outcome"] = "PROTECTED_HASH"
        result["stop_reason"] = "PROTECTED_HASH"
        code = 1
    elif result.get("outcome") is None:
        result["outcome"] = "EXECUTION_FAILURE"
        result["stop_reason"] = "EXECUTION_FAILURE"
        code = 1
    write_result(out, result)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
