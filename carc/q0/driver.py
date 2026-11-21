#!/usr/bin/env python3
"""Qualify theta*_nr (--algo 0) and thread invariance on Swiss-Prot.

Does not edit halo/contract.py. Does not start S3. Development data. Not O1.
Not a speed claim. Submit only after R1 reports blocking 0.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from carc.shard import compare  # noqa: E402
from halo.contract import THETA_NR  # noqa: E402

SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
DIAMOND = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
DIAMOND_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
WORKLOADS = (
    ("W1", Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
     "73885735a402007a416ddcc7ef8b694a"),
    ("TE", Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
     "a703200e3967517b57f8f7469bb1bd8c"),
)


class Stop(Exception):
    pass


def digest(path: Path, algorithm: str) -> str:
    handle_hash = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            handle_hash.update(chunk)
    return handle_hash.hexdigest()


def refuse_shared(path: Path) -> None:
    got = path.resolve()
    shared = SHARED.resolve() if SHARED.is_dir() else SHARED
    if got == shared or str(got).startswith(str(shared) + "/"):
        raise Stop(f"refusing the shared checkout: {got}")


def flags(threads: int, star: bool) -> list[str]:
    out = list(THETA_NR)
    out[out.index("--threads") + 1] = str(threads)
    if star:
        out = out + ["--algo", "0"]
    return out


def theta_star_ok() -> None:
    base = flags(2, False)
    star = flags(2, True)
    if "--algo" in base or star[-2:] != ["--algo", "0"]:
        raise Stop("theta*_nr argv is wrong")
    if flags(8, False)[flags(8, False).index("--threads") + 1] != "8":
        raise Stop("thread replacement failed")
    contract = (ROOT / "halo" / "contract.py").read_text(encoding="utf-8")
    if "QUERY_INDEXED_MIN_DB = 256 * (1 << 20)" not in contract:
        raise Stop("contract.py fence line changed")
    if '"--algo"' in contract:
        raise Stop("contract.py must not put --algo on an argv; Q0 appends it")


def run_diamond(argv: list[str], log: Path) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    Path(argv[argv.index("--tmpdir") + 1]).mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as handle:
        completed = subprocess.run(argv, stdout=handle, stderr=subprocess.STDOUT, check=False)
    if completed.returncode != 0:
        raise Stop(f"diamond failed: {log}")


def require_double_indexed(log: Path) -> None:
    text = log.read_text(encoding="utf-8", errors="replace")
    if "Algorithm: Double-indexed" not in text:
        raise Stop(f"log is not double-indexed: {log}")


def two_runs(binary: Path, db: Path, query: Path, out: Path, tag: str, threads: int, star: bool) -> tuple[bytes, float]:
    bodies = []
    walls = []
    for rep in (0, 1):
        dest = out / f"{tag}.r{rep}.m8"
        tmp = out / f"{tag}.r{rep}.tmp"
        log = out / f"{tag}.r{rep}.log"
        argv = [str(binary), "blastp", "--db", str(db), "--query", str(query), "--out", str(dest),
                "--tmpdir", str(tmp), *flags(threads, star)]
        import time
        start = time.monotonic()
        run_diamond(argv, log)
        walls.append(time.monotonic() - start)
        require_double_indexed(log)
        bodies.append(dest.read_bytes())
    if bodies[0] != bodies[1]:
        raise Stop(f"replicates differ: {tag}")
    return bodies[0], walls[0]


def distance(left: bytes, right: bytes) -> int:
    if compare.ordered_equal(left, right):
        return 0
    delta = compare.multiset_delta(left, right)
    return int(delta["missing"]) + int(delta["extra"]) + int(delta["value_changed"])


def self_check() -> None:
    theta_star_ok()
    print("q0 self-check ok")


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    if len(argv) != 1:
        print("usage: driver.py OUT | --self-check", file=sys.stderr)
        return 2
    out = Path(argv[0])
    refuse_shared(ROOT)
    refuse_shared(Path(__file__).resolve())
    if digest(DIAMOND, "sha256") != DIAMOND_SHA:
        raise Stop("diamond checksum")
    if digest(REFERENCE, "md5") != REFERENCE_MD5:
        raise Stop("reference checksum")
    for _name, path, md5 in WORKLOADS:
        if digest(path, "md5") != md5:
            raise Stop(f"workload checksum {path}")
    out.mkdir(parents=True, exist_ok=True)
    db = out / "db" / "sprot"
    db.parent.mkdir(parents=True, exist_ok=True)
    run_diamond(
        [str(DIAMOND), "makedb", "--in", str(REFERENCE), "--db", str(db), "--threads", "8",
         "--tmpdir", str(out / "db" / "tmp")],
        out / "db" / "makedb.log",
    )
    cells = []
    outcome = "pass"
    for name, query, _md5 in WORKLOADS:
        work = out / name
        base, base_wall = two_runs(DIAMOND, db, query, work, "theta_nr_t2", 2, False)
        star, star_wall = two_runs(DIAMOND, db, query, work, "theta_star_t2", 2, True)
        d_algo = distance(base, star)
        cells.append({"workload": name, "arm": "algo", "d": d_algo, "ordered_equal": d_algo == 0,
                      "wall_s_descriptive": star_wall, "baseline_wall_s_descriptive": base_wall})
        if d_algo != 0:
            outcome = "kill_theta_star"
        for threads in (8, 24):
            body, wall = two_runs(DIAMOND, db, query, work, f"theta_nr_t{threads}", threads, False)
            d_thr = distance(base, body)
            cells.append({"workload": name, "arm": f"threads_{threads}", "d": d_thr,
                          "ordered_equal": d_thr == 0, "wall_s_descriptive": wall})
            if d_thr != 0 and outcome == "pass":
                outcome = "finding_threads"
    payload = {
        "label": "Q0",
        "registered": True,
        "s3": False,
        "development_exact_is_o1": False,
        "speed_claim": False,
        "outcome": outcome,
        "prediction": "d=0 on algo and on threads 8 and 24",
        "cells": cells,
    }
    (out / "result.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"q0 outcome={outcome}")
    return 0 if outcome == "pass" else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Stop as error:
        print(f"q0 stop: {error}", file=sys.stderr)
        sys.exit(1)
