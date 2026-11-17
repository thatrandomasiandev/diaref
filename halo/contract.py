"""Platform/configuration contract checks for the maintained Halo update (O7, O4, O6).

Every check either passes or raises ContractError; nothing is repaired silently. Source citations refer to
DIAMOND v2.2.5 (6dc5717); see carc/O_REPORT.md for the analysis behind each rule.
"""
from __future__ import annotations

import hashlib
import re

# ------------------------------------------------------------------------------------------- θ
# The search options of every stock, discovery and replay invocation (dbsize is added for subsets only).
THETA = ["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0", "--comp-based-stats", "1",
         "--threads", "2", "--outfmt", "6", "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
         "qstart", "qend", "sstart", "send", "evalue", "bitscore"]
# θ_nr: θ_CARC + --no-ranking (extend.cpp:116-118: the ranking chunk becomes the whole target list, so
# extension never stops early). A separately identified configuration; θ (above) is unchanged and default.
THETA_NR = THETA + ["--no-ranking"]
CONFIGS = {"theta_carc": THETA, "theta_nr": THETA_NR}
BLOCK_LETTERS = 2_000_000_000                 # -b 2.0: config.h:447 block_size() = chunk_size * 1e9
QUERY_INDEXED_MIN_DB = 256 * (1 << 20)        # double_indexed.cpp:65 MIN_QUERY_INDEXED_DB_SIZE
# Output ids: OutputFormat::print_title cuts the title at the first of these (output_format.cpp:150-164,
# sequence.cpp:37-38); "\1" and " >" also separate multiple titles.
ID_DELIMITERS = " \a\b\f\n\r\t\v\x01"


class ContractError(Exception):
    pass


# ------------------------------------------------------------------------------------- O7 ids
def diamond_id(header: str) -> str:
    """The identifier DIAMOND prints for a FASTA header (qseqid/sseqid)."""
    for i, c in enumerate(header):
        if c in ID_DELIMITERS:
            return header[:i]
    return header


def entry_hash(header: str, seq: str) -> bytes:
    return hashlib.sha256((header + "\n" + seq).encode()).digest()


def check_records(records, kind: str, hashes: bool) -> None:
    """O7: within one input, identifiers are non-empty, equal to DIAMOND's printed id, and unique; for
    reference releases (hashes=True) entry hashes are unique too. Call before building any id- or
    hash-indexed structure. Equal ids or hashes ACROSS releases are allowed (that is how entries match)."""
    seen: dict[str, int] = {}
    for k, (i, h, s) in enumerate(records):
        if not i:
            raise ContractError(f"{kind}: record {k} has an empty identifier")
        if diamond_id(h) != i:
            raise ContractError(f"{kind}: record {k}: parsed id {i!r} differs from DIAMOND's printed id {diamond_id(h)!r}")
        if not s:
            raise ContractError(f"{kind}: record {k} ({i}) has an empty sequence")
        j = seen.setdefault(i, k)
        if j != k:
            raise ContractError(f"{kind}: duplicate identifier {i!r} at records {j} and {k}")
    if hashes:
        hs: dict[bytes, int] = {}
        for k, (i, h, s) in enumerate(records):
            j = hs.setdefault(entry_hash(h, s), k)
            if j != k:
                raise ContractError(f"{kind}: duplicate entry hash at records {j} and {k}")


# ------------------------------------------------------------------------------- O4/O6 preconditions
def check_preconditions(db_letters: int, query_letters: int, tag: str) -> None:
    """Before a search. O4: one reference block iff 0 < letters <= block size (sequence_file.cpp:561-565,
    ceil division); one query block is required by the same bound on query letters (conservative: strict).
    O6: automatic --algo stays double-indexed when actual database letters < 256 MiB
    (double_indexed.cpp:283-291); --dbsize does not change this choice."""
    if not 0 < db_letters <= BLOCK_LETTERS:
        raise ContractError(f"{tag}: database letters {db_letters} outside the single-block contract")
    if not 0 < query_letters < BLOCK_LETTERS:
        raise ContractError(f"{tag}: query letters {query_letters} outside the single-block contract")
    if db_letters >= QUERY_INDEXED_MIN_DB:
        raise ContractError(f"{tag}: database letters {db_letters} >= 256 MiB; automatic algorithm may switch "
                            "(refused; an explicit --algo is a separately identified configuration)")


_BLOCK = re.compile(r"^Processing query block (\d+), reference block (\d+)/(\d+), shape (\d+)/(\d+)")


def check_log(log: str, tag: str) -> dict:
    """After a search: verify from DIAMOND's own messages, using EVERY progress line, that exactly one query
    block and one reference block were processed with the expected algorithm and settings."""
    lines = log.splitlines()
    blocks = [tuple(map(int, m.groups())) for m in map(_BLOCK.match, lines) if m]
    facts = {"algorithm": sorted({l.split(":", 1)[1].strip() for l in lines if l.startswith("Algorithm:")}),
             "block_size": sorted({l.split("=", 1)[1].strip() for l in lines if l.startswith("Block size =")}),
             "targets": sorted({l.split(":", 1)[1].strip() for l in lines if l.startswith("#Target sequences to report")}),
             "query_blocks": sorted({b[0] for b in blocks}), "ref_blocks": sorted({(b[1], b[2]) for b in blocks}),
             "progress_lines": len(blocks)}
    bad = []
    if not blocks:
        bad.append("no block progress lines")
    if facts["query_blocks"] != [1]:
        bad.append(f"query blocks {facts['query_blocks']}")
    if facts["ref_blocks"] != [(1, 1)]:
        bad.append(f"reference blocks {facts['ref_blocks']}")
    if facts["algorithm"] != ["Double-indexed"]:
        bad.append(f"algorithm {facts['algorithm']}")
    if facts["block_size"] != [str(BLOCK_LETTERS)]:
        bad.append(f"block size {facts['block_size']}")
    if facts["targets"] != ["unlimited"]:
        bad.append(f"target limit {facts['targets']}")
    if bad:
        raise ContractError(f"{tag}: " + "; ".join(bad))
    return facts


def verify_facts(facts, tag: str) -> None:
    """Re-check recorded layout facts (e.g. those of the stock run that produced a cache)."""
    if not isinstance(facts, dict) or facts.get("query_blocks") != [1] or [tuple(x) for x in facts.get("ref_blocks", [])] != [(1, 1)] \
            or facts.get("algorithm") != ["Double-indexed"] or facts.get("block_size") != [str(BLOCK_LETTERS)] \
            or facts.get("targets") != ["unlimited"] or not facts.get("progress_lines"):
        raise ContractError(f"{tag}: recorded layout facts missing or outside the contract")
