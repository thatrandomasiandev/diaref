#!/usr/bin/env python3
"""EXPLORATORY, post hoc (written after pilot 4's KILL; not pre-registered).

Re-runs pilot 4 arm P with a *query-side* halo: the replayed query file also includes the
file-order neighbors (in the original query file) of every query with candidates. Rows of
halo queries and halo subjects are dropped. Everything else is identical to the frozen arm P.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "pilot1_halo"))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("p4", HERE / "cross_release_pilot4.py")
p4 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p4)
from halo_pilot1 import Diamond, body, compare, halo, read_fasta, write_fasta  # noqa: E402

inp, work = HERE.parent / "pilot1_halo" / "inputs", HERE / "work"
dmd = Diamond(inp / "diamond", work)
old = read_fasta(inp / "uniprot_sprot_2026_01.fasta.gz")
new = read_fasta(inp / "uniprot_sprot_2026_03.fasta.gz")
query = work / "q1000.faa"
qrecs = read_fasta(query)
qnames = [r[0] for r in qrecs]
cache, stock = body(work / "S_old.m8"), body(work / "S_new.m8")
pin = p4.EXPECT["new"]["letters"]
out: dict = {"label": "EXPLORATORY_POST_HOC", "not_a_result": True}

for (B, A) in [(16, 32), (48, 48)]:
    d = p4.diff(old, new, B, A)
    sel = d["delta"] | d["nchanged"]
    sel_names = {new[i][0] for i in sel}
    pos = {e[0]: i for i, e in enumerate(new)}
    # Discovery also needs the query halo? It searches ALL queries, so query context is intact.
    disc = body(work / ("P_disc.m8" if (B, A) == (16, 32) else "P48_disc.m8"))
    discovered = [r for r in disc if r.split("\t")[1] in sel_names]
    stable_ok = {e[0] for e in new} - sel_names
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
    keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
    qh = halo(qrecs, keep_q, B, A)               # same halo rule, applied to the query file
    qfile = write_fasta([qrecs[i] for i in sorted(keep_q | qh)], work / f"X_q_{B}_{A}.faa")
    db = work / ("P_rep" if (B, A) == (16, 32) else "P48_rep")
    o = work / f"X_rep_{B}_{A}.m8"
    wall = dmd.search(db, qfile, o, pin)
    cq = {qnames[i] for i in keep_q}
    rows = [r for r in body(o) if r.split("\t")[0] in cq and r.split("\t")[1] in U_names]
    res = compare(stock, rows)
    res.update({"query_halo": len(qh), "queries_replayed": len(keep_q), "search_rep_s": wall,
                "tripwire": sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])})
    out[f"{B}_{A}"] = res
    print(B, A, "equal:", res["bodies_equal"], "missing", res["missing_pairs"], "extra", res["extra_pairs"],
          "lines-", res["lines_only_in_stock"], "lines+", res["lines_only_in_other"], "qhalo", len(qh))

# Is stock itself query-context dependent? Single queries vs full new DB, for the two lost rows.
(work / "exploratory_query_halo.json").write_text(json.dumps(out, indent=2, default=list))
