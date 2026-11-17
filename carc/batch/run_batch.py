#!/usr/bin/env python3
"""Registered batch-intervention tests under θ_nr (carc/batch/PROTOCOL.md). Slurm only.

Usage: python3 -I carc/batch/run_batch.py OUT PROD PROD_MANIFEST DIAG DIAG_MANIFEST
Stage S (selection, diagnostic build, solo runs): focal pairs by class, companion pools screened by bin.
Stage V (interventions): per focal pair, solo baselines (production x2, diagnostic x1) and variants that change
batch companions (type x count x position); production rows compared to the solo baseline; diagnostic logs give
mechanism coverage. Content and ordering are evaluated separately; nothing is sorted before comparison.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))
import contract as C  # noqa: E402
import update as U  # noqa: E402
F = U.F

HALO_ROOT = Path(os.environ["HALO_ROOT"])
REL03 = HALO_ROOT / "inputs" / "uniprot_sprot_2026_03.fasta.gz"
PROD_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
DIAG_SHA256 = "c0d7061e5029976c98dd55f5b9db2894ce4ceaf3091547731a4af6e361f435ab"
DBSIZE = "209017843"                      # pinned in every run: E-values independent of companions
THETA = C.THETA_NR + ["--dbsize", DBSIZE]
AA = "ACDEFGHIKLMNPQRSTVWY"
LANES = {0: 32, 1: 16, 2: 1, 3: 32, 4: 16, 5: 1}     # AVX2 CHANNELS per bin (score_vector_int8.h:403 etc.)
PER_CLASS = 3
SMOKE = bool(os.environ.get("HALO_BATCH_SMOKE"))   # exploratory harness check only; registered runs leave it unset
CLASSES = ("C8", "CO", "C16")
TYPES = ("similar", "tied", "long", "wide")
POSITIONS = ("after", "before")


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mutate(s: str, rate: float, rng: random.Random) -> str:
    return "".join(rng.choice(AA.replace(c, "")) if rng.random() < rate else c for c in s)


def randseq(n: int, rng: random.Random) -> str:
    return "".join(rng.choice(AA) for _ in range(n))


SP_RNG = random.Random(20261201)
SPACER_A, SPACER_B = randseq(80, SP_RNG), randseq(80, SP_RNG)


def run(binary: Path, records: list, q: tuple, d: Path, log: bool) -> dict:
    """makedb + one θ_nr search (pinned --dbsize); returns rows, layout facts and (diagnostic) log path."""
    d.mkdir(parents=True)
    ef = F.write_fasta(records, d / "E.faa"); qf = F.write_fasta([q], d / "Q.faa")
    U.run_diamond(binary, ["makedb", "--in", ef, "--db", d / "E"])
    env = dict(os.environ, DIAMOND_DIAG_BATCH=str(d / "batch.tsv")) if log else None
    p = subprocess.run([str(binary), "blastp", "--db", str(d / "E"), "--query", str(qf), "--out", str(d / "o.m8"),
                        "--tmpdir", str(d), *THETA], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(f"search failed in {d}: {p.stderr[-300:]}")
    return {"rows": (d / "o.m8").read_bytes(), "layout": C.check_log(p.stderr, str(d)), "dir": d}


def passes(d: Path, focal_block: int) -> list[dict]:
    """Parse the diagnostic log. MAP lines give target_idx -> block id (DIAMOND writes them once per align() call;
    the smoke run showed one MAP block per query with two DP passes after it). LANE lines precede the ROUND line of
    their bin round, so each lane is attached to the next ROUND line with the same bin. Returns one entry per MAP
    block with the focal task's lanes in log order."""
    out, cur, pending = [], None, []
    for line in (d / "batch.tsv").read_text().splitlines() if (d / "batch.tsv").exists() else []:
        f = line.split("\t")
        if f[0] == "MAP":
            if cur is None or cur["_lanes_started"]:
                cur = {"map": {}, "lanes": [], "rounds": [], "_lanes_started": False}; out.append(cur)
            cur["map"][int(f[2])] = int(f[3])
        elif f[0] == "LANE" and cur is not None:
            cur["_lanes_started"] = True
            l = {"bin": int(f[2]), "ch_width": int(f[3]), "reverse": int(f[4]), "serial": int(f[5]),
                 "n": int(f[6]), "band": int(f[7]), "channel": int(f[8]), "tidx": int(f[9]),
                 "d_begin": int(f[10]), "d_end": int(f[11]), "best": int(f[12]), "overflow": int(f[13]),
                 "reported": int(f[14]), "round": None}
            cur["lanes"].append(l); pending.append(l)
        elif f[0] == "ROUND" and cur is not None:
            cur["_lanes_started"] = True
            r = {"bin": int(f[2]), "own": int(f[3]), "carried": int(f[4]), "overflow_out": int(f[5])}
            cur["rounds"].append(r)
            for l in [x for x in pending if x["bin"] == r["bin"]]:
                l["round"] = r; pending.remove(l)
    res = []
    for p in out:
        fidx = [t for t, b in p["map"].items() if b == focal_block]
        fl = [l for l in p["lanes"] if l["tidx"] in fidx]
        for l in fl:
            mates = [m for m in p["lanes"] if m["serial"] == l["serial"]]
            l["companions_in_batch"] = len(mates) - 1
            l["companion_tidx"] = sorted(m["tidx"] for m in mates if m["tidx"] not in fidx)
            l["shared_band_gt_own"] = l["band"] > l["d_end"] - l["d_begin"]
        res.append({"focal_tidx": fidx, "focal_lanes": fl, "rounds": p["rounds"], "n_targets": len(p["map"])})
    return res


