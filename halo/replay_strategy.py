"""Replay reference sets for k = 1.

The only legal k in this round is 1. Any other value raises ContractError
before the candidate map is read. Neighbors are ``fast_update.halo``
(engineering/fast_update.py). Radii are the caller's; this module does not
choose them and it does not search.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import contract  # noqa: E402
import fast_update  # noqa: E402


def k1(new, qrecs, cand, *, before, after, k=1):
    """Return ``used``, ``keep_q``, ``rep_idx``, and ``rq_idx``.

    ``used`` is the new-release index of every subject of every ``cand`` key,
    including a key that is not a query id. A subject id absent from ``new``
    raises KeyError. ``keep_q`` is the query indexes whose id ``cand.get``
    accepts, the same truth test as the indexed update. ``rep_idx`` and
    ``rq_idx`` are those sets united with ``fast_update.halo`` and sorted into
    file order.
    """
    if type(k) is not int or k != 1:
        raise contract.ContractError(f"replay k must be 1, not {k!r}")
    pos = {record[0]: index for index, record in enumerate(new)}
    used = {pos[subject] for subjects in cand.values() for subject in subjects}
    keep_q = {index for index, record in enumerate(qrecs) if cand.get(record[0])}
    rep_idx = sorted(used | fast_update.halo(new, used, before, after))
    rq_idx = sorted(keep_q | fast_update.halo(qrecs, keep_q, before, after))
    return used, keep_q, rep_idx, rq_idx
