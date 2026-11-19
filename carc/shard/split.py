#!/usr/bin/env python3
"""Registered cuts for the exact-sharding pilot.

This module does not search. It imports the frozen helpers and does not
reimplement them. Letter totals are sums of sequence lengths, with no
separators. The halo walk stays inside ``fast_update.halo``.

Success JSON has ``outcome`` ``"cuts"``, ``n``, ``L``, ``reference_md5``,
``pairs_sha256``, and ``tolerance``. ``natural`` and ``targeted`` each map
``"2"``, ``"4"``, and ``"8"`` to an object with ``boundaries`` (k-1 indices),
``ranges`` (k half-open shards ``[start, end)``), ``shard_letters``, and
``adjacent_n`` (one count per boundary, same order as ``boundaries``).
Targeted objects also have ``h`` (one integer per boundary) and ``sum_h``
(the sum of those integers, not a unique-pair count).

``dependency_cut`` does not call ``halo``. Its JSON has ``outcome``
``"dependency"``, sorted ``boundaries``, ``k_dep``, ``M``, ``chi_cut``,
``unrecovered``, and ``sides``.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

Record = tuple[str, str, str]

BEFORE = 16
AFTER = 32
KS = (2, 4, 8)
TOLERANCE = "abs(prefix[i] - prefix[b]) * 20 <= prefix[b]"

REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
REFERENCE_N = 575748
OLD_RELEASE_N = 574627

PAIRS = Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8")
PAIRS_SHA256 = "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a"


class PinError(Exception):
    """A pinned path, digest, record count, contract, or m8 line failed."""


class Finding(Exception):
    """A cut is not registrable. ``payload`` is the JSON object to write."""

    def __init__(self, payload: dict) -> None:
        super().__init__(payload["problem"])
        self.payload = payload


def _install_import_path() -> None:
    root = Path(__file__).resolve().parents[2]
    entries = [str(root), str(root / "engineering"), str(root / "halo")]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries


_install_import_path()

import fast_update as F  # noqa: E402
from halo import contract  # noqa: E402


def letter_total(records: Sequence[Record]) -> int:
    """Sum of sequence lengths. No separators."""
    return sum(len(sequence) for _rec_id, _header, sequence in records)


def halo_indices(records: Sequence[Record], keep: set[int]) -> set[int]:
    """Indices outside ``keep`` within the frozen radii 16 and 32."""
    return F.halo(records, keep, BEFORE, AFTER)


def group_ranges(n_query: int, g: int) -> list[tuple[int, int]]:
    """Contiguous groups covering ``[0, n_query)``.

    Sizes differ by at most one. Earlier groups are the larger ones.
    """
    if isinstance(n_query, bool) or not isinstance(n_query, int):
        raise TypeError("n_query must be an integer")
    if isinstance(g, bool) or not isinstance(g, int):
        raise TypeError("g must be an integer")
    if n_query < 0:
        raise ValueError(f"n_query must be non-negative, got {n_query}")
    if g <= 0:
        raise ValueError(f"g must be positive, got {g}")
    base, remainder = divmod(n_query, g)
    ranges: list[tuple[int, int]] = []
    start = 0
    for index in range(g):
        width = base + (1 if index < remainder else 0)
        ranges.append((start, start + width))
        start += width
    return ranges


def replay_letters(records: Sequence[Record], indices: Iterable[int]) -> int:
    """Sum of sequence lengths at ``indices``. No separators. Duplicates count again."""
    n = len(records)
    total = 0
    for index in indices:
        if isinstance(index, bool) or not isinstance(index, int):
            raise TypeError(f"record index {index!r} is not an integer")
        if index < 0 or index >= n:
            raise IndexError(f"record index {index} outside 0..{n - 1}")
        total += len(records[index][2])
    return total


def _letter_prefix(records: Sequence[Record]) -> list[int]:
    prefix = [0]
    total = 0
    for record in records:
        total += len(record[2])
        prefix.append(total)
    return prefix


def _require_int_index(name: str, value: int, n: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if not 1 <= value <= n - 1:
        raise Finding({
            "outcome": "FINDING",
            "problem": f"{name} {value} is outside 1..{n - 1}",
            "boundary": value,
        })
    return value


def natural_boundaries(prefix: Sequence[int], k: int) -> list[int]:
    """Independent indices ``i`` minimizing ``|k*prefix[i] - s*L|``, smaller ``i`` on a tie."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k must be an integer")
    if k < 2:
        raise ValueError(f"k must be at least 2, got {k}")
    n = len(prefix) - 1
    if n < 2:
        raise Finding({
            "outcome": "FINDING",
            "problem": f"natural boundaries for k={k} have no interior index",
            "rule": "natural",
            "k": k,
            "boundaries": [],
        })
    total = prefix[n]
    chosen: list[int] = []
    for s in range(1, k):
        best_i = 1
        best_abs = abs(k * prefix[1] - s * total)
        for i in range(2, n):
            current = abs(k * prefix[i] - s * total)
            if current < best_abs:
                best_abs = current
                best_i = i
        chosen.append(best_i)
    return chosen