def classify(ps: list[dict]) -> set:
    """Classes from all focal lanes in log order (a query's DP passes all follow its MAP block)."""
    lanes = [l for p in ps for l in p["focal_lanes"]]
    b = [(l["bin"], l["overflow"], l["reported"], l["reverse"]) for l in lanes]
    cl = set()
    if any(x == 0 and o for x, o, r, v in b) and any(x == 1 for x, o, r, v in b):
        cl.add("CO")
    if any(x in (2, 5) for x, o, r, v in b):
        cl.add("C32")
    if any(v for x, o, r, v in b):
        cl.add("CB")
    bins = {x for x, o, r, v in b}
    if bins == {0} and any(r for x, o, r, v in b) and not any(o for x, o, r, v in b):
        cl.add("C8")
    if bins == {1} and any(r for x, o, r, v in b):
        cl.add("C16")
    return cl


def context(e_rec):
    return [("ctx_spacer_a", "ctx_spacer_a", SPACER_A), e_rec, ("ctx_spacer_b", "ctx_spacer_b", SPACER_B)]


def focal_rows(rows: bytes, q_id: str, e_id: str) -> list[bytes]:
    return [l for l in rows.splitlines() if l.split(b"\t")[:2] == [q_id.encode(), e_id.encode()]]


def order_check(rows: bytes, db_order: dict) -> dict:
    """Ordering (evaluated separately from content): rows must be non-decreasing in printed e-value, then
    non-increasing printed bit score, then increasing database position. Printed rounding can hide internal
    differences, so a tie in printed values only checks the database position."""
    r = [l.split(b"\t") for l in rows.splitlines() if l.strip()]
    viol = 0
    for a, b in zip(r, r[1:]):
        ka = (float(a[10]), -float(a[11])); kb = (float(b[10]), -float(b[11]))
        if ka > kb or (ka == kb and db_order[a[1].decode()] > db_order[b[1].decode()]):
            viol += 1
    return {"rows": len(r), "violations": viol}


