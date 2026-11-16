#!/usr/bin/env python3
"""Independent validation of the frozen optimized update on a disjoint query draw. See PROTOCOL.md.

Usage (from project root): python3 -I validation/run_validation.py [--work validation/work]
Timing accounting is identical to benchmark/run_benchmark.py (same arm definitions, same commands).
"""
from __future__ import annotations

import argparse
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
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "pilots" / "pilot1_halo"))
import fast_update as F  # noqa: E402  (frozen; checksum verified below)
from halo_pilot1 import read_fasta, write_fasta  # noqa: E402

INP = ROOT / "pilots" / "pilot1_halo" / "inputs"
DIAMOND, NEW, OLD = INP / "diamond", INP / "uniprot_sprot_2026_03.fasta.gz", INP / "uniprot_sprot_2026_01.fasta.gz"
GENOME = INP / "GCF_002853805.1_protein.faa.gz"
RUN_UPDATE = ROOT / "benchmark" / "run_update.py"
FROZEN_SHA256 = {"engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
                 "benchmark/run_update.py": "73349a0e0c4e14739c53d8c0c849be400e587189b8ac747a84de1e205dbd4506"}
EXPECT = {"diamond": "f2671a9f9a3ab3e42c8e65bea223212b", "new": "bc9d398533e6df582b563c6c03093bd0",
          "old": "5245b19456d9a063b13c46602269bc5f", "genome": "b170d133266427c46d87d99284e1fda3",
          "query": "696269204269639baa2617bacfb6088f", "pilot4b_query": "73885735a402007a416ddcc7ef8b694a"}
DRAW_SEED, ORDER_SEED, PAIRS = 20261119, 20261120, 5
FROZEN_ORDER = [["F", "U"], ["F", "U"], ["F", "U"], ["U", "F"], ["U", "F"]]


