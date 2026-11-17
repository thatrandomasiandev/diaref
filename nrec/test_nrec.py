#!/usr/bin/env python3
"""Construction checks for N_rec (pure Python; no searches). Run: python3 -I nrec/test_nrec.py

Each scenario builds an old and a new release, then asserts N_raw ⊆ N_rec and the expected membership of a
named focal entry. A seeded randomized check adds (i) N_raw ⊆ N_rec, (ii) the raw context is the rendering of
sigma, (iii) serialization round-trips, and (iv) the lemma's implication on a simulated block buffer under a
deterministic per-record transform with whole-record dependence: equal sigma ⇒ equal transformed windows.
"""
from __future__ import annotations

import hashlib
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nrec as R  # noqa: E402
F = R.F

B, A = 16, 32
PAD, DELIM = 256, "\x1f"


def rel(*pairs) -> list[tuple[str, str, str]]:
    return [(i, i, s) for i, s in pairs]


def filler(tag: str, n: int = 60) -> str:
    rng = random.Random(tag)
    return "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(n))


def sets(old, new):
    s = R.selection(old, new, B, A)
    idx = {e[0]: i for i, e in enumerate(new)}
    name = lambda S: {new[i][0] for i in S}  # noqa: E731
    return s, idx, name(s["n_raw"]), name(s["n_rec"]), name(s["delta"])


def transform(seq: str) -> str:
    """Synthetic per-record transform with whole-record dependence (stands in for tantan): residue p is
    masked iff a hash of (the WHOLE sequence, p) is even. Deterministic, length-preserving, per record."""
    h = hashlib.sha256(seq.encode()).digest()
    return "".join("x" if (h[p % 32] + p) % 2 == 0 else c for p, c in enumerate(seq))


def buffer(records) -> tuple[str, list[int]]:
    """Simulated single-block layout: PAD delimiters, transformed records joined by one delimiter, PAD delimiters."""
    parts, offs, o = [], [], PAD
    for k, r in enumerate(records):
        offs.append(o); parts.append(transform(r[2])); o += len(r[2]) + 1
    return DELIM * PAD + DELIM.join(parts) + DELIM * PAD, offs


def reserialize(b, a) -> bytes:
    tok = lambda s: "S" if s[0] == "S" else (f"E{s[1]}" if s[0] == "E" else f"R{s[1].hex()}/{s[2]}/{s[3]}/{s[4]}")  # noqa: E731
    return ("B:" + ",".join(map(tok, b)) + ";A:" + ",".join(map(tok, a))).encode()


def window(buf: str, off: int, L: int) -> tuple[str, str]:
    return buf[off - B:off], buf[off + L:off + L + A]


