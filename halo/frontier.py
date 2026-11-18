"""Exact frontier invalidation for an already validated release index.

``ri_format.select_sets`` remains the full-signature oracle. This module does
not replace it. ``select_sets_frontier`` computes the same ``delta``,
``removed``, and ``N_rec`` while calling ``nrec.sigma`` only for retained
entries that are not certified interior to an unchanged run.

The certificate is the stream predicate in ``research/frontier/ARGUMENT.md``.
It is not a raw-window comparison, not a hash of ``sigma``, and not ``halo``.
High churn can put every retained entry on the frontier. Nothing here is a
sublinear or 3× claim.

Coordinates, for lengths ``L`` (the new release, equal to the stored old
lengths on every record of a certifying run):

    s(0) = 0
    s(i+1) = s(i) + L(i) + 1
    t(i) = s(i) + L(i)

``s(i)`` is the first residue of record ``i``. ``t(i)`` is the exclusive end
of that sequence. The separator between ``i`` and ``i+1`` is the position
``t(i)``. There is no separator before record 0 or after the last record.
Positions below 0 and at or beyond ``t(n-1)`` are file-edge positions.

A certifying run is a maximal half-open interval of new indices on which every
entry is retained, the stored lengths are equal positive ints,
``old.identities[p_i]`` equals the new digest, and old positions increase by 1. For a run whose first sequence starts at ``a`` and
whose last sequence ends at ``b``, entry ``i`` is interior when

    s(i) - before >= a  and  t(i) + after <= b.

``F`` is every retained entry that is not interior. Certification failure,
including a length disagreement, leaves the entry in ``F``.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
sys.path.insert(0, str(_ROOT / "nrec"))
sys.path.insert(0, str(_HERE))

import nrec  # noqa: E402
from contract import ContractError  # noqa: E402

__all__ = ["partition_frontier", "select_sets_frontier"]


def _radius(before: int, after: int) -> None:
    if type(before) is not int or type(after) is not int or before < 0 or after < 0:
        raise ContractError("frontier: radii must be nonnegative ints")


def _matched_length(old_length: object, new_length: object) -> bool:
    """True only when both stored lengths are the same positive int.

    Equal identity digests are assumed to imply equal sequences, hence equal
    lengths, on arrays produced by ``bind_records``. A disagreement is not
    certified: the entry stays on the frontier and is signed.
    """
    return (
        type(old_length) is int
        and type(new_length) is int
        and old_length > 0
        and new_length > 0
        and old_length == new_length
    )


def _certified(old_id: object, new_digest: object, old_length: object, new_length: object) -> tuple[bool, bool]:
    """Length match and ``old.identities[p] ==`` the new digest.

    ``load_index`` builds ``pos`` as the inverse of ``identities``. A planted
    disagreement is not certified. Both flags are false only when both fail;
    the entry is still one frontier index.
    """
    return _matched_length(old_length, new_length), old_id == new_digest


def partition_frontier(
    old,
    new_digests: list[bytes],
    new_lengths: list[int],
    *,
    before: int = 16,
    after: int = 32,
) -> dict:
    """Classify retained entries. Does not call ``sigma`` and does not hash.

    ``frontier`` and ``interior`` are increasing lists of new-release indices.
    Their union is the retained set and they are disjoint. ``old_position[i]``
    is the old index, or ``None`` when ``i`` is in ``delta``. ``removed`` is
    built from one ``set`` of the new digests.
    """
    _radius(before, after)
    if len(new_digests) != len(new_lengths):
        raise ContractError("release index: new digest and length counts differ")
    n = len(new_digests)
    old_lengths = old.lengths
    old_ids = old.identities
    if len(old_lengths) != len(old_ids):
        raise ContractError("frontier: old identity and length counts differ")
    n_old = len(old_ids)
    old_position: list[int | None] = [None] * n
    delta: set[int] = set()
    for i, digest in enumerate(new_digests):
        j = old.pos.get(digest)
        if j is None:
            delta.add(i)
            continue
        if type(j) is not int or j < 0 or j >= n_old:
            raise ContractError(f"frontier: old position {j!r} for new record {i} is out of range")
        old_position[i] = j

    frontier: list[int] = []
    interior: list[int] = []
    runs = 0
    length_breaks = 0
    identity_breaks = 0
    i = 0
    while i < n:
        j_old = old_position[i]
        if j_old is None:
            i += 1
            continue
        length_ok, identity_ok = _certified(
            old_ids[j_old], new_digests[i], old_lengths[j_old], new_lengths[i],
        )
        if not (length_ok and identity_ok):
            frontier.append(i)
            if not length_ok:
                length_breaks += 1
            if not identity_ok:
                identity_breaks += 1
            i += 1
            continue
        j = i + 1
        while j < n:
            j_next = old_position[j]
            if j_next is None or j_next != old_position[j - 1] + 1:
                break
            length_ok, identity_ok = _certified(
                old_ids[j_next], new_digests[j], old_lengths[j_next], new_lengths[j],
            )
            if not (length_ok and identity_ok):
                break
            j += 1
        runs += 1
        span = j - i
        total = 0
        for t in range(i, j):
            total += new_lengths[t]
        total += span - 1
        start = 0
        for t in range(i, j):
            end = start + new_lengths[t]
            if start - before >= 0 and end + after <= total:
                interior.append(t)
            else:
                frontier.append(t)
            start = end + 1
        i = j

    n_retained = n - len(delta)
    if len(frontier) + len(interior) != n_retained:
        raise RuntimeError("frontier partition does not cover the retained entries")
    # One construction. Not rebuilt inside the old-index scan.
    present = set(new_digests)
    removed = [k for k, digest in enumerate(old_ids) if digest not in present]
    return {
        "delta": delta,
        "removed": removed,
        "frontier": frontier,
        "interior": interior,
        "runs": runs,
        "n_retained": n_retained,
        "length_breaks": length_breaks,
        "identity_breaks": identity_breaks,
        "old_position": old_position,
    }


def select_sets_frontier(
    old,
    new_digests: list[bytes],
    new_lengths: list[int],
    *,
    before: int = 16,
    after: int = 32,
) -> dict:
    """``select_sets`` with ``sigma`` restricted to the frontier.

    Returns the qualified keys ``delta``, ``n_rec``, ``removed``, and
    ``sigma_calls``, plus the partition. ``frontier`` and ``interior`` are
    sets. ``sigma_calls`` is ``2 * |F|``, including frontier entries whose
    signatures turn out equal. ``frontier_build_s`` is the partition.
    ``signature_s`` is only the frontier comparisons. Neither is a stage wall
    and neither is a speedup.

    Complexity after the arrays exist: one expected-linear pass for positions,
    runs, and the removed set, then ``O(|F|)`` signature calls. Each call walks
    ``O(before + after)`` stream positions. ``|F|`` is at most the retained
    count. Guard failures are all in ``F`` and are not part of a certifying
    run. Inside certifying runs, positive lengths put at most
    ``r * (floor((before - 1) / 2) + floor((after - 1) / 2) + 2)`` entries on
    the frontier. That product does not bound the guard failures, and ``r``
    can equal the retained count. Loading the old index is not part of this
    function.
    """
    built = time.perf_counter()
    part = partition_frontier(old, new_digests, new_lengths, before=before, after=after)
    compared = time.perf_counter()
    sigma = nrec.sigma
    old_ids = old.identities
    old_lengths = old.lengths
    old_position = part["old_position"]
    n_rec: set[int] = set()
    sigma_calls = 0
    for i in part["frontier"]:
        j = old_position[i]
        if j is None:
            raise RuntimeError(f"frontier entry {i} has no old position")
        old_sig = sigma(old_ids, old_lengths, j, before, after)
        new_sig = sigma(new_digests, new_lengths, i, before, after)
        sigma_calls += 2
        if old_sig != new_sig:
            n_rec.add(i)
    signed = time.perf_counter()
    return {
        "delta": part["delta"],
        "n_rec": n_rec,
        "removed": part["removed"],
        "sigma_calls": sigma_calls,
        "frontier": set(part["frontier"]),
        "interior": set(part["interior"]),
        "runs": part["runs"],
        "n_retained": part["n_retained"],
        "length_breaks": part["length_breaks"],
        "identity_breaks": part["identity_breaks"],
        "frontier_build_s": compared - built,
        "signature_s": signed - compared,
    }
