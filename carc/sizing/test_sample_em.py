#!/usr/bin/env python3
"""Gate for the Q4 sample rule. exploratory. s3=false. speed_claim=false."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import sample_em as S  # noqa: E402


def test_rule_and_order(root: Path) -> None:
    src = root / "src.fa"
    # Four records. Which are kept is decided by the rule, then checked.
    recs = [("A", "AC"), ("B", "DE"), ("C", "GH"), ("D", "IK")]
    src.write_text("".join(f">{a} n=1\n{s}\n" for a, s in recs), encoding="utf-8")
    dest = root / "sample.fa"
    stats = {}
    with dest.open("w", encoding="utf-8", newline="") as sink:
        stats = S.stream_sample(src, 2, sink)
    kept = []
    for a, _s in recs:
        if S.in_sample(a, 2):
            kept.append(a)
    text = dest.read_text()
    assert stats["n"] == len(kept)
    assert stats["n_in"] == 4
    # stream order of the kept accessions
    headers = [line[1:].split()[0] for line in text.splitlines() if line.startswith(">")]
    assert headers == kept
    for acc in kept:
        assert S.in_sample(acc, 2)
    for acc, _s in recs:
        if acc not in kept:
            assert not S.in_sample(acc, 2)


def main() -> int:
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    print("task=test_sample_em", flush=True)
    test_rule_and_order(out)
    print("SAMPLE_TESTS_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
