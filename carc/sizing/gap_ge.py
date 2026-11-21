#!/usr/bin/env python3
"""Count UniRef50 records whose (16, 32) halo coverage is below rho_E.

G_E matches carc/gap/test/driver.py: halo walk at 16 before and 32 after,
seed excluded, weight len+1, in the gap when either side is strictly below
rho_E = (48, 36). Counts only. Does not align.
"""
from __future__ import annotations

import gzip
import os
import sys
from pathlib import Path

CURRENT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
)
SHARED = "/scratch1/jjt_373/halo-carc/checkout"


def refuse() -> None:
    root = Path(__file__).resolve().parents[2]
    sizing = os.environ.get("HALO_SIZING", "")
    for path in (root, Path(sizing) if sizing else root):
        got = os.path.realpath(path)
        shared = os.path.realpath(SHARED) if os.path.isdir(SHARED) else SHARED
        if got == shared or got.startswith(shared.rstrip("/") + "/"):
            print("refusing the shared checkout", file=sys.stderr)
            raise SystemExit(2)


def walk(lengths: list[int], index: int, radius: int, step: int) -> int:
    got = 0
    j = index + step
    n = len(lengths)
    while got < radius and 0 <= j < n:
        got += lengths[j] + 1
        j += step
    return got


def main() -> int:
    refuse()
    if len(sys.argv) != 2:
        print("usage: gap_ge.py OUT", file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    lengths: list[int] = []
    with gzip.open(CURRENT, "rt", encoding="utf-8", newline="") as handle:
        length = 0
        seen = False
        for line in handle:
            if line.startswith(">"):
                if seen:
                    lengths.append(length)
                seen = True
                length = 0
            else:
                length += len(line.rstrip("\n"))
        if seen:
            lengths.append(length)
    n = len(lengths)
    ge = 0
    short_both: list[int] = []
    for i in range(n):
        before = walk(lengths, i, 16, -1)
        after = walk(lengths, i, 32, 1)
        before_rho = walk(lengths, i, 48, -1)
        after_rho = walk(lengths, i, 36, 1)
        if before < 48 or after < 36:
            ge += 1
        short_halo = before < 16 or after < 32
        short_rho = before_rho < 48 or after_rho < 36
        if short_halo and short_rho:
            short_both.append(i)
    wanted = set(short_both)
    idents: dict[int, str] = {}
    if wanted:
        with gzip.open(CURRENT, "rt", encoding="utf-8", newline="") as handle:
            index = -1
            for line in handle:
                if line.startswith(">"):
                    index += 1
                    if index in wanted:
                        token = line[1:].split()
                        idents[index] = token[0] if token else ""
                    if len(idents) == len(wanted):
                        break
    lines = [
        "label: exploratory",
        "task: G_E",
        "registered: false",
        "s3: false",
        "alignment: none",
        "definition: (16,32) halo coverage strictly below rho_E=(48,36) on either side",
        "equal_coverage_is_outside_G_E: true",
        f"records_counted: {n}",
        f"G_E: {ge}",
        f"short_at_both_radii: {len(short_both)}",
        f"G_E_excluding_short_both: {ge - len(short_both)}",
    ]
    for index in short_both:
        lines.append(
            "short_record: "
            f"index={index} id={idents.get(index, '')} length={lengths[index]} "
            f"cov16={walk(lengths, index, 16, -1)} cov32={walk(lengths, index, 32, 1)} "
            f"cov48={walk(lengths, index, 48, -1)} cov36={walk(lengths, index, 36, 1)}"
        )
    (out / "G_E.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"G_E={ge} short_both={len(short_both)} n={n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
