#!/usr/bin/env python3
"""List the inner 2026_03 UniRef50 tar stream.

Input is the bytes of the inner ``uniref50.tar`` on stdin.  The script writes a
TSV with exactly these columns:

    name    size    type

It does not extract payload bytes and it does not require any FASTA member name.
"""
from __future__ import annotations

import argparse
import os
import sys
import tarfile
from pathlib import Path

SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"


def is_shared(path: Path | str) -> bool:
    got = os.path.realpath(path)
    shared = os.path.realpath(SHARED_CHECKOUT) if os.path.isdir(SHARED_CHECKOUT) else SHARED_CHECKOUT
    return got == shared or got == SHARED_CHECKOUT or got.startswith(shared.rstrip("/") + "/")


def member_type(member: tarfile.TarInfo) -> str:
    if member.isfile():
        return "file"
    if member.isdir():
        return "dir"
    return "other"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    sizing = os.environ.get("HALO_SIZING")
    if not sizing:
        print("HALO_SIZING is unset", file=sys.stderr)
        return 2
    if is_shared(root) or is_shared(sizing) or is_shared(Path(__file__).resolve()):
        print("refusing the shared checkout", file=sys.stderr)
        return 2

    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(args.out.suffix + ".partial")
    try:
        with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as archive, tmp.open("w", encoding="utf-8") as out:
            out.write("name\tsize\ttype\n")
            for member in archive:
                out.write(f"{member.name}\t{member.size}\t{member_type(member)}\n")
    except tarfile.TarError as exc:
        tmp.unlink(missing_ok=True)
        print(f"tar error while reading inner uniref50.tar: {exc}", file=sys.stderr)
        return 2
    os.replace(tmp, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
