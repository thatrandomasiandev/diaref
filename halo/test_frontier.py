#!/usr/bin/env python3
"""Differential tests for frontier invalidation.

NOT EXECUTED in the preparation that added this file. Do not run it on the Mac.
The CARC protocol runs ``python3 -I halo/test_frontier.py`` on a compute node.

Oracle for radii 16 and 32: ``ri_format.select_sets``, checked against a direct
``nrec.sigma`` loop. Other radii use that loop only, because ``select_sets``
hardcodes 16 and 32. A pass is set equality of delta, removed, and N_rec, plus
``N_rec ⊆ F``. Counts are not the pass condition. Identical inputs do not by
themselves show that an edge entry was signed; those cases also record the
new-side indices passed to ``sigma``.
"""
from __future__ import annotations

import inspect
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(ROOT / "halo"))

import contract  # noqa: E402
import frontier  # noqa: E402
import nrec  # noqa: E402
import ri_format  # noqa: E402

SEED = 20261117
TRIALS = 500
B, A = 16, 32


def seq(tag: str, n: int) -> str:
    rng = random.Random(tag)
    alphabet = "ACDEFGHIKLMNPQRSTVWY"
    return "".join(rng.choice(alphabet) for _ in range(n))


def rec(ident: str, sequence: str, header: str | None = None):
    return (ident, ident if header is None else header, sequence)


def acceptable(records) -> bool:
    if any(contract.diamond_id(header) != ident or not ident or not sequence
           for ident, header, sequence in records):
        return False
    if len({ident for ident, _header, _sequence in records}) != len(records):
        return False
    hashes = [contract.entry_hash(header, sequence) for _ident, header, sequence in records]
    return len(set(hashes)) == len(hashes)


def materials(records):
    _ids, digests, lengths = ri_format.bind_records(records, "release")
    pos: dict[bytes, int] = {}
    for k, digest in enumerate(digests):
        j = pos.setdefault(digest, k)
        if j != k:
            raise AssertionError(f"duplicate digest in a test release at {j} and {k}")
    index = ri_format.ReleaseIndex(
        identities=digests,
        lengths=list(lengths),
        pos=pos,
        source_sha256="0" * 64,
        source_suffix_gz=False,
        n=len(digests),
    )
    return index, digests, list(lengths)


def oracle(old, new_digests, new_lengths, before: int, after: int):
    delta: set[int] = set()
    n_rec: set[int] = set()
    for i, digest in enumerate(new_digests):
        j = old.pos.get(digest)
        if j is None:
            delta.add(i)
            continue
        old_sig = nrec.sigma(old.identities, old.lengths, j, before, after)
        new_sig = nrec.sigma(new_digests, new_lengths, i, before, after)
        if old_sig != new_sig:
            n_rec.add(i)
    present = set(new_digests)
    removed = [k for k, digest in enumerate(old.identities) if digest not in present]
    return delta, n_rec, removed


