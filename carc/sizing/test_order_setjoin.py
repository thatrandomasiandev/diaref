#!/usr/bin/env python3
"""Synthetic gate for order_setjoin. exploratory. s3=false. speed_claim=false."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import order_setjoin as J  # noqa: E402
import order_stream as OS  # noqa: E402


def hdr(acc: str) -> str:
    return f"{acc} Name n=1 Tax=T TaxID=1 RepID=R{acc}"


def write_fa(path: Path, recs) -> None:
    path.write_text("".join(f">{h}\n{s}\n" for h, s in recs), encoding="utf-8")


def ns():
    return type("A", (), dict(
        uniref_gate=False, expect_sha256_0=None, expect_md5_1=None,
        expect_size_0=None, expect_size_1=None,
    ))()


def prior(root: Path, name: str, recs0, recs1) -> Path:
    case = root / name
    case.mkdir(parents=True, exist_ok=True)
    write_fa(case / "a.fa", recs0)
    write_fa(case / "b.fa", recs1)
    out = case / "order"
    OS.run(case / "a.fa", case / "b.fa", out, ns())
    return out


def test_long_swap(root: Path) -> None:
    # All lengths ≥ 8. Immediate-neighbour change is exactly the (8,8) window.
    recs0 = [(hdr(a), "A" * 20) for a in "ABCD"]
    recs1 = [(hdr(a), "A" * 20) for a in "ACBD"]
    p = prior(root, "swap", recs0, recs1)
    diff = J.run(p, root / "swap" / "join", 8, 8, False)["diff"]
    assert diff["symmetric_difference"] == 0, diff
    assert diff["only_C"] == 0 and diff["only_window"] == 0
    assert diff["n_window_only"] == 4 and diff["n_changed"] == 4


def test_spill(root: Path) -> None:
    # C's immediate neighbours match, but B is shorter than 8, so (8,8) sees A vs X.
    r0 = [(hdr("A"), "A" * 100), (hdr("B"), "B" * 3), (hdr("C"), "C" * 100)]
    r1 = [(hdr("X"), "X" * 100), (hdr("B"), "B" * 3), (hdr("C"), "C" * 100)]
    p = prior(root, "spill", r0, r1)
    diff = J.run(p, root / "spill" / "join", 8, 8, False)["diff"]
    assert diff["only_C"] == 0, diff
    assert diff["only_window"] == 1, diff
    assert diff["only_window_long"] == 1
    assert diff["only_window_short"] == 0
    assert diff["symmetric_difference"] == 1


def main() -> int:
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    print("task=test_order_setjoin", flush=True)
    test_long_swap(out)
    test_spill(out)
    print("SETJOIN_TESTS_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
