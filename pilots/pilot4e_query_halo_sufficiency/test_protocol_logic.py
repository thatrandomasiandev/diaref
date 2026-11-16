#!/usr/bin/env python3
"""Synthetic checks of pilot 4e logic. Never invokes DIAMOND or reads pilot 4e outputs."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p4e", HERE / "query_halo_sufficiency_pilot4e.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def recs(lengths):
    return [(f"q{i}", f"q{i}", "ACDEFGHIKLMNPQRSTVWY"[i % 20] * L) for i, L in enumerate(lengths)]


class FakeDiamond:
    """Each query hits sA. Query q reports sB only if its raw 16/32 context equals that in the full file."""
    def __init__(self, full):
        self.full = full
        self.ctx = dict(zip([r[0] for r in full], p.contexts(full, 16, 32)))

    def search(self, db, query, out):
        Q = p.read_fasta(query)
        ctx = p.contexts(Q, 16, 32)
        rows = []
        for (n, _h, _s), c in zip(Q, ctx):
            rows.append(f"{n}\tsA\t1\t10\t0\t0\t20\t30\t1\t10\t1e-5\t50\n")
            if c == self.ctx[n]:
                rows.append(f"{n}\tsB\t1\t10\t0\t0\t3\t12\t1\t10\t1e-5\t50\n")
        raw = "".join(rows).encode()
        out.write_bytes(raw)
        return raw, 0.0


class Checks(unittest.TestCase):
    def test_partition_blocks_of_four(self):
        a0, a1 = p.partitions(18)
        self.assertEqual(a0, [0, 1, 2, 3, 8, 9, 10, 11, 16, 17])
        self.assertEqual(a1, [4, 5, 6, 7, 12, 13, 14, 15])

    def test_design_strict_subset_with_long_records(self):
        dz = p.design(recs([100] * 16))
        # A0 = {0..3, 8..11}; halo adds 4 (after 3), 7 (before 8), 12 (after 11)
        self.assertEqual(dz[0]["H"], [4, 7, 12])
        self.assertFalse(dz[0]["B_is_Q"]); self.assertTrue(dz[0]["A_subset_B"])
        self.assertAlmostEqual(dz[0]["rho"], 11 / 8); self.assertAlmostEqual(dz[0]["eta"], 1 - 11 / 16)

    def test_design_detects_full_cover_with_short_records(self):
        dz = p.design(recs([5] * 16))  # short records: halos traverse everything
        self.assertTrue(dz[0]["B_is_Q"] or dz[1]["B_is_Q"])

    def test_structural_check(self):
        Q = recs([100] * 16)
        dz = p.design(Q)
        self.assertEqual(p.structural_ok(Q, dz[0]["A"], dz[0]["B"]), [])
        self.assertNotEqual(p.structural_ok(Q, dz[0]["A"], dz[0]["A"]), [])  # no halo -> contexts differ

    def test_end_to_end_pass_with_fake_context_coupling(self):
        Q = recs([100] * 16)
        with tempfile.TemporaryDirectory() as tmp:
            R = p.run(FakeDiamond(Q), Q, Path(tmp) / "db", Path(tmp), p.design(Q))
            self.assertTrue(R["R_0"]["equal"]); self.assertTrue(R["R_1"]["equal"])
            self.assertFalse(R["N_0"]["equal"]); self.assertGreater(R["N_0"]["affected_queries"], 0)
            self.assertEqual(p.classify(R)[0], "PASS")

    def test_outcome_precedence(self):
        E, D = {"equal": True}, {"equal": False}
        self.assertEqual(p.classify({"R_0": E, "R_1": E, "N_0": E, "N_1": D})[0], "PASS")
        self.assertEqual(p.classify({"R_0": E, "R_1": E, "N_0": E, "N_1": E})[0], "INCONCLUSIVE")
        self.assertEqual(p.classify({"R_0": D, "R_1": E, "N_0": D, "N_1": D})[0], "KILL")

    def test_order_only_is_mismatch(self):
        c = p.compare(b"a\nb\n", b"b\na\n")
        self.assertFalse(c["equal"]); self.assertTrue(c["order_only_difference"])


if __name__ == "__main__":
    unittest.main()
