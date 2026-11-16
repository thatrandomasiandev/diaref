#!/usr/bin/env python3
"""ENGINEERING MEASUREMENT (not a benchmark). Stage profile of pilot 4b's arm P update path.

Re-executes arm P's logic with stage timers, using the frozen pilot 4b functions unchanged
(diff, contexts, halo, read_fasta, write_fasta, DIAMOND options). Inputs: pilot 4b's fixed inputs,
its cache-fill output S_old (prerequisite, not timed) and its stock S_new (oracle).
Usage: python3 -I engineering/profile_4b.py [--work engineering/work_profile] [--cprofile]
"""
from __future__ import annotations

import argparse
import cProfile
import hashlib
import importlib.util
import io
import json
import pstats
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOTS = ROOT / "pilots"
P4B_DIR = PILOTS / "pilot4b_two_axis"
spec = importlib.util.spec_from_file_location("p4b", P4B_DIR / "two_axis_pilot4b.py")
p4b = importlib.util.module_from_spec(spec); spec.loader.exec_module(p4b)
INP = PILOTS / "pilot1_halo" / "inputs"


class Timer:
    def __init__(self):
        self.t = defaultdict(float)

    def __call__(self, stage):
        timer = self

        class _C:
            def __enter__(s): s.t0 = time.perf_counter()
            def __exit__(s, *a): timer.t[stage] += time.perf_counter() - s.t0
        return _C()


def run(work: Path, do_cprofile: bool) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    T = Timer()
    dmd = p4b.Diamond(INP / "diamond", work)
    query = P4B_DIR / "work" / "q1000.faa"
    cache = p4b.body(P4B_DIR / "work" / "S_old.m8")           # prerequisite (cache fill), untimed
    stock_raw = (P4B_DIR / "work" / "S_new.m8").read_bytes()    # oracle, untimed
    pin = p4b.EXPECT["new"]["letters"]
    t_total0 = time.perf_counter()

    with T("parse_new"):
        new = p4b.read_fasta(INP / "uniprot_sprot_2026_03.fasta.gz")
    with T("parse_old"):
        old = p4b.read_fasta(INP / "uniprot_sprot_2026_01.fasta.gz")
    prof = None
    with T("diff"):
        if do_cprofile:
            prof = cProfile.Profile(); prof.enable()
        d = p4b.diff(old, new, 16, 32)
        if prof:
            prof.disable()
    with T("select"):
        sel = d["delta"] | d["nchanged"]
        sel_names = {new[i][0] for i in sel}
        pos = {e[0]: i for i, e in enumerate(new)}
    with T("halo"):
        disc_idx = sorted(sel | p4b.halo(new, sel, 16, 32))
    with T("write"):
        disc_fa = p4b.write_fasta([new[i] for i in disc_idx], work / "P_disc.faa")
    with T("build"):
        disc_db = dmd.makedb(disc_fa)
    with T("search"):
        dmd.search(disc_db, query, work / "P_disc.m8", pin)
    with T("filter"):
        discovered = [r for r in p4b.body(work / "P_disc.m8") if r.split("\t")[1] in sel_names]
    with T("select"):
        stable_ok = {new[i][0] for i in range(len(new))} - sel_names - {new[i][0] for i in d["delta"]}
        cand = defaultdict(set)
        for r in cache:
            q, s = r.split("\t")[:2]
            if s in stable_ok:
                cand[q].add(s)
        for r in discovered:
            q, s = r.split("\t")[:2]
            cand[q].add(s)
        U = {pos[s] for ss in cand.values() for s in ss}
        U_names = {new[i][0] for i in U}
        qrecs = p4b.read_fasta(query)
        qnames = [r[0] for r in qrecs]
        keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
    with T("halo"):
        qh = p4b.halo(qrecs, keep_q, 16, 32)
        rep_idx = sorted(U | p4b.halo(new, U, 16, 32))
    with T("write"):
        rq = p4b.write_fasta([qrecs[i] for i in sorted(keep_q | qh)], work / "P_q.faa")
        rep_fa = p4b.write_fasta([new[i] for i in rep_idx], work / "P_rep.faa")
    with T("build"):
        rep_db = dmd.makedb(rep_fa)
    with T("search"):
        dmd.search(rep_db, rq, work / "P_rep.m8", pin)
    with T("filter"):
        cq = {qnames[i] for i in keep_q}
        rows = [r for r in p4b.body(work / "P_rep.m8") if r.split("\t")[0] in cq and r.split("\t")[1] in U_names]
        trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])
    with T("write"):
        out = work / "update_output.m8"
        out.write_text("".join(r + "\n" for r in rows))
    total = time.perf_counter() - t_total0

    stages = dict(T.t)
    summed = sum(stages.values())
    res = {"label": "ENGINEERING_PROFILE", "not_a_benchmark": True,
           "stages_s": stages, "summed_s": summed, "total_elapsed_s": total,
           "unaccounted_s": total - summed,
           "output_equals_stock": out.read_bytes() == stock_raw, "tripwire": trip,
           "sizes": {"delta": len(d["delta"]), "nchanged": len(d["nchanged"]), "disc_entries": len(disc_idx),
                     "rep_entries": len(rep_idx), "replay_queries": len(keep_q | qh)}}
    if prof:
        s = io.StringIO(); pstats.Stats(prof, stream=s).sort_stats("cumulative").print_stats(12)
        res["diff_cprofile_top"] = s.getvalue()
    (work / "profile.json").write_text(json.dumps(res, indent=2))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=ROOT / "engineering" / "work_profile")
    ap.add_argument("--cprofile", action="store_true")
    a = ap.parse_args()
    r = run(a.work, a.cprofile)
    print(json.dumps({k: v for k, v in r.items() if k != "diff_cprofile_top"}, indent=2))
    if "diff_cprofile_top" in r:
        print(r["diff_cprofile_top"])
