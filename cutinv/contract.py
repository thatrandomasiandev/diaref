"""Contract checks for the Cut-Invariant DIAMOND surface.

This module intentionally implements only the DIAMOND contract. BLAST+ validators
belong in ``cutinv.blast`` once that module exists.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from halo.contract import BLOCK_LETTERS, THETA_NR


COMMAND_OUTSIDE_QUALIFIED_SET = "command_outside_qualified_set"
MISSING_PIN = "missing_pin"
ALGORITHM_NOT_DOUBLE_INDEXED = "algorithm_not_double_indexed"
BLOCK_COUNT_NOT_ONE = "block_count_not_one"
NONZERO_TRIPWIRE_TAU = "nonzero_tripwire_tau"


class ContractRefusal(Exception):
    """A pre-search contract refusal with a stable machine reason."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        message = f"refusal.{reason}"
        if detail:
            message = f"{message}: {detail}"
        super().__init__(message)


class DiamondLogMismatch(Exception):
    """A post-run DIAMOND stderr mismatch with a stable machine check name."""

    def __init__(self, check: str, detail: str = "") -> None:
        self.check = check
        self.detail = detail
        message = f"diamond_log_mismatch.{check}"
        if detail:
            message = f"{message}: {detail}"
        super().__init__(message)


@dataclass(frozen=True)
class SearchRequest:
    """Facts needed to admit a DIAMOND search subprocess.

    ``kind`` may be ``"makedb"`` for database construction subprocesses. Those
    calls are not searches, but the execution wrapper still routes them through
    ``refuse_before_search`` so there is a single subprocess gate.
    """

    engine: str
    argv: Sequence[str]
    reference_letters: int | None = None
    query_letters: int | None = None
    tau: int = 0
    kind: str = "search"


def load_theta_nr() -> list[str]:
    """Return the maintained Halo theta_nr option list."""

    return list(THETA_NR)


def refuse_before_search(request: SearchRequest) -> None:
    """Raise before a search subprocess when the request is outside contract."""

    if request.tau != 0:
        raise ContractRefusal(NONZERO_TRIPWIRE_TAU, f"tau={request.tau}")

    if request.kind == "makedb":
        if request.engine != "diamond" or not _is_diamond_makedb(request.argv):
            raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, "expected DIAMOND makedb")
        return

    if request.engine != "diamond":
        raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, f"unsupported engine {request.engine!r}")

    if request.reference_letters is None:
        raise ContractRefusal(MISSING_PIN, "full reference letter count L is required")

    validate_diamond_argv(list(request.argv), request.reference_letters)
    _require_one_block(request.query_letters, "query")
    _require_one_block(request.reference_letters, "reference")


def validate_diamond_argv(argv: list[str], L: int) -> None:
    """Verify a DIAMOND blastp argv against theta*_nr with ``--dbsize L``."""

    if L <= 0:
        raise ContractRefusal(MISSING_PIN, f"L must be positive, got {L}")
    if len(argv) < 2 or Path(str(argv[0])).name != "diamond" or argv[1] != "blastp":
        raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, "expected DIAMOND blastp argv")

    options = _parse_options([str(part) for part in argv[2:]])
    required_paths = {"--db", "--query", "--out"}
    if any(flag not in options for flag in required_paths):
        raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, "missing --db, --query, or --out")

    expected = _expected_diamond_options(L)
    allowed = set(expected) | required_paths
    if set(options) != allowed:
        extra = sorted(set(options) - allowed)
        missing = sorted(allowed - set(options))
        if "--dbsize" in missing:
            raise ContractRefusal(MISSING_PIN, "--dbsize is absent")
        if "--algo" in missing:
            raise ContractRefusal(ALGORITHM_NOT_DOUBLE_INDEXED, "--algo 0 is absent")
        detail = f"extra={extra} missing={missing}"
        raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, detail)

    for flag, expected_values in expected.items():
        actual_values = options[flag]
        if flag == "--dbsize" and actual_values != expected_values:
            raise ContractRefusal(MISSING_PIN, f"--dbsize {actual_values!r} != {expected_values!r}")
        if flag == "--algo" and actual_values != expected_values:
            raise ContractRefusal(
                ALGORITHM_NOT_DOUBLE_INDEXED,
                f"--algo {actual_values!r} != {expected_values!r}",
            )
        if actual_values != expected_values:
            raise ContractRefusal(
                COMMAND_OUTSIDE_QUALIFIED_SET,
                f"{flag} {actual_values!r} != {expected_values!r}",
            )


