#!/usr/bin/env python3
"""Registered raw-vs-internal context challenge. See PROTOCOL.md. Diagnostics only.

Usage (from project root): python3 -I diagnostics/raw_vs_internal/run_registered.py [--work DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "pilots" / "pilot1_halo"))
import cases as C  # noqa: E402
import diag_lib as L  # noqa: E402
from halo_pilot1 import read_fasta  # noqa: E402

ROOT = L.ROOT
SPROT = ROOT / "pilots/pilot1_halo/inputs/uniprot_sprot_2026_03.fasta.gz"
VQ = ROOT / "validation/work/qv1000.faa"
VORACLE = ROOT / "validation/work/prereq/S_new.m8"
EXPECT = {"pinned_md5": "f2671a9f9a3ab3e42c8e65bea223212b", "sprot_md5": "bc9d398533e6df582b563c6c03093bd0",
          "vq_md5": "696269204269639baa2617bacfb6088f", "voracle_md5": "3bee366dfadc4118facaf62646d02689",
          "patch_sha256": "47b9a6fee2f3c57e252c47c90e7df95533c060c29a861a3ba469817a3743ecd5",
          "diag_sha256": "c9e203e0e5c9f3c23a4e54b2c83f44a3c8c75009de7651050d4fd0deefa26dcc"}
PIN = ["--dbsize", "209017843"]


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def rows_for(out: bytes, col: int, name: str) -> list[bytes]:
    return [l for l in out.splitlines(keepends=True) if l.split(b"\t")[col].decode() == name]


def run_axis(axis: str, sp, w: Path, R: dict) -> dict:
    w.mkdir(parents=True)
    A: dict = {"axis": axis}
    vq = read_fasta(VQ)
    qlen = {r[0]: len(r[2]) for r in vq}
    slen = {r[0]: len(r[2]) for r in sp}
    orc = [l.split("\t") for l in VORACLE.read_text().splitlines()]
    if axis == "reference":
        ids = {r[1] for r in orc if int(r[8]) <= 16 or int(r[9]) > slen[r[1]] - 32}
        focal_pool = [e for e in sp if e[0] in ids]
    else:
        ids = {r[0] for r in orc if int(r[6]) <= 16 or int(r[7]) > qlen[r[0]] - 32}
        focal_pool = [r for r in vq if r[0] in ids]
    X0, X1, info, _ = C.build(axis, focal_pool, sp, exclude={r[0] for r in focal_pool})
    bad = C.check(X0, X1, info)
    A["construction_violations"] = bad
    A["n_records"] = len(X0); A["n_cases"] = len(info)
    if bad:
        A["outcome"] = "INVALID"; A["reason"] = "construction"; return A
    f0, f1 = L.write_fasta(X0, w / "X0.faa"), L.write_fasta(X1, w / "X1.faa")
    A["X0_md5"], A["X1_md5"] = md5(f0), md5(f1)
    flag = "DIAMOND_DIAG_TARGET" if axis == "reference" else "DIAMOND_DIAG_QUERY"
    dumpname = "target.bin" if axis == "reference" else "query.bin"
    if axis == "reference":
        db0, db1 = L.makedb(L.PINNED, f0), L.makedb(L.PINNED, f1)
        spec = {"X0": (db0, VQ), "X1": (db1, VQ)}; extra = PIN
    else:
        dbf = L.makedb(L.PINNED, L.write_fasta(sp, w / "sprot.faa"))
        spec = {"X0": (dbf, f0), "X1": (dbf, f1)}; extra = []

    def diag(tag, var):
        d = w / f"diag_{tag}"; d.mkdir()
        L.run(L.DIAG, *spec[var], w / f"diag_{tag}.m8", extra, env=dict(os.environ, DIAMOND_DIAG_DIR=str(d), **{flag: "1"}))
        return L.read_dump(d / dumpname), (w / f"diag_{tag}.m8").read_bytes(), (d / dumpname).read_bytes()

    def pinned(tag, var):
        L.run(L.PINNED, *spec[var], w / f"pin_{tag}.m8", extra)
        return (w / f"pin_{tag}.m8").read_bytes()

    d0, dout0, draw0 = diag("X0a", "X0"); _, dout0b, draw0b = diag("X0b", "X0"); d1, dout1, _ = diag("X1", "X1")
    p0, p0b, p1 = pinned("X0a", "X0"), pinned("X0b", "X0"), pinned("X1", "X1")
    ctl = {"diag_dump_deterministic": draw0 == draw0b, "diag_output_deterministic": dout0 == dout0b,
           "pinned_output_deterministic": p0 == p0b,
           "build_agreement_X0": dout0 == p0, "build_agreement_X1": dout1 == p1,
           "dump_maps_records": [len(r) - 48 for r in d0] == [len(r[2]) for r in X0]
                                and [len(r) - 48 for r in d1] == [len(r[2]) for r in X1]}
    pcs = [c for c in info if c["cat"] == "PC"]
    pc_ok = []
    for c in pcs:
        pi = c["focal_index"] - 1                     # edited predecessor P
        off = 16 + len(X0[pi][2]) - c["pos"]          # its edited residue, inside its own dump record
        pc_ok.append(d0[pi][off] != d1[pi][off])
    ctl["positive_controls_detected"] = pc_ok
    A["controls"] = ctl
    valid = all(v for k, v in ctl.items() if k != "positive_controls_detected") and all(pc_ok)
    col = 1 if axis == "reference" else 0
    per = []
    for c in info:
        i, Lf = c["focal_index"], c["focal_len"]
        w0, w1 = L.windows(d0[i], Lf), L.windows(d1[i], Lf)
        diffs = {k: [j for j, (a, b) in enumerate(zip(w0[k], w1[k])) if a != b] for k in w0}
        r0, r1 = rows_for(p0, col, c["focal_id"]), rows_for(p1, col, c["focal_id"])
        c0, c1 = Counter(r0), Counter(r1)
        nb = [X0[j][0] for j in range(i - 2, i + 3) if 0 <= j < len(X0) and j != i and X0[j] != X1[j]]
        nrows = sum(len(rows_for(p0, col, n)) != len(rows_for(p1, col, n)) or rows_for(p0, col, n) != rows_for(p1, col, n) for n in nb)
        per.append({**{k: c.get(k) for k in ("case", "cat", "side", "motif", "k", "nbr", "ls", "pos", "explored_geometry", "focal_id", "focal_index", "focal_len")},
                    "internal_diff_before": len(diffs["before"]), "internal_diff_self": len(diffs["self"]),
                    "internal_diff_after": len(diffs["after"]),
                    "diff_offsets_before": [o - 16 for o in diffs["before"]],      # relative to focal start (-16..-1)
                    "diff_offsets_after": [Lf + o for o in diffs["after"]],        # relative to focal start (len..len+31)
                    "before_X0": list(w0["before"]), "before_X1": list(w1["before"]),
                    "after_X0": list(w0["after"]), "after_X1": list(w1["after"]),
                    "focal_rows_equal": r0 == r1, "focal_rows_X0": len(r0), "focal_rows_X1": len(r1),
                    "focal_missing": sum((c0 - c1).values()), "focal_extra": sum((c1 - c0).values()),
                    "edited_neighbor_rows_changed": int(nrows)})
    A["cases"] = per
    test = [p for p in per if p["cat"] != "PC"]
    cex = [p for p in test if p["internal_diff_before"] or p["internal_diff_self"] or p["internal_diff_after"]]
    A["summary"] = {
        "valid": valid, "test_cases": len(test),
        "cases_internal_diff": len(cex),
        "cases_internal_diff_excluding_explored": sum(not p["explored_geometry"] for p in cex),
        "cases_self_diff": sum(p["internal_diff_self"] > 0 for p in test),
        "by_category": {f"{k[0]}_{k[1]}": {"n": sum(p["cat"] == k[0] and p["side"] == k[1] for p in test),
                                            "internal_diff": sum(p["cat"] == k[0] and p["side"] == k[1] for p in cex)}
                        for k in [("LC", "before"), ("LC", "after"), ("MX", "before"), ("MX", "after"), ("SH", "before"), ("SH", "after")]},
        "cases_focal_output_differs": sum(not p["focal_rows_equal"] for p in test),
        "cases_internal_diff_and_output_differs": sum(not p["focal_rows_equal"] for p in cex),
        "cases_output_differs_without_internal_diff": sum((not p["focal_rows_equal"]) and p not in cex for p in test),
    }
    if not valid:
        A["outcome"] = "INVALID"; A["reason"] = "control failure"
    elif cex:
        A["outcome"] = "IMPLICATION_FALSIFIED"
    else:
        A["outcome"] = "NOT_FALSIFIED_ON_REGISTERED_CASES"
    return A


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=HERE / "work_registered")
    w = ap.parse_args().work.resolve()
    if w.exists() and any(w.iterdir()):
        ap.error("work directory must be empty")
    w.mkdir(parents=True, exist_ok=True)
    R = {"label": "REGISTERED_DIAGNOSTIC", "protocol": "diagnostics/raw_vs_internal/PROTOCOL.md",
         "started_utc": datetime.now(timezone.utc).isoformat(), "host": platform.node(), "platform": platform.platform(),
         "sources_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                            (HERE / "PROTOCOL.md", HERE / "run_registered.py", HERE / "cases.py", HERE / "diag_lib.py",
                             HERE / "diag.patch", HERE / "build_diag.sh")}}
    ids = {"pinned_md5": md5(L.PINNED), "sprot_md5": md5(SPROT), "vq_md5": md5(VQ), "voracle_md5": md5(VORACLE),
           "patch_sha256": L.sha256(HERE / "diag.patch"), "diag_sha256": L.sha256(L.DIAG)}
    R["identities"] = ids
    if ids != EXPECT:
        R["outcome"] = "INVALID"; R["reason"] = f"identity mismatch {ids}"
        (w / "result.json").write_text(json.dumps(R, indent=1)); print(R["reason"]); return 1
    sp = read_fasta(SPROT)
    for axis in ("reference", "query"):
        try:
            R[axis] = run_axis(axis, sp, w / axis, R)
        except Exception as e:  # a failed command invalidates the axis
            R[axis] = {"axis": axis, "outcome": "INVALID", "reason": f"command failure: {e}"}
        (w / "result.json").write_text(json.dumps(R, indent=1))
        print(axis, R[axis].get("outcome"), json.dumps(R[axis].get("summary", R[axis].get("reason")))[:600])
    R["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (w / "result.json").write_text(json.dumps(R, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
