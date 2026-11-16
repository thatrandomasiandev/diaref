#!/usr/bin/env python3
"""Pilot 1: does a halo of file-order neighbors make DIAMOND subset replay exact?

See PROTOCOL.md. Output: work/pilot1.json, labeled PILOT / not_a_result.
Usage: python3 -I halo_pilot1.py [--inputs inputs] [--work work]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import platform
import random
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

EXPECT = {
    "sprot_bytes": 93_801_562,
    "sprot_entries": 575_748,
    "sprot_letters": 209_017_843,
    "v1_query_md5": "3e5efa5cbd22b83c5533d5c0bec6f9e9",
    "v1_stock_rows": 31_377,
}
QUERY_SEED = 20261017
NULL_SEED = 20261201
MAIN_HALO = (16, 32)  # residues before / after; DIAMOND 2.2.5 FingerPrint::load window
SWEEP = [(0, 0), (8, 0), (16, 0), (0, 16), (0, 32), (16, 16), (16, 32), (48, 48)]
ARGV = ["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
        "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid",
        "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send",
        "evalue", "bitscore"]


# ---------------------------------------------------------------- I/O helpers
def read_fasta(path: Path) -> list[tuple[str, str, str]]:
    """(id, header-without->, sequence) in file order."""
    opener = gzip.open if path.suffix == ".gz" else open
    out, head, seq = [], None, []
    with opener(path, "rt") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if head is not None:
                    out.append((head.split()[0], head, "".join(seq)))
                head, seq = line[1:], []
            else:
                seq.append(line.strip())
    if head is not None:
        out.append((head.split()[0], head, "".join(seq)))
    return out


def write_fasta(records, path: Path) -> Path:
    with path.open("w") as fh:
        for _id, head, seq in records:
            fh.write(f">{head}\n{seq}\n")
    return path


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def body(path: Path) -> list[str]:
    return [l for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]


# ------------------------------------------------------------- DIAMOND calls
class Diamond:
    def __init__(self, binary: Path, work: Path):
        self.bin, self.work = binary, work

    def run(self, argv) -> float:
        t = time.monotonic()
        subprocess.run([str(self.bin), *argv], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return time.monotonic() - t

    def makedb(self, fasta: Path) -> Path:
        db = fasta.with_suffix("")
        if not Path(str(db) + ".dmnd").is_file():
            self.run(["makedb", "--in", str(fasta), "--db", str(db), "--threads", "8"])
        return db

    def search(self, db: Path, query: Path, out: Path, dbsize: int | None) -> float:
        extra = ["--dbsize", str(dbsize)] if dbsize else []
        return self.run(["blastp", "--db", str(db), "--query", str(query), "--out", str(out),
                         "--tmpdir", str(self.work), *ARGV, *extra])


# ------------------------------------------------------------------- halo
def halo(entries, keep: set[int], before: int, after: int) -> set[int]:
    """Indices of whole neighbor entries covering >= before/after residues (+1 separator each)."""
    n, out = len(entries), set()
    for i in keep:
        got, j = 0, i - 1
        while got < before and j >= 0:
            out.add(j); got += len(entries[j][2]) + 1; j -= 1
        got, j = 0, i + 1
        while got < after and j < n:
            out.add(j); got += len(entries[j][2]) + 1; j += 1
    return out - keep


def compare(stock: list[str], other: list[str]) -> dict:
    key = lambda l: tuple(l.split("\t")[:2])
    s, o = Counter(map(key, stock)), Counter(map(key, other))
    s_lines, o_lines = Counter(stock), Counter(other)
    return {
        "bodies_equal": stock == other,
        "stock_rows": len(stock), "other_rows": len(other),
        "missing_pairs": sum((s - o).values()), "extra_pairs": sum((o - s).values()),
        "lines_only_in_stock": sum((s_lines - o_lines).values()),
        "lines_only_in_other": sum((o_lines - s_lines).values()),
        "missing_examples": sorted((s - o).keys())[:20],
        "extra_examples": sorted((o - s).keys())[:20],
    }


def subset_arm(dmd, entries, keep_ids, extra_idx, name, work, query, stock, *, filt=True):
    idx = sorted(set(keep_ids) | set(extra_idx))
    fa = write_fasta([entries[i] for i in idx], work / f"{name}.faa")
    db = dmd.makedb(fa)
    out = work / f"{name}.m8"
    wall = dmd.search(db, query, out, EXPECT["sprot_letters"])
    rows = body(out)
    if filt:
        keep_names = {entries[i][0] for i in keep_ids}
        rows = [r for r in rows if r.split("\t")[1] in keep_names]
    res = compare(stock, rows)
    res.update({"entries": len(idx), "halo_or_pad_entries": len(set(extra_idx) - set(keep_ids)),
                "letters": sum(len(entries[i][2]) for i in idx), "wall_s": wall,
                "filtered_to_U": filt, "db_md5": md5(Path(str(db) + ".dmnd"))})
    return res


# ------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=Path(__file__).parent / "inputs")
    ap.add_argument("--work", type=Path, default=Path(__file__).parent / "work")
    a = ap.parse_args()
    inp, work = a.inputs.resolve(), a.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    dmd = Diamond(inp / "diamond", work)
    sprot = inp / "uniprot_sprot_2026_03.fasta.gz"
    result: dict = {"label": "PILOT", "not_a_result": True, "protocol": "PROTOCOL.md",
                    "started_utc": datetime.now(timezone.utc).isoformat(),
                    "host": platform.node(), "platform": platform.platform()}

    def stop(outcome, why):
        result.update({"outcome": outcome, "reason": why})
        (work / "pilot1.json").write_text(json.dumps(result, indent=2))
        print(outcome, why)
        return 1

    # Inputs
    ver = subprocess.run([str(dmd.bin), "version"], capture_output=True, text=True).stdout.strip()
    result["inputs"] = {"diamond_version": ver, "diamond_md5": md5(dmd.bin),
                        "sprot_md5": md5(sprot), "sprot_bytes": sprot.stat().st_size}
    if "2.2.5" not in ver:
        return stop("CONTROLS_FAILED", f"diamond version {ver}")
    if sprot.stat().st_size != EXPECT["sprot_bytes"]:
        return stop("CONTROLS_FAILED", "sprot bytes")
    entries = read_fasta(sprot)
    letters = sum(len(e[2]) for e in entries)
    if len(entries) != EXPECT["sprot_entries"] or letters != EXPECT["sprot_letters"]:
        return stop("CONTROLS_FAILED", f"sprot entries/letters {len(entries)}/{letters}")
    lens = [len(e[2]) for e in entries]
    result["short_entries"] = {f"lt_{t}": sum(l < t for l in lens) for t in (16, 32, 48)}

    # Queries
    genome = read_fasta(inp / "GCF_002853805.1_protein.faa.gz")
    pick = sorted(random.Random(QUERY_SEED).sample(range(len(genome)), 300))
    query = work / "q300.faa"
    with query.open("w") as fh:
        for i in pick:
            _id, head, seq = genome[i]
            fh.write(f">{head}\n{seq}\n")
    result["query"] = {"md5": md5(query), "matches_v1": md5(query) == EXPECT["v1_query_md5"],
                       "genome_records": len(genome)}

    # A, A2: stock
    full_fa = work / "full.faa"
    if not full_fa.is_file():
        write_fasta(entries, full_fa)
    full_db = dmd.makedb(full_fa)
    wa = dmd.search(full_db, query, work / "A.m8", None)
    dmd.search(full_db, query, work / "A2.m8", None)
    stock = body(work / "A.m8")
    result["A"] = {"rows": len(stock), "md5": md5(work / "A.m8"), "wall_s": wa,
                   "db_md5": md5(Path(str(full_db) + ".dmnd")),
                   "matches_v1_rows": len(stock) == EXPECT["v1_stock_rows"]}
    if stock != body(work / "A2.m8"):
        return stop("CONTROLS_FAILED", "A != A2")
    if len(stock) < 10_000:
        return stop("INCONCLUSIVE", "A < 10,000 rows")

    # U
    pos = {e[0]: i for i, e in enumerate(entries)}
    subj = {r.split("\t")[1] for r in stock}
    U = sorted(pos[s] for s in subj if s in pos)
    result["U"] = {"entries": len(U), "unmatched_subjects": len(subj - set(pos))}

    # B, C, C0
    result["B"] = subset_arm(dmd, entries, U, [], "B", work, query, stock)
    H = halo(entries, set(U), *MAIN_HALO)
    result["C"] = subset_arm(dmd, entries, U, H, "C", work, query, stock)
    result["C0"] = subset_arm(dmd, entries, U, H, "C", work, query, stock, filt=False)

    # N: same number of random non-adjacent entries
    adjacent = set(U) | {i + d for i in U for d in (-1, 1)}
    pool = [i for i in range(len(entries)) if i not in adjacent]
    N = random.Random(NULL_SEED).sample(pool, len(H))
    result["N"] = subset_arm(dmd, entries, U, N, "N", work, query, stock)

    # R sweep
    result["R"] = {}
    for b, af in SWEEP:
        Hs = halo(entries, set(U), b, af)
        result["R"][f"{b}_{af}"] = subset_arm(dmd, entries, U, Hs, f"R_{b}_{af}", work, query, stock)

    # BC: existing flag versus default output
    bc_out = work / "BC.m8"
    t = time.monotonic()
    dmd.run(["blastp", "--db", str(full_db), "--query", str(query), "--out", str(bc_out),
             "--tmpdir", str(work), *ARGV, "--hamming-dist-boundary-check"])
    result["BC"] = compare(stock, body(bc_out)) | {"wall_s": time.monotonic() - t}

    # Outcome
    blind = result["B"]["missing_pairs"] == 0 and result["B"]["bodies_equal"]
    if blind:
        outcome = "INCONCLUSIVE"; why = "B lost no rows (blind)"
    elif result["N"]["bodies_equal"]:
        outcome = "INCONCLUSIVE"; why = "random pad N also exact (not attributable to adjacency)"
    elif result["C"]["bodies_equal"]:
        outcome = "PASS"; why = "halo replay body == stock"
    else:
        outcome = "KILL"; why = "halo replay differs from stock"
    result.update({"outcome": outcome, "reason": why,
                   "finished_utc": datetime.now(timezone.utc).isoformat()})
    (work / "pilot1.json").write_text(json.dumps(result, indent=2, default=list))
    print(outcome, why)
    return 0


if __name__ == "__main__":
    sys.exit(main())
