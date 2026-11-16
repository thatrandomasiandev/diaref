#!/usr/bin/env python3
"""Synthetic checks of pilot 4c logic. Never invokes DIAMOND or reads pilot 4c outputs."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("p4c", HERE / "query_axis_pilot4c.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class FakeDiamond:
    """Query 'q2' reports its hit only when its file-order predecessor 'q1' is in the searched file."""
    def search(self, db, query, out):
        names = [r[0] for r in p.read_fasta(query)]
        rows = []
        for i, n in enumerate(names):
            rows.append(f"{n}\tsA\t1.0\t10\t0\t0\t1\t10\t1\t10\t1e-5\t50\n")
            if n == "q2" and i > 0 and names[i - 1] == "q1":
                rows.append(f"{n}\tsB\t1.0\t10\t0\t0\t3\t12\t1\t10\t1e-5\t50\n")
        raw = "".join(rows).encode()
        out.write_bytes(raw)
        return raw, 0.0


def recs(n, length=40):
    return [(f"q{i}", f"q{i}", "M" * length) for i in range(n)]


class Checks(unittest.TestCase):
    def test_partitions_fixed_and_ordered(self):
        a0, a1 = p.partitions(5)
        self.assertEqual(a0, [0, 2, 4]); self.assertEqual(a1, [1, 3])

    def test_projection_preserves_bytes_and_order(self):
        raw = b"a\tx\t1\nb\tx\t2\r\na\ty\t3\n"
        self.assertEqual(p.project(raw, {"a"}), b"a\tx\t1\na\ty\t3\n")
        self.assertEqual(p.project(raw, {"b"}), b"b\tx\t2\r\n")  # CRLF kept

    def test_compare_distinguishes_order_only(self):
        r = p.compare(b"a\nb\n", b"b\na\n")
        self.assertFalse(r["equal"]); self.assertTrue(r["order_only_difference"])
        r = p.compare(b"a\nb\n", b"a\n")
        self.assertEqual(r["missing_lines"], 1); self.assertFalse(r["order_only_difference"])
        r = p.compare(b"a\n", b"a\r\n")
        self.assertFalse(r["equal"])  # line endings matter
        r = p.compare(b"a\na\n", b"a\n")
        self.assertEqual(r["missing_lines"], 1)  # multiplicity matters

    def test_outcome_precedence(self):
        E, D = {"equal": True}, {"equal": False}
        self.assertEqual(p.classify({"H_0": E, "H_1": E, "N_0": D, "N_1": E})[0], "PASS")
        self.assertEqual(p.classify({"H_0": E, "H_1": E, "N_0": E, "N_1": E})[0], "INCONCLUSIVE")
        self.assertEqual(p.classify({"H_0": D, "H_1": E, "N_0": E, "N_1": E})[0], "KILL")
        self.assertEqual(p.classify({"H_0": E, "H_1": D, "N_0": D, "N_1": D})[0], "KILL")

    def test_end_to_end_with_fake_coupling(self):
        with tempfile.TemporaryDirectory() as tmp:
            R = p.run(FakeDiamond(), recs(6), Path(tmp) / "db", Path(tmp))
            # q2 is in A0; without q1 it loses sB, with the halo it keeps it.
            self.assertFalse(R["N_0"]["equal"]); self.assertEqual(R["N_0"]["missing_lines"], 1)
            self.assertTrue(R["H_0"]["equal"]); self.assertTrue(R["H_1"]["equal"])
            self.assertTrue(R["N_1"]["equal"])
            self.assertEqual(R["rho_0"], 2.0); self.assertTrue(R["halo_union_is_Q_0"])
            self.assertEqual(R["N_0_diagnostics"][0]["q_index"], 2)
            self.assertTrue(R["N_0_diagnostics"][0]["touches_first_16"])
            self.assertEqual(p.classify(R)[0], "PASS")

    def test_halo_traverses_short_records(self):
        Q = [("a", "a", "M" * 40), ("b", "b", "M" * 5), ("c", "c", "M" * 5), ("d", "d", "M" * 40)]
        # before-halo of d needs 16: c (6) + b (6) + a (41) -> {0,1,2}
        self.assertEqual(sorted(p.halo(Q, {3}, 16, 32)), [0, 1, 2])

    def test_controls_failed_on_command_error(self):
        class Bad(p.Diamond):
            def __init__(self): pass
        bad = Bad(); bad.bin = Path("/usr/bin/false"); bad.work = Path(".")
        with self.assertRaises(p.ControlsFailed):
            bad._run([])


if __name__ == "__main__":
    unittest.main()
