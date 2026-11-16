#!/usr/bin/env python3
"""Pilot 4c: isolate query-side coupling (full reference in every arm). See PROTOCOL.md.

Usage (from project root): python3 -I pilots/pilot4c_query_axis/query_axis_pilot4c.py [--work DIR]
Output: <work>/pilot4c.json (PILOT / not_a_result).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PILOTS = HERE.parent
sys.path.insert(0, str(PILOTS / "pilot1_halo"))
from halo_pilot1 import halo, md5, read_fasta, write_fasta  # noqa: E402

INP = PILOTS / "pilot1_halo" / "inputs"
Q_PATH = PILOTS / "pilot4b_two_axis" / "work" / "q1000.faa"
Q_INDICES = PILOTS / "pilot4b_two_axis" / "results" / "query_indices.json"
EXPECT = {"diamond": "f2671a9f9a3ab3e42c8e65bea223212b", "new": "bc9d398533e6df582b563c6c03093bd0",
          "dmnd": "efb59b8bd46494c4c1edf504b6a3bfc5", "q": "73885735a402007a416ddcc7ef8b694a",
          "genome": "b170d133266427c46d87d99284e1fda3", "n_q": 1000}
ARGV = ["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
        "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid",
        "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send",
        "evalue", "bitscore"]
BEFORE, AFTER = 16, 32


class ControlsFailed(Exception):
    pass


# ----------------------------------------------------------- pure functions (tested)
def partitions(n: int) -> tuple[list[int], list[int]]:
    return [i for i in range(n) if i % 2 == 0], [i for i in range(n) if i % 2 == 1]


def lines(raw: bytes) -> list[bytes]:
    """Split an output body into lines, keeping each line's terminator."""
    return raw.splitlines(keepends=True)


def project(raw: bytes, names: set[str]) -> bytes:
    """pi_A: keep lines whose qseqid is in names; order and bytes preserved."""
    keep = {n.encode() for n in names}
    return b"".join(l for l in lines(raw) if l.split(b"\t", 1)[0] in keep)


def compare(expected: bytes, observed: bytes) -> dict:
    e, o = lines(expected), lines(observed)
    ce, co = Counter(e), Counter(o)
    missing, extra = ce - co, co - ce
    equal = expected == observed
    return {"equal": equal,
            "expected_rows": len(e), "observed_rows": len(o),
            "missing_lines": sum(missing.values()), "extra_lines": sum(extra.values()),
            "order_only_difference": (not equal) and not missing and not extra,
            "missing": [l.decode() for l in missing.elements()][:200],
            "extra": [l.decode() for l in extra.elements()][:200]}


def classify(r: dict) -> tuple[str, str]:
    if not (r["H_0"]["equal"] and r["H_1"]["equal"]):
        return "KILL", "a query-halo arm differs from its expected projection"
    if r["N_0"]["equal"] and r["N_1"]["equal"]:
        return "INCONCLUSIVE", "both no-halo arms exact: query coupling not exposed"
    return "PASS", "both halo arms exact; at least one no-halo arm differs"