class Differential(unittest.TestCase):
    def compare(self, old_recs, new_recs, before=B, after=A, old_index=None):
        if old_index is None:
            old, _old_d, _old_l = materials(old_recs)
        else:
            old = old_index
        _ids, new_d, new_l = ri_format.bind_records(new_recs, "new release")
        delta, n_rec, removed = oracle(old, new_d, new_l, before, after)
        if before == B and after == A:
            full = ri_format.select_sets(old, new_d, new_l)
            self.assertEqual(full["delta"], delta)
            self.assertEqual(full["n_rec"], n_rec)
            self.assertEqual(full["removed"], removed)
            self.assertEqual(full["sigma_calls"], 2 * (len(new_d) - len(delta)))
        got = frontier.select_sets_frontier(old, new_d, new_l, before=before, after=after)
        self.assertEqual(got["delta"], delta)
        self.assertEqual(got["n_rec"], n_rec)
        self.assertEqual(got["removed"], removed)
        self.assertTrue(set(n_rec) <= got["frontier"])
        self.assertTrue(got["n_rec"] <= got["frontier"])
        self.assertTrue(got["frontier"].isdisjoint(got["interior"]))
        retained = {i for i in range(len(new_d)) if i not in delta}
        self.assertEqual(got["frontier"] | got["interior"], retained)
        self.assertEqual(got["sigma_calls"], 2 * len(got["frontier"]))
        self.assertEqual(got["n_retained"], len(retained))
        if old_index is None:
            self.assertEqual(got["length_breaks"], 0)
            self.assertEqual(got["identity_breaks"], 0)
        part = frontier.partition_frontier(old, new_d, new_l, before=before, after=after)
        self.assertEqual(part["frontier"], sorted(got["frontier"]))
        self.assertEqual(part["interior"], sorted(got["interior"]))
        return got, old, new_d, new_l

    def signed_new(self, old, new_d, new_l, before=B, after=A):
        seen: list[int] = []
        real = nrec.sigma

        def wrapped(ids, lens, i, before=B, after=A):
            if ids is new_d:
                seen.append(i)
            return real(ids, lens, i, before, after)

        nrec.sigma = wrapped
        try:
            got = frontier.select_sets_frontier(old, new_d, new_l, before=before, after=after)
        finally:
            nrec.sigma = real
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(set(seen), got["frontier"])
        self.assertTrue(got["interior"].isdisjoint(seen))
        return got

    def test_identical_long_records_skip_the_middle(self):
        # Length 60. Starts 0, 61, 122, 183, 244. Ends 60, 121, 182, 243, 304.
        # Index 1, 2, 3 satisfy s-16 >= 0 and t+32 <= 304. The two edges do not.
        recs = [rec(name, seq(name, 60)) for name in "apxsz"]
        got, old, new_d, new_l = self.compare(recs, list(recs))
        self.assertEqual(got["interior"], {1, 2, 3})
        self.assertEqual(got["frontier"], {0, 4})
        self.assertEqual(got["n_rec"], set())
        self.assertEqual(got["sigma_calls"], 4)
        self.assertLess(got["sigma_calls"], 2 * len(recs))
        self.signed_new(old, new_d, new_l)
        edge = nrec.parse_sigma(nrec.sigma(new_d, new_l, 0, B, A))[0]
        self.assertEqual(edge, [("E", 16)])

    def test_exact_radius_boundary_on_length_one_records(self):
        # 25 length-1 records. s(k)=2k, t(k)=2k+1, b=49.
        # 2k >= 16 and 2k+33 <= 49 iff k == 8. Only index 8 is interior.
        recs = [rec(f"s{k:02d}", "A") for k in range(25)]
        got, old, new_d, new_l = self.compare(recs, list(recs))
        self.assertEqual(got["interior"], {8})
        self.assertEqual(got["runs"], 1)
        self.assertEqual(got["sigma_calls"], 48)
        self.signed_new(old, new_d, new_l)
        edited = list(recs)
        edited[0] = rec("s00", "C")
        got_edit, *_ = self.compare(recs, edited)
        self.assertIn(0, got_edit["delta"])
        self.assertIn(8, got_edit["frontier"])
        self.assertIn(8, got_edit["n_rec"])
        self.assertNotIn(8, got_edit["interior"])

    def test_separator_and_edge_boundary(self):
        # Two length-5 records. b = 11. Index 1 with before=6 starts at 0,
        # so the before window is exactly record 0 plus the separator. after=0
        # makes the right side vacuous. before=7 includes one edge position.
        pair = [rec("a", "ACDEF"), rec("b", "GHIKL")]
        got, old, new_d, new_l = self.compare(pair, list(pair), before=6, after=0)
        self.assertEqual(got["interior"], {1})
        self.assertEqual(got["frontier"], {0})
        before_segs, after_segs = nrec.parse_sigma(nrec.sigma(new_d, new_l, 1, 6, 0))
        self.assertEqual(after_segs, [])
        self.assertEqual([seg[0] for seg in before_segs], ["R", "S"])
        self.assertFalse(any(seg[0] == "E" for seg in before_segs))
        self.signed_new(old, new_d, new_l, before=6, after=0)

        got7, *_rest = self.compare(pair, list(pair), before=7, after=0)
        self.assertEqual(got7["interior"], set())
        self.assertIn(1, got7["frontier"])
        self.assertEqual(got7["n_rec"], set())
        segs, _after = nrec.parse_sigma(nrec.sigma(new_d, new_l, 1, 7, 0))
        self.assertEqual([seg[0] for seg in segs], ["E", "R", "S"])
        self.assertEqual(segs[0], ("E", 1))
        self.signed_new(old, new_d, new_l, before=7, after=0)

    def test_one_record_and_file_edges(self):
        one = [rec("a", seq("a", 40))]
        got, old, new_d, new_l = self.compare(one, list(one))
        self.assertEqual(got["frontier"], {0})
        self.assertEqual(got["interior"], set())
        self.assertEqual(got["n_rec"], set())
        before_segs, after_segs = nrec.parse_sigma(nrec.sigma(new_d, new_l, 0, B, A))
        self.assertEqual(before_segs, [("E", 16)])
        self.assertEqual(after_segs, [("E", 32)])
        self.signed_new(old, new_d, new_l)

        base = [rec(name, seq(name, 40)) for name in "axs"]
        gained = [rec("n0", seq("n0", 40)), *base]
        got, *_ = self.compare(base, gained)
        self.assertIn(1, got["n_rec"])  # old first record now has a predecessor
        lost = base[1:]
        got, *_ = self.compare(base, lost)
        self.assertIn(0, got["n_rec"])
        self.assertEqual(got["removed"], [0])
        longer = [*base, rec("t", seq("t", 40))]
        got, *_ = self.compare(base, longer)
        self.assertIn(2, got["n_rec"])
        tiny_old = [rec("x", "MK"), rec("s", "AC")]
        tiny_new = [rec("x", "MK"), rec("s2", "AC")]
        got, *_ = self.compare(tiny_old, tiny_new)
        self.assertIn(0, got["n_rec"])
        self.assertNotIn(0, got["delta"])
        edge, rest = nrec.parse_sigma(nrec.sigma(
            [contract.entry_hash("x", "MK"), contract.entry_hash("s", "AC")], [2, 2], 0, B, A,
        ))
        self.assertEqual(edge, [("E", 16)])
        self.assertEqual(rest[0], ("S",))
        self.assertEqual(rest[-1], ("E", 29))

    def test_insertion_deletion_replacement(self):
        recs = [rec(name, seq(name, 60)) for name in "apxsz"]
        for at, name in ((0, "i0"), (2, "i2"), (5, "i5")):
            inserted = list(recs)
            inserted.insert(at, rec(name, seq(name, 60)))
            got, *_ = self.compare(recs, inserted)
            self.assertEqual(got["delta"], {at})
            self.assertNotIn(at, got["n_rec"])
        deleted = recs[1:]
        got, *_ = self.compare(recs, deleted)
        self.assertEqual(got["removed"], [0])
        self.assertEqual(got["delta"], set())
        self.assertIn(0, got["n_rec"])
        replaced = list(recs)
        replaced[2] = rec("x", "W" + recs[2][2][1:])
        got, *_ = self.compare(recs, replaced)
        self.assertEqual(got["delta"], {2})
        self.assertNotIn(2, got["n_rec"])
        self.assertIn(1, got["n_rec"])
        self.assertIn(3, got["n_rec"])

    def test_moved_block_keeps_its_interior(self):
        # Z (50) + s00..s24 (length 1), then the block is moved in front of Z.
        # In the new file only index 8 is interior. Its window is exactly the
        # block, on both releases, so it is not in N_rec. The block edges are.
        block = [rec(f"s{k:02d}", "A") for k in range(25)]
        zee = rec("Z", seq("Z", 50))
        old = [zee, *block]
        new = [*block, zee]
        got, *_ = self.compare(old, new)
        self.assertEqual(got["runs"], 2)
        self.assertEqual(got["interior"], {8})
        self.assertNotIn(8, got["n_rec"])
        self.assertIn(0, got["n_rec"])
        self.assertIn(24, got["n_rec"])
        self.assertIn(25, got["n_rec"])
        self.assertTrue(got["n_rec"] <= got["frontier"])

    def test_reversal_has_no_certifying_interior(self):
        recs = [rec(f"s{k:02d}", "A") for k in range(25)]
        got, *_ = self.compare(recs, list(reversed(recs)))
        self.assertEqual(got["interior"], set())
        self.assertEqual(got["runs"], 25)
        self.assertEqual(got["frontier"], set(range(25)))
        self.assertEqual(got["n_rec"], set(range(25)))

    def test_transitive_short_records(self):
        # Before x, each preceding short record contributes its separator and
        # 3 residues (4 stream positions). t5..t2 cover 16. t1 does not.
        shorts = [rec(f"t{k}", seq(f"t{k}", 3)) for k in range(6)]
        old = [rec("a", seq("a", 40)), *shorts, rec("x", seq("x", 40)), rec("z", seq("z", 40))]
        x = 7
        for k, expect in ((5, True), (2, True), (1, False), (0, False)):
            new = list(old)
            j = 1 + k
            text = new[j][2]
            new[j] = rec(new[j][0], text[:1] + ("W" if text[1] != "W" else "Y") + text[2:])
            got, *_ = self.compare(old, new)
            self.assertEqual(x in got["n_rec"], expect)
            self.assertIn(x, got["frontier"] | got["interior"])
            if expect:
                self.assertIn(x, got["frontier"])

    def test_header_only_and_distant_neighbor(self):
        recs = [rec(name, seq(name, 60)) for name in "apxsz"]
        header = list(recs)
        header[0] = rec("a", recs[0][2], header="a note")
        self.assertEqual(contract.diamond_id("a note"), "a")
        got, *_ = self.compare(recs, header)
        self.assertEqual(got["delta"], {0})
        self.assertIn(1, got["n_rec"])
        self.assertIn(1, got["frontier"])
        distant = list(recs)
        distant[0] = rec("a", "W" + recs[0][2][1:])
        got, *_ = self.compare(recs, distant)
        self.assertIn(2, got["interior"])
        self.assertNotIn(2, got["n_rec"])
        self.assertIn(1, got["n_rec"])
        self.assertIn(1, got["frontier"])

    def test_equal_sequence_distinct_identifiers(self):
        shared = seq("shared", 60)
        old = [
            rec("a", seq("a", 60)),
            rec("r1", shared),
            rec("x", seq("x", 60)),
            rec("r2", shared),
            rec("z", seq("z", 60)),
        ]
        new = [old[0], old[3], old[2], old[1], old[4]]
        self.assertEqual(old[1][2], old[3][2])
        self.assertNotEqual(contract.entry_hash(old[1][1], old[1][2]), contract.entry_hash(old[3][1], old[3][2]))
        got, *_ = self.compare(old, new)
        self.assertIn(2, got["n_rec"])
        self.assertIn(2, got["frontier"])
        self.assertNotIn(2, got["delta"])

    def test_stored_length_disagreement_is_not_certified(self):
        # Record 0's stored old length disagrees. It breaks the run. New index
        # 8 reaches that record and must be signed; new index 9 does not.
        recs = [rec(f"s{k:02d}", "A") for k in range(30)]
        old, _d, _l = materials(recs)
        old.lengths[0] += 3
        got, *_rest = self.compare(recs, list(recs), old_index=old)
        self.assertEqual(got["length_breaks"], 1)
        self.assertIn(0, got["frontier"])
        self.assertNotIn(0, got["delta"])
        self.assertIn(8, got["frontier"])
        self.assertIn(8, got["n_rec"])
        self.assertIn(9, got["interior"])
        self.assertNotIn(9, got["n_rec"])

    def test_zero_radius_skips_every_matched_entry(self):
        recs = [rec(name, seq(name, 4)) for name in "ab"]
        got, old, new_d, new_l = self.compare(recs, list(recs), before=0, after=0)
        self.assertEqual(got["interior"], {0, 1})
        self.assertEqual(got["frontier"], set())
        self.assertEqual(got["sigma_calls"], 0)
        self.assertEqual(got["n_rec"], set())
        self.assertEqual(nrec.sigma(new_d, new_l, 0, 0, 0), b"B:;A:")
        self.signed_new(old, new_d, new_l, before=0, after=0)

    def test_length_break_inside_a_run(self):
        # Disagreement at index 15, not at a run start. Deleting the extension
        # check would certify 8..13 and drop them from N_rec.
        recs = [rec(f"s{k:02d}", "A") for k in range(30)]
        old, _d, _l = materials(recs)
        old.lengths[15] += 3
        got, *_rest = self.compare(recs, list(recs), old_index=old)
        self.assertEqual(got["length_breaks"], 1)
        self.assertEqual(got["identity_breaks"], 0)
        self.assertTrue(set(range(8, 14)) <= got["n_rec"])
        self.assertTrue(set(range(8, 14)) <= got["frontier"])

    def test_after_boundary_is_signed_when_the_edge_changes(self):
        # Y: s=41, t=81, b=112, t+32=113. The predicate keeps Y in F.
        # Old after is S, R(Z), E1. New after is S, R(Z), S.
        old = [rec("X", "A" * 40), rec("Y", "C" * 40), rec("Z", "D" * 30)]
        new = old + [rec("W", "E" * 20)]
        got, *_ = self.compare(old, new)
        self.assertIn(1, got["frontier"])
        self.assertIn(1, got["n_rec"])
        self.assertNotIn(1, got["interior"])

    def test_left_boundary_is_signed_when_the_edge_changes(self):
        # Run starts at X. Local start of Y is 15, so s-16 = -1.
        # The following Z makes t(Y)+32 <= b, so only the left inequality
        # keeps Y out of the interior. Old before is E1, R(X), S.
        # New before is S, R(X), S.
        old = [rec("X", "A" * 14), rec("Y", "C" * 40), rec("Z", "D" * 32)]
        new = [rec("W", "E" * 10), *old]
        got, *_ = self.compare(old, new)
        self.assertIn(2, got["frontier"])
        self.assertIn(2, got["n_rec"])
        self.assertNotIn(2, got["interior"])

    def test_midfile_deletion_is_not_one_run(self):
        recs = [rec(f"s{k:02d}", "A") for k in range(30)]
        got, *_ = self.compare(recs, recs[:15] + recs[16:])
        self.assertEqual(got["removed"], [15])
        self.assertEqual(got["interior"], set())
        self.assertIn(12, got["n_rec"])
        self.assertIn(12, got["frontier"])

    def test_identity_map_disagreement_is_not_certified(self):
        # pos still points at 0, but identities[0] is not that digest.
        # Index 8's before window reads record 0, so it is in N_rec and in F.
        recs = [rec(f"s{k:02d}", "A") for k in range(30)]
        old, _d, _l = materials(recs)
        old.identities[0] = b"\x01" * 32
        got, *_rest = self.compare(recs, list(recs), old_index=old)
        self.assertEqual(got["identity_breaks"], 1)
        self.assertEqual(got["length_breaks"], 0)
        self.assertNotIn(0, got["delta"])
        self.assertIn(8, got["n_rec"])
        self.assertIn(8, got["frontier"])
        self.assertNotIn(8, got["interior"])

    def test_empty_releases(self):
        got, *_ = self.compare([], [])
        self.assertEqual(got["sigma_calls"], 0)
        self.assertEqual(got["runs"], 0)
        lone = [rec("a", "MKVLL")]
        got, *_ = self.compare(lone, [])
        self.assertEqual(got["removed"], [0])
        self.assertEqual(got["delta"], set())
        got, *_ = self.compare([], lone)
        self.assertEqual(got["delta"], {0})
        self.assertEqual(got["frontier"], set())
        self.assertEqual(got["sigma_calls"], 0)


