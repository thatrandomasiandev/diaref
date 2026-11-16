#!/usr/bin/env python3
"""Synthetic protocol checks only; never invokes DIAMOND."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('pilot4b', HERE / 'two_axis_pilot4b.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def record(name, seq='ACDEFGHIKLMNPQRSTVWY' * 3):
    return name, name, seq


class FakeDiamond:
    """The target hit exists only if its original query predecessor is present."""
    def makedb(self, fasta):
        return fasta

    def search(self, db, query, out, pin):
        names = [r[0] for r in p.read_fasta(query)]
        subjects = {r[0] for r in p.read_fasta(db)}
        if '_disc' in out.name:
            rows = []
        else:
            rows = ['q\ts\t42'] if names == ['pre', 'q'] and 's' in subjects else []
            # Outer halo rows must be discarded on both axes.
            if 'pre' in names:
                rows += ['pre\ts\t99']
            if 'h' in subjects:
                rows += ['q\th\t99']
        out.write_text(''.join(r + '\n' for r in rows))
        return 1.0


class ProtocolChecks(unittest.TestCase):
    def test_query_halo_and_both_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            query = p.write_fasta([record('pre'), record('q')], work / 'query.faa')
            args = dict(dmd=FakeDiamond(), new=[record('h'), record('s')],
                        cache_rows=['q\ts\t0'], query=query, qnames=['pre', 'q'],
                        d={'delta': {0}, 'nchanged': set()}, work=work, stock=['q\ts\t42'])
            main = p.replay_arm(name='P', **args)
            negative = p.replay_arm(name='N', use_query_halo=False, **args)
            self.assertTrue(main['bodies_equal'])
            self.assertEqual(main['query_halo_entries'], 1)
            self.assertEqual(main['tripwire_noncandidate_rows'], 0)
            self.assertFalse(negative['bodies_equal'])
            self.assertEqual(negative['missing_pairs'], 1)

    def test_outcome_precedence(self):
        r = {'P': {'bodies_equal': True, 'tripwire_noncandidate_rows': 0},
             'stock': {'new_rows': 10000}, 'P_noquery': {'bodies_equal': False}}
        self.assertEqual(p.classify(r)[0], 'PASS')
        r['P_noquery']['bodies_equal'] = True
        self.assertEqual(p.classify(r)[0], 'INCONCLUSIVE')
        r['P']['bodies_equal'] = False
        self.assertEqual(p.classify(r)[0], 'KILL')
        r['P']['bodies_equal'] = True
        r['P']['tripwire_noncandidate_rows'] = 1
        self.assertEqual(p.classify(r)[0], 'KILL')

    def test_transitive_short_query_halo(self):
        recs = [record(str(i), 'A') for i in range(8)]
        self.assertEqual(p.halo(recs, {4}, 5, 3), {1, 2, 3, 5, 6})

    def test_byte_context_changes(self):
        old = [record('a', 'AAAA'), record('s', 'SSSS'), record('b', 'BBBB')]
        new = [old[0], old[1], record('x', 'CCCC'), old[2]]
        d = p.diff(old, new, 2, 2)
        self.assertIn(1, d['nchanged'])
        self.assertEqual(d['delta'], {2})
        self.assertFalse(p.compare(['q\ts\t1', 'q\tt\t2'],
                                   ['q\tt\t2', 'q\ts\t1'])['bodies_equal'])


if __name__ == '__main__':
    unittest.main()
