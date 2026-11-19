#!/usr/bin/env python3
"""Build the S0 query-axis file. Run later on CARC, not in this workspace.

``python3 -I carc/ablation/construct_tq.py OUTPUT``

Reads the W1 query, checks its md5 and record count, and writes
``q1, z1, ..., q1000, z1000``. One ``random.Random(20261119)`` shuffles each
sequence once. A permutation equal to the source sequence is kept.
``contract.check_records(..., hashes=False)`` runs before any write.
Stdout is the two digest lines the protocol's PENDING placeholders take.
"""
from __future__ import annotations

import gzip
import hashlib
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))
import contract  # noqa: E402

W1_PATH = Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa")
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
N_QUERY = 1000
SEED = 20261119


class Refuse(Exception):
    pass


def parse_fasta(path: Path, raw: bytes) -> list[tuple[str, str, str]]:
    """Same rules as ``engineering/fast_update.py`` ``read_fasta_fast``.

    Gzip only when the suffix is ``.gz``. Strict UTF-8. Records split on a newline
    followed by ``>``. The identifier is ``header.split()[0]``. Newlines are
    removed from the sequence.
    """
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode("utf-8")
    records = []
    for chunk in text.split("\n>"):
        if not chunk:
            continue
        if chunk[0] == ">":
            chunk = chunk[1:]
        header, _, rest = chunk.partition("\n")
        records.append((header.split()[0], header, rest.replace("\n", "")))
    return records


def build() -> bytes:
    if not W1_PATH.is_file():
        raise Refuse(f"missing {W1_PATH}")
    raw = W1_PATH.read_bytes()
    got = hashlib.md5(raw).hexdigest()
    if got != W1_MD5:
        raise Refuse(f"{W1_PATH} md5 {got}")
    try:
        records = parse_fasta(W1_PATH, raw)
    except UnicodeError as exc:
        raise Refuse(f"{W1_PATH} is not strict UTF-8: {exc}") from exc
    if len(records) != N_QUERY:
        raise Refuse(f"{W1_PATH} has {len(records)} records")
    # One generator. Do not reseed. Do not redraw an identity permutation.
    generator = random.Random(SEED)
    built: list[tuple[str, str, str]] = []
    for index, (ident, header, sequence) in enumerate(records, start=1):
        chars = list(sequence)
        generator.shuffle(chars)
        decoy = f"tqz{index:04d}"
        built.append((ident, header, sequence))
        built.append((decoy, decoy, "".join(chars)))
    if len(built) != 2 * N_QUERY:
        raise Refuse(f"built {len(built)} records")
    contract.check_records(built, "TQ", hashes=False)
    return "".join(f">{header}\n{sequence}\n" for _ident, header, sequence in built).encode("utf-8")


def publish(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".partial")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    except Exception:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: construct_tq.py OUTPUT", file=sys.stderr)
        return 1
    output = Path(sys.argv[1])
    try:
        if output.resolve() == W1_PATH.resolve():
            raise Refuse("OUTPUT is the W1 file")
        data = build()
        publish(output, data)
    except Refuse as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except contract.ContractError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print("TQ_MD5 = " + hashlib.md5(data).hexdigest())
    print("TQ_SHA256 = " + hashlib.sha256(data).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
