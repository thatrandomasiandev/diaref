#!/usr/bin/env python3
"""Registered evaluation of record-level neighbor invalidation (N_rec). See nrec/PROTOCOL.md.

Usage (from project root): python3 -I nrec/run_evaluation.py [--work nrec/work]
Phases: 0 identities · 1 construction checks · 2 coverage of the diagnostic cases · 3 end-to-end workloads.
Conclusions are reported separately; nothing here modifies frozen runners or earlier artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import nrec as R  # noqa: E402
import test_nrec  # noqa: E402
F = R.F

INP = ROOT / "pilots/pilot1_halo/inputs"
DIAMOND, REL26_01, REL26_03 = INP / "diamond", INP / "uniprot_sprot_2026_01.fasta.gz", INP / "uniprot_sprot_2026_03.fasta.gz"
DIAG = ROOT / "diagnostics/raw_vs_internal"
P = {  # reused files: path, md5
    "q_dev": (ROOT / "pilots/pilot4b_two_axis/work/q1000.faa", "73885735a402007a416ddcc7ef8b694a"),
    "q_heldout": (ROOT / "validation/work/qv1000.faa", "696269204269639baa2617bacfb6088f"),
    "cache_dev": (ROOT / "pilots/pilot4b_two_axis/work/S_old.m8", "8464ceb4167e9435c070fe12c8e5fbe1"),
    "cache_heldout": (ROOT / "validation/work/prereq/S_old.m8", "46708e194f8fb0742942e7e79dee7d6e"),
    "cache_del": (ROOT / "pilots/pilot4d_delta_plus/work/S0.m8", "f113f1e4a6582c978df5d1a15e536fd3"),
    "diag_ref_X0": (DIAG / "work_registered/reference/X0.faa", "2d7978334818bfa415345a2fe8380e53"),
    "diag_ref_X1": (DIAG / "work_registered/reference/X1.faa", "da09fe05695ab3482dc940a2b2809a18"),
    "diag_qry_X0": (DIAG / "work_registered/query/X0.faa", "e785310f37314ca86514d7949fa954fa"),
    "diag_qry_X1": (DIAG / "work_registered/query/X1.faa", "f391ffd89e5abdb9bbb548c0b0720f5f"),
}
EXPECT = {"diamond": "f2671a9f9a3ab3e42c8e65bea223212b", "rel26_01": "5245b19456d9a063b13c46602269bc5f",
          "rel26_03": "bc9d398533e6df582b563c6c03093bd0", "E1_del": "d483be0968e811facf8bd27031fe95a2"}
HISTORICAL_ORACLE_MD5 = {"W1_dev": "f113f1e4a6582c978df5d1a15e536fd3", "W2_heldout": "3bee366dfadc4118facaf62646d02689",
                         "W3_deletion": "7388bda58bdb828133377c2fb5611e75", "W4_diag_ref": None}
FROZEN_SHA256 = {"engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627"}
DIAG_RESULT = DIAG / "work_registered/result.json"
DIAG_RESULT_SHA256 = "05e57fad7ebc28a99d103b554291e9e28c6fd75fa46a6060a873652e223986fa"
EXPLORE_SHA256 = "71da5f5c1ea4c3504542c979aa5974d2ae1e1424b81db8ab219a16dbe08e93b0"


class Invalid(Exception):
    pass


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def explore_files() -> list[Path]:
    e1 = sorted((DIAG / "work_explore").glob("X*.faa"))
    e2 = sorted((DIAG / "work_explore2").glob("*_[01].faa"))
    return [p for p in e1 + e2 if not p.name.endswith("_q.faa")]


def explore_digest() -> str:
    h = hashlib.sha256()
    for p in explore_files():
        h.update(f"{p.relative_to(ROOT)}\t{sha(p)}\n".encode())
    return h.hexdigest()


def diamond(argv, log: Path | None = None) -> str:
    p = subprocess.run([str(DIAMOND), *map(str, argv)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if log:
        log.write_bytes(p.stderr)
    if p.returncode != 0:
        raise Invalid(f"diamond failed: {argv[:2]} {p.stderr.decode()[-300:]}")
    return p.stderr.decode()


def stock(db_fasta: Path, query: Path, d: Path, tag: str, reps: int) -> tuple[list[bytes], dict]:
    d.mkdir(parents=True, exist_ok=True)
    diamond(["makedb", "--in", db_fasta, "--db", d / f"{tag}_full", "--threads", "8"])
    outs, facts, walls = [], [], []
    for r in range(reps):
        o = d / f"{tag}_stock_{r}.m8"
        t = time.perf_counter()
        log = diamond(["blastp", "--db", d / f"{tag}_full", "--query", query, "--out", o, "--tmpdir", d, *F.ARGV],
                      d / f"{tag}_stock_{r}.log")
        walls.append(time.perf_counter() - t)
        outs.append(o.read_bytes()); facts.append(R.layout_facts(log))
    return outs, {"walls_s": walls, "layout": facts}


def pairs_of(out: bytes) -> set[tuple[str, str]]:
    return {tuple(l.split(b"\t")[:2]) for l in out.splitlines() if l.strip()}


def as_pairs(cands_json: Path) -> set[tuple[bytes, bytes]]:
    return {(q.encode(), s.encode()) for q, s in json.loads(cands_json.read_text())}


# ----------------------------------------------------------------------------------- phase 1
def phase_construction(rel_pairs: dict) -> dict:
    buf = io.StringIO()
    res = unittest.TextTestRunner(stream=buf, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromModule(test_nrec))
    out = {"unit_tests": {"run": res.testsRun, "failures": len(res.failures), "errors": len(res.errors),
                          "log": buf.getvalue()[-4000:]}, "transitions": {}}
    for name, (old_p, new_p) in rel_pairs.items():
        old, new = F.read_fasta_fast(old_p), F.read_fasta_fast(new_p)
        s = R.selection(old, new, 16, 32)
        gap = s["n_rec"] - s["n_raw"]
        # Descriptive cause of N_rec \ N_raw: does the entry's new or old signature mention an identity that is
        # new (Delta) or removed? Otherwise the overlapping records are all retained (moved / re-ordered).
        dh = {s["nh"][i] for i in s["delta"]}
        rh = {s["oh"][j] for j in s["removed"]}
        nlens, olens = [len(e[2]) for e in new], [len(e[2]) for e in old]
        old_pos = {h: j for j, h in enumerate(s["oh"])}
        cause = {"overlaps_new_or_edited_record": 0, "lost_removed_record": 0, "retained_records_only": 0}
        for i in gap:
            ids_new = {seg[1] for side in R.parse_sigma(R.sigma(s["nh"], nlens, i)) for seg in side if seg[0] == "R"}
            ids_old = {seg[1] for side in R.parse_sigma(R.sigma(s["oh"], olens, old_pos[s["nh"][i]])) for seg in side if seg[0] == "R"}
            if ids_new & dh:
                cause["overlaps_new_or_edited_record"] += 1
            elif ids_old & rh:
                cause["lost_removed_record"] += 1
            else:
                cause["retained_records_only"] += 1
        out["transitions"][name] = {
            "old_entries": len(old), "new_entries": len(new), "delta": len(s["delta"]), "removed": len(s["removed"]),
            "n_raw": len(s["n_raw"]), "n_rec": len(s["n_rec"]), "n_rec_minus_n_raw": len(gap),
            "n_raw_minus_n_rec": len(s["n_raw"] - s["n_rec"]),
            "delta_plus_raw": len(s["delta"] | s["n_raw"]), "delta_plus_rec": len(s["delta"] | s["n_rec"]),
            "gap_cause": cause, "subset_holds": s["n_raw"] <= s["n_rec"]}
    out["passed"] = (res.wasSuccessful() and all(t["subset_holds"] for t in out["transitions"].values()))
    return out


# ----------------------------------------------------------------------------------- phase 2
def phase_coverage() -> dict:
    diag = json.loads(DIAG_RESULT.read_text())
    out = {}
    for axis, (k0, k1) in {"reference": ("diag_ref_X0", "diag_ref_X1"), "query": ("diag_qry_X0", "diag_qry_X1")}.items():
        X0, X1 = F.read_fasta_fast(P[k0][0]), F.read_fasta_fast(P[k1][0])
        s = R.selection(X0, X1, 16, 32)
        rows = []
        for c in diag[axis]["cases"]:
            i = c["focal_index"]
            if X0[i][0] != c["focal_id"] or X0[i] != X1[i]:
                raise Invalid(f"{axis} case {c['case']}: focal mapping")
            changed = bool(c["internal_diff_before"] or c["internal_diff_self"] or c["internal_diff_after"])
            rows.append({"case": c["case"], "cat": c["cat"], "side": c["side"], "explored_geometry": c["explored_geometry"],
                         "internal_changed": changed, "in_N_raw": i in s["n_raw"], "in_N_rec": i in s["n_rec"],
                         "in_delta": i in s["delta"]})
        ch = [r for r in rows if r["internal_changed"]]
        out[axis] = {
            "label": "REGISTERED_DIAGNOSTIC_CASES" + ("" if axis == "reference" else " (query axis: outside the fixed-query update contract)"),
            "cases": rows, "changed_cases": len(ch), "changed_covered_by_N_rec": sum(r["in_N_rec"] for r in ch),
            "changed_covered_by_N_raw": sum(r["in_N_raw"] for r in ch),
            "changed_missed_by_N_rec": [r["case"] for r in ch if not r["in_N_rec"]],
            "all_cases_in_N_rec": sum(r["in_N_rec"] for r in rows), "all_cases": len(rows),
            "positive_controls_in_N_raw": sum(r["in_N_raw"] for r in rows if r["cat"] == "PC"),
            "N_raw_subset_N_rec": s["n_raw"] <= s["n_rec"]}
    # Exploratory cases (labels preserved; not evidence on their own)
    e1 = json.loads((DIAG / "results/explore.json").read_text())
    e2 = json.loads((DIAG / "results/explore2.json").read_text())
    ex = []

    def one(label, f0: Path, f1: Path, changed, extra):
        X0, X1 = F.read_fasta_fast(f0), F.read_fasta_fast(f1)
        s = R.selection(X0, X1, 16, 32)
        ex.append({"label": label, "file_X0": str(f0.relative_to(ROOT)), "file_X1": str(f1.relative_to(ROOT)),
                   "internal_changed": changed, "in_N_raw": 2 in s["n_raw"], "in_N_rec": 2 in s["n_rec"],
                   "N_raw_subset_N_rec": s["n_raw"] <= s["n_rec"], **extra})
    W1, W2 = DIAG / "work_explore", DIAG / "work_explore2"
    for key, v in e1["cases"].items():
        d = int(key.rsplit("_", 1)[1])
        one("EXPLORATORY(explore.py)", W1 / "X0.faa", W1 / f"X1_d{d}.faa", v["internal_before_diff_bytes"] > 0, {"dist": d})
    one("EXPLORATORY(explore.py) positive control", W1 / "X0.faa", W1 / "Xpc.faa",
        e1["positive_control_internal_diff_bytes"] > 0, {"dist": 5})
    for r in e2["res"]:
        b = f"{r['motif']}_{r['k']}_{r['dist']}"
        one("EXPLORATORY(explore2.py)", W2 / f"{b}_0.faa", W2 / f"{b}_1.faa", r["diff"] > 0,
            {"motif": r["motif"], "k": r["k"], "dist": r["dist"]})
    exc = [r for r in ex if r["internal_changed"]]
    out["exploratory"] = {"cases": ex, "changed_cases": len(exc), "changed_covered_by_N_rec": sum(r["in_N_rec"] for r in exc),
                          "changed_missed_by_N_rec": [r for r in exc if not r["in_N_rec"]],
                          "N_raw_subset_N_rec": all(r["N_raw_subset_N_rec"] for r in ex)}
    out["covered"] = (not out["reference"]["changed_missed_by_N_rec"] and not out["exploratory"]["changed_missed_by_N_rec"])
    out["query_axis_covered"] = not out["query"]["changed_missed_by_N_rec"]
    return out


# ----------------------------------------------------------------------------------- phase 3
def run_arm(rule, w, old, new, query, cache, cache_md5) -> dict:
    d = w / f"arm_{rule}"
    d.mkdir(parents=True)
    t = time.perf_counter()
    p = subprocess.run([sys.executable, "-I", str(HERE / "run_arm.py"), "--rule", rule, "--old", str(old), "--new", str(new),
                        "--query", str(query), "--cache", str(cache), "--cache-md5", cache_md5, "--diamond", str(DIAMOND),
                        "--work", str(d)], capture_output=True)
    wall = time.perf_counter() - t
    if p.returncode != 0:
        raise Invalid(f"arm {rule} failed: {p.stderr.decode()[-500:]}")
    a = json.loads((d / "arm.json").read_text())
    a["T_update_s"] = wall
    return a


def workload(name: str, w: Path, old: Path, new: Path, query: Path, cache: Path | None, cache_md5: str | None) -> dict:
    W: dict = {"name": name, "old": str(old.relative_to(ROOT)) if old.is_relative_to(ROOT) else str(old),
               "new": str(new.relative_to(ROOT)) if new.is_relative_to(ROOT) else str(new),
               "query": str(query.relative_to(ROOT)), "query_md5": md5(query)}
    try:
        # Stock on the old release: reproduces the reused cache (or produces it) and records its layout.
        so, fo = stock(old, query, w / "stock", "old", 1)
        W["stock_old"] = {"md5": hashlib.md5(so[0]).hexdigest(), **fo}
        if cache is None:
            cache = w / "stock" / "old_stock_0.m8"; cache_md5 = W["stock_old"]["md5"]; W["cache"] = "produced (fresh stock on old)"
        else:
            W["cache"] = f"reused {cache.relative_to(ROOT)}"
            if md5(cache) != cache_md5:
                raise Invalid("reused cache md5")
            W["stock_old_equals_reused_cache"] = W["stock_old"]["md5"] == cache_md5
            if not W["stock_old_equals_reused_cache"]:
                raise Invalid("fresh stock on the old release differs from the reused cache")
        # Stock on the new release, twice (oracle and determinism control).
        sn, fn = stock(new, query, w / "stock", "new", 2)
        W["stock_new"] = {"md5": [hashlib.md5(x).hexdigest() for x in sn], "rows": len(sn[0].splitlines()), **fn}
        if sn[0] != sn[1]:
            raise Invalid("stock nondeterministic")
        hist = HISTORICAL_ORACLE_MD5.get(name)
        W["stock_new_equals_historical"] = None if hist is None else W["stock_new"]["md5"][0] == hist
        if hist is not None and not W["stock_new_equals_historical"]:
            raise Invalid("fresh stock differs from the historical oracle")
        lay = [W["stock_old"]["layout"][0], *W["stock_new"]["layout"]]
        W["single_block_double_indexed"] = all(l["algorithm"] == ["Double-indexed"] and
                                               all(b.endswith("reference block 1/1") and b.startswith("Processing query block 1")
                                                   for b in l["blocks"]) for l in lay)
        oracle = sn[0]
        T = pairs_of(oracle)
        arms = {}
        for rule in ("raw_frozen", "raw_newpath", "rec"):
            arms[rule] = run_arm(rule, w, old, new, query, cache, cache_md5)
            out = (w / f"arm_{rule}" / "update_output.m8").read_bytes()
            C = as_pairs(w / f"arm_{rule}" / "candidates.json")
            M = T - C
            arms[rule].update({"output_equals_stock": out == oracle, "M": len(M),
                               "M_pairs": sorted([q.decode(), s.decode()] for q, s in M)[:50],
                               "candidates_not_in_T": len(C - T)})
        W["arms"] = arms
        fr, nw = arms["raw_frozen"], arms["raw_newpath"]
        same = (fr["file_sha256"] == nw["file_sha256"] and fr["output_sha256"] == nw["output_sha256"]
                and fr["delta"] == nw["delta"] and fr["N_selected"] == nw["N_selected"]
                and (w / "arm_raw_frozen/candidates.json").read_bytes() == (w / "arm_raw_newpath/candidates.json").read_bytes()
                and (w / "arm_raw_frozen/selected_N.json").read_bytes() == (w / "arm_raw_newpath/selected_N.json").read_bytes())
        W["instrumentation_newpath_equals_frozen"] = same
        if not same:
            raise Invalid("new code path with the raw rule differs from the frozen implementation")
        rec = arms["rec"]
        W["completeness_rec"] = "HELD" if rec["M"] == 0 else "FAILED"
        W["end_to_end_rec"] = "MATCHED" if (rec["output_equals_stock"] and rec["tripwire"] == 0) else "DIFFERED"
        W["raw_arm"] = {"M_raw": fr["M"], "output_equals_stock": fr["output_equals_stock"], "tripwire": fr["tripwire"],
                        "note": "a successful raw arm means its defect was not exercised at the output level here"}
        W["costs"] = {"N_rec_minus_N_raw": rec["n_rec_minus_n_raw"], "N_raw_minus_N_rec": rec["n_raw_minus_n_rec"],
                      "delta_plus_raw": fr["delta_plus"], "delta_plus_rec": rec["delta_plus"],
                      "candidate_pairs_raw": fr["candidate_pairs"], "candidate_pairs_rec": rec["candidate_pairs"],
                      "discovery_db_raw": fr["discovery_db"], "discovery_db_rec": rec["discovery_db"],
                      "replay_db_raw": fr["replay_db"], "replay_db_rec": rec["replay_db"],
                      "replay_queries_raw": fr["replay_queries"], "replay_queries_rec": rec["replay_queries"],
                      "T_update_s": {k: v["T_update_s"] for k, v in arms.items()},
                      "peak_rss_bytes": {k: v["peak_rss_bytes"] for k, v in arms.items()}}
        W["outcome"] = ("CORRECTNESS_FAILURE" if W["completeness_rec"] == "FAILED" or W["end_to_end_rec"] == "DIFFERED"
                        else "EXACT")
    except Exception as e:  # input or instrumentation failure invalidates this workload's comparison only
        W["outcome"] = "INVALID"; W["reason"] = repr(e)
    return W


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=HERE / "work")
    w = ap.parse_args().work.resolve()
    if w.exists() and any(w.iterdir()):
        ap.error("work directory must be empty")
    w.mkdir(parents=True, exist_ok=True)
    Rj: dict = {"label": "REGISTERED_EVALUATION", "protocol": "nrec/PROTOCOL.md",
                "started_utc": datetime.now(timezone.utc).isoformat(), "host": platform.node(),
                "platform": platform.platform(),
                "sources_sha256": {p.name: sha(p) for p in (HERE / "PROTOCOL.md", HERE / "nrec.py", HERE / "test_nrec.py",
                                                            HERE / "run_arm.py", HERE / "run_evaluation.py")}}

    def save():
        (w / "result.json").write_text(json.dumps(Rj, indent=1, default=str))

    try:
        ids = {"diamond": md5(DIAMOND), "rel26_01": md5(REL26_01), "rel26_03": md5(REL26_03)}
        ids.update({k: md5(v[0]) for k, v in P.items()})
        Rj["input_md5"] = ids
        for k, v in ids.items():
            want = EXPECT.get(k) or P[k][1]
            if v != want:
                raise Invalid(f"{k} md5 {v} != {want}")
        impl = {k: sha(ROOT / k) for k in FROZEN_SHA256}
        Rj["frozen_sha256"] = impl
        if impl != FROZEN_SHA256:
            raise Invalid("frozen implementation changed")
        if sha(DIAG_RESULT) != DIAG_RESULT_SHA256 or explore_digest() != EXPLORE_SHA256:
            raise Invalid("diagnostic artifacts changed")
        Rj["diagnostic_artifacts"] = {"result_sha256": DIAG_RESULT_SHA256, "exploratory_digest": EXPLORE_SHA256}
        E1 = F.read_fasta_fast(REL26_03)
        e1_del = F.write_fasta([e for i, e in enumerate(E1) if i % 8 != 7], w / "E1_deletion.faa")
        del E1
        if md5(e1_del) != EXPECT["E1_del"]:
            raise Invalid("deletion-update E1 does not reproduce pilot 4d")
        Rj["input_md5"]["E1_del"] = EXPECT["E1_del"]
    except Invalid as e:
        Rj.update({"outcome": "INVALID", "reason": str(e)}); save(); print("INVALID", e); return 1
    save()

    try:
        Rj["phase1_construction"] = phase_construction({
            "T_release_2026_01_to_03": (REL26_01, REL26_03), "T_deletion": (REL26_03, e1_del),
            "T_diag_reference": (P["diag_ref_X0"][0], P["diag_ref_X1"][0])})
    except Exception as e:  # e.g. duplicate identities: the construction cannot be evaluated
        Rj["phase1_construction"] = {"passed": False, "transitions": {}, "error": repr(e)}
    save()
    print("construction", Rj["phase1_construction"]["passed"],
          {k: (v["n_raw"], v["n_rec"], v["n_rec_minus_n_raw"], v["n_raw_minus_n_rec"]) for k, v in Rj["phase1_construction"]["transitions"].items()})
    if not Rj["phase1_construction"]["passed"]:
        Rj.update({"outcome": "CONSTRUCTION_FAILED", "finished_utc": datetime.now(timezone.utc).isoformat()}); save()
        return 1

    try:
        Rj["phase2_coverage"] = phase_coverage()
    except Exception as e:  # an instrumentation failure invalidates the coverage comparison only
        Rj["phase2_coverage"] = {"outcome": "INVALID", "reason": repr(e)}
    save()
    c = Rj["phase2_coverage"]
    print("coverage", c.get("covered"), "ref", c.get("reference", {}).get("changed_covered_by_N_rec"), "/",
          c.get("reference", {}).get("changed_cases"), "explore", c.get("exploratory", {}).get("changed_covered_by_N_rec"),
          "/", c.get("exploratory", {}).get("changed_cases"), "query", c.get("query", {}).get("changed_covered_by_N_rec"),
          "/", c.get("query", {}).get("changed_cases"))

    WL = [("W1_dev", REL26_01, REL26_03, P["q_dev"][0], P["cache_dev"][0], P["cache_dev"][1]),
          ("W2_heldout", REL26_01, REL26_03, P["q_heldout"][0], P["cache_heldout"][0], P["cache_heldout"][1]),
          ("W3_deletion", REL26_03, e1_del, P["q_dev"][0], P["cache_del"][0], P["cache_del"][1]),
          ("W4_diag_ref", P["diag_ref_X0"][0], P["diag_ref_X1"][0], P["q_heldout"][0], None, None)]
    Rj["phase3_workloads"] = {}
    for name, old, new, q, cache, cmd5 in WL:
        Rj["phase3_workloads"][name] = W = workload(name, w / name, old, new, q, cache, cmd5)
        save()
        print(name, W["outcome"], W.get("reason", ""), "M_rec", W.get("arms", {}).get("rec", {}).get("M"),
              "M_raw", W.get("arms", {}).get("raw_frozen", {}).get("M"))
    ws = Rj["phase3_workloads"].values()
    Rj["conclusions"] = {
        "construction": "PASSED",
        "coverage_reference_and_exploratory": "COVERED" if c.get("covered") else ("INVALID" if "outcome" in c else "MISSED"),
        "coverage_query_axis_outside_contract": "COVERED" if c.get("query_axis_covered") else ("INVALID" if "outcome" in c else "MISSED"),
        "candidate_completeness": {x["name"]: x.get("completeness_rec", "INVALID") for x in ws},
        "end_to_end": {x["name"]: x.get("end_to_end_rec", "INVALID") for x in ws},
        "correctness_failures": [x["name"] for x in ws if x["outcome"] == "CORRECTNESS_FAILURE"],
        "invalid_comparisons": [x["name"] for x in ws if x["outcome"] == "INVALID"]}
    Rj["finished_utc"] = datetime.now(timezone.utc).isoformat()
    save()
    print(json.dumps(Rj["conclusions"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
