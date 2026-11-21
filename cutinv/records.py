"""FASTA records and stable Cut-Invariant record identities."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Union
import gzip


PathLike = Union[str, Path]


@dataclass(frozen=True, slots=True)
class Record:
    """One FASTA record with sequence bytes stored without newline bytes."""

    accession: str
    header: str
    sequence: bytes


def _read_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    if path.suffix == ".gz":
        return gzip.decompress(raw)
    return raw


def read_fasta(path: PathLike) -> list[Record]:
    """Parse FASTA records.

    The accession is the first whitespace-delimited token in the header. Sequence
    bytes are kept verbatim except that CR/LF bytes are removed.
    """

    data = _read_bytes(Path(path))
    records: list[Record] = []
    header: bytes | None = None
    sequence_parts: list[bytes] = []

    def flush() -> None:
        if header is None:
            return
        header_text = header.decode("utf-8")
        fields = header_text.split()
        if not fields:
            raise ValueError("FASTA header is empty")
        sequence = b"".join(part.replace(b"\r", b"").replace(b"\n", b"") for part in sequence_parts)
        records.append(Record(accession=fields[0], header=header_text, sequence=sequence))

    for raw_line in data.splitlines(keepends=True):
        if raw_line.startswith(b">"):
            flush()
            header = raw_line[1:].rstrip(b"\r\n")
            sequence_parts = []
        else:
            if header is None:
                if raw_line.strip():
                    raise ValueError("FASTA sequence data appeared before the first header")
                continue
            sequence_parts.append(raw_line)

    flush()
    return records


def record_identity(record: Record) -> tuple[str, str]:
    """Return ``(accession, sha256(sequence_bytes_without_newlines))``."""

    return record.accession, sha256(record.sequence).hexdigest()
