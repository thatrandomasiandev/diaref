#!/usr/bin/env python3
"""Registered qualification of θ_nr = θ_CARC + --no-ranking (carc/nr/PROTOCOL.md). Slurm only.

Usage: python3 -I carc/nr/run_nr.py OUT PROD_BINARY PROD_MANIFEST DIAG_RANK_BINARY DIAG_RANK_MANIFEST
"""
from __future__ import annotations

import hashlib
import json
import os
import re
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
INP = HALO_ROOT / "inputs"
X = HALO_ROOT / "transfer_20261116/files"
REL01, REL03 = INP / "uniprot_sprot_2026_01.fasta.gz", INP / "uniprot_sprot_2026_03.fasta.gz"
QDEV, QHELD = X / "pilots/pilot4b_two_axis/work/q1000.faa", X / "validation/work/qv1000.faa"
DIAG_X0, DIAG_X1 = X / "diagnostics/raw_vs_internal/work_registered/reference/X0.faa", X / "diagnostics/raw_vs_internal/work_registered/reference/X1.faa"
PROD_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
DIAG_RANK_SHA256 = "8a5f80dbf583d3989593fb86a492d36e37f74fde403edb896b1122c20bbecc79"
E1_DEL_MD5 = "d483be0968e811facf8bd27031fe95a2"
FAMILIES = [("kinase", r"Serine/threonine-protein kinase"), ("abc", r"ABC transporter|ATP-binding cassette"),
            ("p450", r"Cytochrome P450")]
PER_FAMILY = 20


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lines(b: bytes) -> list[bytes]:
    return [l for l in b.splitlines() if l.strip()]


def timed_search(binary: Path, db: Path, q: Path, out: Path, w: Path, theta: list, env=None) -> dict:
    """One search; wall time and the child's peak RSS from os.wait4 (Amendment 1: attempt 1 used /usr/bin/time,
    which compute nodes lack). Log checked against the contract."""
    t0 = time.perf_counter()
    p = subprocess.Popen([str(binary), "blastp", "--db", str(db), "--query", str(q), "--out", str(out), "--tmpdir", str(w),
                          *theta], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=env)
    err = p.stderr.read()
    _pid, status, ru = os.wait4(p.pid, 0)
    p.returncode = os.waitstatus_to_exitcode(status)
    wall = time.perf_counter() - t0
    if p.returncode != 0:
        raise RuntimeError(f"search failed: {err[-400:]}")
    out.with_suffix(".log").write_text(err)
    return {"wall_s": wall, "peak_rss_kb": ru.ru_maxrss, "layout": C.check_log(err, out.name)}


def divergence(a: bytes, b: bytes) -> dict:
    """θ_CARC output a vs θ_nr output b: missing/extra pairs, changed lines on common pairs, order of common pairs."""
    la, lb = lines(a), lines(b)
    ka = {tuple(l.split(b"\t")[:2]): l for l in la}
    kb = {tuple(l.split(b"\t")[:2]): l for l in lb}
    common = set(ka) & set(kb)
    oa = [tuple(l.split(b"\t")[:2]) for l in la if tuple(l.split(b"\t")[:2]) in common]
    ob = [tuple(l.split(b"\t")[:2]) for l in lb if tuple(l.split(b"\t")[:2]) in common]
    only_a, only_b = sorted(set(ka) - set(kb)), sorted(set(kb) - set(ka))
    return {"bytes_equal": a == b, "rows_theta": len(la), "rows_nr": len(lb),
            "pairs_only_theta": len(only_a), "pairs_only_nr": len(only_b),
            "changed_lines_on_common_pairs": sum(ka[k] != kb[k] for k in common),
            "common_pair_order_equal": oa == ob,
            "queries_affected": sorted({k[0].decode() for k in only_a + only_b}),
            "examples_only_nr": [[x.decode() for x in k] for k in only_b[:10]],
            "examples_only_theta": [[x.decode() for x in k] for k in only_a[:10]]}


def targeted_queries(w: Path) -> Path:
    """W5 generation rule (frozen): from Swiss-Prot 2026_03 in file order, the first 20 entries whose header
    matches each family pattern; ids prefixed 'tq_' (sequence unchanged), families concatenated in order."""
    E = F.read_fasta_fast(REL03)
    Q = []
    for fam, pat in FAMILIES:
        rx = re.compile(pat)
        hits = [e for e in E if rx.search(e[1].split(" ", 1)[1] if " " in e[1] else "")][:PER_FAMILY]
        Q += [("tq_" + i, "tq_" + h, s) for i, h, s in hits]
    return F.write_fasta(Q, w / "Q_targeted.faa")


