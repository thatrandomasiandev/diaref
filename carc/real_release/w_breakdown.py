"""Classify W(E0,E1) for job 14458824 by cause, using the maintained selection (read-only)."""
import json, sys, hashlib
from pathlib import Path
root = Path(sys.argv[1]); ex = Path(sys.argv[2])
sys.path[:0] = [str(root), str(root / "engineering"), str(root / "nrec")]
import fast_update as F
import nrec as maintained
e0 = F.read_fasta_fast(ex / "E0_2026_03.faa")
e1 = F.read_fasta_fast(ex / "E1_2026_04.faa")
sel = maintained.selection(e0, e1, 48, 36)
delta, nrec = set(sel["delta"]), set(sel["n_rec"])
W = delta | nrec
tok0 = {r[0]: r for r in e0}
ac = lambda t: t.split("|")[1] if t.count("|") >= 2 else t
ac0 = {ac(r[0]) for r in e0}
c = {"sequence_changed": 0, "header_only": 0, "added_renamed_token": 0, "added_new_accession": 0, "window_only": 0}
for i in sorted(W):
    t, h, s = e1[i]
    if i in nrec and i not in delta:
        c["window_only"] += 1
    elif t in tok0:
        c["sequence_changed" if tok0[t][2] != s else "header_only"] += 1
    else:
        c["added_renamed_token" if ac(t) in ac0 else "added_new_accession"] += 1
out = {"job": 14458824, "abs_W": len(W), "abs_delta": len(delta), "abs_n_rec": len(nrec),
       "overlap_delta_nrec": len(delta & nrec), "causes": c,
       "e0_sha256": hashlib.sha256((ex / "E0_2026_03.faa").read_bytes()).hexdigest(),
       "e1_sha256": hashlib.sha256((ex / "E1_2026_04.faa").read_bytes()).hexdigest(),
       "radii_e": [48, 36], "selection": "nrec.selection(e0, e1, 48, 36); W = delta | n_rec (as driver.maintained_W)"}
print(json.dumps(out, indent=1))