def _strictly_increasing(values: Sequence[int]) -> bool:
    return all(values[i] < values[i + 1] for i in range(len(values) - 1))


def adjacent_singleton(records: Sequence[Record], boundary: int) -> set[int]:
    """Indices on the other side of ``boundary`` from each singleton halo."""
    n = len(records)
    boundary = _require_int_index("boundary", boundary, n)
    right = {j for j in halo_indices(records, {boundary - 1}) if j >= boundary}
    left = {j for j in halo_indices(records, {boundary}) if j < boundary}
    return right | left


def contiguous_halos(records: Sequence[Record], boundary: int) -> tuple[set[int], set[int]]:
    """``F.halo`` of the full left prefix and of the full right suffix."""
    n = len(records)
    boundary = _require_int_index("boundary", boundary, n)
    left_prefix = halo_indices(records, set(range(boundary)))
    right_suffix = halo_indices(records, set(range(boundary, n)))
    return left_prefix, right_suffix


def checked_adjacent(records: Sequence[Record], boundary: int, rule: str, k: int) -> set[int]:
    """Singleton reduction, required equal to the two contiguous halos.

    The left-prefix halo equals the singleton spill at or to the right of the
    boundary. The right-suffix halo equals the singleton spill to the left.
    Those two pieces are disjoint, so this is equality of the unions as well.
    """
    n = len(records)
    boundary = _require_int_index("boundary", boundary, n)
    right = {j for j in halo_indices(records, {boundary - 1}) if j >= boundary}
    left = {j for j in halo_indices(records, {boundary}) if j < boundary}
    left_prefix, right_suffix = contiguous_halos(records, boundary)
    if left_prefix != right or right_suffix != left:
        raise Finding({
            "outcome": "FINDING",
            "problem": "singleton reduction differs from the contiguous halo",
            "rule": rule,
            "k": k,
            "boundary": boundary,
            "left_prefix_equals_singleton": left_prefix == right,
            "right_suffix_equals_singleton": right_suffix == left,
            "singleton_n": len(right | left),
            "contiguous_n": len(left_prefix | right_suffix),
        })
    return right | left


def _within_tolerance(prefix: Sequence[int], index: int, boundary: int) -> bool:
    return abs(prefix[index] - prefix[boundary]) * 20 <= prefix[boundary]


def _h_at(records: Sequence[Record], boundary: int, pair_counts: dict[str, int]) -> int:
    adjacent = adjacent_singleton(records, boundary)
    return sum(pair_counts.get(records[j][0], 0) for j in adjacent)


