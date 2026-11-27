#!/usr/bin/env python3
"""Synthetic gate for order_letters. exploratory. s3=false. speed_claim=false."""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import order_letters as OL  # noqa: E402
import order_stream as OS  # noqa: E402


def hdr(acc: str, n: int = 1) -> str:
    return f"{acc} Name n={n} Tax=T TaxID=1 RepID=R{acc}"


def write_fa(path: Path, recs) -> None:
    path.write_text("".join(f">{h}\n{s}\n" for h, s in recs), encoding="utf-8")


def ns():
    return type("A", (), dict(
        uniref_gate=False, expect_sha256_0=None, expect_md5_1=None,
        expect_size_0=None, expect_size_1=None,
    ))()


def prior(root: Path, name: str, recs0, recs1) -> Path:
    case = root / name
    case.mkdir(parents=True)
    write_fa(case / "a.fa", recs0)
    write_fa(case / "b.fa", recs1)
    out = case / "order"
    OS.run(case / "a.fa", case / "b.fa", out, ns())
    return out


def test_identity(root: Path) -> None:
    recs = [(hdr("A"), "A" * 10), (hdr("B"), "B" * 20), (hdr("C"), "C" * 30)]
    p = prior(root, "id", recs, recs)
    got = OL.run(p, root / "id" / "letters", False)
    m = got["masses"]
    assert m["L1"] == 60
    assert m["L"]["C0"] == 60
    assert m["L"]["Delta"] == 0 and m["L"]["CR"] == 0
    assert m["underline_f_L"] == 0
    assert m["f3_pass"] is False


def test_removal(root: Path) -> None:
    r0 = [(hdr("A"), "A" * 10), (hdr("X"), "X" * 5), (hdr("B"), "B" * 20)]
    r1 = [(hdr("A"), "A" * 10), (hdr("B"), "B" * 20)]
    p = prior(root, "rm", r0, r1)
    m = OL.run(p, root / "rm" / "letters", False)["masses"]
    assert m["L1"] == 30
    assert m["counts"]["Cdelta"] == 2 and m["counts"]["C0"] == 0
    assert m["L"]["Cdelta"] == 30
    assert m["underline_f_L"] == 1
    assert m["one_over_underline_f_L_ceil4"] == "1.000"
    assert m["f3_pass"] is True


def test_ceil() -> None:
    # 10/9 = 1.111... ceiling to 4 sig figs is 1.112
    assert OL.ceil_sig_ratio(10, 9, 4) == "1.112"
    assert OL.ceil_sig_ratio(2, 2, 4) == "1.000"


def main() -> int:
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    print("task=test_order_letters", flush=True)
    test_ceil()
    test_identity(out)
    test_removal(out)
    print("LETTER_TESTS_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
