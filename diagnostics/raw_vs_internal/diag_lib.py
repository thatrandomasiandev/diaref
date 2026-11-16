"""Helpers for the raw-vs-internal context investigation (diagnostics only; no frozen code is modified)."""
from __future__ import annotations

import hashlib
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINNED = ROOT / "pilots" / "pilot1_halo" / "inputs" / "diamond"
DIAG = Path(__file__).resolve().parent / "diamond-diag"
ALPHABET = "ARNDCQEGHILKMFPSTWYVBJZX*_"
MASK_LETTER, DELIM = 23, 31
SEP = "\x00"
ARGV = ["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1",
        "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
        "qstart", "qend", "sstart", "send", "evalue", "bitscore"]


def write_fasta(records, path: Path) -> Path:
    path.write_text("".join(f">{h}\n{s}\n" for _i, h, s in records))
    return path


def raw_context(records, i: int, before: int = 16, after: int = 32) -> tuple[str, str]:
    """Raw context exactly as the implementation defines it (stream of residues joined by one separator)."""
    b, j = "", i - 1
    while len(b) < before and j >= 0:
        b = records[j][2] + SEP + b; j -= 1
    a, j = "", i + 1
    while len(a) < after and j < len(records):
        a = a + SEP + records[j][2]; j += 1
    return (b[-before:] if before else "", a[:after] if after else "")


def run(binary: Path, db: Path, query: Path, out: Path, extra=(), env=None) -> None:
    p = subprocess.run([str(binary), "blastp", "--db", str(db), "--query", str(query), "--out", str(out),
                        "--tmpdir", str(out.parent), *ARGV, *extra], capture_output=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[-400:])


def makedb(binary: Path, fasta: Path) -> Path:
    db = fasta.with_suffix("")
    p = subprocess.run([str(binary), "makedb", "--in", str(fasta), "--db", str(db), "--threads", "2"], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[-400:])
    return db


def read_dump(path: Path) -> list[bytes]:
    """Per record: (len + 48) bytes = 16 before, the record, 32 after (letter_mask applied)."""
    raw = path.read_bytes()
    (n,) = struct.unpack_from("<I", raw, 0)
    out, p = [], 4
    for _ in range(n):
        (L,) = struct.unpack_from("<I", raw, p); p += 4
        out.append(raw[p:p + L + 48]); p += L + 48
    if p != len(raw):
        raise ValueError("dump length mismatch")
    return out


def encode(seq: str) -> bytes:
    return bytes(ALPHABET.index(c) if c in ALPHABET else MASK_LETTER for c in seq)


def windows(dump_rec: bytes, L: int) -> dict:
    """Split a record's dump into the fingerprint-relevant regions."""
    return {"before": dump_rec[:16], "self": dump_rec[16:16 + L], "after": dump_rec[16 + L:16 + L + 32]}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()
