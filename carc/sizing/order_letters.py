#!/usr/bin/env python3
"""Letter masses of Δ, C0, CΔ, C_R from a finished order_stream OUT.

exploratory. s3=false. speed_claim=false.
Reads the prior OUT. Does not edit order_stream.py or that directory.
Class labels are recomputed with order_stream.classify_reasons.
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, ROUND_CEILING
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import order_stream as OS  # noqa: E402

# Integrity against job 14954459. Not a fitted letter threshold.
UNIREF_COUNTS = {
    "Delta": 8_910_702,
    "C0": 1_896_863,
    "Cdelta": 10_932_656,
    "CR": 19_503_303,
    "n1": 41_243_524,
    "L1": 12_727_386_480,
}


class LetterFailure(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def ceil_sig_ratio(num: int, den: int, sig: int = 4) -> str:
    """Ceiling of num/den to `sig` significant figures, as a decimal string."""
    if den <= 0:
        raise LetterFailure(2, "non-positive denominator")
    if num <= 0:
        return "0"
    value = Decimal(num) / Decimal(den)
    exp = value.adjusted()
    quantum = Decimal(10) ** (exp - (sig - 1))
    return format(value.quantize(quantum, rounding=ROUND_CEILING), "f")


def letter_masses(prior: Path) -> dict:
    work = prior / "work"
    raw1 = work / "raw1.tsv"
    by_o1 = work / "u_by_o1.tsv"
    delta = OS.load_u64(work / "delta64.txt")
    rm = OS.load_u64(work / "rm64.txt")
    sums = {"Delta": 0, "C0": 0, "Cdelta": 0, "CR": 0}
    counts = {"Delta": 0, "C0": 0, "Cdelta": 0, "CR": 0}
    n1 = 0
    L1 = 0
    with raw1.open(encoding="utf-8") as fr, by_o1.open(encoding="utf-8") as fu:
        uline = fu.readline()
        u = _parse_u(uline) if uline else None
        prev_o1 = -1
        for line in fr:
            ord_s, _digest, length_s, _lam, _rho, _acc, _n = line.rstrip("\n").split("\t")
            o = int(ord_s)
            length = int(length_s)
            if o != n1:
                raise LetterFailure(2, f"raw1 ordinal gap at {o}, expected {n1}")
            n1 += 1
            L1 += length
            if u is not None and u[0] < o:
                raise LetterFailure(2, f"u ordinal {u[0]} missing from raw1")
            if u is not None and u[0] == o:
                if u[0] <= prev_o1:
                    raise LetterFailure(2, f"u_by_o1 not strictly increasing at {u[0]}")
                prev_o1 = u[0]
                label, _hd, _hr = OS.classify_reasons(u[1], u[2], delta, rm)
                sums[label] += length
                counts[label] += 1
                uline = fu.readline()
                u = _parse_u(uline) if uline else None
            else:
                sums["Delta"] += length
                counts["Delta"] += 1
            if n1 % 5_000_000 == 0:
                print(f"letters_progress n={n1}", flush=True)
        if u is not None:
            raise LetterFailure(2, f"trailing u ordinal {u[0]}")
    if sums["Delta"] + sums["C0"] + sums["Cdelta"] + sums["CR"] != L1:
        raise LetterFailure(2, "PARTITION_FAIL letters")
    if counts["Delta"] + counts["C0"] + counts["Cdelta"] + counts["CR"] != n1:
        raise LetterFailure(2, "PARTITION_FAIL counts")
    lc0 = sums["C0"]
    f = (L1 - lc0) / L1 if L1 else None
    inv = (L1 / (L1 - lc0)) if L1 > lc0 else None
    return {
        "n1": n1,
        "L1": L1,
        "L": sums,
        "counts": counts,
        "L_frac": {k: (sums[k] / L1 if L1 else None) for k in sums},
        "underline_f_L": f,
        "one_over_underline_f_L": inv,
        "one_over_underline_f_L_ceil4": (
            ceil_sig_ratio(L1, L1 - lc0, 4) if L1 > lc0 else None
        ),
        "L_C0_over_L1": (lc0 / L1 if L1 else None),
        "f3_pass": bool(L1 and lc0 < L1 / 3),
    }


def _parse_u(line: str):
    parts = line.rstrip("\n").split("\t")
    # o0, o1, lam0, rho0, lam1, rho1, ...
    return int(parts[1]), (parts[2], parts[3]), (parts[4], parts[5])


def _check_prior_inputs(prior: Path) -> dict:
    summary = json.loads((prior / "SUMMARY.json").read_text())
    inputs = summary["inputs"]
    expect = {
        "sha256_0": "75b84190495cfa2585767c6e09e001cf9cd18b5200d921b0fbbbcdd0d0c3d6bc",
        "md5_1": "0dd988dc772143255691f30c0fb9e396",
        "size0": 16956977217,
        "size1": 9182717121,
    }
    bad = [k for k, v in expect.items() if inputs.get(k) != v]
    if bad:
        raise LetterFailure(2, "INPUT_SHA_MISMATCH " + ",".join(bad))
    return inputs


def run(prior: Path, out: Path, uniref_gate: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print("task=order_letters", flush=True)
    inputs = _check_prior_inputs(prior) if uniref_gate else None
    masses = letter_masses(prior)
    if uniref_gate:
        if masses["L1"] != UNIREF_COUNTS["L1"] or masses["n1"] != UNIREF_COUNTS["n1"]:
            raise LetterFailure(2, f"COUNT_FAIL L1/n1 {masses['L1']} {masses['n1']}")
        for key, exp in UNIREF_COUNTS.items():
            if key in ("n1", "L1"):
                continue
            if masses["counts"][key] != exp:
                raise LetterFailure(2, f"COUNT_FAIL {key} {masses['counts'][key]} != {exp}")
    payload = {
        "label": "exploratory",
        "s3": False,
        "speed_claim": False,
        "inputs": inputs,
        "masses": masses,
        "prediction_L_C0_over_L1_le_0.10": (
            masses["L_C0_over_L1"] is not None and masses["L_C0_over_L1"] <= 0.10
        ),
        "prediction_one_over_f_lt_1.12": (
            masses["one_over_underline_f_L"] is not None and masses["one_over_underline_f_L"] < 1.12
        ),
    }
    (out / "LETTERS.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload["masses"], indent=2), flush=True)
    print("order_letters_done", flush=True)
    return payload


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--uniref-gate", action="store_true")
    args = p.parse_args(argv)
    try:
        run(args.prior, args.out, args.uniref_gate)
    except LetterFailure as exc:
        print(f"LETTERS_FAIL code={exc.code} {exc}", flush=True)
        return exc.code
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
