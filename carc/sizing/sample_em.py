#!/usr/bin/env python3
"""Write E^(m) with the Q4 sample rule. Does not edit the Q4 driver.

Rule (S3_DESIGN.md; driver.py SAMPLE_RULE): SHA-256 of the UTF-8 first header
token, as a big-endian integer, modulo m equals 0. Stream order. Bytes copied.
exploratory. s3=false. speed_claim=false.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

SAMPLE_RULE = (
    "q4-sample/1: SHA-256(UTF-8 first header token) as big-endian integer "
    "mod m == 0; stream order; bytes copied"
)


def in_sample(accession: str, m: int) -> bool:
    if m < 1:
        raise ValueError(f"modulus {m}")
    digest = hashlib.sha256(accession.encode("utf-8")).digest()
    return int.from_bytes(digest, "big") % m == 0


def stream_sample(source: Path, m: int, sink) -> dict:
    n_in = n_out = letters = 0
    keep = False
    sha, md5 = hashlib.sha256(), hashlib.md5()
    opener = gzip.open if str(source).endswith(".gz") else open
    with opener(source, "rt", encoding="utf-8", newline="") as src:
        for line in src:
            if line.startswith(">"):
                n_in += 1
                parts = line[1:].split(None, 1)
                if not parts:
                    raise SystemExit(f"empty accession at record {n_in}")
                keep = in_sample(parts[0], m)
                n_out += int(keep)
            elif keep:
                letters += len(line.rstrip("\n"))
            if keep:
                raw = line.encode("utf-8")
                sha.update(raw)
                md5.update(raw)
                sink.write(line)
            if n_in and n_in % 5_000_000 == 0 and line.startswith(">"):
                print(f"sample_progress {source.name} n_in={n_in} n_out={n_out}", flush=True)
    return {
        "rule": SAMPLE_RULE,
        "m": m,
        "n_in": n_in,
        "n": n_out,
        "L": letters,
        "sha256": sha.hexdigest(),
        "md5": md5.hexdigest(),
    }


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--m", type=int, required=True)
    p.add_argument("--dest", type=Path, required=True)
    args = p.parse_args(argv)
    if args.dest.exists():
        raise SystemExit(f"refusing to reuse {args.dest}")
    args.dest.parent.mkdir(parents=True, exist_ok=True)
    with args.dest.open("w", encoding="utf-8", newline="") as sink:
        stats = stream_sample(args.source, args.m, sink)
    file_sha = hashlib.sha256(args.dest.read_bytes()).hexdigest()
    if file_sha != stats["sha256"]:
        raise SystemExit("sample digest mismatch")
    args.dest.with_suffix(args.dest.suffix + ".sample.json").write_text(
        json.dumps(stats, indent=2) + "\n"
    )
    print(json.dumps(stats), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
