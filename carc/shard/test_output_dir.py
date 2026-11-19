#!/usr/bin/env python3
"""Pin the stage directory that a FASTA write requires.

``Path.write_text`` into a missing parent is the failure. ``prepare_output_dir``
creates that directory once and refuses a second call.
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from carc.shard.controls import Stop, prepare_output_dir  # noqa: E402


class OutputDirTests(unittest.TestCase):
    def test_write_text_missing_parent_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "stage" / "ref.faa"
            with self.assertRaises(FileNotFoundError):
                target.write_text(">x\nM\n")

    def test_prepare_output_dir_creates_then_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / "work" / "s0"
            created = prepare_output_dir(stage)
            self.assertEqual(created, stage)
            self.assertTrue(stage.is_dir())
            with self.assertRaises(Stop) as caught:
                prepare_output_dir(stage)
            self.assertEqual(caught.exception.problem, "output directory exists")


if __name__ == "__main__":
    unittest.main(verbosity=1)
