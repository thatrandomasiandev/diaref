#!/usr/bin/env python3
"""Frozen paired benchmark: full rerun (F) vs optimized two-axis halo update (U). See PROTOCOL.md.

Usage (from project root): python3 -I benchmark/run_benchmark.py
Writes benchmark/work/benchmark.json and per-pair directories. Stops on any correctness failure.
"""
from __future__ import annotations

import hashlib
import json
import platform
import random
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
WORK = BENCH / "work"
sys.path.insert(0, str(ROOT / "engineering"))
import fast_update as F  # noqa: E402

INP = ROOT / "pilots" / "pilot1_halo" / "inputs"
P4B = ROOT / "pilots" / "pilot4b_two_axis" / "work"
DIAMOND = INP / "diamond"
NEW = INP / "uniprot_sprot_2026_03.fasta.gz"
OLD = INP / "uniprot_sprot_2026_01.fasta.gz"
QUERY = P4B / "q1000.faa"
CACHE = P4B / "S_old.m8"
STOCK = P4B / "S_new.m8"
EXPECT = {"diamond": "f2671a9f9a3ab3e42c8e65bea223212b", "new": "bc9d398533e6df582b563c6c03093bd0",
          "old": "5245b19456d9a063b13c46602269bc5f", "query": "73885735a402007a416ddcc7ef8b694a",
          "cache": "8464ceb4167e9435c070fe12c8e5fbe1", "stock": "f113f1e4a6582c978df5d1a15e536fd3"}
SEED, PAIRS = 20261118, 5
FROZEN_ORDER = [["U", "F"], ["F", "U"], ["U", "F"], ["U", "F"], ["U", "F"]]


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def timed(argv) -> float:
    t = time.perf_counter()
    p = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    wall = time.perf_counter() - t
    if p.returncode != 0:
        raise SystemExit(f"command failed ({p.returncode}): {' '.join(map(str, argv))}\n{p.stderr.decode()[-500:]}")
    return wall


def arm_F(d: Path) -> dict:
    d.mkdir(parents=True)
    t0 = time.perf_counter()
    tb = timed([DIAMOND, "makedb", "--in", NEW, "--db", d / "full", "--threads", "8"])
    ts = timed([DIAMOND, "blastp", "--db", d / "full", "--query", QUERY, "--out", d / "out.m8",
                "--tmpdir", d, *F.ARGV])
    return {"T": time.perf_counter() - t0, "build_s": tb, "search_s": ts, "output": d / "out.m8"}


def arm_U(d: Path, manifest: Path, meta: Path) -> dict:
    d.mkdir(parents=True)
    t = timed([sys.executable, "-I", BENCH / "run_update.py", "--new", NEW, "--query", QUERY, "--cache", CACHE,
               "--cache-meta", meta, "--manifest", manifest, "--diamond", DIAMOND, "--work", d])
    info = json.loads((d / "update.json").read_text())
    return {"T": t, **info, "output": d / "update_output.m8"}


def main() -> int:
    if WORK.exists() and any(WORK.iterdir()):
        raise SystemExit("benchmark/work must be empty")
    WORK.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    order = []
    for _ in range(PAIRS):
        o = ["F", "U"]; rng.shuffle(o); order.append(o)
    if order != FROZEN_ORDER:
        raise SystemExit("order does not match the frozen order")
    R = {"label": "BENCHMARK", "protocol": "benchmark/PROTOCOL.md", "seed": SEED, "order": order,
         "started_utc": datetime.now(timezone.utc).isoformat(), "host": platform.node(),
         "platform": platform.platform(), "machine": platform.machine(),
         "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in (BENCH / "PROTOCOL.md", BENCH / "run_benchmark.py", BENCH / "run_update.py",
                                     ROOT / "engineering" / "fast_update.py")}}
    ids = {"diamond": md5(DIAMOND), "new": md5(NEW), "old": md5(OLD), "query": md5(QUERY),
           "cache": md5(CACHE), "stock": md5(STOCK)}
    R["input_md5"] = ids
    if ids != EXPECT:
        raise SystemExit(f"input identity mismatch: {ids}")
    stock = STOCK.read_bytes()
    meta = WORK / "cache_meta.json"
    meta.write_text(json.dumps({"old_source_md5": EXPECT["old"], "cache_md5": EXPECT["cache"],
                                "query_md5": EXPECT["query"]}))
    R["pairs"] = []
    for i, o in enumerate(order):
        pd = WORK / f"pair_{i}"
        (pd / "M").mkdir(parents=True)
        m = F.build_manifest(OLD, pd / "M" / "M0.manifest", 16, 32, source_md5=EXPECT["old"])  # T_M, fresh
        rec = {"pair": i, "order": o, "T_M_s": m["build_s"], "manifest_bytes": m["bytes"]}
        for arm in o:
            if arm == "F":
                f = arm_F(pd / "F")
                f_ok = f["output"].read_bytes() == stock
                rec["F"] = {k: v for k, v in f.items() if k != "output"} | {"output_equals_stock": f_ok}
            else:
                u = arm_U(pd / "U", pd / "M" / "M0.manifest", meta)
                u_ok = u["output"].read_bytes() == stock and u["tripwire"] == 0
                rec["U"] = {k: v for k, v in u.items() if k != "output"} | {"output_equals_stock": u["output"].read_bytes() == stock}
        R["pairs"].append(rec)
        (WORK / "benchmark.json").write_text(json.dumps(R, indent=2))
        if not rec["F"]["output_equals_stock"] or not rec["U"]["output_equals_stock"] or rec["U"]["tripwire"] != 0:
            R["stopped"] = f"correctness failure in pair {i}"
            (WORK / "benchmark.json").write_text(json.dumps(R, indent=2))
            print(R["stopped"]); return 1
        rec["s_warm"] = rec["F"]["T"] / rec["U"]["T"]
        rec["s_cold"] = rec["F"]["T"] / (rec["T_M_s"] + rec["U"]["T"])
        print(f"pair {i} {o}: T_F={rec['F']['T']:.2f} T_U={rec['U']['T']:.2f} T_M={rec['T_M_s']:.2f} "
              f"s_warm={rec['s_warm']:.3f} s_cold={rec['s_cold']:.3f}")
    R["median_s_warm"] = statistics.median(p["s_warm"] for p in R["pairs"])
    R["median_s_cold"] = statistics.median(p["s_cold"] for p in R["pairs"])
    R["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (WORK / "benchmark.json").write_text(json.dumps(R, indent=2))
    print(f"median s_warm {R['median_s_warm']:.3f}  median s_cold {R['median_s_cold']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
