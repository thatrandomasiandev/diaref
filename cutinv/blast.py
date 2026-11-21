"""BLAST+ command and alias helpers for the Cut-Invariant safe profile.

This module deliberately does not run BLAST+.  It builds and validates the
small admitted BLAST+ surface from ``cutinv/SPEC.md`` so callers can refuse a
bad request before any subprocess is started.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping, Sequence


OUTFMT_FIELDS: tuple[str, ...] = (
    "qseqid",
    "sseqid",
    "pident",
    "length",
    "mismatch",
    "gapopen",
    "qstart",
    "qend",
    "sstart",
    "send",
    "evalue",
    "bitscore",
)
BLAST_OUTFMT = "6 " + " ".join(OUTFMT_FIELDS)

BLASTP_BINARY = "blastp"
MAKEBLASTDB_BINARY = "makeblastdb"
SAFE_BLAST_ENV = {
    "BATCH_SIZE": "1",
}
UNSET_BLAST_ENV = (
    "ADAPTIVE_CBS",
    "OLD_FSC",
    "BLAST_MT_QUERY_BATCH_SIZE",
)

_BLASTP_VALUE_FLAGS = {
    "-db",
    "-query",
    "-out",
    "-outfmt",
    "-num_threads",
    "-dbsize",
    "-max_target_seqs",
}
_MAKEBLASTDB_VALUE_FLAGS = {
    "-in",
    "-dbtype",
    "-out",
}
_FORBIDDEN_BLASTP_FLAGS = {
    "-searchsp",
    "-comp_based_stats",
    "--searchsp",
    "--comp_based_stats",
    "--comp-based-stats",
}


class BlastRefusal(Exception):
    """Base class for BLAST+ pre-subprocess refusals."""

    code = "refusal.command_outside_qualified_set"

    def __init__(self, message: str) -> None:
        super().__init__(message)


class BlastCommandOutsideQualifiedSet(BlastRefusal):
    """Raised when argv contains a command or flag outside theta_blast_safe."""

    code = "refusal.command_outside_qualified_set"


class BlastMissingPin(BlastRefusal):
    """Raised when a required theta_blast_safe pin is absent or wrong."""

    code = "refusal.missing_pin"


def _require_positive_int(value: int, name: str) -> None:
    if type(value) is not int or value < 1:
        raise BlastMissingPin(f"{name} must be a positive integer")


def _parse_value_flags(
    argv: Sequence[str],
    *,
    command: str,
    allowed_flags: set[str],
) -> dict[str, str]:
    if not argv or argv[0] != command:
        raise BlastCommandOutsideQualifiedSet(f"expected {command!r} command")

    parsed: dict[str, str] = {}
    i = 1
    while i < len(argv):
        flag = argv[i]
        if flag not in allowed_flags:
            raise BlastCommandOutsideQualifiedSet(f"{command}: flag {flag!r} is not admitted")
        if flag in parsed:
            raise BlastCommandOutsideQualifiedSet(f"{command}: repeated flag {flag!r}")
        if i + 1 >= len(argv):
            raise BlastCommandOutsideQualifiedSet(f"{command}: flag {flag!r} has no value")
        value = argv[i + 1]
        if value.startswith("-") and flag != "-outfmt":
            raise BlastCommandOutsideQualifiedSet(f"{command}: flag {flag!r} has invalid value {value!r}")
        parsed[flag] = value
        i += 2
    return parsed


def _parse_int_token(value: str, label: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise BlastMissingPin(f"{label} is not an integer") from exc
    if str(parsed) != value or parsed < 1:
        raise BlastMissingPin(f"{label} must be a positive decimal integer")
    return parsed


def validate_blast_argv(argv: Sequence[str], L: int, n: int) -> None:
    """Validate the SPEC's ``theta_blast_safe`` ``blastp`` argv.

    Admitted shape:
    ``blastp -db DB -query QUERY -out OUT -outfmt BLAST_OUTFMT -num_threads 1
    -dbsize L -max_target_seqs M`` with ``M >= n``.
    """
    _require_positive_int(L, "L")
    _require_positive_int(n, "n")

    for token in argv:
        if token in _FORBIDDEN_BLASTP_FLAGS:
            raise BlastCommandOutsideQualifiedSet(f"forbidden BLAST+ flag {token!r}")

    parsed = _parse_value_flags(
        argv,
        command=BLASTP_BINARY,
        allowed_flags=set(_BLASTP_VALUE_FLAGS),
    )
    required = set(_BLASTP_VALUE_FLAGS)
    missing = required - set(parsed)
    if missing:
        if {"-dbsize", "-max_target_seqs", "-num_threads"} & missing:
            raise BlastMissingPin(f"missing required BLAST+ pin(s): {', '.join(sorted(missing))}")
        raise BlastCommandOutsideQualifiedSet(f"missing required BLAST+ flag(s): {', '.join(sorted(missing))}")

    if not parsed["-db"] or not parsed["-query"] or not parsed["-out"]:
        raise BlastCommandOutsideQualifiedSet("BLAST+ db, query, and out values must be non-empty")
    if parsed["-outfmt"] != BLAST_OUTFMT:
        raise BlastCommandOutsideQualifiedSet("BLAST+ outfmt is outside theta_blast_safe")
    if parsed["-num_threads"] != "1":
        raise BlastMissingPin("BLAST+ -num_threads must be 1")
    if _parse_int_token(parsed["-dbsize"], "-dbsize") != L:
        raise BlastMissingPin("BLAST+ -dbsize must equal full reference letters L")
    if _parse_int_token(parsed["-max_target_seqs"], "-max_target_seqs") < n:
        raise BlastMissingPin("BLAST+ -max_target_seqs must be at least n")


def validate_makeblastdb_argv(argv: Sequence[str]) -> None:
    """Validate the minimal admitted protein ``makeblastdb`` argv."""
    parsed = _parse_value_flags(
        argv,
        command=MAKEBLASTDB_BINARY,
        allowed_flags=set(_MAKEBLASTDB_VALUE_FLAGS),
    )
    missing = set(_MAKEBLASTDB_VALUE_FLAGS) - set(parsed)
    if missing:
        raise BlastCommandOutsideQualifiedSet(f"missing makeblastdb flag(s): {', '.join(sorted(missing))}")
    if parsed["-dbtype"] != "prot":
        raise BlastCommandOutsideQualifiedSet("makeblastdb -dbtype must be prot")
    if not parsed["-in"] or not parsed["-out"]:
        raise BlastCommandOutsideQualifiedSet("makeblastdb input and output values must be non-empty")


def validate_blast_alias(text: str, n: int, min_seq_length: int) -> None:
    """Validate a safe protein alias file.

    Non-empty non-comment lines must be exactly:
    ``DBLIST ...``, ``STATS_NSEQ n``, and
    ``MIN_SEQ_LENGTH min_seq_length``.
    """
    _require_positive_int(n, "n")
    _require_positive_int(min_seq_length, "min_seq_length")

    rows: list[list[str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        rows.append(line.split())

    keys = [row[0] for row in rows if row]
    if keys != ["DBLIST", "STATS_NSEQ", "MIN_SEQ_LENGTH"]:
        raise BlastCommandOutsideQualifiedSet(f"alias keys {keys!r} are outside theta_blast_safe")
    if len(rows[0]) < 2:
        raise BlastCommandOutsideQualifiedSet("alias DBLIST must name at least one volume")
    if len(rows[1]) != 2 or _parse_int_token(rows[1][1], "STATS_NSEQ") != n:
        raise BlastMissingPin("alias STATS_NSEQ must equal n")
    if len(rows[2]) != 2 or _parse_int_token(rows[2][1], "MIN_SEQ_LENGTH") != min_seq_length:
        raise BlastMissingPin("alias MIN_SEQ_LENGTH must equal the full reference minimum length")


def blast_alias_text(dblist: Sequence[str], n: int, min_seq_length: int) -> str:
    """Return newline-terminated safe BLAST+ protein alias text."""
    _require_positive_int(n, "n")
    _require_positive_int(min_seq_length, "min_seq_length")
    volumes = [str(item) for item in dblist]
    if not volumes or any(not item or item.isspace() or any(ch.isspace() for ch in item) for item in volumes):
        raise BlastCommandOutsideQualifiedSet("alias DBLIST volumes must be non-empty whitespace-free strings")
    text = (
        "DBLIST "
        + " ".join(volumes)
        + f"\nSTATS_NSEQ {n}\nMIN_SEQ_LENGTH {min_seq_length}\n"
    )
    validate_blast_alias(text, n, min_seq_length)
    return text


def write_blast_alias(path: str | os.PathLike[str], dblist: Sequence[str], n: int, min_seq_length: int) -> Path:
    """Write a safe alias file and return its path."""
    alias_path = Path(path)
    text = blast_alias_text(dblist, n, min_seq_length)
    alias_path.parent.mkdir(parents=True, exist_ok=True)
    alias_path.write_text(text, encoding="utf-8", newline="\n")
    validate_blast_alias(alias_path.read_text(encoding="utf-8"), n, min_seq_length)
    return alias_path


def theta_blast_safe_makeblastdb_argv(
    fasta: str | os.PathLike[str],
    out_db: str | os.PathLike[str],
) -> list[str]:
    """Build the admitted protein database creation argv."""
    argv = [
        MAKEBLASTDB_BINARY,
        "-in",
        str(fasta),
        "-dbtype",
        "prot",
        "-out",
        str(out_db),
    ]
    validate_makeblastdb_argv(argv)
    return argv


def theta_blast_safe_blastp_argv(
    db: str | os.PathLike[str],
    query: str | os.PathLike[str],
    out: str | os.PathLike[str],
    L: int,
    n: int,
    *,
    max_target_seqs: int | None = None,
) -> list[str]:
    """Build the admitted ``blastp`` argv for ``theta_blast_safe``."""
    _require_positive_int(L, "L")
    _require_positive_int(n, "n")
    M = n if max_target_seqs is None else max_target_seqs
    _require_positive_int(M, "max_target_seqs")
    argv = [
        BLASTP_BINARY,
        "-db",
        str(db),
        "-query",
        str(query),
        "-out",
        str(out),
        "-outfmt",
        BLAST_OUTFMT,
        "-num_threads",
        "1",
        "-dbsize",
        str(L),
        "-max_target_seqs",
        str(M),
    ]
    validate_blast_argv(argv, L, n)
    return argv


def theta_blast_safe_env(base: Mapping[str, str] | None = None) -> dict[str, str]:
    """Return a BLAST+ environment with the SPEC's safe batch pins."""
    env = dict(os.environ if base is None else base)
    env.update(SAFE_BLAST_ENV)
    for key in UNSET_BLAST_ENV:
        env.pop(key, None)
    return env


__all__ = [
    "BLAST_OUTFMT",
    "BLASTP_BINARY",
    "MAKEBLASTDB_BINARY",
    "OUTFMT_FIELDS",
    "SAFE_BLAST_ENV",
    "UNSET_BLAST_ENV",
    "BlastCommandOutsideQualifiedSet",
    "BlastMissingPin",
    "BlastRefusal",
    "blast_alias_text",
    "theta_blast_safe_blastp_argv",
    "theta_blast_safe_env",
    "theta_blast_safe_makeblastdb_argv",
    "validate_blast_alias",
    "validate_blast_argv",
    "validate_makeblastdb_argv",
    "write_blast_alias",
]