def targeted_boundary(
    records: Sequence[Record],
    prefix: Sequence[int],
    boundary: int,
    pair_counts: dict[str, int],
) -> int:
    """Index inside the registered tolerance maximizing ``h``, then closer, then smaller."""
    n = len(prefix) - 1
    boundary = _require_int_index("natural boundary", boundary, n)
    lo = boundary
    while lo > 1 and _within_tolerance(prefix, lo - 1, boundary):
        lo -= 1
    hi = boundary
    while hi < n - 1 and _within_tolerance(prefix, hi + 1, boundary):
        hi += 1
    best_i = boundary
    best_key: tuple[int, int, int] | None = None
    for index in range(lo, hi + 1):
        if not _within_tolerance(prefix, index, boundary):
            continue
        height = _h_at(records, index, pair_counts)
        key = (-height, abs(prefix[index] - prefix[boundary]), index)
        if best_key is None or key < best_key:
            best_key = key
            best_i = index
    return best_i


def _ranges(n: int, boundaries: Sequence[int]) -> list[tuple[int, int]]:
    edges = [0, *boundaries, n]
    return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]


def _reject_unordered(rule: str, failed: list[dict]) -> None:
    if not failed:
        return
    raise Finding({
        "outcome": "FINDING",
        "problem": f"{rule} boundaries are not strictly increasing",
        "rule": rule,
        "boundaries": failed,
    })


def _pack(
    records: Sequence[Record],
    prefix: Sequence[int],
    rule: str,
    k: int,
    boundaries: Sequence[int],
    pair_counts: dict[str, int] | None,
) -> dict:
    n = len(records)
    ranges = _ranges(n, boundaries)
    letters = [prefix[end] - prefix[start] for start, end in ranges]
    if sum(letters) != prefix[n]:
        raise RuntimeError("shard letter totals do not sum to L")
    adjacent_n: list[int] = []
    heights: list[int] = []
    for boundary in boundaries:
        adjacent = checked_adjacent(records, boundary, rule, k)
        adjacent_n.append(len(adjacent))
        if pair_counts is not None:
            heights.append(sum(pair_counts.get(records[j][0], 0) for j in adjacent))
    payload: dict = {
        "k": k,
        "boundaries": list(boundaries),
        "ranges": [[start, end] for start, end in ranges],
        "shard_letters": letters,
        "adjacent_n": adjacent_n,
    }
    if pair_counts is not None:
        payload["h"] = heights
        payload["sum_h"] = sum(heights)
    return payload


