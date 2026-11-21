"""Synthetic unit tests for the implemented Cut-Invariant helper modules.

These tests use only in-memory objects, temporary FASTA/m8 files, and argv
lists. They deliberately do not execute DIAMOND, BLAST+, Slurm, discovery,
replay, check, or CLI code.
"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from halo.contract import BLOCK_LETTERS, THETA_NR

from cutinv import blast, contract, diamond, halo, plan, publish, records, update


class RecordsRuleTests(unittest.TestCase):
    def test_accession_is_first_header_token_and_identity_hashes_sequence_without_newlines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fasta = Path(tmp) / "synthetic.faa"
            fasta.write_bytes(b">acc one description\nAC\nGT\r\n>second\tfield\nAA\n")

            parsed = records.read_fasta(fasta)

        self.assertEqual([record.accession for record in parsed], ["acc", "second"])
        self.assertEqual(parsed[0].header, "acc one description")
        self.assertEqual(parsed[0].sequence, b"ACGT")
        self.assertEqual(
            records.record_identity(parsed[0]),
            ("acc", hashlib.sha256(b"ACGT").hexdigest()),
        )


class HaloRuleTests(unittest.TestCase):
    def test_radii_constants_and_neighbor_weight_len_plus_one_excluding_seeds(self) -> None:
        recs = [
            records.Record("r0", "r0", b"AAAAA"),
            records.Record("r1", "r1", b"CCCC"),
            records.Record("r2", "r2", b"GG"),
            records.Record("r3", "r3", b"TTTTTT"),
        ]

        self.assertEqual(halo.RHO_Q, (16, 31))
        self.assertEqual(halo.RHO_E, (48, 36))
        self.assertEqual(halo.letter_halo(recs, {1}, before=6, after=3), {0, 2})
        self.assertNotIn(1, halo.letter_halo(recs, {1}, before=100, after=100))


class GroupRangeRuleTests(unittest.TestCase):
    def test_group_ranges_require_explicit_g_and_return_contiguous_cover(self) -> None:
        with self.assertRaises(TypeError):
            plan.group_ranges(5)  # type: ignore[call-arg]

        self.assertEqual(plan.group_ranges(10, 3), [(0, 4), (4, 7), (7, 10)])
        self.assertEqual(plan.group_ranges(2, 4), [(0, 1), (1, 2), (2, 2), (2, 2)])

    def test_build_group_plans_has_no_hidden_default_g(self) -> None:
        q = [records.Record(f"q{i}", f"q{i}", b"Q") for i in range(3)]
        e = [records.Record(f"e{i}", f"e{i}", b"E") for i in range(3)]

        with self.assertRaisesRegex(ValueError, "g must be provided"):
            plan.build_group_plans(q, e, {})


class PublishRuleTests(unittest.TestCase):
    def test_concatenates_kept_rows_in_supplied_query_order(self) -> None:
        group = publish.PublishGroup(
            rows=(
                b"q2\ts2\tlate\n",
                b"q1\ts1\tearly\n",
                b"ctx\ts1\tcontext-query\n",
                b"q1\tctx\tcontext-subject\n",
            ),
            queries=frozenset({"q1", "q2"}),
            subjects=frozenset({"s1", "s2"}),
            query_order=("q1", "q2"),
        )

        self.assertEqual(publish.publish_groups([group]), b"q1\ts1\tearly\nq2\ts2\tlate\n")

    def test_missing_query_order_and_nonzero_tau_refuse_before_emitting_body(self) -> None:
        body_iterated = False

        class LazyRows:
            def __iter__(self):
                nonlocal body_iterated
                body_iterated = True
                yield b"q\ts\n"

        with self.assertRaisesRegex(publish.PublicationRefused, "missing_query_order"):
            publish.publish_groups([{"rows": LazyRows(), "queries": {"q"}, "subjects": {"s"}}])
        self.assertFalse(body_iterated)

        with self.assertRaisesRegex(publish.PublicationRefused, "nonzero_tripwire_tau"):
            publish.publish_groups(
                [{"rows": LazyRows(), "queries": {"q"}, "subjects": {"s"}, "query_order": ("q",)}],
                tau=1,
            )
        self.assertFalse(body_iterated)

    def test_kept_row_requires_query_in_group_and_subject_in_u_g(self) -> None:
        group = {
            "rows": [
                "q\ts\tkeep",
                "q\toutside_subject\tdrop",
                "outside_query\ts\tdrop",
            ],
            "queries": {"q"},
            "subjects": {"s"},
            "query_order": ("q",),
        }

        self.assertEqual(publish.publish_groups([group]), b"q\ts\tkeep\n")


class DiamondContractRuleTests(unittest.TestCase):
    def qualified_diamond_argv(self, L: int = 9) -> list[str]:
        return [
            "diamond",
            "blastp",
            "--db",
            "db.dmnd",
            "--query",
            "query.faa",
            "--out",
            "out.m8",
            *THETA_NR,
            "--algo",
            "0",
            "--dbsize",
            str(L),
        ]

    def test_theta_star_nr_imports_theta_nr_and_adds_algo_and_dbsize(self) -> None:
        argv = diamond.build_blastp_argv(
            diamond="diamond",
            database="db.dmnd",
            query="query.faa",
            out="out.m8",
            L=123,
        )

        self.assertEqual(contract.load_theta_nr(), list(THETA_NR))
        self.assertEqual(argv[8 : 8 + len(THETA_NR)], list(THETA_NR))
        self.assertEqual(argv[-4:], ["--algo", "0", "--dbsize", "123"])
        contract.validate_diamond_argv(argv, 123)

    def test_refuse_before_search_refuses_bad_requests_before_subprocess(self) -> None:
        good = self.qualified_diamond_argv()
        cases = [
            contract.SearchRequest("blast", good, reference_letters=9, query_letters=1),
            contract.SearchRequest("diamond", [*good[:-2]], reference_letters=9, query_letters=1),
            contract.SearchRequest(
                "diamond",
                [*good[:-4], "--algo", "1", "--dbsize", "9"],
                reference_letters=9,
                query_letters=1,
            ),
            contract.SearchRequest("diamond", good, reference_letters=9, query_letters=0),
            contract.SearchRequest("diamond", good, reference_letters=9, query_letters=1, tau=1),
        ]
        expected_reasons = [
            contract.COMMAND_OUTSIDE_QUALIFIED_SET,
            contract.MISSING_PIN,
            contract.ALGORITHM_NOT_DOUBLE_INDEXED,
            contract.BLOCK_COUNT_NOT_ONE,
            contract.NONZERO_TRIPWIRE_TAU,
        ]

        for request, reason in zip(cases, expected_reasons, strict=True):
            with self.subTest(reason=reason), patch("cutinv.diamond.subprocess.run") as run:
                with self.assertRaises(contract.ContractRefusal) as caught:
                    diamond.run_diamond(request.argv, request=request)
                self.assertEqual(caught.exception.reason, reason)
                run.assert_not_called()

    def test_check_diamond_log_mismatches_are_not_contract_refusals(self) -> None:
        good_log = "\n".join(
            [
                "Algorithm: Double-indexed",
                f"Block size = {BLOCK_LETTERS}",
                "#Target sequences to report: unlimited",
                "Processing query block 1, reference block 1/1, shape 1/1",
            ]
        )
        facts = contract.check_diamond_log(good_log)
        self.assertEqual(facts["algorithm"], ["Double-indexed"])

        bad_logs = [
            good_log.replace("Algorithm: Double-indexed\n", ""),
            good_log.replace("Processing query block 1, reference block 1/1", "Processing query block 1, reference block 1/2"),
        ]
        for bad_log in bad_logs:
            with self.subTest(log=bad_log):
                with self.assertRaises(contract.DiamondLogMismatch):
                    contract.check_diamond_log(bad_log)


class BlastRuleTests(unittest.TestCase):
    def test_blast_safe_argv_pins_and_refusals(self) -> None:
        argv = blast.theta_blast_safe_blastp_argv("db", "query.faa", "out.m8", L=17, n=4)

        self.assertIn("-dbsize", argv)
        self.assertEqual(argv[argv.index("-dbsize") + 1], "17")
        self.assertGreaterEqual(int(argv[argv.index("-max_target_seqs") + 1]), 4)
        self.assertEqual(argv[argv.index("-num_threads") + 1], "1")
        blast.validate_blast_argv(argv, L=17, n=4)

        for forbidden in ("-searchsp", "-comp_based_stats"):
            with self.subTest(forbidden=forbidden):
                with self.assertRaises(blast.BlastCommandOutsideQualifiedSet):
                    blast.validate_blast_argv([*argv, forbidden, "1"], L=17, n=4)

    def test_blast_alias_and_environment_pins(self) -> None:
        text = blast.blast_alias_text(["vol0", "vol1"], n=4, min_seq_length=3)
        self.assertEqual(text, "DBLIST vol0 vol1\nSTATS_NSEQ 4\nMIN_SEQ_LENGTH 3\n")
        blast.validate_blast_alias(text, n=4, min_seq_length=3)

        env = blast.theta_blast_safe_env(
            {
                "BATCH_SIZE": "99",
                "ADAPTIVE_CBS": "1",
                "OLD_FSC": "1",
                "BLAST_MT_QUERY_BATCH_SIZE": "99",
                "KEEP": "yes",
            }
        )
        self.assertEqual(env["BATCH_SIZE"], "1")
        self.assertEqual(env["KEEP"], "yes")
        for key in blast.UNSET_BLAST_ENV:
            self.assertNotIn(key, env)


class UpdateRuleTests(unittest.TestCase):
    def rec(self, accession: str, sequence: bytes) -> records.Record:
        return records.Record(accession, accession, sequence)

    def test_modified_record_is_in_both_delta_minus_and_delta_plus(self) -> None:
        old = [self.rec("same", b"AAAA"), self.rec("deleted", b"DD")]
        new = [self.rec("same", b"CCCC"), self.rec("added", b"AA")]

        delta = update.identity_delta(old, new)

        self.assertEqual(delta.minus, frozenset({0, 1}))
        self.assertEqual(delta.plus, frozenset({0, 1}))
        self.assertEqual(delta.modified_minus, frozenset({0}))
        self.assertEqual(delta.modified_plus, frozenset({0}))
        self.assertEqual(delta.modified_record_count, 1)

    def test_discovery_set_is_delta_plus_halo_delta_plus_union_neighborhood_delta_minus(self) -> None:
        old_ref = [
            self.rec("e0", b"AAAA"),
            self.rec("modified", b"old"),
            self.rec("deleted", b"D"),
            self.rec("e3", b"CCCC"),
        ]
        new_ref = [
            self.rec("e0", b"AAAA"),
            self.rec("modified", b"new"),
            self.rec("added", b"AA"),
            self.rec("e3", b"CCCC"),
        ]
        old_q = [self.rec("q0", b"QQ"), self.rec("q1", b"RR")]
        new_q = [self.rec("q0", b"QQ"), self.rec("q1", b"RR")]

        expected_delta = update.identity_delta(old_ref, new_ref)
        delta_plus = set(expected_delta.plus)
        expected_halo = update.letter_halo(new_ref, delta_plus, *update.RHO_E)
        expected_neighborhood = update.deletion_neighborhood(old_ref, new_ref, expected_delta.minus, *update.RHO_E)

        plan_obj = update.build_update_plan(
            q0=old_q,
            q1=new_q,
            e0=old_ref,
            e1=new_ref,
            groups=1,
            engine="diamond",
        )

        self.assertEqual(plan_obj.discovery.subset_reference_indices, tuple(sorted(delta_plus | expected_halo | expected_neighborhood)))
        self.assertEqual(plan_obj.discovery.dbsize, sum(len(record.sequence) for record in new_ref))
        self.assertEqual(plan_obj.dbsize, sum(len(record.sequence) for record in new_ref))

    def test_nonzero_tau_refuses_before_plan(self) -> None:
        with self.assertRaisesRegex(update.UpdateRefusal, "nonzero_tripwire_tau"):
            update.build_update_plan(q0=[], q1=[], e0=[], e1=[], groups=1, tau=1)

    def test_old_row_bytes_are_not_published_body_when_candidate_targets_are_derived(self) -> None:
        q1 = [self.rec("q", b"Q")]
        e1 = [self.rec("kept", b"K")]
        plan_obj = update.UpdatePlan(
            engine="diamond",
            groups=1,
            tau=0,
            dbsize=1,
            reference_delta=update.IdentityDelta(frozenset(), frozenset(), frozenset(), frozenset()),
            query_delta=update.IdentityDelta(frozenset(), frozenset(), frozenset(), frozenset()),
            reference_halo_delta_plus=frozenset(),
            reference_neighborhood_delta_minus=frozenset(),
            changed_query_indices=frozenset(),
            delta_query_indices=frozenset(),
            discovery=update.DiscoveryPlan((0,), (), (), (), dbsize=1),
        )

        with tempfile.TemporaryDirectory() as tmp:
            old_out = Path(tmp) / "old.m8"
            old_out.write_bytes(b"q\tkept\told-row-bytes-must-not-be-published\n")
            candidates = update.candidate_targets_from_outputs(plan_obj, q1, e1, old_out=old_out)

        self.assertEqual(candidates, {"q": {"kept"}})
        self.assertNotIn(b"old-row-bytes", repr(candidates).encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
