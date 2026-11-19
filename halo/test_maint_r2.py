#!/usr/bin/env python3
"""Regressions F1–F4 for maintained revision r2.

These tests have not been executed.

The stand-in constant and function below are not ``contract.ID_DELIMITERS``
and not ``contract.diamond_id``. This file does not edit ``contract.py``.
"""
from __future__ import annotations

import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as C  # noqa: E402
import maint_r2 as M  # noqa: E402

# Stand-in dependency. Its assignment text is part of the F4 pin.
STAND_IN_DELIMITERS = " \t"


def stand_in_diamond_id(header: str) -> str:
    """Cut a header at the first stand-in delimiter. The value is not inlined."""
    for i, c in enumerate(header):
        if c in STAND_IN_DELIMITERS:
            return header[:i]
    return header


class FullReleaseFence(unittest.TestCase):
    def test_full_target_at_least_256_mib_refuses_when_subsets_are_small(self):
        # Integer letter counts only. No sequence of this length is allocated.
        full = C.QUERY_INDEXED_MIN_DB
        self.assertEqual(full, 256 * (1 << 20))
        self.assertIs(type(full), int)
        query_letters = 3
        subsets = [(4, 5, "discovery"), (6, 7, "replay")]
        for database_letters, subset_query_letters, tag in subsets:
            self.assertGreater(database_letters, 0)
            self.assertGreater(subset_query_letters, 0)
            C.check_preconditions(database_letters, subset_query_letters, tag)

        with self.assertRaises(C.ContractError) as caught:
            M.check_new_release_letters(full, query_letters, subsets)
        self.assertIn("256 MiB", str(caught.exception))
        self.assertIn(str(full), str(caught.exception))

        M.check_new_release_letters(full - 1, query_letters, subsets)

        with self.assertRaises(C.ContractError):
            M.check_new_release_letters(100, query_letters, [(0, query_letters, "discovery")])


class CompletionIdentity(unittest.TestCase):
    def test_early_refusal_does_not_accept_another_runs_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            marker = {
                "kind": "release_index_completion",
                "schema": 1,
                "run_id": "run-previous",
                "output": "update_output.m8",
                "output_sha256": "ab" * 32,
                "next_index": "release_index.idx",
                "next_index_sha256": "cd" * 32,
            }
            path = work / "completion.json"
            path.write_text(json.dumps(marker), encoding="utf-8")
            (work / "status.json").write_text(
                json.dumps({"status": "REFUSED", "refusal_kind": "CONTRACT_REFUSAL"}),
                encoding="utf-8",
            )
            before = path.read_bytes()

            self.assertFalse(
                M.completion_valid_for_run(work, "run-next", early_refusal=True)
            )
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue(path.is_file())

            self.assertFalse(
                M.completion_valid_for_run(work, "run-previous", early_refusal=True)
            )
            self.assertEqual(path.read_bytes(), before)

            self.assertFalse(
                M.completion_valid_for_run(work, "run-next", early_refusal=False)
            )
            self.assertTrue(
                M.completion_valid_for_run(work, "run-previous", early_refusal=False)
            )
            self.assertEqual(path.read_bytes(), before)


class ThetaRequired(unittest.TestCase):
    def test_omitted_theta_refuses_before_frozen_update(self):
        default = inspect.signature(M.update).parameters["theta"].default
        self.assertIsNot(default, C.THETA)
        forwarded = inspect.getsource(M.update).replace(" ", "").replace("\n", "")
        self.assertIn("theta=theta", forwarded)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "run"
            with self.assertRaises(C.ContractError) as caught:
                M.update(
                    diamond=root / "diamond",
                    old_fasta=root / "old.faa",
                    new_fasta=root / "new.faa",
                    query=root / "query.faa",
                    cache=root / "cache.m8",
                    cache_meta={},
                    work=work,
                )
            self.assertIn("theta", str(caught.exception))
            self.assertFalse(work.exists())
            self.assertEqual(list(root.iterdir()), [])


class DependencyPin(unittest.TestCase):
    def test_stand_in_constant_source_changes_the_pin(self):
        self.assertNotIn("ID_DELIMITERS", inspect.getsource(stand_in_diamond_id))
        self.assertNotEqual(
            inspect.getsource(stand_in_diamond_id),
            inspect.getsource(C.diamond_id),
        )
        source = Path(__file__).read_text(encoding="utf-8")
        assignment_at = source.index("\nSTAND_IN_DELIMITERS = ")
        line_end = source.index("\n", assignment_at + 1)
        assignment = source[assignment_at + 1:line_end + 1]
        changed = assignment.replace("=", " =", 1)
        self.assertNotEqual(assignment, changed)
        altered = source[:assignment_at + 1] + changed + source[line_end + 1:]

        original_pin = M.pin_function(
            stand_in_diamond_id, ("STAND_IN_DELIMITERS",), module_source=source,
        )
        changed_pin = M.pin_function(
            stand_in_diamond_id, ("STAND_IN_DELIMITERS",), module_source=altered,
        )
        self.assertNotEqual(original_pin, changed_pin)

        comment_only = source.replace(
            "These tests have not been executed.",
            "These tests have not been executed. ",
            1,
        )
        self.assertEqual(
            original_pin,
            M.pin_function(
                stand_in_diamond_id, ("STAND_IN_DELIMITERS",), module_source=comment_only,
            ),
        )

        live = inspect.getsource(stand_in_diamond_id)
        tampered_function = source.replace(live, live.replace("header", "header ", 1), 1)
        self.assertEqual(
            original_pin,
            M.pin_function(
                stand_in_diamond_id,
                ("STAND_IN_DELIMITERS",),
                module_source=tampered_function,
            ),
        )


if __name__ == "__main__":
    # These tests have not been executed.
    unittest.main(verbosity=1)
