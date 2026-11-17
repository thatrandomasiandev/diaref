#!/usr/bin/env python3
"""Registered CARC suite (see carc/osuite/PROTOCOL.md). Run under Slurm only (carc/jobs/osuite.sbatch).

Usage: python3 -I carc/osuite/run_osuite.py OUT_DIR DIAMOND_BINARY BUILD_MANIFEST
Parts: A real-release matrix under θ_CARC · B ordering (O5) cases · C block detector controls (O4) ·
       D algorithm-switch control (O6) · E --no-ranking observation (separate configuration) ·
       F cross-platform observation. Conclusions are recorded per part; nothing is sorted before comparison.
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
from collections import Counter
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
MAC_ORACLE = {"W1_dev": X / "pilots/pilot4b_two_axis/work/S_new.m8", "W2_heldout": X / "validation/work/prereq/S_new.m8",
              "W3_deletion": X / "pilots/pilot4d_delta_plus/work/S1.m8"}
MAC_CACHE = {"W1_dev": X / "pilots/pilot4b_two_axis/work/S_old.m8", "W2_heldout": X / "validation/work/prereq/S_old.m8",
             "W3_deletion": X / "pilots/pilot4d_delta_plus/work/S0.m8"}
E1_DEL_MD5 = "d483be0968e811facf8bd27031fe95a2"
BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"   # build job 14307442


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pairs(out: bytes) -> set:
    return {tuple(l.split(b"\t")[:2]) for l in out.splitlines() if l.strip()}


def workload(name: str, w: Path, binary: Path, old: Path, new: Path, q: Path) -> dict:
    """Fresh CARC stock on E0 (cache) and on E1 twice; maintained update; byte comparison."""
    w.mkdir(parents=True)
    R = {"name": name, "old_sha256": sha(old), "new_sha256": sha(new), "query_sha256": sha(q)}
    s0 = U.stock(binary, old, q, w / "S0.m8", w / "stock0")
    s1 = U.stock(binary, new, q, w / "S1.m8", w / "stock1")
    s1b = U.stock(binary, new, q, w / "S1b.m8", w / "stock1b")
    o1 = (w / "S1.m8").read_bytes()
    R["stock"] = {"S0": s0, "S1": s1, "S1b": s1b, "S0_sha256": sha(w / "S0.m8"), "S1_sha256": sha(w / "S1.m8"),
                  "S1_rows": len(o1.splitlines()), "deterministic": o1 == (w / "S1b.m8").read_bytes()}
    meta = {"binary_sha256": sha(binary), "theta": C.THETA, "cache_sha256": sha(w / "S0.m8"), "query_sha256": sha(q),
            "stock_layout": s0["layout"]}
    t = time.perf_counter()
    st = U.update(diamond=binary, old_fasta=old, new_fasta=new, query=q, cache=w / "S0.m8", cache_meta=meta, work=w / "update")
    R["update_wall_s"] = time.perf_counter() - t
    R["update"] = {k: v for k, v in st.items() if k != "candidates"}
    T, Cs = pairs(o1), {(a.encode(), b.encode()) for a, b in st.get("candidates", [])}
    R["M"] = len(T - Cs) if st["status"] == "PUBLISHED" else None
    R["output_equals_stock"] = st["status"] == "PUBLISHED" and Path(st["output"]).read_bytes() == o1
    R["exact"] = bool(R["stock"]["deterministic"] and st["status"] == "PUBLISHED" and st.get("tripwire") == 0
                      and R["M"] == 0 and R["output_equals_stock"])
    return R


# ----------------------------------------------------------------------------------- part B (O5)
def build_order_cases(w: Path) -> tuple[Path, Path, Path, dict]:
    """Constructed update exercising ties, identical sequences under distinct ids (both inputs), duplicated
    domains (two candidate HSPs per pair; θ reports one), halo-only records between tied candidates, and
    shifted subset positions. Deterministic (seed 20261117); defined before any search."""
    rng = random.Random(20261117)
    base = F.read_fasta_fast(REL03)[:4000]
    qs = F.read_fasta_fast(QDEV)
    tie_src = [qs[i] for i in (3, 101, 202, 303, 404, 505)]              # fixed query positions
    E0 = list(base)
    info = {"tie_groups": [], "domain_dup": [], "query_dups": []}
    for g, (qi, qh, qseq) in enumerate(tie_src):                        # 3 identical copies, spread out
        ids = []
        for c in range(3):
            pos = 200 + g * 600 + c * 157
            rid = f"tie{g}_c{c}"
            E0.insert(pos, (rid, f"{rid} constructed tie copy of {qi}", qseq)); ids.append(rid)
        info["tie_groups"].append({"query": qi, "copies": ids})
    for g, (qi, qh, qseq) in enumerate(tie_src[:3]):                    # duplicated domain: two HSP candidates
        rid = f"dom{g}"
        E0.insert(3700 + g * 50, (rid, f"{rid} duplicated domain of {qi}", qseq + "GGSGGSGGSG" + qseq))
        info["domain_dup"].append({"query": qi, "target": rid})
    # E1: delete every 7th base entry, insert 120 new records, edit 30 base entries; tie copies and domain
    # records are retained unchanged, so their subset/full positions shift.
    keep = [e for k, e in enumerate(E0) if not (e[0][:3] not in ("tie", "dom") and k % 7 == 3)]
    donors = F.read_fasta_fast(REL03)[100000:100120]
    for d in donors:
        keep.insert(rng.randrange(len(keep) + 1), d)
    base_idx = [k for k, e in enumerate(keep) if e[0][:3] not in ("tie", "dom")]
    for k in rng.sample(base_idx, 30):
        i, h, s = keep[k]; p = rng.randrange(len(s))
        keep[k] = (i, h, s[:p] + ("W" if s[p] != "W" else "Y") + s[p + 1:])
    E1 = keep
    Q = list(qs[:400])                                                  # queries: 400 dev queries + duplicates
    for g, (qi, qh, qseq) in enumerate(tie_src[:3]):
        for c in range(2):
            rid = f"qdup{g}_c{c}"
            Q.insert(50 + g * 120 + c * 37, (rid, f"{rid} identical copy of {qi}", qseq))
        info["query_dups"].append(qi)
    return F.write_fasta(E0, w / "E0.faa"), F.write_fasta(E1, w / "E1.faa"), F.write_fasta(Q, w / "Q.faa"), info


def tie_stats(out: bytes, info: dict, E1: Path, rep: Path | None) -> dict:
    rows = [l.split(b"\t") for l in out.splitlines() if l.strip()]
    key = Counter((r[0], r[10], r[11]) for r in rows)                   # (query, evalue, bitscore)
    tied = {k: n for k, n in key.items() if n > 1}
    pos_full = {e[0]: i for i, e in enumerate(F.read_fasta_fast(E1))}
    pos_sub = {e[0]: i for i, e in enumerate(F.read_fasta_fast(rep))} if rep and rep.exists() else {}
    shifted = 0
    for g in info["tie_groups"]:
        a = [pos_full[c] for c in g["copies"]]; b = [pos_sub.get(c) for c in g["copies"]]
        if None not in b and [x - a[0] for x in a] != [x - b[0] for x in b]:
            shifted += 1
    by_q = Counter(r[0] for r in rows)
    return {"tied_row_groups": len(tied), "tied_rows": sum(tied.values()),
            "tie_groups_with_shifted_relative_positions_in_replay_db": shifted,
            "rows_tie_copies": sum(r[1].startswith(b"tie") for r in rows),
            "rows_domain_targets": sum(r[1].startswith(b"dom") for r in rows),
            "rows_query_dups": sum(r[0].startswith(b"qdup") for r in rows),
            "max_rows_one_pair": max(Counter((r[0], r[1]) for r in rows).values(), default=0),
            "queries_with_rows": len(by_q)}


# ----------------------------------------------------------------------------------- parts C, D
def detector_controls(w: Path, binary: Path) -> dict:
    """O4: run DIAMOND with a deliberately tiny block size (a detector control, not a configuration) and
    check that check_log refuses both multiple reference blocks and multiple query blocks."""
    w.mkdir(parents=True)
    E = F.read_fasta_fast(REL03)[:3000]; q = F.read_fasta_fast(QDEV)          # ~307k query letters > 200k
    ef, qf = F.write_fasta(E, w / "E.faa"), F.write_fasta(q, w / "Q.faa")
    U.run_diamond(binary, ["makedb", "--in", ef, "--db", w / "E"])
    small = [a if a != "2.0" else "0.0002" for a in C.THETA]           # -b 0.0002 => 200,000-letter blocks
    log = U.run_diamond(binary, ["blastp", "--db", w / "E", "--query", qf, "--out", w / "o.m8", "--tmpdir", w, *small],
                        w / "small_block.log")
    R = {"letters_ref": sum(len(e[2]) for e in E), "letters_query": sum(len(x[2]) for x in q)}
    try:
        C.check_log(log, "control"); R["multi_block_detected"] = False
    except C.ContractError as e:
        R["multi_block_detected"] = True; R["detector_message"] = str(e)
    blocks = [l for l in log.splitlines() if l.startswith("Processing query block")]
    R["distinct_block_lines"] = sorted({", ".join(l.split(",")[:2]) for l in blocks})[:12]
    R["query_blocks_seen"] = sorted({int(l.split(",")[0].split()[-1]) for l in blocks})
    R["ref_blocks_seen"] = sorted({l.split(",")[1].strip() for l in blocks})[:12]
    R["passed"] = R["multi_block_detected"] and len(R["query_blocks_seen"]) > 1 and len(R["ref_blocks_seen"]) > 1
    return R


def algo_control(w: Path, binary: Path) -> dict:
    """O6: a >= 256 MiB database (2026_01 then 2026_03, concatenated, ids prefixed to stay unique) must be
    refused by check_preconditions; DIAMOND is run directly once to record which algorithm it selects."""
    w.mkdir(parents=True)
    a = [(f"r01_{i}", f"r01_{h}", s) for i, h, s in F.read_fasta_fast(REL01)]
    b = [(f"r03_{i}", f"r03_{h}", s) for i, h, s in F.read_fasta_fast(REL03)]
    big = F.write_fasta(a + b, w / "big.faa"); del a, b
    letters = sum(len(e[2]) for e in F.read_fasta_fast(big))
    q = F.write_fasta(F.read_fasta_fast(QDEV)[:200], w / "Q.faa")
    R = {"letters": letters}
    try:
        C.check_preconditions(letters, 1, "control"); R["refused"] = False
    except C.ContractError as e:
        R["refused"] = True; R["message"] = str(e)
    U.run_diamond(binary, ["makedb", "--in", big, "--db", w / "big"])
    log = U.run_diamond(binary, ["blastp", "--db", w / "big", "--query", q, "--out", w / "o.m8", "--tmpdir", w, *C.THETA],
                        w / "big.log")
    R["algorithm_selected"] = sorted({l.split(":", 1)[1].strip() for l in log.splitlines() if l.startswith("Algorithm:")})
    log2 = U.run_diamond(binary, ["blastp", "--db", w / "big", "--query", q, "--out", w / "o_dbsize.m8", "--tmpdir", w,
                                  *C.THETA, "--dbsize", "209017843"], w / "big_dbsize.log")
    R["algorithm_selected_with_dbsize_pin"] = sorted({l.split(":", 1)[1].strip() for l in log2.splitlines() if l.startswith("Algorithm:")})
    R["passed"] = R["refused"]
    return R


def o7_cases(w: Path, binary: Path) -> dict:
    """O7 registered matrix. Base: first 2,000 Swiss-Prot 2026_03 entries (E0); E1 = E0 with 10 point edits;
    Q = first 100 development queries. Refusal cases must be CONTRACT_REFUSAL with no DIAMOND invocation and
    nothing published; allowed cases must publish output equal to CARC stock."""
    w.mkdir(parents=True)
    E0 = F.read_fasta_fast(REL03)[:2000]
    rng = random.Random(20261118)
    E1 = list(E0)
    for k in rng.sample(range(len(E1)), 10):
        i, h, s_ = E1[k]; p = rng.randrange(len(s_)); E1[k] = (i, h, s_[:p] + ("W" if s_[p] != "W" else "Y") + s_[p + 1:])
    Q = F.read_fasta_fast(QDEV)[:100]
    f0, f1, fq = F.write_fasta(E0, w / "E0.faa"), F.write_fasta(E1, w / "E1.faa"), F.write_fasta(Q, w / "Q.faa")
    s0 = U.stock(binary, f0, fq, w / "S0.m8", w / "stock0")
    meta = {"binary_sha256": sha(binary), "theta": C.THETA, "cache_sha256": sha(w / "S0.m8"), "query_sha256": sha(fq),
            "stock_layout": s0["layout"]}
    cases = {
        "dup_query_id": ("refuse", f0, f1, F.write_fasta(Q + [(Q[5][0], Q[5][0] + " second", "MKVLAAG")], w / "Q_dup.faa")),
        "dup_id_old_release": ("refuse", F.write_fasta(E0 + [(E0[3][0], E0[3][0] + " x", "MKV")], w / "E0_dupid.faa"), f1, fq),
        "dup_id_new_release": ("refuse", f0, F.write_fasta(E1 + [(E1[7][0], E1[7][0] + " y", "MKV")], w / "E1_dupid.faa"), fq),
        "dup_entry_new_release": ("refuse", f0, F.write_fasta(E1 + [E1[9]], w / "E1_dupentry.faa"), fq),
        "ctrlA_header_new_release": ("refuse", f0, F.write_fasta(E1[:-1] + [("zz\x01b", "zz\x01b c", "MKVLL")], w / "E1_ctrlA.faa"), fq),
        "cross_release_reordered": ("publish", f0, F.write_fasta(list(reversed(E0)), w / "E1_reversed.faa"), fq),
        "query_id_equals_reference_id": ("publish", f0, f1, F.write_fasta([(E0[0][0], E0[0][1], Q[0][2])] + Q[1:], w / "Q_refid.faa")),
    }
    R = {}
    for name, (expect, old, new, q) in cases.items():
        d = w / name
        m = dict(meta, query_sha256=sha(q))
        cache = w / "S0.m8"
        if q != fq:                                      # a different query file needs its own stock cache
            if expect == "publish":
                sq = U.stock(binary, old, q, d.with_name(name + "_S0.m8"), w / f"stock_{name}")
                cache = d.with_name(name + "_S0.m8"); m = dict(meta, query_sha256=sha(q), cache_sha256=sha(cache), stock_layout=sq["layout"])
        st = U.update(diamond=binary, old_fasta=old, new_fasta=new, query=q, cache=cache, cache_meta=m, work=d)
        r = {"expect": expect, "status": st["status"], "reasons": st["reasons"], "refusal_kind": st.get("refusal_kind"),
             "diamond_invoked": any(d.glob("*.log")), "published": (d / "update_output.m8").exists()}
        if expect == "publish":
            so = d.with_name(name + "_stock_new.m8")
            U.stock(binary, new, q, so, w / f"stocknew_{name}")
            r["output_equals_stock"] = r["published"] and (d / "update_output.m8").read_bytes() == so.read_bytes()
            r["passed"] = st["status"] == "PUBLISHED" and r["output_equals_stock"] and st.get("tripwire") == 0
        else:
            r["passed"] = (st["status"] == "REFUSED" and st.get("refusal_kind") == "CONTRACT_REFUSAL"
                           and not r["diamond_invoked"] and not r["published"])
        R[name] = r
    R["passed"] = all(v["passed"] for v in R.values() if isinstance(v, dict))
    return R


def no_ranking_observation(w: Path, binary: Path) -> dict:
    """Separate configuration θ + --no-ranking vs θ on 2026_03 with the held-out queries. Descriptive only."""
    w.mkdir(parents=True)
    U.run_diamond(binary, ["makedb", "--in", REL03, "--db", w / "E", "--threads", "8"])
    la = U.run_diamond(binary, ["blastp", "--db", w / "E", "--query", QHELD, "--out", w / "theta.m8", "--tmpdir", w, *C.THETA], w / "theta.log")
    lb = U.run_diamond(binary, ["blastp", "--db", w / "E", "--query", QHELD, "--out", w / "nr.m8", "--tmpdir", w, *C.THETA,
                                "--no-ranking"], w / "nr.log")
    a, b = (w / "theta.m8").read_bytes(), (w / "nr.m8").read_bytes()
    return {"config": "θ_CARC + --no-ranking (separately identified; observation only)", "equals_theta_stock": a == b,
            "rows_theta": len(a.splitlines()), "rows_no_ranking": len(b.splitlines()),
            "pairs_only_theta": len(pairs(a) - pairs(b)), "pairs_only_no_ranking": len(pairs(b) - pairs(a)),
            "layout_theta": C.check_log(la, "theta"), "layout_nr": C.check_log(lb, "no-ranking")}


def main() -> int:
    out, binary, manifest = map(lambda p: Path(p).resolve(), sys.argv[1:4])
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "REGISTERED_CARC_SUITE", "protocol": "carc/osuite/PROTOCOL.md", "job": os.environ.get("SLURM_JOB_ID"),
               "host": os.uname().nodename,
               "checkout_commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
               "sources_sha256": {p: sha(ROOT / p) for p in ("carc/osuite/PROTOCOL.md", "carc/osuite/run_osuite.py", "halo/contract.py",
                                                             "halo/update.py", "nrec/nrec.py", "engineering/fast_update.py")},
               "binary_sha256": sha(binary), "theta": C.THETA, "started": time.time()}
    save = lambda: (out / "result.json").write_text(json.dumps(R, indent=1, default=str))  # noqa: E731
    R["binary_in_manifest"] = R["binary_sha256"] in manifest.read_text()
    if not R["binary_in_manifest"] or R["binary_sha256"] != BINARY_SHA256:
        R["outcome"] = "INVALID"; save(); return 1
    save()

    def part(name, fn):
        try:
            R[name] = fn()
        except Exception as e:
            R[name] = {"outcome": "INFRASTRUCTURE_FAILURE", "error": repr(e), "traceback": traceback.format_exc()}
        save()
        print(name, json.dumps(R[name], default=str)[:400], flush=True)

    # Order fixed by the protocol: O7 -> O4 -> O6 -> O5 -> real-release matrix -> cross-platform observation.
    part("P1_O7_identities", lambda: o7_cases(out / "P1", binary))
    part("P2_O4_block_detector", lambda: detector_controls(out / "P2", binary))
    part("P3_O6_algo_switch", lambda: algo_control(out / "P3a", binary))
    part("P3_O6_no_ranking_observation", lambda: no_ranking_observation(out / "P3b", binary))

    def partB():
        w = out / "P4"; w.mkdir()
        E0, E1, Q, info = build_order_cases(w)
        res = workload("P4_order", w / "run", binary, E0, E1, Q)
        res["construction"] = info
        res["ties"] = tie_stats((w / "run" / "S1.m8").read_bytes(), info, E1, w / "run" / "update" / "P_rep.faa")
        res["ties_exercised"] = res["ties"]["tied_row_groups"] > 0 and res["ties"]["tie_groups_with_shifted_relative_positions_in_replay_db"] > 0
        return res
    part("P4_O5_order", partB)

    e1_del = out / "inputs" / "E1_deletion.faa"
    (out / "inputs").mkdir()
    F.write_fasta([e for i, e in enumerate(F.read_fasta_fast(REL03)) if i % 8 != 7], e1_del)
    R["E1_deletion_md5_matches_pilot4d"] = hashlib.md5(e1_del.read_bytes()).hexdigest() == E1_DEL_MD5
    WL = [("W1_dev", REL01, REL03, QDEV), ("W2_heldout", REL01, REL03, QHELD), ("W3_deletion", REL03, e1_del, QDEV),
          ("W4_diag_ref", DIAG_X0, DIAG_X1, QHELD)]
    for name, old, new, q in WL:
        part(f"P5_{name}", lambda name=name, old=old, new=new, q=q: workload(name, out / "P5" / name, binary, old, new, q))

    def partF():
        r = {}
        for name in ("W1_dev", "W2_heldout", "W3_deletion"):
            a = R.get(f"P5_{name}", {})
            if "stock" not in a:
                r[name] = "no CARC stock"; continue
            r[name] = {"new_release_stock_equal_mac": sha(out / "P5" / name / "S1.m8") == sha(MAC_ORACLE[name]),
                       "old_release_stock_equal_mac": sha(out / "P5" / name / "S0.m8") == sha(MAC_CACHE[name]),
                       "pairs_equal_mac": pairs((out / "P5" / name / "S1.m8").read_bytes()) == pairs(MAC_ORACLE[name].read_bytes())}
        return r
    part("P6_cross_platform", partF)

    g = lambda k, f: R[k].get(f, R[k].get("outcome"))  # noqa: E731
    R["conclusions"] = {
        "P1_O7_passed": g("P1_O7_identities", "passed"),
        "P2_O4_detector_passed": g("P2_O4_block_detector", "passed"),
        "P3_O6_algo_refused": g("P3_O6_algo_switch", "passed"),
        "P3_O6_no_ranking_equal_on_W2_new": g("P3_O6_no_ranking_observation", "equals_theta_stock"),
        "P4_O5_order_exact": g("P4_O5_order", "exact"), "P4_O5_ties_exercised": R["P4_O5_order"].get("ties_exercised"),
        "P5_exact": {n: g(f"P5_{n}", "exact") for n, *_ in WL},
        "correctness_failures": [n for n, *_ in WL if R[f"P5_{n}"].get("exact") is False]
                                + (["P4_O5_order"] if R["P4_O5_order"].get("exact") is False else [])}
    R["finished"] = time.time()
    save()
    print(json.dumps(R["conclusions"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