class ControlsFailed(Exception):
    pass


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def timed(argv) -> float:
    t = time.perf_counter()
    p = subprocess.run([str(a) for a in argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    wall = time.perf_counter() - t
    if p.returncode != 0:
        raise ControlsFailed(f"command failed ({p.returncode}): {argv[:3]} {p.stderr.decode()[-400:]}")
    return wall


def draw(work: Path) -> tuple[Path, list[int], bool]:
    g = read_fasta(GENOME)
    n = len(g)
    p1 = set(random.Random(20261017).sample(range(n), 300))
    rest = [i for i in range(n) if i not in p1]
    p4 = set(random.Random(20261202).sample(rest, 1000))
    rem = [i for i in rest if i not in p4]
    p4b = set(random.Random(20261117).sample(rem, 1000))
    remaining = [i for i in rem if i not in p4b]
    check4b = write_fasta([g[i] for i in sorted(p4b)], work / "pilot4b_regen_check.faa")
    if md5(check4b) != EXPECT["pilot4b_query"]:
        raise ControlsFailed("exclusion reconstruction does not reproduce pilot 4b's query file")
    pick = sorted(random.Random(DRAW_SEED).sample(remaining, 1000))
    q = write_fasta([g[i] for i in pick], work / "qv1000.faa")
    return q, pick, not (set(pick) & (p1 | p4 | p4b))


def arm_F(d: Path, query: Path) -> dict:
    d.mkdir(parents=True)
    t0 = time.perf_counter()
    tb = timed([DIAMOND, "makedb", "--in", NEW, "--db", d / "full", "--threads", "8"])
    ts = timed([DIAMOND, "blastp", "--db", d / "full", "--query", query, "--out", d / "out.m8", "--tmpdir", d, *F.ARGV])
    return {"T": time.perf_counter() - t0, "build_s": tb, "search_s": ts}


def arm_U(d: Path, query: Path, cache: Path, meta: Path, manifest: Path) -> dict:
    d.mkdir(parents=True)
    t = timed([sys.executable, "-I", RUN_UPDATE, "--new", NEW, "--query", query, "--cache", cache,
               "--cache-meta", meta, "--manifest", manifest, "--diamond", DIAMOND, "--work", d])
    return {"T": t, **json.loads((d / "update.json").read_text())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=ROOT / "validation" / "work")
    work = ap.parse_args().work.resolve()
    if work.exists() and any(work.iterdir()):
        ap.error("work directory must be empty")
    work.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "VALIDATION", "protocol": "validation/PROTOCOL.md", "draw_seed": DRAW_SEED,
               "order_seed": ORDER_SEED, "started_utc": datetime.now(timezone.utc).isoformat(),
               "host": platform.node(), "platform": platform.platform()}

    def finish(outcome, why):
        R.update({"outcome": outcome, "reason": why, "finished_utc": datetime.now(timezone.utc).isoformat()})
        (work / "validation.json").write_text(json.dumps(R, indent=2))
        print(outcome, why)
        return 0 if outcome == "VALIDATED" else 1

    try:
        impl = {k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest() for k in FROZEN_SHA256}
        R["implementation_sha256"] = impl
        if impl != FROZEN_SHA256:
            raise ControlsFailed("implementation differs from frozen checksums")
        ids = {"diamond": md5(DIAMOND), "new": md5(NEW), "old": md5(OLD), "genome": md5(GENOME)}
        R["input_md5"] = ids
        for k, v in ids.items():
            if v != EXPECT[k]:
                raise ControlsFailed(f"{k} md5 {v}")
        query, pick, disjoint = draw(work)
        R["query"] = {"md5": md5(query), "n": len(pick), "disjoint_from_pilots_1_4_4b": disjoint}
        (work / "query_indices.json").write_text(json.dumps(pick))
        if R["query"]["md5"] != EXPECT["query"] or not disjoint:
            raise ControlsFailed("query draw md5 or disjointness")
        rng = random.Random(ORDER_SEED); order = []
        for _ in range(PAIRS):
            o = ["F", "U"]; rng.shuffle(o); order.append(o)
        if order != FROZEN_ORDER:
            raise ControlsFailed("order differs from frozen order")
        R["order"] = order

        # Prerequisite: cache fill on the old release (timed, reported, not part of the update)
        pre = work / "prereq"; pre.mkdir()
        tb = timed([DIAMOND, "makedb", "--in", OLD, "--db", pre / "old_full", "--threads", "8"])
        ts = timed([DIAMOND, "blastp", "--db", pre / "old_full", "--query", query, "--out", pre / "S_old.m8",
                    "--tmpdir", pre, *F.ARGV])
        cache = pre / "S_old.m8"
        R["cache_fill"] = {"build_s": tb, "search_s": ts, "rows": len(cache.read_bytes().splitlines()), "md5": md5(cache)}
        meta = work / "cache_meta.json"
        meta.write_text(json.dumps({"old_source_md5": EXPECT["old"], "cache_md5": md5(cache), "query_md5": R["query"]["md5"]}))

        # Oracle
        timed([DIAMOND, "makedb", "--in", NEW, "--db", pre / "new_full", "--threads", "8"])
        timed([DIAMOND, "blastp", "--db", pre / "new_full", "--query", query, "--out", pre / "S_new.m8", "--tmpdir", pre, *F.ARGV])
        timed([DIAMOND, "blastp", "--db", pre / "new_full", "--query", query, "--out", pre / "S_new2.m8", "--tmpdir", pre, *F.ARGV])
        oracle = (pre / "S_new.m8").read_bytes()
        if oracle != (pre / "S_new2.m8").read_bytes():
            raise ControlsFailed("oracle nondeterministic")
        R["oracle"] = {"rows": len(oracle.splitlines()), "md5": hashlib.md5(oracle).hexdigest()}

        R["pairs"] = []
        for i, o in enumerate(order):
            pd = work / f"pair_{i}"
            (pd / "M").mkdir(parents=True)
            m = F.build_manifest(OLD, pd / "M" / "M0.manifest", 16, 32, source_md5=EXPECT["old"])
            rec = {"pair": i, "order": o, "T_M_s": m["build_s"], "manifest_bytes": m["bytes"]}
            for arm in o:
                if arm == "F":
                    rec["F"] = arm_F(pd / "F", query)
                    rec["F"]["output_equals_stock"] = (pd / "F" / "out.m8").read_bytes() == oracle
                else:
                    rec["U"] = arm_U(pd / "U", query, cache, meta, pd / "M" / "M0.manifest")
                    rec["U"]["output_equals_stock"] = (pd / "U" / "update_output.m8").read_bytes() == oracle
            R["pairs"].append(rec)
            (work / "validation.json").write_text(json.dumps(R, indent=2))
            if not (rec["F"]["output_equals_stock"] and rec["U"]["output_equals_stock"] and rec["U"]["tripwire"] == 0):
                return finish("FAIL", f"correctness failure in pair {i}")
            rec["s_warm"] = rec["F"]["T"] / rec["U"]["T"]
            rec["s_cold"] = rec["F"]["T"] / (rec["T_M_s"] + rec["U"]["T"])
            print(f"pair {i} {o}: T_F={rec['F']['T']:.2f} T_U={rec['U']['T']:.2f} T_M={rec['T_M_s']:.2f} "
                  f"s_warm={rec['s_warm']:.3f} s_cold={rec['s_cold']:.3f}")
        R["median_s_warm"] = statistics.median(p["s_warm"] for p in R["pairs"])
        R["median_s_cold"] = statistics.median(p["s_cold"] for p in R["pairs"])
    except ControlsFailed as e:
        return finish("CONTROLS_FAILED", str(e))
    return finish("VALIDATED", "all 5 update and 5 full-rerun outputs equal stock; tripwire 0 throughout")


if __name__ == "__main__":
    sys.exit(main())