def comparison1(name, w, binary, old, new, q, theta, tag) -> dict:
    """update vs stock under one configuration (fresh cache, fresh stock twice)."""
    w.mkdir(parents=True)
    s0 = U.stock(binary, old, q, w / "S0.m8", w / "stock0", theta)
    t = time.perf_counter(); s1 = U.stock(binary, new, q, w / "S1.m8", w / "stock1", theta); t1 = time.perf_counter() - t
    s1b = U.stock(binary, new, q, w / "S1b.m8", w / "stock1b", theta)
    o1 = (w / "S1.m8").read_bytes()
    meta = {"binary_sha256": sha(binary), "theta": theta, "cache_sha256": sha(w / "S0.m8"), "query_sha256": sha(q),
            "stock_layout": s0["layout"]}
    t = time.perf_counter()
    st = U.update(diamond=binary, old_fasta=old, new_fasta=new, query=q, cache=w / "S0.m8", cache_meta=meta,
                  work=w / "update", theta=theta)
    tu = time.perf_counter() - t
    T = {tuple(l.split(b"\t")[:2]) for l in lines(o1)}
    Cs = {(a.encode(), b.encode()) for a, b in st.get("candidates", [])}
    R = {"name": name, "config": tag, "stock_rows": len(lines(o1)), "stock_deterministic": o1 == (w / "S1b.m8").read_bytes(),
         "stock_search_s": [s0["search_s"], s1["search_s"], s1b["search_s"]], "stock_E1_total_s": t1, "update_wall_s": tu,
         "update": {k: v for k, v in st.items() if k != "candidates"},
         "M": len(T - Cs) if st["status"] == "PUBLISHED" else None,
         "output_equals_stock": st["status"] == "PUBLISHED" and Path(st["output"]).read_bytes() == o1}
    R["exact"] = bool(R["stock_deterministic"] and st["status"] == "PUBLISHED" and st.get("tripwire") == 0
                      and R["M"] == 0 and R["output_equals_stock"])
    R["unexpected_refusal"] = st["status"] != "PUBLISHED"
    return R


