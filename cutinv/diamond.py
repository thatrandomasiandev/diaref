"""DIAMOND argv builders and guarded execution for Cut-Invariant runs."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .contract import (
    COMMAND_OUTSIDE_QUALIFIED_SET,
    ContractRefusal,
    SearchRequest,
    check_diamond_log,
    load_theta_nr,
    refuse_before_search,
)


@dataclass(frozen=True)
class DiamondRun:
    """Result of a guarded DIAMOND subprocess."""

    argv: list[str]
    stderr: str
    returncode: int
    facts: dict[str, object] | None = None


def build_makedb_argv(*, diamond: Path | str, reference: Path | str, database: Path | str) -> list[str]:
    """Build the DIAMOND makedb argv."""

    return [str(diamond), "makedb", "--in", str(reference), "--db", str(database)]


def build_blastp_argv(
    *,
    diamond: Path | str,
    database: Path | str,
    query: Path | str,
    out: Path | str,
    L: int,
) -> list[str]:
    """Build the qualified DIAMOND blastp argv under theta*_nr."""

    return [
        str(diamond),
        "blastp",
        "--db",
        str(database),
        "--query",
        str(query),
        "--out",
        str(out),
        *load_theta_nr(),
        "--algo",
        "0",
        "--dbsize",
        str(L),
    ]


def run_diamond(
    argv: Sequence[str],
    *,
    request: SearchRequest,
    stderr_log: Path | str | None = None,
) -> DiamondRun:
    """Run DIAMOND only after the relevant pre-search refusal gate passes."""

    argv_list = [str(part) for part in argv]
    if [str(part) for part in request.argv] != argv_list:
        raise ContractRefusal(COMMAND_OUTSIDE_QUALIFIED_SET, "validated argv differs from execution argv")
    refuse_before_search(request)
    completed = subprocess.run(argv_list, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    stderr = completed.stderr.decode(errors="replace")
    if stderr_log is not None:
        Path(stderr_log).write_text(stderr)
        stderr = Path(stderr_log).read_text()
    if completed.returncode != 0:
        raise RuntimeError(f"DIAMOND failed with return code {completed.returncode}: {stderr[-400:]}")
    facts = check_diamond_log(stderr) if request.kind == "search" else None
    return DiamondRun(argv=argv_list, stderr=stderr, returncode=completed.returncode, facts=facts)


def run_makedb(
    *,
    diamond: Path | str,
    reference: Path | str,
    database: Path | str,
    stderr_log: Path | str | None = None,
) -> DiamondRun:
    """Build and run a guarded DIAMOND makedb subprocess."""

    argv = build_makedb_argv(diamond=diamond, reference=reference, database=database)
    request = SearchRequest(engine="diamond", argv=argv, kind="makedb")
    return run_diamond(argv, request=request, stderr_log=stderr_log)


def run_blastp(
    *,
    diamond: Path | str,
    database: Path | str,
    query: Path | str,
    out: Path | str,
    L: int,
    query_letters: int,
    reference_letters: int,
    stderr_log: Path | str,
    tau: int = 0,
) -> DiamondRun:
    """Build and run a guarded DIAMOND blastp subprocess, then verify its log."""

    argv = build_blastp_argv(diamond=diamond, database=database, query=query, out=out, L=L)
    request = SearchRequest(
        engine="diamond",
        argv=argv,
        reference_letters=reference_letters,
        query_letters=query_letters,
        tau=tau,
    )
    return run_diamond(argv, request=request, stderr_log=stderr_log)
