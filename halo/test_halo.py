#!/usr/bin/env python3
"""Unit tests for the maintained contract checks (O7, O4/O6 preconditions, log verification) and for the
ordering of checks inside halo.update. Pure Python; no DIAMOND execution. Run: python3 -I halo/test_halo.py"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as C  # noqa: E402
import update as U  # noqa: E402

GOOD_LOG = """Block size = 2000000000
#Target sequences to report alignments for: unlimited
Algorithm: Double-indexed
Processing query block 1, reference block 1/1, shape 1/2, index chunk 1/4.
Processing query block 1, reference block 1/1, shape 2/2, index chunk 4/4.
"""


def recs(*pairs):
    return [(h.split()[0], h, s) for h, s in pairs]


class Ids(unittest.TestCase):
    def test_diamond_id(self):
        self.assertEqual(C.diamond_id("sp|P1|X_HUMAN Protein X OS=..."), "sp|P1|X_HUMAN")
        self.assertEqual(C.diamond_id("a\x01b c"), "a")
        self.assertEqual(C.diamond_id("a\tb"), "a")
        self.assertEqual(C.diamond_id("plain"), "plain")

    def test_unique_ok_and_cross_release_matches_allowed(self):
        old = recs(("a x", "MK"), ("b y", "MKV"))
        new = recs(("b y", "MKV"), ("a x", "MK"))            # same identities in another release: allowed
        C.check_records(old, "old", True); C.check_records(new, "new", True)

    def test_duplicate_query_ids(self):
        with self.assertRaisesRegex(C.ContractError, "duplicate identifier 'q1'"):
            C.check_records(recs(("q1 first", "MK"), ("q2", "MKV"), ("q1 second", "AAA")), "queries", False)

    def test_duplicate_reference_ids_within_release(self):
        with self.assertRaisesRegex(C.ContractError, "duplicate identifier"):
            C.check_records(recs(("e1 v1", "MK"), ("e1 v2", "MKV")), "release", True)

    def test_duplicate_entries(self):
        # Equal (header, sequence) implies equal id, so the id check fires first; the hash check is a backstop.
        with self.assertRaises(C.ContractError):
            C.check_records(recs(("e1 d", "MK"), ("e1 d", "MK")), "release", True)
        bad = [("e1", "e1 d", "MK"), ("e2", "e1 d", "MK")]       # ids forced distinct: id/header mismatch caught
        with self.assertRaisesRegex(C.ContractError, "differs from DIAMOND's printed id"):
            C.check_records(bad, "release", True)

    def test_parser_id_mismatch_refused(self):
        r = [("a\x01b", "a\x01b c", "MK")]                      # Python split() keeps \x01; DIAMOND cuts there
        with self.assertRaisesRegex(C.ContractError, "printed id"):
            C.check_records(r, "queries", False)

    def test_empty(self):
        with self.assertRaises(C.ContractError):
            C.check_records([("", "", "MK")], "q", False)
        with self.assertRaises(C.ContractError):
            C.check_records([("a", "a", "")], "q", False)


class Preconditions(unittest.TestCase):
    def test_bounds(self):
        C.check_preconditions(268_435_455, 1, "t")
        for db, q in ((268_435_456, 1), (0, 1), (10, 0), (10, C.BLOCK_LETTERS)):
            with self.assertRaises(C.ContractError):
                C.check_preconditions(db, q, "t")


class Logs(unittest.TestCase):
    def test_good(self):
        f = C.check_log(GOOD_LOG, "t")
        self.assertEqual((f["query_blocks"], f["ref_blocks"]), ([1], [(1, 1)]))

    def test_bad(self):
        for bad in (GOOD_LOG + "Processing query block 2, reference block 1/1, shape 1/2, index chunk 1/4.\n",
                    GOOD_LOG.replace("reference block 1/1, shape 2/2", "reference block 1/2, shape 2/2"),
                    GOOD_LOG.replace("Double-indexed", "Query-indexed"),
                    GOOD_LOG.replace("unlimited", "25"),
                    GOOD_LOG.replace("2000000000", "400000000"),
                    "\n".join(l for l in GOOD_LOG.splitlines() if not l.startswith("Processing"))):
            with self.assertRaises(C.ContractError):
                C.check_log(bad, "t")


class Configurations(unittest.TestCase):
    def test_theta_nr(self):
        self.assertEqual(C.THETA_NR, C.THETA + ["--no-ranking"])
        self.assertNotIn("--no-ranking", C.THETA)

    def test_cache_from_other_configuration_refused(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake = d / "diamond"; fake.write_text("x")
            f = d / "a.faa"; f.write_text(">e1\nMK\n")
            cache = d / "S.m8"; cache.write_text("")
            meta = {"binary_sha256": U.sha256(fake), "theta": C.THETA, "cache_sha256": U.sha256(cache),
                    "query_sha256": U.sha256(f), "stock_layout": C.check_log(GOOD_LOG, "t")}
            st = U.update(diamond=fake, old_fasta=f, new_fasta=f, query=f, cache=cache, cache_meta=meta,
                          work=d / "w", theta=C.THETA_NR)       # θ cache offered to a θ_nr update
            self.assertEqual(st["status"], "REFUSED")
            self.assertIn("binary and θ", st["reasons"][0])
            st = U.update(diamond=fake, old_fasta=f, new_fasta=f, query=f, cache=cache, cache_meta=meta,
                          work=d / "w2", theta=C.THETA + ["--max-hsps", "2"])
            self.assertIn("unsupported configuration", st["reasons"][0])


class Facts(unittest.TestCase):
    def test_verify_facts(self):
        C.verify_facts(C.check_log(GOOD_LOG, "t"), "t")
        for bad in (None, {}, dict(C.check_log(GOOD_LOG, "t"), algorithm=["Query-indexed"]),
                    dict(C.check_log(GOOD_LOG, "t"), ref_blocks=[(1, 2)])):
            with self.assertRaises(C.ContractError):
                C.verify_facts(bad, "t")


class UpdateOrdering(unittest.TestCase):
    """Identity checks must run before any search or indexed structure: with duplicate query ids the update
    refuses and never invokes DIAMOND (the 'binary' here is a non-executable placeholder)."""

    def test_refuses_before_search(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake = d / "diamond"; fake.write_text("not a binary")
            old = d / "old.faa"; old.write_text(">e1\nMKVL\n>e2\nAAGG\n")
            new = d / "new.faa"; new.write_text(">e1\nMKVL\n>e3\nWWPP\n")
            q = d / "q.faa"; q.write_text(">q1\nMKVL\n>q1 dup\nAAGG\n")
            cache = d / "S.m8"; cache.write_text("")
            meta = {"binary_sha256": U.sha256(fake), "theta": C.THETA, "cache_sha256": U.sha256(cache),
                    "query_sha256": U.sha256(q), "stock_layout": C.check_log(GOOD_LOG, "t")}
            st = U.update(diamond=fake, old_fasta=old, new_fasta=new, query=q, cache=cache, cache_meta=meta, work=d / "w")
            self.assertEqual(st["status"], "REFUSED")
            self.assertIn("duplicate identifier 'q1'", st["reasons"][0])
            self.assertFalse((d / "w" / "P_disc.faa").exists())
            js = json.loads((d / "w" / "status.json").read_text())
            self.assertEqual(js["status"], "REFUSED")
            self.assertEqual(js["refusal_kind"], "CONTRACT_REFUSAL")
            self.assertFalse(any(js["predicates"].values()))
            self.assertFalse((d / "w" / "update_output.m8").exists())

    def test_cache_without_verified_stock_layout_refused(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake = d / "diamond"; fake.write_text("x")
            f = d / "a.faa"; f.write_text(">e1\nMK\n")
            cache = d / "S.m8"; cache.write_text("")
            meta = {"binary_sha256": U.sha256(fake), "theta": C.THETA, "cache_sha256": U.sha256(cache),
                    "query_sha256": U.sha256(f)}
            for lay in (None, {"query_blocks": [1, 2]}):
                st = U.update(diamond=fake, old_fasta=f, new_fasta=f, query=f, cache=cache,
                              cache_meta=dict(meta, stock_layout=lay), work=d / f"w{lay is None}")
                self.assertEqual(st["status"], "REFUSED")
                self.assertIn("recorded layout facts", st["reasons"][0])

    def test_cache_binding(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            fake = d / "diamond"; fake.write_text("x")
            f = d / "a.faa"; f.write_text(">e1\nMK\n")
            cache = d / "S.m8"; cache.write_text("")
            st = U.update(diamond=fake, old_fasta=f, new_fasta=f, query=f, cache=cache,
                          cache_meta={"binary_sha256": "0" * 64, "theta": C.THETA}, work=d / "w")
            self.assertEqual(st["status"], "REFUSED")
            self.assertIn("binary and θ", st["reasons"][0])


if __name__ == "__main__":
    unittest.main(verbosity=1)
