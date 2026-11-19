#!/usr/bin/env python3
"""Regenerate the pilot-1 query file from commit 8356043.

The job checks out that commit and passes the clone directory as argv[1].
This script imports read_fasta from that tree. It does not search and it
does not call DIAMOND.
"""
from __future__ import annotations

import hashlib
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REQUIRED_COMMIT = "8356043ed725064f32e62aefa2cc8d3f6995d218"
QUERY_SEED = 20261017
N_QUERIES = 300

GENOME = Path("/scratch1/jjt_373/halo-carc/inputs/GCF_002853805.1_protein.faa.gz")
REQUIRED_GENOME_MD5 = "b170d133266427c46d87d99284e1fda3"

OUT = Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa")
REQUIRED_MD5 = "a703200e3967517b57f8f7469bb1bd8c"
REQUIRED_SHA256 = "93b09356b1cf4df692c028c4cd979657631bd107078e7726054828d0b41661f8"
REQUIRED_BYTES = 114470


def file_md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def head_commit(clone: str) -> tuple[int, str, str]:
    proc = subprocess.run(
        ["git", "-C", clone, "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(
            "usage: regen_te.py <clone-of-8356043ed725064f32e62aefa2cc8d3f6995d218>",
            file=sys.stderr,
        )
        return 1

    clone = argv[1]
    code, observed_commit, err = head_commit(clone)
    if code != 0 or observed_commit != REQUIRED_COMMIT:
        print(f"commit: observed {observed_commit!r} required {REQUIRED_COMMIT}")
        if err:
            print(err)
        return 1

    if os.path.lexists(OUT):
        print(f"output exists: {OUT}")
        return 1
    if not OUT.parent.is_dir():
        print(f"output directory missing: {OUT.parent}")
        return 1

    pkg = Path(clone) / "pilots" / "pilot1_halo"
    sys.path.insert(0, str(pkg))
    from halo_pilot1 import read_fasta

    if not GENOME.exists():
        print(f"genome missing: {GENOME}")
        return 1
    if not GENOME.is_file():
        print(f"genome not a file: {GENOME}")
        return 1
    try:
        observed_genome_md5 = file_md5(GENOME)
    except OSError as exc:
        print(f"genome unreadable: {GENOME}: {exc}")
        return 1
    if observed_genome_md5 != REQUIRED_GENOME_MD5:
        print(
            "genome md5 mismatch: "
            f"observed {observed_genome_md5} required {REQUIRED_GENOME_MD5}"
        )
        return 1

    genome = read_fasta(GENOME)
    pick = sorted(random.Random(QUERY_SEED).sample(range(len(genome)), N_QUERIES))

    if os.path.lexists(OUT):
        print(f"output exists: {OUT}")
        return 1

    try:
        fd, tmp_name = tempfile.mkstemp(prefix=".s0_te_q300_20261119.", dir=OUT.parent)
    except OSError as exc:
        print(f"write failed: {exc}")
        return 1
    tmp = Path(tmp_name)
    replaced = False
    try:
        with os.fdopen(fd, "w") as fh:
            for i in pick:
                _id, head, seq = genome[i]
                fh.write(f">{head}\n{seq}\n")
        if os.path.lexists(OUT):
            print(f"output exists: {OUT}")
            return 1
        os.replace(tmp, OUT)
        replaced = True
    except OSError as exc:
        print(f"write failed: {exc}")
        return 1
    finally:
        if not replaced and tmp.exists():
            tmp.unlink()

    os.chmod(OUT, 0o444)
    observed_md5 = file_md5(OUT)
    observed_sha256 = file_sha256(OUT)
    observed_bytes = OUT.stat().st_size
    print(f"observed_md5 = {observed_md5}")
    print(f"observed_sha256 = {observed_sha256}")
    print(f"observed_bytes = {observed_bytes}")
    print("python = " + sys.version.replace("\n", "\\n"))
    print(f"genome_records = {len(genome)}")

    failed = []
    if observed_md5 != REQUIRED_MD5:
        failed.append("md5")
    if observed_sha256 != REQUIRED_SHA256:
        failed.append("sha256")
    if observed_bytes != REQUIRED_BYTES:
        failed.append("bytes")
    if failed:
        print("pins = mismatch " + " ".join(failed))
        return 1
    print("pins = match")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
