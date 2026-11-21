"""Publication filtering for grouped replay outputs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence


class PublicationRefused(ValueError):
    """Raised when publication must not emit a body."""


@dataclass(frozen=True, slots=True)
class PublishGroup:
    """Rows and keep predicate inputs for one replay group."""

    rows: Sequence[bytes | str]
    queries: frozenset[str]
    subjects: frozenset[str]
    query_order: tuple[str, ...]


def publish_groups(groups: Iterable[PublishGroup | Mapping[str, object] | object], tau: int = 0) -> bytes:
    """Concatenate kept replay rows in group/query order.

    A row is kept iff its query is in the primary group and its subject is in
    ``U_G``. If ``tau`` is nonzero, publication is refused before any body is
    emitted.
    """

    if tau != 0:
        raise PublicationRefused("refusal.nonzero_tripwire_tau")

    body = bytearray()
    for group in groups:
        rows, queries, subjects, query_order = _coerce_group(group)
        row_buckets = {query: [] for query in query_order}

        for row in rows:
            raw = _row_bytes(row)
            if not raw.strip():
                continue
            fields = raw.rstrip(b"\r\n").split(b"\t")
            if len(fields) < 2:
                raise ValueError("published rows must contain at least query and subject columns")
            query = fields[0].decode("utf-8")
            subject = fields[1].decode("utf-8")
            if query in queries and subject in subjects:
                row_buckets.setdefault(query, []).append(raw.rstrip(b"\r\n") + b"\n")

        for query in query_order:
            for kept in row_buckets.get(query, ()):
                body.extend(kept)

    return bytes(body)


def _coerce_group(group: PublishGroup | Mapping[str, object] | object) -> tuple[
    Sequence[bytes | str], set[str], set[str], tuple[str, ...]
]:
    rows = _get(group, "rows", "replay_rows", "body")
    queries = set(str(value) for value in _get(group, "queries", "query_ids", "primary_queries"))
    subjects = set(str(value) for value in _get(group, "subjects", "subject_ids", "candidate_subjects", "U_G"))
    query_order_value = _get_optional(group, "query_order")
    if query_order_value is None:
        raise PublicationRefused("refusal.missing_query_order")
    query_order = tuple(str(value) for value in query_order_value)

    if not isinstance(rows, Sequence):
        rows = tuple(rows)  # type: ignore[arg-type]
    return rows, queries, subjects, query_order


def _get(group: PublishGroup | Mapping[str, object] | object, *names: str) -> object:
    value = _get_optional(group, *names)
    if value is None:
        raise ValueError(f"group is missing one of: {', '.join(names)}")
    return value


def _get_optional(group: PublishGroup | Mapping[str, object] | object, *names: str) -> object | None:
    if isinstance(group, Mapping):
        for name in names:
            if name in group:
                return group[name]
        return None
    for name in names:
        if hasattr(group, name):
            return getattr(group, name)
    return None


def _row_bytes(row: bytes | str) -> bytes:
    if isinstance(row, bytes):
        return row
    return row.encode("utf-8")
