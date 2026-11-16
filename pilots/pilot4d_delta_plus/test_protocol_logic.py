#!/usr/bin/env python3
"""Synthetic checks of pilot 4d logic. Never invokes DIAMOND or reads pilot 4d outputs."""
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p4d", HERE / "delta_plus_pilot4d.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def recs(n, L=60):
    return [(f"e{i}", f"e{i} d", "ACDEFGHIKLMNPQRSTVWY"[i % 20] * L) for i in range(n)]


class Checks(unittest.TestCase):
    def test_deletion_every_eighth(self):
        E0 = recs(17)
        keep, E1 = p.deletion_update(E0)
        self.assertEqual(keep, [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 16])
        self.assertEqual([e[0] for e in E1], [f"e{i}" for i in keep])

    def test_delta_empty_and_neighbors_changed(self):
        E0 = recs(17)
        _, E1 = p.deletion_update(E0)
        d = p.diff(E0, E1, 16, 32)
        self.assertEqual(d["delta"], set())
        N = sorted(E1[i][0] for i in d["nchanged"])
        # neighbors of deleted e7 and e15: e6, e8, e14, e16
        self.assertEqual(N, ["e14", "e16", "e6", "e8"])

    def test_pairs_ignore_values(self):
        raw = b"q1\ts1\t99\t1e-5\nq1\ts1\t98\t2e-5\nq2\ts3\t1\t1\n"
        self.assertEqual(p.pairs(raw), {("q1", "s1"), ("q2", "s3")})

    def test_selection_and_outcomes(self):
        K = {("q", "a"), ("q", "b"), ("q", "gone")}
        T = {("q", "a"), ("q", "b"), ("q", "n")}           # (q, n) newly appears on neighbor-changed n
        E1 = {"a", "b", "n"}
        N = {"n", "b"}
        F_good = {("q", "n"), ("q", "b")}
        C_d, C_p, M_d, M_p = p.selection(K, T, E1, N, F_good)
        self.assertEqual(M_d, {("q", "n")}); self.assertEqual(M_p, set())
        self.assertEqual(p.classify(M_d, M_p)[0], "PASS")
        # Discovery that misses b (cached pair on N subject is dropped from C_plus) -> KILL
        _, _, M_d2, M_p2 = p.selection(K, T, E1, N, {("q", "n")})
        self.assertEqual(M_p2, {("q", "b")}); self.assertEqual(p.classify(M_d2, M_p2)[0], "KILL")
        # Nothing new appears -> INCONCLUSIVE
        _, _, M_d3, M_p3 = p.selection(K, {("q", "a")}, E1, N, set())
        self.assertEqual(p.classify(M_d3, M_p3)[0], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
