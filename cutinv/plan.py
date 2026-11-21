"""Planning helpers for grouped Cut-Invariant replay."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

try:
    from .halo import reference_halo, query_halo
except ImportError:  # pragma: no cover - supports direct module execution.
    from halo import reference_halo, query_halo


@dataclass(frozen=True, slots=True)
class GroupPlan:
    """One replay group and its expanded query/reference index sets."""

    group_index: int
    start: int
    stop: int
    primary_queries: tuple[int, ...]
    replay_queries: tuple[int, ...]
    candidate_subjects: tuple[int, ...]
    replay_subjects: tuple[int, ...]


def group_ranges(n_query: int, g: int) -> list[tuple[int, int]]:
    """Return a contiguous ordered cover of ``range(n_query)``.

    The first groups receive one extra query when ``n_query`` is not divisible
    by ``g``. There is intentionally no default ``g``.
    """

    if n_query < 0:
        raise ValueError("n_query must be non-negative")
    if g <= 0:
        raise ValueError("g must be positive")

    base, remainder = divmod(n_query, g)
    ranges: list[tuple[int, int]] = []
    start = 0
    for group_index in range(g):
        width = base + (1 if group_index < remainder else 0)
        stop = start + width
        ranges.append((start, stop))
        start = stop
    return ranges


def validate_shard_boundaries(n_reference: int, boundaries: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Validate caller-supplied discovery shard boundaries."""

    if n_reference < 0:
        raise ValueError("n_reference must be non-negative")

    normalized = [(int(start), int(stop)) for start, stop in boundaries]
    cursor = 0
    for start, stop in normalized:
        if start != cursor or stop < start or stop > n_reference:
            raise ValueError("shard boundaries must be an ordered contiguous cover")
        cursor = stop
    if cursor != n_reference:
        raise ValueError("shard boundaries must cover the full reference")
    return normalized


def subject_sets_by_group(
    ranges: Sequence[tuple[int, int]],
    per_query_subjects: Mapping[int, Iterable[int]] | Sequence[Iterable[int]],
) -> list[set[int]]:
    """Build ``U_G = union(U_q for q in G)`` for each query group."""

    out: list[set[int]] = []
    for start, stop in ranges:
        subjects: set[int] = set()
        for query_index in range(start, stop):
            subjects.update(_subjects_for_query(per_query_subjects, query_index))
        out.append(subjects)
    return out


def build_group_plans(
    query_records: Sequence[object],
    reference_records: Sequence[object],
    per_query_subjects: Mapping[int, Iterable[int]] | Sequence[Iterable[int]],
    *,
    g: int | None = None,
    ranges: Sequence[tuple[int, int]] | None = None,
    shard_boundaries: Sequence[tuple[int, int]] | None = None,
) -> list[GroupPlan]:
    """Plan replay groups with explicit grouping and shard inputs.

    For each primary group ``G``, this builds query indices ``G union H_Q(G)``
    and reference indices ``U_G union H_E(U_G)``.
    """

    if ranges is None:
        if g is None:
            raise ValueError("g must be provided when ranges are not supplied")
        ranges = group_ranges(len(query_records), g)
    else:
        ranges = _validate_group_ranges(len(query_records), ranges)

    if shard_boundaries is not None:
        validate_shard_boundaries(len(reference_records), shard_boundaries)

    plans: list[GroupPlan] = []
    for group_index, (start, stop) in enumerate(ranges):
        primary_queries = set(range(start, stop))
        candidate_subjects = set()
        for query_index in primary_queries:
            candidate_subjects.update(_subjects_for_query(per_query_subjects, query_index))

        replay_queries = primary_queries | query_halo(query_records, primary_queries)
        replay_subjects = candidate_subjects | reference_halo(reference_records, candidate_subjects)

        plans.append(
            GroupPlan(
                group_index=group_index,
                start=start,
                stop=stop,
                primary_queries=tuple(sorted(primary_queries)),
                replay_queries=tuple(sorted(replay_queries)),
                candidate_subjects=tuple(sorted(candidate_subjects)),
                replay_subjects=tuple(sorted(replay_subjects)),
            )
        )

    return plans


def _subjects_for_query(
    per_query_subjects: Mapping[int, Iterable[int]] | Sequence[Iterable[int]], query_index: int
) -> Iterable[int]:
    if isinstance(per_query_subjects, Mapping):
        return per_query_subjects.get(query_index, ())
    if query_index >= len(per_query_subjects):
        return ()
    return per_query_subjects[query_index]


def _validate_group_ranges(n_query: int, ranges: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    normalized = [(int(start), int(stop)) for start, stop in ranges]
    cursor = 0
    for start, stop in normalized:
        if start != cursor or stop < start or stop > n_query:
            raise ValueError("group ranges must be an ordered contiguous cover")
        cursor = stop
    if cursor != n_query:
        raise ValueError("group ranges must cover all queries")
    return normalized
