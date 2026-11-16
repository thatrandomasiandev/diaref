#!/usr/bin/env python3
"""EXPLORATORY (not registered; results are not evidence). Checks that the diagnostic dump maps records
correctly and whether a length-preserving edit outside the raw context can change the internal bytes.
Usage: python3 -I diagnostics/raw_vs_internal/explore.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "pilots" / "pilot1_halo"))
import diag_lib as L  # noqa: E402
from halo_pilot1 import read_fasta  # noqa: E402

W = HERE / "work_explore"
shutil.rmtree(W, ignore_errors=True); W.mkdir(parents=True)
sp = read_fasta(L.ROOT / "pilots" / "pilot1_halo" / "inputs" / "uniprot_sprot_2026_03.fasta.gz")
focal, fa, fb, body = sp[1000], sp[2000], sp[3000], sp[4000][2][:80]


def rec(name, seq):
    return (name, name, seq)


def dump_ref(records, tag, query_records):
    fa_ = L.write_fasta(records, W / f"{tag}.faa")
    db = L.makedb(L.PINNED, fa_)
    q = L.write_fasta(query_records, W / f"{tag}_q.faa")
    d = W / f"{tag}_diag"; d.mkdir()
    env = dict(os.environ, DIAMOND_DIAG_DIR=str(d), DIAMOND_DIAG_TARGET="1", DIAMOND_DIAG_QUERY="1")
    L.run(L.DIAG, db, q, W / f"{tag}_diag.m8", env=env)
    L.run(L.PINNED, db, q, W / f"{tag}_pinned.m8")
    return L.read_dump(d / "target.bin"), L.read_dump(d / "query.bin")


out = {"label": "EXPLORATORY", "not_evidence": True}
# Mapping check: dumped lengths and unmasked letters vs the FASTA
lc_tail = "Q" * 40
P0 = rec("P_lc", body + lc_tail)
x = focal
S0 = rec("S_mx", fb[2][:120])
X0 = [fa, P0, x, S0, sp[5000]]
t0, q0 = dump_ref(X0, "X0", [x])
out["map_lengths_ok"] = [len(r) - 48 for r in t0] == [len(r[2]) for r in X0]
enc = L.encode(x[2]); self0 = t0[2][16:16 + len(x[2])]
out["focal_self_unmasked_positions_match"] = all(a == b or a == L.MASK_LETTER for a, b in zip(self0, enc))
out["focal_self_masked_count"] = sum(a == L.MASK_LETTER and b != L.MASK_LETTER for a, b in zip(self0, enc))

cases = {}
for d in (18, 22, 26, 30, 36, 44):  # distance from P's end of a single substitution inside the Q run
    s = list(P0[2]); s[len(s) - d] = "W"; P1 = rec("P_lc", "".join(s))
    X1 = [fa, P1, x, S0, sp[5000]]
    assert L.raw_context(X0, 2) == L.raw_context(X1, 2), d
    t1, _ = dump_ref(X1, f"X1_d{d}", [x])
    b0, b1 = t0[2][:16], t1[2][:16]
    cases[f"before_edit_at_dist_{d}"] = {"raw_context_equal": True,
                                         "internal_before_diff_bytes": sum(a != b for a, b in zip(b0, b1)),
                                         "before0": list(b0), "before1": list(b1)}
# Positive control: edit inside the context (distance 5)
s = list(P0[2]); s[len(s) - 5] = "W"; Xpc = [fa, rec("P_lc", "".join(s)), x, S0, sp[5000]]
tpc, _ = dump_ref(Xpc, "Xpc", [x])
out["positive_control_raw_context_differs"] = L.raw_context(X0, 2) != L.raw_context(Xpc, 2)
out["positive_control_internal_diff_bytes"] = sum(a != b for a, b in zip(t0[2][:16], tpc[2][:16]))
out["cases"] = cases
(W / "explore.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "cases"}, indent=1))
for k, v in cases.items():
    print(k, "internal before-bytes differing:", v["internal_before_diff_bytes"], v["before0"], v["before1"])
