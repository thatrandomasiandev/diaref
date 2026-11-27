#!/usr/bin/env python3
"""Synthetic gates for order_stream. exploratory. s3=false. speed_claim=false.

Coverage: every C0 / Cdelta / CR branch, both Delta-neighbour and Rm-neighbour
entries into Cdelta, and both file edges (⊥).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import order_stream as OS  # noqa: E402


def hdr(acc: str, n: int, name: str = "Name") -> str:
    return f"{acc} {name} n={n} Tax=T TaxID=1 RepID=R{acc}"


def write_fa(path: Path, records: list[tuple[str, str]]) -> None:
    path.write_text("".join(f">{h}\n{s}\n" for h, s in records), encoding="utf-8")


def ns(**kwargs):
    base = dict(
        uniref_gate=False,
        expect_sha256_0=None,
        expect_md5_1=None,
        expect_size_0=None,
        expect_size_1=None,
    )
    base.update(kwargs)
    return type("A", (), base)()


def run_case(root: Path, name: str, recs0, recs1, **kw):
    case = root / name
    case.mkdir(parents=True)
    write_fa(case / "a.fa", recs0)
    write_fa(case / "b.fa", recs1)
    return OS.run(case / "a.fa", case / "b.fa", case / "out", ns(**kw))


def approx(a, b, tol=1e-12) -> bool:
    return abs(a - b) <= tol


def test_lis_and_classify() -> None:
    import array

    ranks = array.array("I", [0, 1, 2, 3])
    a_u, ell, adj, lis = OS.adjacency_and_lis(ranks)
    assert a_u == 1 and ell == 1 and adj == 3 and lis == 4
    ranks = array.array("I", [0, 2, 1, 3])
    a_u, ell, adj, lis = OS.adjacency_and_lis(ranks)
    assert a_u == 0 and adj == 0 and lis == 3 and approx(ell, 0.75)
    ranks = array.array("I", [2, 1, 0])
    a_u, ell, _adj, lis = OS.adjacency_and_lis(ranks)
    assert a_u == 0 and lis == 1 and approx(ell, 1 / 3)
    one = array.array("I", [0])
    a_u, ell, _adj, lis = OS.adjacency_and_lis(one)
    assert a_u == 1 and ell == 1 and lis == 1

    empty = array.array("Q")
    assert OS.classify_record(("", "aa"), ("", "aa"), empty, empty) == "C0"
    delta = array.array("Q", [int("ab", 16)])
    # n1 right neighbour in Delta, n0 neighbours not in Rm
    assert OS.classify_record(("aa", "bb"), ("aa", "ab"), delta, empty) == "Cdelta"
    rm = array.array("Q", [int("cc", 16)])
    assert OS.classify_record(("cc", "bb"), ("aa", "bb"), empty, rm) == "Cdelta"
    assert OS.classify_record(("aa", "bb"), ("bb", "aa"), empty, empty) == "CR"
    # edge sentinels are not members
    assert OS.classify_record(("", "bb"), ("", "aa"), empty, empty) == "CR"


def test_identity(root: Path) -> dict:
    long = "A" * 80
    recs = [(hdr("A", 3), long), (hdr("B", 2), long), (hdr("C", 1), long)]
    summary = run_case(root, "identity", recs, recs)
    s1, t1, t2 = summary["section1"], summary["T1"], summary["T2"]
    assert (s1["U"], s1["Delta"], s1["Rm"]) == (3, 0, 0)
    assert s1["q0"] == 0 and s1["q1"] == 0
    assert t1["a_U"] == 1 and t1["ell"] == 1
    assert (t2["C0"], t2["Cdelta"], t2["CR"]) == (3, 0, 0)
    assert summary["T3"] is None
    raw = (root / "identity" / "out" / "work" / "raw0.tsv").read_text().splitlines()
    rows = [line.split("\t") for line in raw]
    assert rows[0][3] == "" and rows[-1][4] == ""
    assert rows[0][4] == rows[1][1][:16]
    assert rows[1][3] == rows[0][1][:16]
    # identity bytes match the PAIR rule
    h, seq = recs[0]
    expect = hashlib.sha256((h + "\n" + seq).encode()).hexdigest()
    assert rows[0][1] == expect
    assert t2["left_edge"] >= 1 and t2["right_edge"] >= 1
    return summary


def test_insert(root: Path) -> dict:
    long = "C" * 80
    r0 = [(hdr("A", 3), long), (hdr("B", 2), long), (hdr("C", 1), long)]
    r1 = [
        (hdr("A", 3), long),
        (hdr("X", 9), long),
        (hdr("B", 2), long),
        (hdr("Y", 8), long),
        (hdr("C", 1), long),
    ]
    summary = run_case(root, "insert", r0, r1)
    assert (summary["section1"]["U"], summary["section1"]["Delta"], summary["section1"]["Rm"]) == (3, 2, 0)
    assert summary["T1"]["a_U"] == 1 and summary["T1"]["ell"] == 1
    t2 = summary["T2"]
    assert (t2["C0"], t2["Cdelta"], t2["CR"]) == (0, 3, 0)
    assert t2["via_delta_only"] == 3
    return summary


def test_removal(root: Path) -> dict:
    long = "G" * 80
    r0 = [(hdr("A", 3), long), (hdr("X", 9), long), (hdr("B", 1), long)]
    r1 = [(hdr("A", 3), long), (hdr("B", 1), long)]
    summary = run_case(root, "removal", r0, r1)
    assert (summary["section1"]["U"], summary["section1"]["Delta"], summary["section1"]["Rm"]) == (2, 0, 1)
    assert summary["T1"]["a_U"] == 1
    t2 = summary["T2"]
    assert (t2["C0"], t2["Cdelta"], t2["CR"]) == (0, 2, 0)
    assert t2["via_rm_only"] == 2
    return summary


def test_swap(root: Path) -> dict:
    long = "T" * 80
    r0 = [(hdr(a, n), long) for a, n in (("A", 4), ("B", 3), ("C", 2), ("D", 1))]
    r1 = [(hdr(a, n), long) for a, n in (("A", 4), ("C", 2), ("B", 3), ("D", 1))]
    summary = run_case(root, "swap", r0, r1)
    assert summary["section1"]["U"] == 4
    assert summary["T1"]["a_U"] == 0 and approx(summary["T1"]["ell"], 0.75)
    assert (summary["T2"]["C0"], summary["T2"]["Cdelta"], summary["T2"]["CR"]) == (0, 0, 4)
    t3 = summary["T3"]
    assert t3 is not None
    assert t3["s0"]["s"] == 1
    assert approx(t3["s1"]["s"], 2 / 3)
    assert approx(t3["s0"]["s_tie"], 1)
    assert approx(t3["s1"]["s_tie"], 2 / 3)
    assert t3["U_n_mismatch"] == 0
    return summary


def test_reversal(root: Path) -> dict:
    long = "R" * 80
    r0 = [(hdr(a, n), long) for a, n in (("A", 3), ("B", 2), ("C", 1))]
    r1 = list(reversed(r0))
    summary = run_case(root, "reversal", r0, r1)
    assert summary["T1"]["a_U"] == 0 and approx(summary["T1"]["ell"], 1 / 3)
    assert summary["T2"]["CR"] == 3 and summary["T2"]["C0"] == 0
    return summary


def test_tie_and_short(root: Path) -> dict:
    # a_U = 0 so T3 runs. Lengths both ≥ 48. Equal n, shorter record first,
    # so K = (-n, -length, acc) is not sorted while m is non-increasing.
    recs0 = [
        (hdr("B", 5), "A" * 60),
        (hdr("A", 5), "A" * 80),
        (hdr("C", 1), "A" * 80),
    ]
    recs1 = list(reversed(recs0))
    summary = run_case(root, "tie", recs0, recs1)
    assert summary["T1"]["a_U"] == 0
    assert summary["section1"]["q0"] == 0
    t3 = summary["T3"]
    assert t3["s0"]["s"] == 1
    assert approx(t3["s0"]["s_tie"], 0.5)
    assert approx(t3["s1"]["s"], 0.5)
    assert approx(t3["s1"]["s_tie"], 0.5)
    # short-record fraction on a preserved pair
    short0 = [(hdr("S", 2), "A" * 8), (hdr("L", 2), "A" * 80)]
    short = run_case(root, "short", short0, short0)
    assert approx(short["section1"]["q0"], 0.5)
    assert approx(short["section1"]["q1"], 0.5)
    assert short["T2"]["C0"] == 2
    return summary


def test_single_edge(root: Path) -> dict:
    recs = [(hdr("A", 1), "A" * 80)]
    summary = run_case(root, "single", recs, recs)
    assert summary["section1"]["U"] == 1
    assert summary["T1"]["a_U"] == 1 and summary["T1"]["ell"] == 1
    assert summary["T2"]["C0"] == 1
    assert summary["T2"]["left_edge"] >= 1 and summary["T2"]["right_edge"] >= 1
    return summary


def test_duplicate(root: Path) -> None:
    long = "D" * 80
    recs0 = [(hdr("A", 1), long), (hdr("A", 1), long)]
    recs1 = [(hdr("A", 1), long)]
    try:
        run_case(root, "dup", recs0, recs1)
    except OS.OrderFailure as exc:
        assert exc.code == 2 and "duplicate digest" in str(exc)
        return
    raise AssertionError("duplicate digest was accepted")


def test_input_and_section1(root: Path) -> None:
    long = "Z" * 80
    recs = [(hdr("A", 1), long)]
    try:
        run_case(root, "badsha", recs, recs, expect_sha256_0="0" * 64)
    except OS.OrderFailure as exc:
        assert "INPUT_MISMATCH" in str(exc)
    else:
        raise AssertionError("sha mismatch accepted")
    try:
        run_case(root, "gate", recs, recs, uniref_gate=True)
    except OS.OrderFailure as exc:
        assert "SECTION1_FAIL" in str(exc)
    else:
        raise AssertionError("uniref gate accepted a fixture")
    summary = json.loads((root / "gate" / "out" / "SUMMARY.json").read_text())
    assert summary["section1"]["ok"] is False
    assert "T1" not in summary


def main() -> int:
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print("task=test_order_stream", flush=True)
    test_lis_and_classify()
    summaries = [
        test_identity(out),
        test_insert(out),
        test_removal(out),
        test_swap(out),
        test_reversal(out),
        test_tie_and_short(out),
        test_single_edge(out),
    ]
    test_duplicate(out)
    test_input_and_section1(out)
    branches = set()
    saw_delta = saw_rm = saw_left = saw_right = False
    for summary in summaries:
        t2 = summary["T2"]
        if t2["C0"]:
            branches.add("C0")
        if t2["Cdelta"]:
            branches.add("Cdelta")
        if t2["CR"]:
            branches.add("CR")
        if t2["via_delta_only"] or t2["via_both"]:
            saw_delta = True
        if t2["via_rm_only"] or t2["via_both"]:
            saw_rm = True
        if t2["left_edge"]:
            saw_left = True
        if t2["right_edge"]:
            saw_right = True
    coverage = {
        "branches": sorted(branches),
        "saw_delta_neighbor": saw_delta,
        "saw_rm_neighbor": saw_rm,
        "saw_left_edge": saw_left,
        "saw_right_edge": saw_right,
    }
    ok = branches == {"C0", "Cdelta", "CR"} and saw_delta and saw_rm and saw_left and saw_right
    (out / "COVERAGE.json").write_text(json.dumps({"ok": ok, **coverage}, indent=2) + "\n")
    print(json.dumps(coverage), flush=True)
    if not ok:
        print("COVERAGE_FAIL", flush=True)
        return 2
    print("ORDER_TESTS_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