class Scenarios(unittest.TestCase):
    def check(self, old, new, focal, raw_expect, rec_expect):
        s, idx, nraw, nrec, delta = sets(old, new)
        self.assertTrue(nraw <= nrec, f"N_raw ⊄ N_rec: {sorted(nraw - nrec)}")
        self.assertEqual(focal in nraw, raw_expect, "raw membership")
        self.assertEqual(focal in nrec, rec_expect, "rec membership")
        self.assertNotIn(focal, delta)

    def base(self):
        return rel(("a", filler("a")), ("p", filler("p")), ("x", filler("x")), ("s", filler("s")), ("z", filler("z")))

    def test_identical(self):
        old = self.base()
        s, *_ = sets(old, list(old))
        self.assertEqual((s["n_raw"], s["n_rec"], s["delta"]), (set(), set(), set()))

    def test_edit_inside_window(self):
        old = self.base(); new = list(old)
        p = new[1][2]; new[1] = ("p", "p", p[:-3] + "W" + p[-2:])
        self.check(old, new, "x", True, True)

    def test_edit_neighbor_outside_raw_window(self):
        old = self.base(); new = list(old)
        p = new[1][2]; new[1] = ("p", "p", "W" + p[1:])          # first residue of a 60-residue predecessor
        self.check(old, new, "x", False, True)
        p = old[3][2]; new = list(old); new[3] = ("s", "s", p[:-1] + "W")  # last residue of the successor
        self.check(old, new, "x", False, True)

    def test_edit_beyond_reach_not_selected(self):
        old = self.base(); new = list(old)
        a = new[0][2]; new[0] = ("a", "a", a[:5] + "W" + a[6:])  # record a does not overlap x's before-region
        self.check(old, new, "x", False, False)

    def test_insertion(self):
        old = self.base()
        new = old[:2] + rel(("ins", filler("ins"))) + old[2:]
        self.check(old, new, "x", True, True)
        new = old[:1] + rel(("far", filler("far"))) + old[1:]     # between a and p: outside x's reach
        self.check(old, new, "x", False, False)

    def test_deletion(self):
        old = self.base()
        new = old[:1] + old[2:]
        self.check(old, new, "x", True, True)

    def test_move_with_same_sequence_distinct_id(self):
        old = self.base()
        new = old[:1] + rel(("p2", old[1][2])) + old[2:] + rel(("p", filler("pp")))
        self.check(old, new, "x", False, True)                    # raw identical, neighbor record differs

    def test_repeated_sequences_distinct_ids_swapped(self):
        r = filler("rep")
        old = rel(("a", filler("a")), ("r1", r), ("x", filler("x")), ("r2", r), ("z", filler("z")))
        new = rel(("a", filler("a")), ("r2", r), ("x", filler("x")), ("r1", r), ("z", filler("z")))
        self.check(old, new, "x", False, True)

    def test_neighbor_length_change_far_side(self):
        old = self.base(); new = list(old)
        new[1] = ("p", "p", "MKV" + old[1][2])                     # longer at its far end; raw window equal
        self.check(old, new, "x", False, True)

    def test_file_edges(self):
        old = rel(("x", filler("x")), ("s", filler("s")))
        self.check(old, rel(("new0", filler("n0"))) + old, "x", True, True)    # gains a predecessor
        old2 = rel(("a", filler("a")), ("x", filler("x")), ("s", filler("s")))
        self.check(old2, old2[1:], "x", True, True)                          # becomes first record
        old3 = rel(("a", filler("a")), ("x", filler("x")))
        self.check(old3, old3 + rel(("t", filler("t"))), "x", True, True)    # gains a successor
        tiny = rel(("x", "MK"), ("s", "AC"))
        self.check(tiny, rel(("x", "MK"), ("s2", "AC")), "x", False, True)   # whole file shorter than window
        sig = R.sigma(F.hashes(tiny), [2, 2], 0, B, A)
        b, a = R.parse_sigma(sig)
        self.assertEqual(b, [("E", 16)])
        self.assertEqual(a[0], ("S",)); self.assertEqual(a[-1], ("E", 29))

    def test_transitive_short_records(self):
        short = [("t%d" % k, filler("t%d" % k, 3)) for k in range(6)]
        old = rel(("a", filler("a")), *short, ("x", filler("x")), ("z", filler("z")))
        # Before x: sep+3 per short record => t5,t4,t3,t2 exactly cover 16 positions; t1 does not overlap.
        for k, expect in ((5, True), (2, True), (1, False), (0, False)):
            new = list(old); j = 1 + k
            t = new[j][2]; new[j] = (new[j][0], new[j][0], t[:1] + ("W" if t[1] != "W" else "Y") + t[2:])
            self.check(old, new, "x", expect, expect)                       # in-window edits: both rules agree
        b, _ = R.parse_sigma(R.sigma(F.hashes(old), [len(e[2]) for e in old], 7, B, A))
        self.assertEqual([s[0] for s in b], ["R", "S"] * 4)
        new = list(old); new[2] = ("t1", "t1", "MKVL")                       # t1 longer: shifts nothing in window
        self.check(old, new, "x", False, False)
        new = list(old); new[3] = ("t2", "t2", "W" + old[3][2])              # t2 longer at far end: raw same
        self.check(old, new, "x", False, True)

    def test_focal_edited_is_delta(self):
        old = self.base(); new = list(old); new[2] = ("x", "x", "W" + old[2][2][1:])
        s, *_ = sets(old, new)
        self.assertEqual({new[i][0] for i in s["delta"]}, {"x"})
        self.assertNotIn(2, s["n_rec"])

    def test_header_only_change_counts_as_identity_change(self):
        old = self.base(); new = list(old); new[1] = ("p", "p renamed", old[1][2])
        self.check(old, new, "x", False, True)                    # conservative: identity includes the header

    def test_duplicates_rejected(self):
        old = self.base()
        with self.assertRaises(ValueError):
            R.selection(old + [old[0]], old, B, A)