class Refusals(unittest.TestCase):
    def test_duplicate_identifier_is_refused_before_selection(self):
        records = [rec("a", "MKVLL"), rec("a", "ACDEF")]
        with self.assertRaises(contract.ContractError) as caught:
            ri_format.bind_records(records, "new release")
        self.assertIn("duplicate", str(caught.exception))

    def test_duplicate_hash_is_refused_by_patching_entry_hash(self):
        # Distinct valid ids do not share a digest without a collision.
        records = [rec("a", "MKVVVV"), rec("b", "AAAAAA")]
        contract.check_records(records, "new release", hashes=False)
        original = contract.entry_hash
        original_bound = ri_format.entry_hash
        try:
            contract.entry_hash = lambda header, sequence: b"\x00" * 32
            ri_format.entry_hash = contract.entry_hash
            with self.assertRaises(contract.ContractError):
                contract.check_records(records, "new release", hashes=True)
            with self.assertRaises(contract.ContractError):
                ri_format.bind_records(records, "new release")
        finally:
            contract.entry_hash = original
            ri_format.entry_hash = original_bound

    def test_nrec_selection_refuses_duplicate_inputs(self):
        old = [rec("a", "MKVLL"), rec("a", "MKVLL")]
        with self.assertRaises(ValueError) as caught:
            nrec.selection(old, [rec("b", "ACDEF")], B, A)
        self.assertIn("duplicate", str(caught.exception))

    def test_negative_radius_and_ragged_arrays(self):
        records = [rec("a", "MKVLL")]
        old, digests, lengths = materials(records)
        with self.assertRaises(contract.ContractError):
            frontier.select_sets_frontier(old, digests, lengths, before=-1, after=32)
        with self.assertRaises(contract.ContractError):
            frontier.partition_frontier(old, digests, lengths[:-1])
        with self.assertRaises(contract.ContractError):
            ri_format.select_sets(old, digests, lengths[:-1])


