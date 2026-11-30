#!/usr/bin/env python3
"""Exploratory Q2 arm comparison. Not a registered result.

Each arm is theta_def, or theta_def plus one flag, or theta_nr.
theta_def is halo.contract.THETA (already -k 0). theta_nr is THETA_NR.
Single-block (-b 2.0) is run twice; multi-block (-b 0.1) once.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

# Pinned in halo/contract.py. theta_def has no --algo and no --no-ranking.
THETA_DEF = [
    "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
]
THETA_NR = THETA_DEF + ["--no-ranking"]

ARMS = {
    "a0": THETA_DEF,
    "a1": THETA_DEF,  # unlimited targets: -k 0 is already in theta_def
    "a2": THETA_DEF + ["--no-ranking"],
    "a3": THETA_DEF + ["--algo", "0"],
    "a4": THETA_NR,
}


def lines_of(path: Path) -> list[str]:
    text = path.read_text()
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def distance(left: Path, right: Path) -> int:
    a, b = Counter(lines_of(left)), Counter(lines_of(right))
    return sum((a - b).values()) + sum((b - a).values())


def with_block(argv: list[str], block: str) -> list[str]:
    out = list(argv)
    slot = out.index("-b")
    out[slot + 1] = block
    return out


def slice_query(src: Path, dest: Path, limit: int) -> None:
    kept = 0
    with src.open() as inp, dest.open("w") as out:
        writing = False
        for line in inp:
            if line.startswith(">"):
                if kept >= limit:
                    break
                kept += 1
                writing = True
            if writing:
                out.write(line)


def run_blastp(binary: Path, db: Path, query: Path, argv: list[str], out: Path, tmp: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    cmd = [str(binary), "blastp", "--db", str(db), "--query", str(query), "--out", str(out), "--tmpdir", str(tmp), *argv]
    proc = subprocess.run(cmd, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    (out.parent / "blastp.log").write_text(proc.stderr)
    if proc.returncode != 0:
        raise SystemExit(f"diamond exit {proc.returncode}: {proc.stderr[-400:]}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", required=True, choices=sorted(ARMS))
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--query", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    work = args.out
    work.mkdir(parents=True, exist_ok=True)
    query = args.query
    if args.limit:
        query = work / "query_slice.faa"
        slice_query(args.query, query, args.limit)
    argv = ARMS[args.arm]
    for name, block in (("S", "2.0"), ("Sp", "2.0"), ("M", "0.1")):
        run_blastp(args.binary, args.db, query, with_block(argv, block), work / name / "hits.m8", work / name / "tmp")
    result = {
        "label": "exploratory; no prediction registered",
        "arm": args.arm,
        "argv": argv,
        "identical_to_a0": argv == THETA_DEF,
        "identical_to_a2": argv == THETA_DEF + ["--no-ranking"],
        "limit": args.limit,
        "d_rep": distance(work / "S" / "hits.m8", work / "Sp" / "hits.m8"),
        "d_blk": distance(work / "S" / "hits.m8", work / "M" / "hits.m8"),
        "job": os.environ.get("SLURM_JOB_ID"),
    }
    (work / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"arm": result["arm"], "d_rep": result["d_rep"], "d_blk": result["d_blk"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
