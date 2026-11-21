"""Letter-halo walks for query and reference context expansion."""

from __future__ import annotations

from typing import Iterable, Protocol


RHO_Q = (16, 31)
RHO_E = (48, 36)


class _HasSequence(Protocol):
    sequence: bytes


def _sequence_length(record: object) -> int:
    if hasattr(record, "sequence"):
        sequence = getattr(record, "sequence")
        return len(sequence)
    if isinstance(record, tuple) and len(record) >= 3:
        return len(record[2])
    raise TypeError("records must expose .sequence or be tuple-like with sequence at index 2")


def letter_halo(records: Iterable[_HasSequence], seeds: Iterable[int], before: int, after: int) -> set[int]:
    """Return the engineering letter halo around ``seeds``.

    This matches ``engineering/fast_update.py::halo``: each whole record has
    weight ``len(sequence) + 1``, the walk expands left and right until the
    requested letter budgets are met, and the returned set excludes seeds.
    """

    recs = list(records)
    keep = set(seeds)
    n_records = len(recs)
    out: set[int] = set()

    for index in keep:
        if index < 0 or index >= n_records:
            raise IndexError(f"seed index out of range: {index}")

        got = 0
        cursor = index - 1
        while got < before and cursor >= 0:
            out.add(cursor)
            got += _sequence_length(recs[cursor]) + 1
            cursor -= 1

        got = 0
        cursor = index + 1
        while got < after and cursor < n_records:
            out.add(cursor)
            got += _sequence_length(recs[cursor]) + 1
            cursor += 1

    return out - keep


def query_halo(records: Iterable[_HasSequence], seeds: Iterable[int]) -> set[int]:
    """Query-axis halo at rho_Q = (16, 31)."""

    return letter_halo(records, seeds, *RHO_Q)


def reference_halo(records: Iterable[_HasSequence], seeds: Iterable[int]) -> set[int]:
    """Reference-axis halo at rho_E = (48, 36)."""

    return letter_halo(records, seeds, *RHO_E)