def main() -> int:
    out, prod, pman, diag, dman = (Path(a).resolve() for a in sys.argv[1:6])
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "REGISTERED_BATCH_INTERVENTIONS", "protocol": "carc/batch/PROTOCOL.md", "job": os.environ.get("SLURM_JOB_ID"),
               "host": os.uname().nodename,
               "checkout_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
               "sources_sha256": {p: sha(ROOT / p) for p in ("carc/batch/PROTOCOL.md", "carc/batch/run_batch.py", "carc/batch/diag_batch.patch",
                                                             "halo/contract.py", "halo/update.py")},
               "prod_sha256": sha(prod), "diag_sha256": sha(diag), "theta": THETA, "started": time.time()}
    save = lambda: (out / "result.json").write_text(json.dumps(R, indent=1, default=str))  # noqa: E731
    if R["prod_sha256"] != PROD_SHA256 or PROD_SHA256 not in pman.read_text() or R["diag_sha256"] != DIAG_SHA256 or DIAG_SHA256 not in dman.read_text():
        R["outcome"] = "INVALID"; R["reason"] = "binary identity"; save(); return 1
    sp = F.read_fasta_fast(REL03)

    # ---------------------------------------------------------------- Stage S: focal selection (solo, diag)
    bases = [e for e in sp if 180 <= len(e[2]) <= 260][:(6 if SMOKE else 40)]
    recipes = [("full", 0.35), ("full", 0.5), ("full", 0.6), ("full", 0.65), ("half", 0.4), ("half", 0.5)]
    cands = []
    for j, (bi, bh, bs) in enumerate(bases):
        for r, (kind, rate) in enumerate(recipes):
            rng = random.Random(1000 * j + r)
            e = mutate(bs, rate, rng) if kind == "full" else mutate(bs[:len(bs) // 2], rate, rng) + randseq(len(bs) - len(bs) // 2, rng)
            cands.append({"id": f"b{j}_r{r}", "base": bi, "recipe": [kind, rate], "q": (f"q_b{j}", f"q_b{j}", bs), "e": (f"e_b{j}_r{r}", f"e_b{j}_r{r}", e)})
    if SMOKE:
        pass
    cands.append({"id": "C32_huge", "base": "sp[30000:30100]", "recipe": ["identical", 0.0],
                  "q": ("q_huge", "q_huge", "".join(x[2] for x in sp[30000:30100])[:15000]), "e": None})
    cands[-1]["e"] = ("e_huge", "e_huge", cands[-1]["q"][2])
    lq = "".join(x[2] for x in sp[20000:20040])[:8000]
    cands.append({"id": "CB_long", "base": "sp[20000:20040]", "recipe": ["full", 0.3], "q": ("q_long", "q_long", lq),
                  "e": ("e_long", "e_long", mutate(lq, 0.3, random.Random(9)))})
    sel = {c: [] for c in CLASSES + ("C32", "CB")}
    S = []
    for c in cands:
        try:
            r = run(diag, context(c["e"]), c["q"], out / "S" / c["id"], True)
            ps = passes(r["dir"], 1)
            cl = classify(ps)
        except Exception as ex:
            cl = set(); ps = []; c["error"] = repr(ex)
        c["classes"] = sorted(cl)
        S.append({k: v for k, v in c.items() if k not in ("q", "e")})
        for k in CLASSES:
            if k in cl and len(sel[k]) < PER_CLASS and not any(c["id"] == x["id"] for v in sel.values() for x in v):
                sel[k].append(c)
        for k in ("C32", "CB"):
            if c["id"].startswith(k) and k in cl and not SMOKE:
                sel[k].append(c)
    R["stage_S_candidates"] = S
    R["selected"] = {k: [x["id"] for x in v] for k, v in sel.items()}
    save(); print("selected", R["selected"], flush=True)

    # ---------------------------------------------------------------- Stage V: interventions per focal pair
    R["focal"] = {}
    for cls, focs in sel.items():
        for f in focs:
            key = f"{cls}:{f['id']}"
            try:
                R["focal"][key] = intervene(out / "V" / key.replace(":", "_"), cls, f, prod, diag)
            except Exception as ex:
                R["focal"][key] = {"outcome": "INVALID", "reason": "infrastructure", "error": repr(ex), "traceback": traceback.format_exc()}
            save(); print(key, json.dumps({k: v for k, v in R["focal"][key].items() if k in ("outcome", "coverage", "content_mismatches", "reason")}, default=str)[:400], flush=True)
    R["summary"] = summarize(R)
    R["finished"] = time.time(); save()
    print(json.dumps(R["summary"], indent=1, default=str))
    return 0


def intervene(w: Path, cls: str, f: dict, prod: Path, diag: Path) -> dict:
    q, e = f["q"], f["e"]
    kind, rate = f["recipe"]
    # Focal bin of interest (solo): C8 -> 0, CO and C16 -> 1, C32 -> 2/5, CB -> 3/4.
    want = {"C8": {0}, "CO": {1}, "C16": {1}, "C32": {2, 5}, "CB": {3, 4}}[cls]
    base_records = context(e)
    sol = [run(prod, base_records, q, w / "solo_prod_1", False), run(prod, base_records, q, w / "solo_prod_2", False),
           run(diag, base_records, q, w / "solo_diag", True)]
    base_rows = focal_rows(sol[0]["rows"], q[0], e[0])
    solo_passes = passes(sol[2]["dir"], 1)
    solo_bins = sorted({l["bin"] for p in solo_passes for l in p["focal_lanes"]} & want)
    # L = lane width of the focal pair's observed solo bin of interest (AVX2 CHANNELS)
    L = LANES[solo_bins[0]] if solo_bins else LANES[min(want)]
    # Companion pool: same recipe as the focal on the same query, distinct seeds; screened solo by bin.
    pool, i = [], 0
    pool_size = {"C8": 800, "CO": 150, "C16": 150, "C32": 0, "CB": 40}[cls] if not SMOKE else 6
    comp_recipes = [(kind, rate)] if cls not in ("C8", "CO") else [(kind, rate), ("half", 0.4), ("half", 0.5), ("full", 0.6), ("full", 0.65)]
    while i < pool_size and len(pool) < L:
        rng = random.Random(f"{f['id']}/comp/{i}")
        ck, cr = comp_recipes[i % len(comp_recipes)]
        bs = q[2]
        if ck == "half":
            s = mutate(bs[:len(bs) // 2], cr, rng) + randseq(len(bs) - len(bs) // 2, rng)
        elif ck == "identical":
            s = bs
        else:
            s = mutate(bs, cr, rng)
        rec = (f"comp_{i}", f"comp_{i}", s)
        r = run(diag, context(rec), q, w / "screen" / f"c{i}", True)
        bins = {l["bin"] for p in passes(r["dir"], 1) for l in p["focal_lanes"]}
        if bins & want:
            pool.append(rec)
        i += 1
    if cls == "C32":
        pool = [(f"comp_{k}", f"comp_{k}", e[2]) for k in range(2)]
    counts = sorted({max(0, L - 2), L - 1, L}) if L > 1 else [0, 1, 2]
    if SMOKE:
        counts = [2, 3]
    res = {"class": cls, "L": L, "solo_bins_of_interest": solo_bins, "companion_pool_screened": i,
           "companion_pool_kept": len(pool), "counts": counts, "variants": {}}
    res["solo"] = {"focal_rows": [x.decode() for x in base_rows], "deterministic": sol[0]["rows"] == sol[1]["rows"],
                   "diag_equals_prod": sol[2]["rows"] == sol[0]["rows"], "focal_passes": solo_passes}
    controls_ok = res["solo"]["deterministic"] and res["solo"]["diag_equals_prod"] and len(base_rows) >= 1
    types = TYPES if cls in CLASSES else (("tied",) if cls == "C32" else ("similar", "tied"))
    positions = POSITIONS if cls in CLASSES else ("after",)
    for t in types:
        for n in counts:
            for pos in positions:
                if t == "tied":
                    comps = [(f"tie_{k}", f"tie_{k}", e[2]) for k in range(n)]
                else:
                    if n > len(pool):
                        res["variants"][f"{t}/{n}/{pos}"] = {"status": "NOT_RUN_POOL_TOO_SMALL"}; continue
                    comps = pool[:n]
                    if t == "long":
                        comps = [(c[0], c[1], c[2] + randseq(500, random.Random(f"{c[0]}/long"))) for c in comps]
                    if t == "wide":
                        comps = [(c[0], c[1], c[2][:len(c[2]) // 2] + randseq(12, random.Random(f"{c[0]}/ins")) + c[2][len(c[2]) // 2:]) for c in comps]
                recs = (base_records + comps) if pos == "after" else (comps + base_records)
                focal_block = 1 if pos == "after" else n + 1
                tag = f"{t}/{n}/{pos}"
                d = w / tag.replace("/", "_")
                rp = run(prod, recs, q, d / "prod", False)
                rd = run(diag, recs, q, d / "diag", True)
                fr = focal_rows(rp["rows"], q[0], e[0])
                ps = passes(rd["dir"], focal_block)
                db_order = {r[0]: k for k, r in enumerate(recs)}
                v = {"diag_equals_prod": rd["rows"] == rp["rows"], "focal_rows": [x.decode() for x in fr],
                     "content_equal": fr == base_rows, "presence_equal": bool(fr) == bool(base_rows), "multiplicity": len(fr),
                     "ordering": order_check(rp["rows"], db_order), "mapped": all(p["focal_tidx"] for p in ps) and bool(ps)}
                fl = [l for p in ps for l in p["focal_lanes"]]
                v["mech"] = {"focal_lanes": [{k: l[k] for k in ("bin", "ch_width", "reverse", "n", "band", "channel", "overflow",
                                                                    "reported", "companions_in_batch", "shared_band_gt_own")} | {"round": l["round"]} for l in fl]}
                res["variants"][tag] = v
    vs = [v for v in res["variants"].values() if "content_equal" in v]
    controls_ok = controls_ok and all(v["diag_equals_prod"] and v["mapped"] for v in vs)
    lanes = [l for v in vs for l in v["mech"]["focal_lanes"] if l["bin"] in want or (cls == "CO" and l["bin"] in (0, 1))]
    totals = Counter((l["round"]["own"] + l["round"]["carried"]) for l in lanes if l["round"])
    res["coverage"] = {
        "batched_with_companions": any(l["companions_in_batch"] > 0 for l in lanes),
        "round_task_counts_seen": dict(sorted(totals.items())),
        "boundary_counts_seen": sorted(k for k in totals if k in (L - 1, L, L + 1)),
        "distinct_focal_channels": len({l["channel"] for l in lanes}),
        "shared_band_gt_own": any(l["shared_band_gt_own"] and l["companions_in_batch"] > 0 for l in lanes),
        "overflow_merge": cls == "CO" and any(l["bin"] == 1 and l["round"] and l["round"]["carried"] > 0 and l["round"]["own"] > 0 for l in lanes),
        "int32_path": cls == "C32" and any(l["bin"] in (2, 5) for l in lanes),
        "reversed_path_with_companions": cls == "CB" and any(l["reverse"] and l["companions_in_batch"] > 0 for l in lanes)}
    res["content_mismatches"] = [k for k, v in res["variants"].items() if "content_equal" in v and not v["content_equal"]]
    res["ordering_violations"] = sum(v["ordering"]["violations"] for v in vs)
    if not controls_ok:
        res["outcome"] = "INVALID"
    elif res["content_mismatches"]:
        res["outcome"] = "COUNTEREXAMPLE"
    elif not res["coverage"]["batched_with_companions"]:
        res["outcome"] = "UNEXERCISED"
    else:
        res["outcome"] = "NO_DIFFERENCE_OBSERVED"
    return res


def summarize(R: dict) -> dict:
    fo = R["focal"]
    by = defaultdict(list)
    for k, v in fo.items():
        by[k.split(":")[0]].append(v)
    mech = {}
    for cls in CLASSES + ("C32", "CB"):
        vs = by.get(cls, [])
        mech[cls] = {"focal_pairs": len(vs), "outcomes": Counter(v.get("outcome") for v in vs),
                     "coverage_any": {k: any(v.get("coverage", {}).get(k) for v in vs) for k in
                                      ("batched_with_companions", "shared_band_gt_own", "overflow_merge", "int32_path", "reversed_path_with_companions")},
                     "boundary_counts_seen": sorted({b for v in vs for b in v.get("coverage", {}).get("boundary_counts_seen", [])}),
                     "max_distinct_channels": max((v.get("coverage", {}).get("distinct_focal_channels", 0) for v in vs), default=0)}
    outs = [v.get("outcome") for v in fo.values()]
    overall = ("INVALID" if "INVALID" in outs else "COUNTEREXAMPLE" if "COUNTEREXAMPLE" in outs
               else "NO_DIFFERENCE_OBSERVED" if outs and all(o in ("NO_DIFFERENCE_OBSERVED", "UNEXERCISED") for o in outs) else "UNEXERCISED")
    return {"overall": overall, "by_class": mech, "ordering_violations": sum(v.get("ordering_violations", 0) for v in fo.values()),
            "task_split_mechanism": "UNEXERCISED (not instrumented; requires >= 1e8 DP cells per round)"}


if __name__ == "__main__":
    sys.exit(main())