class Randomized(unittest.TestCase):
    def test_seeded_transformations_match_full_signatures(self):
        rng = random.Random(SEED)
        done = 0
        attempts = 0
        while done < TRIALS and attempts < TRIALS * 5:
            attempts += 1
            n = rng.randint(1, 12)
            old = []
            for k in range(n):
                ident = f"r{k}"
                old.append(rec(ident, seq(f"{SEED}-{attempts}-{k}", rng.choice([1, 2, 3, 5, 8, 21, 40]))))
            new = list(old)
            for _ in range(rng.randint(1, 3)):
                op = rng.choice(["edit", "ins", "del", "move", "reverse", "header", "len", "dupseq"])
                if op == "edit" and new:
                    j = rng.randrange(len(new))
                    text = new[j][2]
                    p = rng.randrange(len(text))
                    new[j] = rec(new[j][0], text[:p] + ("W" if text[p] != "W" else "Y") + text[p + 1:])
                elif op == "ins":
                    ident = f"i{rng.randrange(10**12)}"
                    new.insert(rng.randrange(len(new) + 1), rec(ident, seq(ident, rng.choice([2, 7, 30]))))
                elif op == "del" and len(new) > 1:
                    new.pop(rng.randrange(len(new)))
                elif op == "move" and len(new) > 1:
                    item = new.pop(rng.randrange(len(new)))
                    new.insert(rng.randrange(len(new) + 1), item)
                elif op == "reverse":
                    new.reverse()
                elif op == "header" and new:
                    j = rng.randrange(len(new))
                    new[j] = rec(new[j][0], new[j][2], header=new[j][0] + " note")
                elif op == "len" and new:
                    j = rng.randrange(len(new))
                    new[j] = rec(new[j][0], "M" + new[j][2])
                elif op == "dupseq" and new:
                    ident = f"d{rng.randrange(10**12)}"
                    new.insert(rng.randrange(len(new) + 1), rec(ident, rng.choice(new)[2]))
            if not acceptable(old) or not acceptable(new):
                continue
            Differential.compare(self, old, new)
            done += 1
        self.assertEqual(done, TRIALS)


class Locks(unittest.TestCase):
    def test_update_default_is_the_full_selector(self):
        import ri_update
        default = inspect.signature(ri_update.update).parameters["selection"].default
        self.assertEqual(default, "full")
        src = inspect.getsource(ri_update.update)
        self.assertIn('selection == "full"', src)
        self.assertIn("ri_format.select_sets", src)
        self.assertIn("select_sets_frontier", src)

    def test_select_sets_source_does_not_call_the_frontier(self):
        src = inspect.getsource(ri_format.select_sets)
        self.assertIn("nrec.sigma(old.identities, old.lengths, j, 16, 32)", src)
        self.assertIn("nrec.sigma(new_digests, new_lengths, i, 16, 32)", src)
        self.assertNotIn("partition_frontier", src)
        self.assertNotIn("select_sets_frontier", src)

    def test_frontier_module_does_not_rehash_or_parse(self):
        src = Path(frontier.__file__).read_text(encoding="utf-8")
        for banned in ("entry_hash", "read_fasta", "diff_fast", "contexts_fast", "nrec.nrec", ".hashes("):
            self.assertNotIn(banned, src, banned)
        self.assertIn("nrec.sigma", src)


if __name__ == "__main__":
    unittest.main()
