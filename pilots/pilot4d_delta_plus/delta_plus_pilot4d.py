#!/usr/bin/env python3
"""Pilot 4d: is Δ⁺ discovery needed when neighbors change? Deletion-only update. See PROTOCOL.md.

Usage (from project root): python3 -I pilots/pilot4d_delta_plus/delta_plus_pilot4d.py
Output: <work>/pilot4d.json (PILOT / not_a_result).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import platform
import sys
import time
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


P4C = _load("p4c", PILOTS / "pilot4c_query_axis" / "query_axis_pilot4c.py")
P4 = _load("p4", PILOTS / "pilot4_cross_release" / "cross_release_pilot4.py")
ControlsFailed, ARGV = P4C.ControlsFailed, P4C.ARGV
diff, contexts = P4.diff, P4.contexts

INP = PILOTS / "pilot1_halo" / "inputs"
Q_PATH = PILOTS / "pilot4b_two_axis" / "work" / "q1000.faa"
Q_INDICES = PILOTS / "pilot4b_two_axis" / "results" / "query_indices.json"
EXPECT = dict(P4C.EXPECT, entries=575_748, letters=209_017_843)
BEFORE, AFTER, PERIOD, DROP = 16, 32, 8, 7
DEPS = [Path(__file__).resolve(), HERE / "PROTOCOL.md", PILOTS / "pilot1_halo" / "halo_pilot1.py",
        PILOTS / "pilot4c_query_axis" / "query_axis_pilot4c.py",
        PILOTS / "pilot4_cross_release" / "cross_release_pilot4.py"]


class Diamond(P4C.Diamond):
    def search_pinned(self, db, query, out, dbsize):
        wall = self._run(["blastp", "--db", str(db), "--query", str(query), "--out", str(out),
                          "--tmpdir", str(self.work), *ARGV, "--dbsize", str(dbsize)])
        return out.read_bytes(), wall


# ------------------------------------------------------------- pure functions (tested)
def deletion_update(E0):
    keep = [i for i in range(len(E0)) if i % PERIOD != DROP]
    return keep, [E0[i] for i in keep]


def pairs(raw: bytes) -> set[tuple[str, str]]:
    out = set()
    for l in raw.splitlines():
        if l.strip():
            f = l.split(b"\t")
            out.add((f[0].decode(), f[1].decode()))
    return out


def selection(K, T, E1_names, N_names, F):
    """Return C_delta, C_plus, M_delta, M_plus."""
    C_d = {(q, e) for (q, e) in K if e in E1_names}
    C_p = {(q, e) for (q, e) in K if e in E1_names and e not in N_names} | set(F)
    return C_d, C_p, T - C_d, T - C_p


def classify(M_d, M_p) -> tuple[str, str]:
    if M_p:
        return "KILL", f"Δ⁺ selection omits {len(M_p)} required pairs"
    if not M_d:
        return "INCONCLUSIVE", "Δ-only selection also complete: neighbor change not exercised"
    return "PASS", f"Δ-only omits {len(M_d)} required pairs; Δ⁺ omits none"


# ------------------------------------------------------------------------------ main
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
        (work / "pilot4d.json").write_text(json.dumps(R, indent=2))
        print(outcome, why)
        return 0 if outcome != "CONTROLS_FAILED" else 1

    try:
        dmd = Diamond(INP / "diamond", work)
        src = INP / "uniprot_sprot_2026_03.fasta.gz"
        checks = {"diamond": md5(dmd.bin), "new": md5(src), "q": md5(Q_PATH)}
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
        if md5(write_fasta([genome[i] for i in json.loads(Q_INDICES.read_text())], work / "q_regen.faa")) != EXPECT["q"]:
            raise ControlsFailed("Q differs from regeneration from pilot 4b indices")

        # Construction (no search)
        E0 = read_fasta(src)
        if len(E0) != EXPECT["entries"] or sum(len(e[2]) for e in E0) != EXPECT["letters"]:
            raise ControlsFailed("E0 entries/letters")
        if len({e[0] for e in E0}) != len(E0):
            raise ControlsFailed("duplicate ids in E0")
        keep, E1 = deletion_update(E0)
        deleted = [i for i in range(len(E0)) if i % PERIOD == DROP]
        d = diff(E0, E1, BEFORE, AFTER)
        if d["delta"]:
            raise ControlsFailed(f"Δ not empty ({len(d['delta'])})")
        if len(d["removed"]) != len(deleted):
            raise ControlsFailed("removed count mismatch")
        N = d["nchanged"]
        E1_letters = sum(len(e[2]) for e in E1)
        R["construction"] = {"E0_entries": len(E0), "E1_entries": len(E1), "deleted": len(deleted),
                             "E1_letters": E1_letters, "delta": 0, "N": len(N), "N_frac": len(N) / len(E1),
                             "retained_ids_sha256": hashlib.sha256("\n".join(e[0] for e in E1).encode()).hexdigest(),
                             "nchanged_cause": d["cause"]}
        (work / "deleted_indices.json").write_text(json.dumps(deleted))
        (work / "N_indices_in_E1.json").write_text(json.dumps(sorted(N)))

        # Databases and stock oracle (complete Q every time)
        db0 = dmd.makedb(write_fasta(E0, work / "E0.faa"))
        R["E0_dmnd_md5"] = md5(Path(str(db0) + ".dmnd"))
        if R["E0_dmnd_md5"] != EXPECT["dmnd"]:
            raise ControlsFailed("E0 database md5")
        db1 = dmd.makedb(write_fasta(E1, work / "E1.faa"))
        R["E1_fasta_md5"] = md5(work / "E1.faa"); R["E1_dmnd_md5"] = md5(Path(str(db1) + ".dmnd"))
        S0, w0 = dmd.search(db0, Q_PATH, work / "S0.m8"); S0b, _ = dmd.search(db0, Q_PATH, work / "S0b.m8")
        S1, w1 = dmd.search(db1, Q_PATH, work / "S1.m8"); S1b, _ = dmd.search(db1, Q_PATH, work / "S1b.m8")
        if S0 != S0b or S1 != S1b:
            raise ControlsFailed("stock nondeterminism")
        K, T = pairs(S0), pairs(S1)
        G = T - K
        R["oracle"] = {"S0_rows": len(S0.splitlines()), "S1_rows": len(S1.splitlines()),
                       "S0_md5": hashlib.md5(S0).hexdigest(), "S1_md5": hashlib.md5(S1).hexdigest(),
                       "K": len(K), "T": len(T), "G": len(G), "lost_pairs_K_not_T": len(K - T),
                       "S0_wall_s": w0, "S1_wall_s": w1}

        # Δ⁺ discovery (Δ-only discovery is empty and skipped)
        D_idx = sorted(set(N) | halo(E1, set(N), BEFORE, AFTER))
        dfa = write_fasta([E1[i] for i in D_idx], work / "D.faa")
        t0 = time.monotonic(); dbD = dmd.makedb(dfa); t_mk = time.monotonic() - t0
        Draw, wD = dmd.search_pinned(dbD, Q_PATH, work / "D.m8", E1_letters)
        N_names = {E1[i][0] for i in N}
        F = {pq for pq in pairs(Draw) if pq[1] in N_names}
        E1_names = {e[0] for e in E1}
        C_d, C_p, M_d, M_p = selection(K, T, E1_names, N_names, F)
        R["selection"] = {"C_delta": len(C_d), "C_plus": len(C_p), "F": len(F), "F_not_in_T": len(F - T),
                          "M_delta": len(M_d), "M_plus": len(M_p),
                          "D_entries": len(D_idx), "D_letters": sum(len(E1[i][2]) for i in D_idx),
                          "discovery_makedb_s": t_mk, "discovery_search_s": wD,
                          "delta_only_discovery": "skipped (Δ = ∅)"}

        # Diagnostics for G, M_delta, M_plus
        pos0 = {e[0]: i for i, e in enumerate(E0)}
        pos1 = {e[0]: i for i, e in enumerate(E1)}
        c0, c1 = contexts(E0, BEFORE, AFTER), contexts(E1, BEFORE, AFTER)
        rows1 = {}
        for l in S1.decode().splitlines():
            f = l.split("\t")
            rows1.setdefault((f[0], f[1]), f)

        def info(pq):
            q, s = pq
            f = rows1.get(pq)
            slen = len(E1[pos1[s]][2])
            out = {"qseqid": q, "sseqid": s, "subject_in_N": s in N_names,
                   "E0_index": pos0[s], "E1_index": pos1[s], "slen": slen,
                   "old_context": list(c0[pos0[s]]), "new_context": list(c1[pos1[s]])}
            if f:
                ss, se = int(f[8]), int(f[9])
                out.update({"qstart": int(f[6]), "qend": int(f[7]), "sstart": ss, "send": se,
                            "touches_subject_first_16": min(ss, se) <= 16,
                            "touches_subject_last_32": max(ss, se) > slen - 32})
            return out

        R["G_pairs"] = [info(pq) for pq in sorted(G)]
        R["M_delta_pairs"] = [info(pq) for pq in sorted(M_d)]
        R["M_plus_pairs"] = [info(pq) for pq in sorted(M_p)]
        R["G_subject_in_N"] = sum(x["subject_in_N"] for x in R["G_pairs"])
    except ControlsFailed as e:
        return finish("CONTROLS_FAILED", str(e))
    return finish(*classify(M_d, M_p))


if __name__ == "__main__":
    sys.exit(main())