def _read_pinned(path: Path, label: str) -> bytes:
    if not path.is_file():
        raise PinError(f"{label} missing: {path}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise PinError(f"{label} unreadable: {path}: {exc}") from exc


def load_reference() -> list[Record]:
    raw = _read_pinned(REFERENCE, "reference")
    got = hashlib.md5(raw).hexdigest()
    if got != REFERENCE_MD5:
        raise PinError(f"reference md5 {got}")
    records = F.read_fasta_fast(REFERENCE)
    if len(records) != REFERENCE_N:
        note = ""
        if len(records) == OLD_RELEASE_N:
            note = "; 574627 is the old release and is not this file"
        raise PinError(f"reference records {len(records)}{note}")
    try:
        contract.check_records(records, "reference", hashes=True)
    except contract.ContractError as exc:
        raise PinError(str(exc)) from exc
    return records


def load_pair_counts() -> dict[str, int]:
    raw = _read_pinned(PAIRS, "pairs")
    got = hashlib.sha256(raw).hexdigest()
    if got != PAIRS_SHA256:
        raise PinError(f"pairs sha256 {got}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PinError(f"pairs encoding: {exc}") from exc
    seen: dict[str, set[str]] = {}
    for number, line in enumerate(text.splitlines(), 1):
        columns = line.split("\t")
        if len(columns) < 2:
            raise PinError(f"pairs short line {number}")
        query_id, subject_id = columns[0], columns[1]
        queries = seen.get(subject_id)
        if queries is None:
            seen[subject_id] = {query_id}
        else:
            queries.add(query_id)
    return {subject_id: len(queries) for subject_id, queries in seen.items()}


def compute() -> dict:
    records = load_reference()
    prefix = _letter_prefix(records)
    if prefix[-1] != letter_total(records):
        raise RuntimeError("letter prefix does not match letter_total")
    pair_counts = load_pair_counts()
    n = len(records)
    natural_chosen = {k: natural_boundaries(prefix, k) for k in KS}
    _reject_unordered("natural", [
        {"k": k, "boundaries": bounds}
        for k, bounds in natural_chosen.items()
        if not _strictly_increasing(bounds)
    ])
    natural = {
        str(k): _pack(records, prefix, "natural", k, bounds, None)
        for k, bounds in natural_chosen.items()
    }
    targeted_chosen: dict[int, list[int]] = {}
    for k, bounds in natural_chosen.items():
        targeted_chosen[k] = [
            targeted_boundary(records, prefix, boundary, pair_counts) for boundary in bounds
        ]
    _reject_unordered("targeted", [
        {"k": k, "boundaries": bounds}
        for k, bounds in targeted_chosen.items()
        if not _strictly_increasing(bounds)
    ])
    targeted = {
        str(k): _pack(records, prefix, "targeted", k, bounds, pair_counts)
        for k, bounds in targeted_chosen.items()
    }
    return {
        "outcome": "cuts",
        "n": n,
        "L": prefix[-1],
        "reference_path": str(REFERENCE),
        "reference_md5": REFERENCE_MD5,
        "pairs_path": str(PAIRS),
        "pairs_sha256": PAIRS_SHA256,
        "tolerance": TOLERANCE,
        "natural": natural,
        "targeted": targeted,
    }


def write_json(path: Path, payload: dict) -> None:
    text = json.dumps(payload, indent=2) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def main(argv: Sequence[str]) -> int:
    if len(argv) != 2:
        print("usage: python3 -I carc/shard/split.py OUTPUT_JSON", file=sys.stderr)
        return 2
    out = Path(argv[1])
    try:
        payload = compute()
    except PinError as exc:
        write_json(out, {"outcome": "INVALID_INPUT", "problem": str(exc)})
        print(f"INVALID_INPUT {exc}", file=sys.stderr)
        return 2
    except Finding as exc:
        write_json(out, exc.payload)
        print(exc.payload["problem"], file=sys.stderr)
        return 1
    write_json(out, payload)
    return 0


_ABLATION = Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248")
_DEPENDENCY_WORKLOADS = ("TE", "W1")


def _m8_pairs(path: Path, label: str, digest: str | None = None) -> set[tuple[str, str]]:
    """Distinct ``(qseqid, sseqid)`` pairs. A short line is a pin failure."""
    raw = _read_pinned(path, label)
    if digest is not None:
        got = hashlib.sha256(raw).hexdigest()
        if got != digest:
            raise PinError(f"{label} sha256 {got}")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PinError(f"{label} encoding: {exc}") from exc
    pairs: set[tuple[str, str]] = set()
    for number, line in enumerate(text.splitlines(), 1):
        columns = line.split("\t")
        if len(columns) < 2:
            raise PinError(f"{label} short line {number}")
        pairs.add((columns[0], columns[1]))
    return pairs


def _header_ids(path: Path, label: str) -> set[str]:
    """First token after ``>`` on each header line."""
    raw = _read_pinned(path, label)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PinError(f"{label} encoding: {exc}") from exc
    found: set[str] = set()
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith(">"):
            continue
        token = line[1:].split()
        if not token:
            raise PinError(f"{label} empty header line {number}")
        found.add(token[0])
    return found


def _dependency_index(
    workload: str,
    subject: str,
    position: dict[str, int],
    replay_ids: set[str],
) -> int:
    """Reference index of ``subject``. It must also head that workload's U-E replay."""
    index = position.get(subject)
    if index is None:
        raise PinError(f"{workload} subject {subject!r} is not a reference id")
    if subject not in replay_ids:
        raise PinError(f"{workload} subject {subject!r} is not a U-E P_rep header")
    return index


def dependency_cut() -> dict:
    """Boundaries placed by restored neighbors of stock pairs missing from U-E.

    ``M`` is the union, over TE and W1 only, of the ``(qseqid, sseqid)`` pairs
    present in that workload's stock and absent from its U-E body. A restored
    id is a header id of the full-on ``P_rep.faa`` absent from the U-E
    ``P_rep.faa`` of the same workload.

    ``e`` is the id of reference record ``i`` and a header in that workload's
    U-E replay. The left side is restored when ``i > 0`` and the reference id
    at ``i - 1`` is restored; it places boundary ``i``. The right side is
    restored when ``i + 1`` is in range and the reference id at ``i + 1`` is
    restored; it places boundary ``i + 1``. A pair with neither side restored
    is unrecovered. This does not call ``halo``. ``chi_cut`` counts members of
    ``M`` for which at least one boundary was placed. A pair that occurs in
    both workloads is one member of ``M``.
    """
    records = load_reference()
    ids = [record[0] for record in records]
    n = len(ids)
    position = {identifier: index for index, identifier in enumerate(ids)}
    sides: list[dict] = []
    boundaries: set[int] = set()
    recovered: set[tuple[str, str]] = set()
    for workload in _DEPENDENCY_WORKLOADS:
        root = _ABLATION / workload
        stock = root / "stock_F1" / "out.m8"
        digest = PAIRS_SHA256 if stock == PAIRS else None
        stock_pairs = _m8_pairs(stock, f"{workload} stock", digest)
        body_pairs = _m8_pairs(
            root / "arms" / "U-E" / "update_output.m8",
            f"{workload} U-E body",
        )
        full_ids = _header_ids(root / "arms" / "U" / "P_rep.faa", f"{workload} full-on P_rep")
        replay_ids = _header_ids(
            root / "arms" / "U-E" / "P_rep.faa",
            f"{workload} U-E P_rep",
        )
        restored = full_ids - replay_ids
        for query, subject in sorted(stock_pairs - body_pairs):
            index = _dependency_index(workload, subject, position, replay_ids)
            left = index > 0 and ids[index - 1] in restored
            right = index + 1 < n and ids[index + 1] in restored
            if left:
                boundaries.add(index)
            if right:
                boundaries.add(index + 1)
            if left or right:
                recovered.add((query, subject))
            sides.append({
                "workload": workload,
                "q": query,
                "e": subject,
                "i": index,
                "left": left,
                "right": right,
            })
    members: dict[tuple[str, str], list[dict]] = {}
    for side in sides:
        members.setdefault((side["q"], side["e"]), []).append(side)
    chi_cut = 0
    unrecovered: list[dict] = []
    for query, subject in sorted(members):
        group = members[(query, subject)]
        if (query, subject) in recovered:
            chi_cut += 1
            continue
        unrecovered.append({
            "q": query,
            "e": subject,
            "i": group[0]["i"],
            "workloads": [side["workload"] for side in group],
        })
    ordered = sorted(boundaries)
    return {
        "outcome": "dependency",
        "boundaries": ordered,
        "k_dep": len(ordered) + 1,
        "M": len(members),
        "chi_cut": chi_cut,
        "unrecovered": unrecovered,
        "sides": sides,
    }


def _write_dependency(argv: Sequence[str]) -> int:
    if len(argv) != 3 or argv[1] != "dependency":
        print(
            "usage: python3 -I carc/shard/split.py dependency OUTPUT_JSON",
            file=sys.stderr,
        )
        return 2
    out = Path(argv[2])
    try:
        payload = dependency_cut()
    except PinError as exc:
        write_json(out, {"outcome": "INVALID_INPUT", "problem": str(exc)})
        print(f"INVALID_INPUT {exc}", file=sys.stderr)
        return 2
    write_json(out, payload)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "dependency":
        sys.exit(_write_dependency(sys.argv))
    sys.exit(main(sys.argv))