# ---------------------------------------------------------------- DIAMOND wrapper
class Diamond:
    def __init__(self, binary: Path, work: Path):
        self.bin, self.work = binary, work

    def _run(self, argv) -> float:
        t = time.monotonic()
        p = subprocess.run([str(self.bin), *argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if p.returncode != 0:
            raise ControlsFailed(f"diamond exited {p.returncode}: {p.stderr.decode()[-500:]}")
        return time.monotonic() - t

    def makedb(self, fasta: Path) -> Path:
        db = fasta.with_suffix("")
        self._run(["makedb", "--in", str(fasta), "--db", str(db), "--threads", "8"])
        return db

    def search(self, db: Path, query: Path, out: Path) -> tuple[bytes, float]:
        wall = self._run(["blastp", "--db", str(db), "--query", str(query), "--out", str(out),
                          "--tmpdir", str(self.work), *ARGV])
        return out.read_bytes(), wall


# --------------------------------------------------------------------------- main
def run(dmd, Q, db, work: Path) -> dict:
    names = [r[0] for r in Q]
    n = len(Q)
    R: dict = {}

    def arm(tag: str, idx: list[int]) -> tuple[bytes, dict]:
        qf = write_fasta([Q[i] for i in idx], work / f"{tag}.faa")
        raw, wall = dmd.search(db, qf, work / f"{tag}.m8")
        meta = {"query_indices": idx, "n_queries": len(idx), "output_md5": hashlib.md5(raw).hexdigest(),
                "rows": len(lines(raw)), "wall_s": wall}
        return raw, meta

    S, R["S"] = arm("S", list(range(n)))
    S2, R["S2"] = arm("S2", list(range(n)))
    if S != S2:
        raise ControlsFailed("S != S'")

    for j, A in enumerate(partitions(n)):
        Aset = set(A)
        A_names = {names[i] for i in A}
        T = project(S, A_names)
        Nraw, R[f"N_{j}_search"] = arm(f"N_{j}", A)
        hal = sorted(halo(Q, Aset, BEFORE, AFTER))
        union = sorted(Aset | set(hal))
        Hraw, R[f"H_{j}_search"] = arm(f"H_{j}", union)
        Hproj = project(Hraw, A_names)
        R[f"H_{j}_search"]["halo_indices"] = hal
        R[f"rho_{j}"] = len(union) / len(A)
        R[f"halo_union_is_Q_{j}"] = union == list(range(n))
        R[f"T_{j}"] = {"rows": len(lines(T)), "md5": hashlib.md5(T).hexdigest()}
        R[f"N_{j}"] = compare(T, Nraw)
        R[f"H_{j}"] = compare(T, Hproj)
        # Boundary diagnostics for N_j differences
        pos = {nm: i for i, nm in enumerate(names)}
        qlen = {r[0]: len(r[2]) for r in Q}
        diag = []
        for kind in ("missing", "extra"):
            for l in R[f"N_{j}"][kind]:
                f = l.rstrip("\n").split("\t")
                i = pos[f[0]]
                diag.append({"kind": kind, "qseqid": f[0], "sseqid": f[1], "q_index": i,
                             "neighbors_in_Q": [k for k in (i - 1, i + 1) if 0 <= k < n],
                             "qstart": int(f[6]), "qend": int(f[7]), "qlen": qlen[f[0]],
                             "touches_first_16": int(f[6]) <= 16,
                             "touches_last_32": int(f[7]) > qlen[f[0]] - 32})
        R[f"N_{j}_diagnostics"] = diag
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
               "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in (Path(__file__).resolve(), HERE / "PROTOCOL.md",
                                           PILOTS / "pilot1_halo" / "halo_pilot1.py")}}

    def finish(outcome, why):
        R.update({"outcome": outcome, "reason": why, "finished_utc": datetime.now(timezone.utc).isoformat()})
        (work / "pilot4c.json").write_text(json.dumps(R, indent=2))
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
        # Q must equal the file regenerated from pilot 4b's stored indices
        gpath = INP / "GCF_002853805.1_protein.faa.gz"
        if md5(gpath) != EXPECT["genome"]:
            raise ControlsFailed("genome md5")
        genome = read_fasta(gpath)
        regen = write_fasta([genome[i] for i in json.loads(Q_INDICES.read_text())], work / "q_regen.faa")
        if md5(regen) != EXPECT["q"]:
            raise ControlsFailed("Q differs from regeneration from pilot 4b indices")
        new = read_fasta(INP / "uniprot_sprot_2026_03.fasta.gz")
        db = dmd.makedb(write_fasta(new, work / "full_new.faa"))
        R["dmnd_md5"] = md5(Path(str(db) + ".dmnd"))
        if R["dmnd_md5"] != EXPECT["dmnd"]:
            raise ControlsFailed("database md5")
        R.update(run(dmd, Q, db, work))
    except ControlsFailed as e:
        return finish("CONTROLS_FAILED", str(e))
    return finish(*classify(R))


if __name__ == "__main__":
    sys.exit(main())
