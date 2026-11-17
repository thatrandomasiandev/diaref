#!/usr/bin/env python3
"""Registered CARC benchmark: maintained N_rec + --no-ranking update vs matching θ_nr stock (carc/bench/PROTOCOL.md).

Usage: python3 -I carc/bench/run_bench.py OUT PROD_BINARY PROD_MANIFEST
Setup (untimed, reported): identities, cache fill under θ_nr per workload (timed separately).
Per workload, 5 pairs in a frozen order; arms F (full stock) and U (update), each a fresh directory, run
sequentially in this one job. Correctness checked after each pair; stop on a correctness failure.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))
import contract as C  # noqa: E402
import update as U  # noqa: E402

HALO_ROOT = Path(os.environ["HALO_ROOT"])
REL01, REL03 = HALO_ROOT / "inputs/uniprot_sprot_2026_01.fasta.gz", HALO_ROOT / "inputs/uniprot_sprot_2026_03.fasta.gz"
X = HALO_ROOT / "transfer_20261116/files"
WORKLOADS = [("W1_dev", X / "pilots/pilot4b_two_axis/work/q1000.faa"), ("W2_heldout", X / "validation/work/qv1000.faa")]
EXPECT = {"prod": "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e",
          "rel01_md5": "5245b19456d9a063b13c46602269bc5f", "rel03_md5": "bc9d398533e6df582b563c6c03093bd0",
          "W1_dev_md5": "73885735a402007a416ddcc7ef8b694a", "W2_heldout_md5": "696269204269639baa2617bacfb6088f"}
PAIRS = 1 if os.environ.get("HALO_BENCH_SMOKE") else 5
ORDER_SEED = 20261203


class CorrectnessFailure(Exception):
    pass


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def md5(p) -> str:
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def timed(argv, log: Path | None = None) -> dict:
    """Run one process; wall time from the clock, rusage from os.wait4 (that process and its waited-for
    descendants: ru_maxrss is the largest single process, NOT a simultaneous whole-job peak)."""
    t0 = time.perf_counter()
    p = subprocess.Popen([str(a) for a in argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    err = p.stderr.read()
    _pid, status, ru = os.wait4(p.pid, 0)
    wall = time.perf_counter() - t0
    if log:
        log.write_bytes(err)
    return {"wall_s": wall, "exit": os.waitstatus_to_exitcode(status), "max_single_process_rss_kb": ru.ru_maxrss,
            "user_s": ru.ru_utime, "sys_s": ru.ru_stime, "stderr_tail": err.decode(errors="replace")[-400:]}


def arm_F(d: Path, binary: Path, q: Path) -> dict:
    """T_F: compressed new-release FASTA -> fresh .dmnd -> θ_nr stock search -> completed output."""
    d.mkdir(parents=True)
    t0 = time.perf_counter()
    mk = timed([binary, "makedb", "--in", REL03, "--db", d / "full", "--threads", "8"], d / "makedb.log")
    se = timed([binary, "blastp", "--db", d / "full", "--query", q, "--out", d / "out.m8", "--tmpdir", d, *C.THETA_NR], d / "search.log")
    T = time.perf_counter() - t0
    if mk["exit"] or se["exit"]:
        raise RuntimeError(f"F arm command failed: {mk['stderr_tail']} {se['stderr_tail']}")
    return {"T_F_s": T, "makedb": mk, "search": se, "layout": C.check_log((d / "search.log").read_text(), "F")}


def arm_U(d: Path, binary: Path, q: Path, cache: Path, meta: Path) -> dict:
    """T_U: one process from the persistent state to published, contract-checked output."""
    d.mkdir(parents=True)
    r = timed([sys.executable, "-I", ROOT / "carc/bench/update_cli.py", "--old", REL01, "--new", REL03, "--query", q,
               "--cache", cache, "--cache-meta", meta, "--diamond", binary, "--work", d], d.parent / f"{d.name}_cli.log")
    st = json.loads((d / "status.json").read_text()) if (d / "status.json").exists() else {}
    return {"T_U_s": r["wall_s"], "process": r, "status": st}


def main() -> int:
    out, prod, pman = (Path(a).resolve() for a in sys.argv[1:4])
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "REGISTERED_CARC_BENCHMARK" if PAIRS == 5 else "EXPLORATORY_SMOKE", "protocol": "carc/bench/PROTOCOL.md",
               "job": os.environ.get("SLURM_JOB_ID"), "host": os.uname().nodename,
               "slurm": {k: os.environ.get(k) for k in ("SLURM_CPUS_PER_TASK", "SLURM_CPUS_ON_NODE", "SLURM_JOB_CPUS_PER_NODE",
                                                         "SLURM_MEM_PER_NODE", "SLURM_JOB_PARTITION", "SLURM_JOB_ACCOUNT")},
               "checkout_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
               "sources_sha256": {p: sha(ROOT / p) for p in ("carc/bench/PROTOCOL.md", "carc/bench/run_bench.py", "carc/bench/update_cli.py",
                                                             "halo/contract.py", "halo/update.py", "nrec/nrec.py", "engineering/fast_update.py")},
               "prod_sha256": sha(prod), "theta_nr": C.THETA_NR, "storage": str(out), "started": time.time()}
    save = lambda: (out / "result.json").write_text(json.dumps(R, indent=1, default=str))  # noqa: E731
    ids = {"prod": R["prod_sha256"], "rel01_md5": md5(REL01), "rel03_md5": md5(REL03)}
    ids.update({f"{n}_md5": md5(q) for n, q in WORKLOADS})
    R["identities"] = ids
    if ids != EXPECT or EXPECT["prod"] not in pman.read_text():
        R["outcome"] = "INVALID"; R["reason"] = "identity"; save(); return 1
    rng = random.Random(ORDER_SEED)
    order = {}
    for n, _ in WORKLOADS:
        order[n] = []
        for _ in range(PAIRS):
            o = ["F", "U"]; rng.shuffle(o); order[n].append(o)
    R["order"] = order
    save()
    try:
        for name, q in WORKLOADS:
            W = R.setdefault("workloads", {}).setdefault(name, {"pairs": []})
            # Setup (untimed for s_i): cache fill under θ_nr on the old release, reported separately.
            cf = out / name / "cache_fill"
            t0 = time.perf_counter()
            s0 = U.stock(prod, REL01, q, cf / "S0.m8", cf / "work", C.THETA_NR)
            W["cache_fill"] = {"wall_s": time.perf_counter() - t0, "search_s": s0["search_s"], "rows": len((cf / "S0.m8").read_bytes().splitlines()),
                               "S0_sha256": sha(cf / "S0.m8")}
            meta = {"binary_sha256": sha(prod), "theta": C.THETA_NR, "cache_sha256": sha(cf / "S0.m8"), "query_sha256": sha(q),
                    "stock_layout": s0["layout"]}
            (cf / "cache_meta.json").write_text(json.dumps(meta))
            W["persistent_state_at_U_start"] = {"old_release": str(REL01), "new_release": str(REL03), "query": str(q),
                                               "cache": str(cf / "S0.m8"), "cache_meta": str(cf / "cache_meta.json"),
                                               "binary": str(prod), "manifest": None}
            save()
            first_F = None
            for i, o in enumerate(order[name]):
                pd = out / name / f"pair_{i}"
                rec = {"pair": i, "order": o}
                for arm in o:
                    if arm == "F":
                        rec["F"] = arm_F(pd / "F", prod, q)
                    else:
                        rec["U"] = arm_U(pd / "U", prod, q, cf / "S0.m8", cf / "cache_meta.json")
                W["pairs"].append(rec); save()
                oF = (pd / "F" / "out.m8").read_bytes()
                st = rec["U"]["status"]
                if first_F is None:
                    first_F = oF
                rec["F_deterministic_vs_pair0"] = oF == first_F
                if st.get("status") != "PUBLISHED":
                    rec["refusal"] = st.get("reasons"); save()
                    raise CorrectnessFailure(f"{name} pair {i}: update refused {st.get('reasons')}")
                oU = Path(st["output"]).read_bytes()
                T = {tuple(l.split(b"\t")[:2]) for l in oF.splitlines() if l.strip()}
                Cs = {(a.encode(), b.encode()) for a, b in json.loads((pd / "U" / "candidates.json").read_text())}
                rec["correct"] = {"output_equals_stock": oU == oF, "tripwire": st.get("tripwire"), "M": len(T - Cs),
                                  "predicates": st.get("predicates"), "F_deterministic": rec["F_deterministic_vs_pair0"]}
                rec["s"] = rec["F"]["T_F_s"] / rec["U"]["T_U_s"]
                save()
                print(name, i, o, f"T_F={rec['F']['T_F_s']:.2f} T_U={rec['U']['T_U_s']:.2f} s={rec['s']:.3f}", rec["correct"], flush=True)
                c = rec["correct"]
                if not (c["output_equals_stock"] and c["tripwire"] == 0 and c["M"] == 0 and all((c["predicates"] or {}).values())
                        and c["F_deterministic"]):
                    raise CorrectnessFailure(f"{name} pair {i}: {c}")
            W["median_s"] = statistics.median(p["s"] for p in W["pairs"])
            W["T_F_s"] = [p["F"]["T_F_s"] for p in W["pairs"]]; W["T_U_s"] = [p["U"]["T_U_s"] for p in W["pairs"]]
            save()
        R["outcome"] = "COMPLETED"
    except CorrectnessFailure as e:
        R["outcome"] = "CORRECTNESS_FAILURE"; R["reason"] = str(e)
    except Exception as e:
        R["outcome"] = "INFRASTRUCTURE_FAILURE"; R["reason"] = repr(e); R["traceback"] = traceback.format_exc()
    R["finished"] = time.time(); save()
    print(R["outcome"], R.get("reason", ""), {n: R.get("workloads", {}).get(n, {}).get("median_s") for n, _ in WORKLOADS})
    return 0 if R["outcome"] == "COMPLETED" else 1


if __name__ == "__main__":
    sys.exit(main())
