#!/usr/bin/env python3
"""Draw the phase-2 proteome index list. Re-run on CARC with Python 3.11.9.

``module load python/3.11.9``
``python3.11 carc/workloads/draw.py /scratch1/jjt_373/halo-carc/exploratory/workloads-20261120``

Enumeration calls ``parse_fasta`` in ``carc/ablation/construct_tq.py``. This
file does not parse FASTA. The proteome order is P1, P2, P3. ``n`` is the
number of records in that concatenation. One ``random.Random(20261120)``
draws the sample. ``Q_1e4`` and ``Q_1e3`` are prefixes of the sorted sample.

The script writes no index list when a publisher md5 differs from the
registered value, when the downloaded bytes differ from that md5, or when
``n < 100000``. A refusal leaves any existing index file in place. Each
index file is a UTF-8 JSON array with separators ``","`` and ``":"`` and a
trailing newline. The SHA-256 is the hash of those bytes.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "carc" / "ablation"))
import construct_tq  # noqa: E402

SEED = 20261120
M = 100000
PYTHON = (3, 11, 9)

# Registered publisher md5 of each protein FASTA. The zebrafish Gnomon file
# (md5 ac3a57930f01fa13d54878a2ae03b552) is a different object and is absent
# from this list. GCF_002853805.1 and GCF_023657995.1 are absent too.
PROTEOMES = (
    {
        "order": "P1",
        "accession": "GCF_000001405.40",
        "directory": "GCF_000001405.40_GRCh38.p14",
        "filename": "GCF_000001405.40_GRCh38.p14_protein.faa.gz",
        "publisher_md5": "b488aaefa148fc4e8336ce340ea1f5b1",
    },
    {
        "order": "P2",
        "accession": "GCF_000001635.27",
        "directory": "GCF_000001635.27_GRCm39",
        "filename": "GCF_000001635.27_GRCm39_protein.faa.gz",
        "publisher_md5": "234563084013b9e3ebe68e4f5a92fd53",
    },
    {
        "order": "P3",
        "accession": "GCF_000002035.6",
        "directory": "GCF_000002035.6_GRCz11",
        "filename": "GCF_000002035.6_GRCz11_protein.faa.gz",
        "publisher_md5": "809dc62df1c766d05566e412dd2ae888",
    },
)


class Refuse(Exception):
    pass


def publisher_md5(checksum_path: Path, filename: str) -> str:
    """First field of the checksum line whose filename is this protein FASTA."""
    matches: list[str] = []
    text = checksum_path.read_text(encoding="utf-8")
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        digest, name = parts
        if name == f"./{filename}" or name == filename:
            matches.append(digest)
    if len(matches) != 1:
        raise Refuse(f"{checksum_path} has {len(matches)} lines for {filename}")
    return matches[0]


def count_records(path: Path, raw: bytes) -> int:
    try:
        records = construct_tq.parse_fasta(path, raw)
    except UnicodeError as exc:
        raise Refuse(f"{path} is not strict UTF-8: {exc}") from exc
    count = len(records)
    del records
    return count


def write_array(path: Path, values: list[int]) -> dict[str, object]:
    payload = json.dumps(values, separators=(",", ":")).encode("utf-8") + b"\n"
    temporary = path.with_name(path.name + ".partial")
    try:
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    except Exception:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise
    return {
        "name": path.stem,
        "path": str(path),
        "count": len(values),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def draw(scratch: Path) -> dict[str, object]:
    if sys.version_info[:3] != PYTHON:
        raise Refuse(f"CPython {'.'.join(map(str, PYTHON))} required, got {sys.version.split()[0]}")
    counted = []
    total = 0
    for spec in PROTEOMES:
        fasta = scratch / "fasta" / spec["filename"]
        checksum = scratch / "checksums" / f"{spec['directory']}.md5checksums.txt"
        if not fasta.is_file():
            raise Refuse(f"missing {fasta}")
        if not checksum.is_file():
            raise Refuse(f"missing {checksum}")
        published = publisher_md5(checksum, spec["filename"])
        if published != spec["publisher_md5"]:
            raise Refuse(
                f"{spec['accession']} publisher md5 {published} differs from {spec['publisher_md5']}"
            )
        raw = fasta.read_bytes()
        computed = hashlib.md5(raw).hexdigest()
        if computed != published:
            raise Refuse(f"{spec['accession']} downloaded md5 {computed} differs from publisher {published}")
        n_file = count_records(fasta, raw)
        del raw
        counted.append(
            {
                "order": spec["order"],
                "accession": spec["accession"],
                "filename": spec["filename"],
                "path": str(fasta),
                "checksum_path": str(checksum),
                "publisher_md5": published,
                "computed_md5": computed,
                "md5_match": True,
                "bytes": fasta.stat().st_size,
                "n": n_file,
                "offset": total,
            }
        )
        total += n_file
    if total < M:
        raise Refuse(f"n={total} < {M}")
    # One generator. The prefixes are slices of this sorted sample.
    generator = random.Random(SEED)
    sample = sorted(generator.sample(range(total), M))
    lists = (
        ("Q.json", sample),
        ("Q_1e4.json", sample[:10000]),
        ("Q_1e3.json", sample[:1000]),
    )
    index_dir = scratch / "indices"
    index_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    outputs = []
    try:
        for name, values in lists:
            path = index_dir / name
            outputs.append(write_array(path, values))
            written.append(path)
    except Exception:
        for path in written:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    return {
        "python": sys.version.split()[0],
        "seed": SEED,
        "m": M,
        "enumerator": "carc/ablation/construct_tq.py:parse_fasta",
        "enumerator_sha256": hashlib.sha256(inspect.getsource(construct_tq.parse_fasta).encode("utf-8")).hexdigest(),
        "n": total,
        "proteomes": counted,
        "indices": outputs,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: draw.py SCRATCH", file=sys.stderr)
        return 1
    try:
        result = draw(Path(argv[1]))
    except Refuse as exc:
        print(str(exc), file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
