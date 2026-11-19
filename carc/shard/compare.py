#!/usr/bin/env python3
"""Compare m8 bodies by line multiset, query order, and query-subject pairs.

The row difference is the S0 classification: ``d`` is the multiset symmetric
difference of full lines, and unmatched lines that share a coordinate key are
one value change. This module does not read a database.
"""

from __future__ import annotations

from collections import Counter

__all__ = [
    "cell_outcome",
    "coordinate_key",
    "lines_of",
    "miss_spur",
    "multiset_delta",
    "ordered_equal",
    "pair_of",
    "phi",
]

_Coordinate = tuple[str, str, str, str, str, str]


def lines_of(data: bytes) -> list[str]:
    """UTF-8 lines, without a trailing empty piece and without empty lines."""
    if not isinstance(data, bytes):
        raise TypeError("m8 body must be bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeError as error:
        raise ValueError("m8 body is not utf-8") from error
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [part for part in parts if part != ""]


def ordered_equal(left: bytes, right: bytes) -> bool:
    """Raw byte equality, including a trailing newline."""
    if not isinstance(left, bytes) or not isinstance(right, bytes):
        raise TypeError("m8 bodies must be bytes")
    return left == right


def pair_of(line: str) -> tuple[str, str]:
    """Columns 0 and 1. A line with no tab raises."""
    if "\t" not in line:
        raise ValueError("m8 line has no tab")
    columns = line.split("\t")
    return columns[0], columns[1]


def coordinate_key(line: str) -> _Coordinate | None:
    """``(qseqid, sseqid, qstart, qend, sstart, send)`` when 10 columns exist."""
    columns = line.split("\t")
    if len(columns) < 10:
        return None
    return (columns[0], columns[1], columns[6], columns[7], columns[8], columns[9])


def _qseqid_of(line: str) -> str:
    tab = line.find("\t")
    return line if tab < 0 else line[:tab]


def _reordered_queries(left: list[str], right: list[str]) -> int:
    queries: list[str] = []
    seen: set[str] = set()
    for line in left + right:
        query = _qseqid_of(line)
        if query not in seen:
            seen.add(query)
            queries.append(query)
    count = 0
    for query in queries:
        left_rows = [line for line in left if _qseqid_of(line) == query]
        right_rows = [line for line in right if _qseqid_of(line) == query]
        left_at = [index for index, line in enumerate(left) if _qseqid_of(line) == query]
        right_at = [index for index, line in enumerate(right) if _qseqid_of(line) == query]
        if left_rows != right_rows or left_at != right_at:
            count += 1
    return count


def multiset_delta(stock: bytes, other: bytes) -> dict:
    """Classify the multiset symmetric difference of full lines.

    A stock-only line and an other-only line with the same coordinate key are
    one ``value_changed`` pair and contribute 2 to ``d``. When ``d`` is 0 and
    the sequences differ, ``reorder_only`` is true and ``nu`` counts queries
    whose relative order or positions changed. When ``d`` is 0 and the
    sequences match, ``nu`` is 0. Otherwise ``nu`` counts distinct qseqids in
    the missing, extra, and value-changed lines.
    """
    left = lines_of(stock)
    right = lines_of(other)
    stock_counts = Counter(left)
    other_counts = Counter(right)
    only_stock: list[str] = []
    only_other: list[str] = []
    for line, count in stock_counts.items():
        excess = count - other_counts.get(line, 0)
        if excess > 0:
            only_stock.extend([line] * excess)
    for line, count in other_counts.items():
        excess = count - stock_counts.get(line, 0)
        if excess > 0:
            only_other.extend([line] * excess)
    d = len(only_stock) + len(only_other)

    def sort_key(line: str):
        key = coordinate_key(line)
        if key is None:
            return (1, line, line)
        return (0, key, line)

    only_stock.sort(key=sort_key)
    only_other.sort(key=sort_key)
    used = [False] * len(only_other)
    buckets: dict[_Coordinate, list[int]] = {}
    for index, line in enumerate(only_other):
        key = coordinate_key(line)
        if key is not None:
            buckets.setdefault(key, []).append(index)
    missing: list[str] = []
    pairs: list[tuple[str, str]] = []
    for line in only_stock:
        key = coordinate_key(line)
        match = None
        if key is not None:
            for index in buckets.get(key, []):
                if not used[index]:
                    match = index
                    break
        if match is None:
            missing.append(line)
        else:
            used[match] = True
            pairs.append((line, only_other[match]))
    extra = [only_other[index] for index in range(len(only_other)) if not used[index]]
    missing_n = len(missing)
    extra_n = len(extra)
    changed_n = len(pairs)
    if d != missing_n + extra_n + 2 * changed_n:
        raise ValueError("d != missing + extra + 2 * value_changed")
    if d == 0 and left == right:
        reorder_only = False
        nu = 0
    elif d == 0:
        reorder_only = True
        nu = _reordered_queries(left, right)
    else:
        reorder_only = False
        ids = {_qseqid_of(line) for line in missing}
        ids.update(_qseqid_of(line) for line in extra)
        for stock_line, other_line in pairs:
            ids.add(_qseqid_of(stock_line))
            ids.add(_qseqid_of(other_line))
        nu = len(ids)
    return {
        "missing": missing_n,
        "extra": extra_n,
        "value_changed": changed_n,
        "d": d,
        "nu": nu,
        "reorder_only": reorder_only,
    }


def phi(left: bytes, right: bytes, n_query: int) -> dict:
    """Fraction of ``n_query`` whose ordered hit lines differ.

    Lines are grouped by qseqid, in file order. A query present on only one
    side differs. ``n_query`` is the denominator, not the number of queries
    that happen to have hits.
    """
    if type(n_query) is not int:
        raise TypeError("n_query must be an int")
    if n_query <= 0:
        raise ValueError("n_query must be positive")

    def grouped(data: bytes) -> dict[str, list[str]]:
        rows: dict[str, list[str]] = {}
        for line in lines_of(data):
            rows.setdefault(_qseqid_of(line), []).append(line)
        return rows

    left_rows = grouped(left)
    right_rows = grouped(right)
    numerator = 0
    seen: set[str] = set()
    for query in list(left_rows) + list(right_rows):
        if query in seen:
            continue
        seen.add(query)
        if left_rows.get(query, []) != right_rows.get(query, []):
            numerator += 1
    return {
        "numerator": numerator,
        "denominator": n_query,
        "phi": numerator / n_query,
    }


def _pairs_of(data: bytes) -> set[tuple[str, str]]:
    return {pair_of(line) for line in lines_of(data)}


def miss_spur(stock: bytes, discovery: list[bytes]) -> dict:
    """Stock pairs absent from discovery, and discovery pairs absent from stock.

    A pair is ``(qseqid, sseqid)``. Several HSP lines for one pair count once.
    A line with no tab raises.
    """
    if not isinstance(discovery, list):
        raise TypeError("discovery must be a list of m8 bodies")
    stock_pairs = _pairs_of(stock)
    found: set[tuple[str, str]] = set()
    for body in discovery:
        found.update(_pairs_of(body))
    return {
        "miss": len(stock_pairs - found),
        "spur": len(found - stock_pairs),
    }


def cell_outcome(equal: bool, refused: bool) -> str:
    """``refusal`` if refused, else ``pass`` if equal, else ``fail``."""
    if refused:
        return "refusal"
    if equal:
        return "pass"
    return "fail"


def _body(lines: list[str]) -> bytes:
    return ("\n".join(lines) + "\n").encode("utf-8")


def _synthetic() -> None:
    """Five lines: a reorder, a value change, a missing pair, and a refusal."""
    lines = [
        "q1\ts1\t100\t50\t0\t0\t1\t50\t1\t50\t1e-10\t100",
        "q1\ts1\t80\t30\t1\t0\t60\t90\t10\t40\t1e-3\t70",
        "q1\ts2\t90\t40\t1\t0\t1\t40\t10\t50\t1e-5\t80",
        "q2\ts1\t95\t30\t0\t0\t5\t35\t1\t30\t1e-8\t90",
        "q3\ts1\t99\t10\t0\t0\t1\t10\t1\t10\t1e-3\t50",
    ]
    if len(lines) != 5:
        raise AssertionError("synthetic body must be five lines")
    stock = _body(lines)
    assert lines_of(stock) == lines
    assert ordered_equal(stock, stock)
    assert not ordered_equal(stock, stock[:-1])
    assert lines_of(stock[:-1]) == lines
    same = multiset_delta(stock, stock)
    assert same == {
        "missing": 0,
        "extra": 0,
        "value_changed": 0,
        "d": 0,
        "nu": 0,
        "reorder_only": False,
    }

    reordered = _body([lines[1], lines[0], lines[2], lines[3], lines[4]])
    assert not ordered_equal(stock, reordered)
    reorder = multiset_delta(stock, reordered)
    assert reorder == {
        "missing": 0,
        "extra": 0,
        "value_changed": 0,
        "d": 0,
        "nu": 1,
        "reorder_only": True,
    }
    # Four queries in the file, three of which have hits. q1's HSP order changed.
    reorder_phi = phi(stock, reordered, 4)
    assert reorder_phi == {"numerator": 1, "denominator": 4, "phi": 0.25}

    moved = _body([lines[0], lines[1], lines[2], lines[4], lines[3]])
    moved_delta = multiset_delta(stock, moved)
    assert moved_delta["d"] == 0 and moved_delta["reorder_only"] is True
    assert moved_delta["nu"] == 2
    assert phi(stock, moved, 4)["numerator"] == 0

    scored = lines[0].split("\t")
    scored[11] = "101"
    value_changed = multiset_delta(stock, _body(["\t".join(scored), *lines[1:]]))
    assert value_changed == {
        "missing": 0,
        "extra": 0,
        "value_changed": 1,
        "d": 2,
        "nu": 1,
        "reorder_only": False,
    }
    shifted = lines[0].split("\t")
    shifted[6] = "2"
    coordinate_change = multiset_delta(stock, _body(["\t".join(shifted), *lines[1:]]))
    assert coordinate_change["value_changed"] == 0
    assert coordinate_change["missing"] == 1 and coordinate_change["extra"] == 1
    assert coordinate_change["d"] == 2

    # Two stock HSPs for (q1, s1). Discovery keeps one of them and drops (q3, s1).
    missing_pair = miss_spur(stock, [_body([lines[0], lines[2], lines[3]])])
    assert missing_pair == {"miss": 1, "spur": 0}
    one_sided = phi(stock, _body(lines[:4]), 4)
    assert one_sided == {"numerator": 1, "denominator": 4, "phi": 0.25}

    refusal = cell_outcome(True, True)
    assert refusal == "refusal"
    assert cell_outcome(False, True) == "refusal"
    assert cell_outcome(True, False) == "pass"
    assert cell_outcome(False, False) == "fail"

    bare = False
    try:
        pair_of("q1 s1")
    except ValueError:
        bare = True
    assert bare
    bare_body = False
    try:
        miss_spur(b"q1 s1\n", [])
    except ValueError:
        bare_body = True
    assert bare_body
    bad_text = False
    try:
        lines_of(b"\xff")
    except ValueError:
        bad_text = True
    assert bad_text

    print("reorder", reorder)
    print("value_changed", value_changed)
    print("missing_pair", missing_pair)
    print("refusal", refusal)


if __name__ == "__main__":
    _synthetic()
