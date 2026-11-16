#!/usr/bin/env python3
"""EXPLORATORY 2 (not registered; not evidence): repeats straddling the 16-residue boundary."""
import json, os, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "pilots" / "pilot1_halo"))
import diag_lib as L
from halo_pilot1 import read_fasta
W = HERE / "work_explore2"; shutil.rmtree(W, ignore_errors=True); W.mkdir(parents=True)
sp = read_fasta(L.ROOT / "pilots/pilot1_halo/inputs/uniprot_sprot_2026_03.fasta.gz")
focal, fa, body = sp[1000], sp[2000], sp[4000][2][:80]
rec = lambda n, s: (n, n, s)
def before_bytes(records, tag):
    fa_ = L.write_fasta(records, W / f"{tag}.faa"); db = L.makedb(L.PINNED, fa_)
    q = L.write_fasta([focal], W / f"{tag}_q.faa"); d = W / f"{tag}_d"; d.mkdir()
    L.run(L.DIAG, db, q, W / f"{tag}.m8", env=dict(os.environ, DIAMOND_DIAG_DIR=str(d), DIAMOND_DIAG_TARGET="1"))
    return L.read_dump(d / "target.bin")[2][:16]
res = []
for motif in ("Q", "AP", "SGG", "PEPE"):
    for k in (20, 24, 30):
        tail = (motif * 40)[:k]
        P0 = rec("P", body + tail)
        for dist in (17, 19, 22):
            if dist > k: continue
            s = list(P0[2]); s[len(s) - dist] = "W"; P1 = rec("P", "".join(s))
            X0 = [fa, P0, focal, sp[5000]]; X1 = [fa, P1, focal, sp[5000]]
            assert L.raw_context(X0, 2) == L.raw_context(X1, 2)
            b0 = before_bytes(X0, f"{motif}_{k}_{dist}_0"); b1 = before_bytes(X1, f"{motif}_{k}_{dist}_1")
            n = sum(a != b for a, b in zip(b0, b1))
            res.append({"motif": motif, "k": k, "dist": dist, "diff": n, "b0": list(b0), "b1": list(b1)})
            print(motif, k, dist, "diff", n, list(b0), list(b1))
(W / "explore2.json").write_text(json.dumps({"label": "EXPLORATORY", "not_evidence": True, "res": res}, indent=1))