def check_diamond_log(log: str) -> dict[str, object]:
    """Verify DIAMOND stderr facts for the one-block double-indexed contract."""

    lines = log.splitlines()
    blocks = [tuple(map(int, match.groups())) for match in map(_BLOCK_RE.match, lines) if match]
    facts: dict[str, object] = {
        "algorithm": sorted({line.split(":", 1)[1].strip() for line in lines if line.startswith("Algorithm:")}),
        "block_size": sorted({line.split("=", 1)[1].strip() for line in lines if line.startswith("Block size =")}),
        "targets": sorted(
            {line.split(":", 1)[1].strip() for line in lines if line.startswith("#Target sequences to report")}
        ),
        "query_blocks": sorted({block[0] for block in blocks}),
        "ref_blocks": sorted({(block[1], block[2]) for block in blocks}),
        "progress_lines": len(blocks),
    }

    if facts["algorithm"] != ["Double-indexed"]:
        raise DiamondLogMismatch("diamond_algorithm_mismatch", f"algorithm {facts['algorithm']!r}")
    if not blocks or facts["query_blocks"] != [1] or facts["ref_blocks"] != [(1, 1)]:
        raise DiamondLogMismatch(
            "diamond_block_count_mismatch",
            f"query_blocks={facts['query_blocks']!r} ref_blocks={facts['ref_blocks']!r}",
        )
    if facts["block_size"] != [str(BLOCK_LETTERS)]:
        raise DiamondLogMismatch("diamond_block_size_mismatch", f"block_size={facts['block_size']!r}")
    if facts["targets"] != ["unlimited"]:
        raise DiamondLogMismatch("diamond_target_limit_mismatch", f"target_limit={facts['targets']!r}")
    return facts


_BLOCK_RE = re.compile(r"^Processing query block (\d+), reference block (\d+)/(\d+), shape \d+/\d+")


def _is_diamond_makedb(argv: Sequence[str]) -> bool:
    return len(argv) >= 2 and Path(str(argv[0])).name == "diamond" and argv[1] == "makedb"


def _require_one_block(letters: int | None, axis: str) -> None:
    if letters is None:
        raise ContractRefusal(BLOCK_COUNT_NOT_ONE, f"{axis} letter count is required")
    blocks = math.ceil(letters / BLOCK_LETTERS) if letters > 0 else 0
    if blocks != 1:
        raise ContractRefusal(BLOCK_COUNT_NOT_ONE, f"{axis} letters={letters} blocks={blocks}")


def _expected_diamond_options(L: int) -> dict[str, tuple[str, ...]]:
    return _option_map([*load_theta_nr(), "--algo", "0", "--dbsize", str(L)])


def _parse_options(parts: Sequence[str]) -> dict[str, tuple[str, ...]]:
    options = _option_map(parts)
    for flag in ("--db", "--query", "--out"):
        if flag in options and (len(options[flag]) != 1 or not options[flag][0]):
            raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, f"invalid {flag}")
    return options


def _option_map(parts: Sequence[str]) -> dict[str, tuple[str, ...]]:
    parsed: dict[str, tuple[str, ...]] = {}
    i = 0
    while i < len(parts):
        flag = parts[i]
        arity = _OPTION_ARITY.get(flag)
        if arity is None:
            raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, f"unknown option {flag!r}")
        if flag in parsed:
            raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, f"duplicate option {flag!r}")
        values = tuple(parts[i + 1 : i + 1 + arity])
        if len(values) != arity:
            raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, f"{flag!r} expects {arity} value(s)")
        parsed[flag] = values
        i += 1 + arity
    return parsed


def _theta_option_arities() -> dict[str, int]:
    arities: dict[str, int] = {}
    theta = load_theta_nr()
    i = 0
    while i < len(theta):
        flag = theta[i]
        if flag == "--no-ranking":
            arities[flag] = 0
            i += 1
            continue
        j = i + 1
        while j < len(theta) and not theta[j].startswith("-"):
            j += 1
        arities[flag] = j - i - 1
        i = j
    return arities


_OPTION_ARITY = {
    "--db": 1,
    "--query": 1,
    "--out": 1,
    "--algo": 1,
    "--dbsize": 1,
    **_theta_option_arities(),
}
