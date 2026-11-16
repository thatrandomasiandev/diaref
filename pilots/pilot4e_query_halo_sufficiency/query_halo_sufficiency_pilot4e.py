#!/usr/bin/env python3
"""Pilot 4e: query-halo sufficiency with blocks of four (full reference everywhere). See PROTOCOL.md.

Usage (from project root): python3 -I pilots/pilot4e_query_halo_sufficiency/query_halo_sufficiency_pilot4e.py
Output: <work>/pilot4e.json (PILOT / not_a_result).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PILOTS = HERE.parent
sys.path.insert(0, str(PILOTS / "pilot1_halo"))
from halo_pilot1 import halo, md5, read_fasta, write_fasta  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


# Frozen helpers reused verbatim from earlier registrations (hashed into the result).
P4C = _load("p4c", PILOTS / "pilot4c_query_axis" / "query_axis_pilot4c.py")
P4 = _load("p4", PILOTS / "pilot4_cross_release" / "cross_release_pilot4.py")
ControlsFailed, Diamond, project, compare, lines = P4C.ControlsFailed, P4C.Diamond, P4C.project, P4C.compare, P4C.lines
contexts = P4.contexts

INP = PILOTS / "pilot1_halo" / "inputs"
Q_PATH = PILOTS / "pilot4b_two_axis" / "work" / "q1000.faa"
Q_INDICES = PILOTS / "pilot4b_two_axis" / "results" / "query_indices.json"
EXPECT = P4C.EXPECT
BEFORE, AFTER = 16, 32
DEPS = [Path(__file__).resolve(), HERE / "PROTOCOL.md", PILOTS / "pilot1_halo" / "halo_pilot1.py",
        PILOTS / "pilot4c_query_axis" / "query_axis_pilot4c.py",
        PILOTS / "pilot4_cross_release" / "cross_release_pilot4.py"]


# ------------------------------------------------------------- pure functions (tested)
def partitions(n: int) -> tuple[list[int], list[int]]:
    return [i for i in range(n) if (i // 4) % 2 == 0], [i for i in range(n) if (i // 4) % 2 == 1]


def design(Q, before=BEFORE, after=AFTER) -> dict:
    """Index lists, halo, ratios, and the strict-subset check. No searching."""
    n = len(Q)
    out = {}
    for j, A in enumerate(partitions(n)):
        H = sorted(halo(Q, set(A), before, after))
        B = sorted(set(A) | set(H))
        out[j] = {"A": A, "H": H, "B": B, "A_subset_B": set(A) <= set(B), "B_is_Q": len(B) == n,
                  "size_A": len(A), "size_B": len(B), "rho": len(B) / len(A), "eta": 1 - len(B) / n}
    return out


def structural_ok(Q, A, B, before=BEFORE, after=AFTER) -> list[int]:
    """Indices q in A whose raw context in the B-file differs from their context in Q."""
    full = contexts(Q, before, after)
    sub_recs = [Q[i] for i in B]
    sub = contexts(sub_recs, before, after)
    where = {i: k for k, i in enumerate(B)}
    return [i for i in A if full[i] != sub[where[i]]]


def classify(r: dict) -> tuple[str, str]:
    if not (r["R_0"]["equal"] and r["R_1"]["equal"]):
        return "KILL", "a halo arm differs from its expected projection"
    if r["N_0"]["equal"] and r["N_1"]["equal"]:
        return "INCONCLUSIVE", "both no-halo arms exact: coupling not exposed by this design"
    return "PASS", "both halo arms exact; at least one no-halo arm differs"


def affected(cmp: dict) -> int:
    return len({l.split("\t", 1)[0] for l in cmp["missing"] + cmp["extra"]})


# ----------------------------------------------------------------------- search phase
def run(dmd, Q, db, work: Path, dz: dict) -> dict:
    names = [r[0] for r in Q]
    n = len(Q)
    R: dict = {}

    def arm(tag, idx):
        qf = write_fasta([Q[i] for i in idx], work / f"{tag}.faa")
        raw, wall = dmd.search(db, qf, work / f"{tag}.m8")
        return raw, {"n_queries": len(idx), "output_md5": hashlib.md5(raw).hexdigest(),
                     "rows": len(lines(raw)), "wall_s": wall}

    S, R["S"] = arm("S", list(range(n)))
    S2, R["S2"] = arm("S2", list(range(n)))
    if S != S2:
        raise ControlsFailed("S != S'")
    qlen = {r[0]: len(r[2]) for r in Q}
    pos = {nm: i for i, nm in enumerate(names)}
    for j in (0, 1):
        A, B = dz[j]["A"], dz[j]["B"]
        A_names = {names[i] for i in A}
        T = project(S, A_names)
        Nraw, R[f"N_{j}_search"] = arm(f"N_{j}", A)
        Braw, R[f"R_{j}_search"] = arm(f"B_{j}", B)
        (work / f"T_{j}.m8").write_bytes(T)
        (work / f"R_{j}.m8").write_bytes(project(Braw, A_names))
        R[f"T_{j}"] = {"rows": len(lines(T)), "md5": hashlib.md5(T).hexdigest()}
        for tag, obs in (("N", Nraw), ("R", project(Braw, A_names))):
            c = compare(T, obs)
            c["affected_queries"] = affected(c)
            c["boundary"] = [{"kind": k, "q_index": pos[f[0]], "qseqid": f[0], "sseqid": f[1],
                              "touches_first_16": int(f[6]) <= 16,
                              "touches_last_32": int(f[7]) > qlen[f[0]] - 32}
                             for k in ("missing", "extra")
                             for f in (l.rstrip("\r\n").split("\t") for l in c[k])]
            R[f"{tag}_{j}"] = c
    return R


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=HERE / "work")
    work = ap.parse_args().work.resolve()
    if work.exists() and any(work.iterdir()):
        ap.error("work directory must be empty")
    work.mkdir(parents=True, exist_ok=True)
    R: dict = {"label": "PILOT", "not_a_result": True, "protocol": "PROTOCOL.md",
               "reuses_pilot4b_queries": True, "independent_draw": False,
               "started_utc": datetime.now(timezone.utc).isoformat(),
               "host": platform.node(), "platform": platform.platform(),
               "source_sha256": {str(p.relative_to(PILOTS)): hashlib.sha256(p.read_bytes()).hexdigest() for p in DEPS}}

    def finish(outcome, why):
        R.update({"outcome": outcome, "reason": why, "finished_utc": datetime.now(timezone.utc).isoformat()})
        (work / "pilot4e.json").write_text(json.dumps(R, indent=2))
        print(outcome, why)
        return 0 if outcome != "CONTROLS_FAILED" else 1

    try:
        dmd = Diamond(INP / "diamond", work)
        checks = {"diamond": md5(dmd.bin), "new": md5(INP / "uniprot_sprot_2026_03.fasta.gz"), "q": md5(Q_PATH)}
        R["input_md5"] = checks
        for k, v in checks.items():
            if v != EXPECT[k]:
                raise ControlsFailed(f"{k} md5 {v}")
        Q = read_fasta(Q_PATH)
        if len(Q) != EXPECT["n_q"] or len({r[0] for r in Q}) != len(Q):
            raise ControlsFailed("Q count or duplicate ids")
        gpath = INP / "GCF_002853805.1_protein.faa.gz"
        if md5(gpath) != EXPECT["genome"]:
            raise ControlsFailed("genome md5")
        genome = read_fasta(gpath)
        regen = write_fasta([genome[i] for i in json.loads(Q_INDICES.read_text())], work / "q_regen.faa")
        if md5(regen) != EXPECT["q"]:
            raise ControlsFailed("Q differs from regeneration from pilot 4b indices")

        # Design and structural checks, before any search
        dz = design(Q)
        R["design"] = {str(j): v for j, v in dz.items()}
        (work / "design_indices.json").write_text(json.dumps(R["design"]))
        for j in (0, 1):
            if not dz[j]["A_subset_B"]:
                raise ControlsFailed(f"A_{j} not subset of B_{j}")
            bad = structural_ok(Q, dz[j]["A"], dz[j]["B"])
            R[f"structural_mismatches_{j}"] = bad
            if bad:
                raise ControlsFailed(f"context mismatch in B_{j} for {len(bad)} queries")
        if dz[0]["B_is_Q"] or dz[1]["B_is_Q"]:
            return finish("INCONCLUSIVE", "design: a halo union equals Q (no searches run)")

        new = read_fasta(INP / "uniprot_sprot_2026_03.fasta.gz")
        db = dmd.makedb(write_fasta(new, work / "full_new.faa"))
        R["dmnd_md5"] = md5(Path(str(db) + ".dmnd"))
        if R["dmnd_md5"] != EXPECT["dmnd"]:
            raise ControlsFailed("database md5")
        R.update(run(dmd, Q, db, work, dz))
    except ControlsFailed as e:
        return finish("CONTROLS_FAILED", str(e))
    return finish(*classify(R))


if __name__ == "__main__":
    sys.exit(main())
