"""Maintained revision r2. Not a qualification.

Four checks live here so the frozen update is not patched:

* the full new-release letter sum goes through ``check_preconditions``, and so
  does each subset;
* a completion marker is valid for a run only when it names that run and the
  caller is not reporting an early refusal;
* ``theta`` is required on the wrapper that calls the frozen update;
* a pin covers ``inspect.getsource`` of a function and the source text of its
  declared dependencies.

Frozen historical qualifications are not invalidated. Existing indexes are not
relabelled. O1, O8, and the undischarged part of O6 stay open.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import re
import sys
from pathlib import Path
from typing import Iterable, Sequence

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

import contract as C  # noqa: E402

# Not a search configuration. Present only so an omitted theta can be refused
# in this wrapper, before the frozen update is called.
_REQUIRED = object()

_MARKER = "completion.json"


def check_new_release_letters(
    full_letters: int,
    query_letters: int,
    subsets: Iterable[tuple[int, int, str]],
) -> None:
    """Check the full new-release letter sum, then each subset.

    ``full_letters`` is the integer letter count of the whole new release.
    ``subsets`` entries are ``(database_letters, query_letters, tag)`` for the
    searches that follow. Both steps call ``contract.check_preconditions``.
    A full count of at least ``QUERY_INDEXED_MIN_DB`` (256 MiB) is a
    ``ContractError`` even when every subset count is small and positive.
    This function does not build a sequence of that length.
    """
    C.check_preconditions(full_letters, query_letters, "full new release")
    for database_letters, subset_query_letters, tag in subsets:
        C.check_preconditions(database_letters, subset_query_letters, tag)


def completion_valid_for_run(work: Path, run_id: str, *, early_refusal: bool) -> bool:
    """Whether ``work/completion.json`` is this run's completion.

    True only when the marker's ``run_id`` equals ``run_id`` and
    ``early_refusal`` is false. An early refusal in a directory whose marker
    names a different run is not valid for the new run. This function does
    not delete, rename, or rewrite the marker.
    """
    if type(run_id) is not str or type(early_refusal) is not bool:
        return False
    path = Path(work) / _MARKER
    try:
        marker = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    if type(marker) is not dict:
        return False
    named = marker.get("run_id")
    return (not early_refusal) and type(named) is str and named == run_id


def update(
    *,
    diamond: Path,
    old_fasta: Path,
    new_fasta: Path,
    query: Path,
    cache: Path,
    cache_meta: dict,
    work: Path,
    theta: list = _REQUIRED,
):
    """Call the frozen update with an explicit theta.

    ``theta`` is required. Omitting it raises ``ContractError`` before the
    frozen update is imported or called, so that function's default is not
    used and no search starts.
    """
    if theta is _REQUIRED:
        raise C.ContractError("theta is required; refused before search")
    import update as frozen_update

    return frozen_update.update(
        diamond=diamond,
        old_fasta=old_fasta,
        new_fasta=new_fasta,
        query=query,
        cache=cache,
        cache_meta=cache_meta,
        work=work,
        theta=theta,
    )


def _assignment_source(module_source: str, name: str) -> str:
    """Exact top-level assignment line for ``name``, including its newline."""
    match = re.search(rf"(?m)^{re.escape(name)}[ \t]*=[^\n]*\n?", module_source)
    if match is None:
        raise C.ContractError(f"declared dependency {name} has no assignment in the source")
    return match.group(0)


def pin_function(
    fn: object,
    dependencies: Sequence[str],
    *,
    module_source: str | None = None,
) -> str:
    """SHA-256 of the function source and each declared dependency's source.

    The function text is ``inspect.getsource(fn)``. Each dependency is the
    raw top-level assignment of that name, taken from ``module_source`` or,
    when that is omitted, from the function's module. Assignment text is not
    normalized: a change in that source text changes the pin.
    """
    if module_source is None:
        module = inspect.getmodule(fn)
        if module is None:
            raise C.ContractError("pin function has no module source")
        module_source = inspect.getsource(module)
    parts = [inspect.getsource(fn)]
    for name in dependencies:
        if type(name) is not str:
            raise C.ContractError("declared dependency names are strings")
        parts.append(_assignment_source(module_source, name))
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()
