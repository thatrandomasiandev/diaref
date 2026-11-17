#!/usr/bin/env python3
"""EXPLORATORY (not registered; not evidence). Slurm only. Calibrates the registered batch-intervention generators.

Usage: python3 -I carc/batch/explore_batch.py OUT PROD_BINARY DIAG_BATCH_BINARY
X1: natural workloads (2026_03 with dev, held-out and targeted queries) under θ_nr, with the diagnostic build:
    which bins / lane widths / batch sizes / overflow fallbacks / reversed recomputations / int32 lanes occur,
    plus diagnostic-vs-production output agreement.
X2: synthetic probes: mutation rate -> bin for a ~200 aa focal pair; a two-segment overflow attempt; a long
    pair for the big-DP algorithm bins; a very long identical pair for int32.
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo")); sys.path.insert(0, str(ROOT / "carc" / "nr"))
import contract as C  # noqa: E402
import update as U  # noqa: E402
F = U.F

HALO_ROOT = Path(os.environ["HALO_ROOT"])
REL03 = HALO_ROOT / "inputs" / "uniprot_sprot_2026_03.fasta.gz"
X = HALO_ROOT / "transfer_20261116/files"
QDEV, QHELD = X / "pilots/pilot4b_two_axis/work/q1000.faa", X / "validation/work/qv1000.faa"
AA = "ACDEFGHIKLMNPQRSTVWY"


def run(binary, db, q, out, w, theta, log=None):
    env = dict(os.environ, DIAMOND_DIAG_BATCH=str(log)) if log else None
    p = subprocess.run([str(binary), "blastp", "--db", str(db), "--query", str(q), "--out", str(out), "--tmpdir", str(w),
                        *theta], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-500:])
    return C.check_log(p.stderr, out.name)


def summarize(log: Path) -> dict:
    lanes = defaultdict(list); rounds = []; maps = 0
    for l in log.read_text().splitlines() if log.exists() else []:
        f = l.split("\t")
        if f[0] == "LANE":
            lanes[int(f[5])].append(f)
        elif f[0] == "ROUND":
            rounds.append(f)
        elif f[0] == "MAP":
            maps += 1
    by_bin = Counter(); size_hist = defaultdict(Counter); of = []; rev = Counter(); shared_gt_own = 0
    for serial, rows in lanes.items():
        b, ch, r, n, band = int(rows[0][2]), int(rows[0][3]), int(rows[0][4]), int(rows[0][6]), int(rows[0][7])
        by_bin[(b, ch, r)] += 1
        size_hist[(b, ch)][n] += 1
        rev[r] += len(rows)
        for x in rows:
            if int(x[13]):
                of.append({"query": x[1], "bin": b, "target_idx": int(x[9]), "best": int(x[12])})
            if band > int(x[11]) - int(x[10]):
                shared_gt_own += 1
    return {"lane_calls_by_bin_channels_reverse": {f"{k[0]}/{k[1]}/{k[2]}": v for k, v in sorted(by_bin.items())},
            "batch_size_hist": {f"{k[0]}/{k[1]}": dict(sorted(v.items())) for k, v in sorted(size_hist.items())},
            "rounds": len(rounds), "rounds_with_carried_in": sum(int(r[4]) > 0 for r in rounds),
            "overflow_lanes": len(of), "overflow_examples": of[:20], "lanes_by_reverse": dict(rev),
            "lanes_with_shared_band_gt_own": shared_gt_own, "map_lines": maps}


def mutate(s, rate, rng):
    return "".join(rng.choice(AA.replace(c, "")) if rng.random() < rate else c for c in s)


def main():
    out, prod, diag = (Path(a).resolve() for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=False)
    R = {"label": "EXPLORATORY", "not_evidence": True}
    th = C.THETA_NR
    import run_nr  # targeted-query rule from the θ_nr registration (unchanged)
    w = out / "X1"; w.mkdir()
    U.run_diamond(prod, ["makedb", "--in", REL03, "--db", w / "E", "--threads", "8"])
    qT = run_nr.targeted_queries(w)
    for name, q in (("targeted", qT), ("dev", QDEV), ("heldout", QHELD)):
        log = w / f"diag_{name}.tsv"
        run(diag, w / "E", q, w / f"diag_{name}.m8", w, th, log)
        run(prod, w / "E", q, w / f"prod_{name}.m8", w, th)
        R[f"X1_{name}"] = summarize(log)
        R[f"X1_{name}"]["diag_equals_prod"] = (w / f"diag_{name}.m8").read_bytes() == (w / f"prod_{name}.m8").read_bytes()
        (out / "explore.json").write_text(json.dumps(R, indent=1))
        print(name, json.dumps(R[f"X1_{name}"])[:600], flush=True)

    # X2 synthetic probes
    sp = F.read_fasta_fast(REL03)
    rng = random.Random(7)
    w = out / "X2"; w.mkdir()
    probes = {}
    base = [e for e in sp if 190 <= len(e[2]) <= 230][:3]
    for k, (i, h, s) in enumerate(base):
        for rate in (0.3, 0.4, 0.5, 0.6, 0.7):
            e = mutate(s, rate, random.Random(1000 * k + int(rate * 100)))
            tag = f"rate_{k}_{int(rate*100)}"
            probes[tag] = ([("q", "q", s)], [("sp0", "sp0", "".join(rng.choice(AA) for _ in range(80))), ("e", "e", e),
                                             ("sp1", "sp1", "".join(rng.choice(AA) for _ in range(80)))])
    A, B = sp[5000][2][:110], sp[5001][2][:110]
    for k, (ra, gap) in enumerate(((0.25, 6), (0.3, 12), (0.35, 20), (0.2, 30))):
        e = mutate(A, ra, random.Random(50 + k)) + "".join(random.Random(60 + k).choice(AA) for _ in range(gap)) + mutate(B, ra, random.Random(70 + k))
        probes[f"overflow_{k}"] = ([("q", "q", A + B)], [("e", "e", e)])
    longq = "".join(e[2] for e in sp[20000:20040])[:8000]
    probes["bigdp_8000"] = ([("q", "q", longq)], [("e", "e", mutate(longq, 0.3, random.Random(9)))])
    huge = "".join(e[2] for e in sp[30000:30100])[:15000]
    probes["int32_15000"] = ([("q", "q", huge)], [("e", "e", huge)])
    for tag, (qr, er) in probes.items():
        d = w / tag; d.mkdir()
        qf, ef = F.write_fasta(qr, d / "q.faa"), F.write_fasta(er, d / "e.faa")
        U.run_diamond(prod, ["makedb", "--in", ef, "--db", d / "E"])
        try:
            run(diag, d / "E", qf, d / "diag.m8", d, th, d / "log.tsv")
            run(prod, d / "E", qf, d / "prod.m8", d, th)
            lanes = [l.split("\t") for l in (d / "log.tsv").read_text().splitlines() if l.startswith("LANE")] if (d / "log.tsv").exists() else []
            rounds = [l.split("\t") for l in (d / "log.tsv").read_text().splitlines() if l.startswith("ROUND")] if (d / "log.tsv").exists() else []
            probes_r = {"lanes": [[x[2], x[3], x[4], x[6], x[7], x[12], x[13], x[14]] for x in lanes],
                        "rounds": [r[2:] for r in rounds], "rows": (d / "prod.m8").read_text().splitlines()[:3],
                        "agree": (d / "diag.m8").read_bytes() == (d / "prod.m8").read_bytes()}
        except Exception as ex:
            probes_r = {"error": repr(ex)}
        R.setdefault("X2", {})[tag] = probes_r
        (out / "explore.json").write_text(json.dumps(R, indent=1))
        print(tag, json.dumps(probes_r)[:300], flush=True)


if __name__ == "__main__":
    main()
