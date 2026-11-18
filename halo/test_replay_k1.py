#!/usr/bin/env python3
"""k = 1 replay indexes.

NOT EXECUTED. Do not treat an import of this file as a pass. The cases call
``replay_strategy.k1`` and, for the empty-query refusal, ``check_preconditions``.
They do not publish. Candidate maps are passed through as built: keys absent
from the query file stay, and a missing subject is not dropped.
"""
from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "halo"))

import contract  # noqa: E402
import fast_update  # noqa: E402
import replay_strategy  # noqa: E402


def record(identifier: str, sequence: str):
    return (identifier, identifier, sequence)


def recomputed(new, qrecs, cand, before, after):
    """The index sets, from ``fast_update.halo`` on the original lists."""
    pos = {item[0]: index for index, item in enumerate(new)}
    used = {pos[subject] for subjects in cand.values() for subject in subjects}
    keep_q = {index for index, item in enumerate(qrecs) if cand.get(item[0])}
    rep_idx = sorted(used | fast_update.halo(new, used, before, after))
    rq_idx = sorted(keep_q | fast_update.halo(qrecs, keep_q, before, after))
    return used, keep_q, rep_idx, rq_idx


class ReplayK1(unittest.TestCase):
    def test_orphan_key_keeps_its_subject(self):
        new = [record("s0", "ACDEFGHIK")]
        qrecs = [record("q0", "M")]
        cand = {"orphan": {"s0"}}
        used, keep_q, rep_idx, rq_idx = replay_strategy.k1(
            new, qrecs, cand, before=16, after=32, k=1,
        )
        self.assertEqual(cand, {"orphan": {"s0"}})
        self.assertEqual(used, {0})
        self.assertEqual(keep_q, set())
        self.assertEqual(rep_idx, [0])
        self.assertEqual(rq_idx, [])

    def test_orphan_zero_query_letters_refuse(self):
        new = [record("s0", "ACDEFGHIK")]
        qrecs = [record("q0", "M")]
        cand = {"orphan": {"s0"}}
        _used, _keep_q, rep_idx, rq_idx = replay_strategy.k1(
            new, qrecs, cand, before=16, after=32,
        )
        rep_letters = sum(len(new[i][2]) for i in rep_idx)
        query_letters = sum(len(qrecs[i][2]) for i in rq_idx)
        self.assertGreater(rep_letters, 0)
        self.assertEqual(query_letters, 0)
        with self.assertRaisesRegex(contract.ContractError, "query letters"):
            contract.check_preconditions(rep_letters, query_letters, "replay")

    def test_empty_cand(self):
        new = [record("s0", "ACDE"), record("s1", "MMMM")]
        qrecs = [record("q0", "KK")]
        used, keep_q, rep_idx, rq_idx = replay_strategy.k1(
            new, qrecs, {}, before=16, after=32,
        )
        self.assertEqual((used, keep_q, rep_idx, rq_idx), (set(), set(), [], []))

    def test_missing_subject_raises_keyerror(self):
        new = [record("s0", "ACDE")]
        qrecs = [record("q0", "M")]
        cand = {"q0": {"no-such-subject"}}
        with self.assertRaises(KeyError):
            replay_strategy.k1(new, qrecs, cand, before=16, after=32, k=1)
        self.assertEqual(cand, {"q0": {"no-such-subject"}})

    def test_k_other_than_one_raises(self):
        new = [record("s0", "ACDE")]
        qrecs = [record("q0", "M")]
        cand = {"q0": {"missing-subject"}}
        for bad in (2, True, 1.0):
            with self.assertRaises(contract.ContractError):
                replay_strategy.k1(new, qrecs, cand, before=16, after=32, k=bad)
        self.assertEqual(cand, {"q0": {"missing-subject"}})

    def test_two_queries_match_recomputed_file_order(self):
        # Length 50 makes one neighbor enough at radii 16 and 32, and leaves
        # a gap so file order is not range(n).
        new = [record(f"s{i}", ("ACDEFGHIKLMNPQRSTVWY" * 3)[:50]) for i in range(6)]
        qrecs = [record("q0", "M" * 50), record("q1", "K" * 50), record("q2", "V" * 50)]
        cand = {"q0": {"s0"}, "q2": {"s5"}}
        before, after = 16, 32
        expected = recomputed(new, qrecs, cand, before, after)
        self.assertEqual(expected[2], [0, 1, 4, 5])
        self.assertEqual(expected[3], [0, 1, 2])
        self.assertEqual(expected[2], sorted(expected[2]))
        self.assertEqual(expected[3], sorted(expected[3]))
        got = replay_strategy.k1(new, qrecs, cand, before=before, after=after)
        explicit = replay_strategy.k1(new, qrecs, cand, before=before, after=after, k=1)
        self.assertEqual(got, expected)
        self.assertEqual(explicit, expected)
        self.assertEqual(cand, {"q0": {"s0"}, "q2": {"s5"}})
        wide = recomputed(new, qrecs, cand, 1000, 1000)
        self.assertEqual(
            replay_strategy.k1(new, qrecs, cand, before=1000, after=1000),
            wide,
        )
        self.assertNotEqual(wide[2], expected[2])

    def test_update_selection_default_is_full(self):
        import ri_update
        default = inspect.signature(ri_update.update).parameters["selection"].default
        self.assertEqual(default, "full")


if __name__ == "__main__":
    unittest.main()