def rank_log(path: Path, q: Path) -> dict:
    ids = [r[0] for r in F.read_fasta_fast(q)]
    rows = [list(map(int, l.split("\t"))) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
    ranked = [r for r in rows if r[1] > r[2]]          # target_count > chunk_size: ranked, multi-chunk path
    early = [r for r in rows if r[5] == 1]
    return {"queries_logged": len(rows), "chunk_sizes": sorted({r[2] for r in rows}) if len({r[2] for r in rows}) < 6 else "varies",
            "queries_target_count_gt_chunk": len(ranked), "max_target_count": max((r[1] for r in rows), default=0),
            "queries_multi_chunk": sum(r[3] > 1 for r in rows), "queries_early_stop": len(early),
            "targets_not_extended": sum(r[1] - r[4] for r in early),
            "early_stop_query_ids": sorted({ids[r[0]] for r in early if r[0] < len(ids)})}


def mechanism(w: Path, prod: Path, diag: Path, db_fasta: Path, q: Path, name: str) -> dict:
    """Diagnostic build (separately identified): per-query ranking log under θ and θ_nr, plus build agreement
    (diagnostic output == production output, same inputs and configuration)."""
    w.mkdir(parents=True)
    U.run_diamond(prod, ["makedb", "--in", db_fasta, "--db", w / "E", "--threads", "8"])
    R = {"name": name}
    for tag, theta in (("theta_carc", C.THETA), ("theta_nr", C.THETA_NR)):
        logp = w / f"rank_{tag}.tsv"
        timed_search(diag, w / "E", q, w / f"diag_{tag}.m8", w, theta, env=dict(os.environ, DIAMOND_DIAG_RANK=str(logp)))
        timed_search(prod, w / "E", q, w / f"prod_{tag}.m8", w, theta)
        R[tag] = rank_log(logp, q)
        R[tag]["build_agreement"] = (w / f"diag_{tag}.m8").read_bytes() == (w / f"prod_{tag}.m8").read_bytes()
    return R


def main() -> int:
    out, prod, pman, diag, dman = (Path(a).resolve() for a in sys.argv[1:6])
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "REGISTERED_THETA_NR_QUALIFICATION", "protocol": "carc/nr/PROTOCOL.md", "job": os.environ.get("SLURM_JOB_ID"),
               "host": os.uname().nodename,
               "checkout_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
               "sources_sha256": {p: sha(ROOT / p) for p in ("carc/nr/PROTOCOL.md", "carc/nr/run_nr.py", "carc/nr/diag_rank.patch",
                                                             "halo/contract.py", "halo/update.py", "halo/test_halo.py", "nrec/nrec.py",
                                                             "engineering/fast_update.py")},
               "prod_sha256": sha(prod), "diag_rank_sha256": sha(diag), "theta_carc": C.THETA, "theta_nr": C.THETA_NR,
               "started": time.time()}
    save = lambda: (out / "result.json").write_text(json.dumps(R, indent=1, default=str))  # noqa: E731
    invalid = []
    if R["prod_sha256"] != PROD_SHA256 or R["prod_sha256"] not in pman.read_text():
        invalid.append("production binary identity")
    if R["diag_rank_sha256"] != DIAG_RANK_SHA256 or R["diag_rank_sha256"] not in dman.read_text():
        invalid.append("diagnostic binary identity")
    ut = subprocess.run([sys.executable, "-I", str(ROOT / "halo/test_halo.py")], capture_output=True, text=True)
    R["unit_tests"] = {"exit": ut.returncode, "tail": (ut.stdout + ut.stderr)[-600:]}
    if ut.returncode:
        invalid.append("unit tests")
    if invalid:
        R["outcome"] = "INVALID"; R["reason"] = invalid; save(); print("INVALID", invalid); return 1
    save()

    def part(key, fn):
        try:
            R[key] = fn()
        except Exception as e:
            R[key] = {"outcome": "INFRASTRUCTURE_FAILURE", "error": repr(e), "traceback": traceback.format_exc()}
        save(); print(key, json.dumps(R[key], default=str)[:300], flush=True)

    (out / "inputs").mkdir()
    e1_del = F.write_fasta([e for i, e in enumerate(F.read_fasta_fast(REL03)) if i % 8 != 7], out / "inputs" / "E1_deletion.faa")
    R["E1_deletion_md5_ok"] = hashlib.md5(e1_del.read_bytes()).hexdigest() == E1_DEL_MD5
    qT = targeted_queries(out / "inputs")
    R["W5_query_sha256"] = sha(qT); R["W5_query_count"] = len(F.read_fasta_fast(qT))
    WL = [("W1_dev", REL01, REL03, QDEV), ("W2_heldout", REL01, REL03, QHELD), ("W3_deletion", REL03, e1_del, QDEV),
          ("W4_diag_ref", DIAG_X0, DIAG_X1, QHELD), ("W5_targeted", REL01, REL03, qT)]

    # Mechanism controls first (they decide whether the targeted workload exercises the original early stop).
    part("M_W5_targeted", lambda: mechanism(out / "M" / "W5", prod, diag, REL03, qT, "W5_targeted"))
    part("M_W1_dev", lambda: mechanism(out / "M" / "W1", prod, diag, REL03, QDEV, "W1_dev"))
    part("M_W2_heldout", lambda: mechanism(out / "M" / "W2", prod, diag, REL03, QHELD, "W2_heldout"))

    # Comparison 1 (θ_nr: update vs stock) and comparison 2 (θ_CARC stock vs θ_nr stock), per workload.
    for name, old, new, q in WL:
        part(f"C1_{name}", lambda name=name, old=old, new=new, q=q:
             comparison1(name, out / "C1" / name, prod, old, new, q, C.THETA_NR, "theta_nr"))

        def c2(name=name, new=new, q=q):
            w = out / "C2" / name; w.mkdir(parents=True)
            sa = U.stock(prod, new, q, w / "S1_theta.m8", w / "stock", C.THETA)
            a = (w / "S1_theta.m8").read_bytes(); b = (out / "C1" / name / "S1.m8").read_bytes()
            d = divergence(a, b); d["theta_search_s"] = sa["search_s"]
            d["nr_search_s"] = R.get(f"C1_{name}", {}).get("stock_search_s", [None, None])[1]
            return d
        part(f"C2_{name}", c2)

    # Original-configuration observation on the targeted workload: θ_CARC update vs θ_CARC stock.
    part("O_W5_theta_carc_update", lambda: comparison1("W5_targeted", out / "O" / "W5", prod, REL01, REL03, qT, C.THETA, "theta_carc"))

    ok = [R[f"C1_{n}"].get("exact") for n, *_ in WL]
    mech = R["M_W5_targeted"]
    agree = all(R[k].get(t, {}).get("build_agreement") for k in ("M_W5_targeted", "M_W1_dev", "M_W2_heldout") for t in ("theta_carc", "theta_nr"))
    det = all(R[f"C1_{n}"].get("stock_deterministic") for n, *_ in WL)
    if not (R["E1_deletion_md5_ok"] and agree and det) or any(R[f"C1_{n}"].get("outcome") == "INFRASTRUCTURE_FAILURE" for n, *_ in WL):
        outcome = "INVALID"
    elif not all(ok):
        outcome = "UNEXPECTED_REFUSAL" if any(R[f"C1_{n}"].get("unexpected_refusal") for n, *_ in WL) and \
            not any(R[f"C1_{n}"].get("update", {}).get("status") == "PUBLISHED" and not R[f"C1_{n}"].get("exact") for n, *_ in WL) \
            else "CORRECTNESS_FAILURE"
    else:
        outcome = "QUALIFIED"
    early = mech.get("theta_carc", {}).get("queries_early_stop", 0) if isinstance(mech, dict) else 0
    R["conclusions"] = {
        "theta_nr_qualification": outcome,
        "theta_nr_exact": {n: R[f"C1_{n}"].get("exact") for n, *_ in WL},
        "early_stop_control_W5": "EXERCISED" if early else "UNEXERCISED",
        "early_stop_counts": {k: R[k].get("theta_carc", {}).get("queries_early_stop") for k in ("M_W5_targeted", "M_W1_dev", "M_W2_heldout")},
        "build_agreement": agree,
        "theta_vs_nr_stock_bytes_equal": {n: R[f"C2_{n}"].get("bytes_equal") for n, *_ in WL},
        "original_config_W5_update_exact": R["O_W5_theta_carc_update"].get("exact")}
    R["finished"] = time.time(); save()
    print(json.dumps(R["conclusions"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