class Randomized(unittest.TestCase):
    SEED, TRIALS = 20261125, 2000

    def test_properties(self):
        rng = random.Random(self.SEED)
        viol, used, gap, retained_checked, raw_defect = 0, 0, 0, 0, 0
        for t in range(self.TRIALS):
            n = rng.randint(1, 14)
            old = [(f"r{t}_{k}", f"r{t}_{k}", "".join(rng.choice("APQSG") for _ in range(rng.choice([1, 2, 3, 5, 9, 20, 40]))))
                   for k in range(n)]
            new = list(old)
            for _ in range(rng.randint(1, 3)):
                op = rng.choice(["edit", "ins", "del", "move", "dupseq", "lenchg"])
                if op == "edit" and new:
                    j = rng.randrange(len(new)); s = new[j][2]; p = rng.randrange(len(s))
                    new[j] = (new[j][0], new[j][1], s[:p] + ("W" if s[p] != "W" else "Y") + s[p + 1:])
                elif op == "ins":
                    k = f"i{t}_{rng.randrange(10**9)}"
                    new.insert(rng.randrange(len(new) + 1), (k, k, "".join(rng.choice("APQSG") for _ in range(rng.choice([2, 7, 30])))))
                elif op == "del" and len(new) > 1:
                    new.pop(rng.randrange(len(new)))
                elif op == "move" and len(new) > 1:
                    e = new.pop(rng.randrange(len(new))); new.insert(rng.randrange(len(new) + 1), e)
                elif op == "dupseq" and new:
                    k = f"d{t}_{rng.randrange(10**9)}"
                    new.insert(rng.randrange(len(new) + 1), (k, k, rng.choice(new)[2]))
                elif op == "lenchg" and new:
                    j = rng.randrange(len(new)); new[j] = (new[j][0], new[j][1], "M" + new[j][2])
            if len({F.hashes([e])[0] for e in new}) != len(new) or len({e[0] for e in new}) != len(new):
                continue
            s = R.selection(old, new, B, A)
            used += 1; gap += len(s["n_rec"] - s["n_raw"])
            self.assertTrue(s["n_raw"] <= s["n_rec"], f"trial {t}")
            seq_of = {h: e[2] for h, e in zip(s["nh"], new)} | {h: e[2] for h, e in zip(s["oh"], old)}
            nlens = [len(e[2]) for e in new]
            ctx = F.contexts_fast(new, B, A)
            bufN, offN = buffer(new)
            bufO, offO = buffer(old)
            old_pos = {h: j for j, h in enumerate(s["oh"])}
            for i, h in enumerate(s["nh"]):
                sig = R.sigma(s["nh"], nlens, i, B, A)
                b, a = R.parse_sigma(sig)
                self.assertEqual(reserialize(b, a), sig, "serialization round-trip")
                self.assertEqual((R.render(b, seq_of), R.render(a, seq_of)), ctx[i], "raw context = render(sigma)")
                tr = {k: transform(v) for k, v in seq_of.items()}
                wN = window(bufN, offN[i], nlens[i])
                self.assertEqual((R.render(b, tr, DELIM, DELIM), R.render(a, tr, DELIM, DELIM)), wN,
                                 "simulated internal window = transformed render(sigma)")
                j = old_pos.get(h)
                if j is not None and i not in s["n_raw"] and window(bufO, offO[j], nlens[i]) != wN:
                    raw_defect += 1                       # the synthetic transform exhibits the raw-rule defect
                if j is not None and i not in s["n_rec"]:
                    retained_checked += 1
                    wO = window(bufO, offO[j], nlens[i])
                    if wO != wN:
                        viol += 1
        self.assertEqual(viol, 0, "equal sigma but different simulated internal window")
        # The check must exercise the gap between the rules and many retained, unselected entries.
        self.assertGreaterEqual(used, 1500); self.assertGreater(gap, 0); self.assertGreater(retained_checked, 3000)
        self.assertGreater(raw_defect, 0, "negative control: raw rule should miss some simulated window changes")
        print(f"\nrandomized: trials used {used}, |N_rec \\ N_raw| summed {gap}, retained unselected checked {retained_checked}, "
              f"raw-rule misses (negative control) {raw_defect}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
