#!/usr/bin/env python3
"""Set join of W_window_only at a radius with C_Δ ∪ C_R.

exploratory. s3=false. speed_claim=false.
Imports pair_stream.compute_delta_nrec and order_stream.classify_reasons.
Does not edit either module. Reads a finished order OUT; writes a fresh OUT.
"""
from __future__ import annotations

import argparse
import array
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import order_stream as OS  # noqa: E402
import pair_stream as PS  # noqa: E402


class JoinFailure(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _load_release(raw: Path) -> PS.ReleaseIndex:
    digests = bytearray()
    lens = array.array("I")
    n = 0
    total = 0
    with raw.open(encoding="utf-8") as handle:
        for line in handle:
            _ord, digest, length_s, _lam, _rho, _acc, _n = line.rstrip("\n").split("\t")
            digests.extend(bytes.fromhex(digest))
            length = int(length_s)
            lens.append(length)
            total += length
            n += 1
            if n % 5_000_000 == 0:
                print(f"load_release {raw.name} n={n}", flush=True)
    return PS.ReleaseIndex(n, total, digests, lens, "", raw, raw)


def _write_changed(prior_work: Path, dest: Path) -> int:
    delta = OS.load_u64(prior_work / "delta64.txt")
    rm = OS.load_u64(prior_work / "rm64.txt")
    n = 0
    with (prior_work / "u_by_o1.tsv").open(encoding="utf-8") as src, dest.open("w", encoding="utf-8") as out:
        for line in src:
            parts = line.rstrip("\n").split("\t")
            o1 = int(parts[1])
            label, _a, _b = OS.classify_reasons((parts[2], parts[3]), (parts[4], parts[5]), delta, rm)
            if label != "C0":
                out.write(f"{o1}\n")
                n += 1
    return n


def _symdiff(wo_path: Path, changed_path: Path, lens: array.array) -> dict:
    """Both index files are sorted ascending, one integer per line."""

    def nxt(handle):
        line = handle.readline()
        return int(line) if line else None

    only_wo = only_c = 0
    wo_short = wo_long = c_short = c_long = 0
    L_only_wo = L_only_c = 0
    with wo_path.open(encoding="utf-8") as fw, changed_path.open(encoding="utf-8") as fc:
        a = nxt(fw)
        b = nxt(fc)
        while a is not None or b is not None:
            if a is not None and (b is None or a < b):
                only_wo += 1
                length = int(lens[a])
                L_only_wo += length
                if length < 8:
                    wo_short += 1
                else:
                    wo_long += 1
                a = nxt(fw)
            elif b is not None and (a is None or b < a):
                only_c += 1
                length = int(lens[b])
                L_only_c += length
                if length < 8:
                    c_short += 1
                else:
                    c_long += 1
                b = nxt(fc)
            else:
                a = nxt(fw)
                b = nxt(fc)
    return {
        "symmetric_difference": only_wo + only_c,
        "only_window": only_wo,
        "only_C": only_c,
        "only_window_short": wo_short,
        "only_window_long": wo_long,
        "only_C_short": c_short,
        "only_C_long": c_long,
        "L_only_window": L_only_wo,
        "L_only_C": L_only_c,
        "short_total": wo_short + c_short,
        "long_total": wo_long + c_long,
    }


def run(prior: Path, out: Path, before: int, after: int, uniref_gate: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print(f"task=order_setjoin before={before} after={after}", flush=True)
    prior_work = prior / "work"
    n_changed = _write_changed(prior_work, work / "c_changed.txt")
    print(f"c_changed={n_changed}", flush=True)
    old = _load_release(prior_work / "raw0.tsv")
    new = _load_release(prior_work / "raw1.tsv")
    _delta, n_rec = PS.compute_delta_nrec(old, new, before, after, work)
    # Index files are on disk. Drop the in-memory sets before the merge.
    n_wo = len(n_rec)
    n_delta = len(_delta)
    del _delta, n_rec, old
    diff = _symdiff(work / "n_rec_indices.txt", work / "c_changed.txt", new.lens)
    diff["n_window_only"] = n_wo
    diff["n_delta"] = n_delta
    diff["n_changed"] = n_changed
    diff["before"] = before
    diff["after"] = after
    diff["tolerance"] = 1_600_451
    diff["within_tolerance"] = diff["symmetric_difference"] <= 1_600_451
    if uniref_gate and n_delta != 8_910_702:
        raise JoinFailure(2, f"DELTA_COUNT_FAIL {n_delta}")
    payload = {
        "label": "exploratory",
        "s3": False,
        "speed_claim": False,
        "diff": diff,
    }
    (out / "SETJOIN.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(diff, indent=2), flush=True)
    print("order_setjoin_done", flush=True)
    return payload


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--before", type=int, default=8)
    p.add_argument("--after", type=int, default=8)
    p.add_argument("--uniref-gate", action="store_true")
    args = p.parse_args(argv)
    try:
        run(args.prior, args.out, args.before, args.after, args.uniref_gate)
    except JoinFailure as exc:
        print(f"JOIN_FAIL code={exc.code} {exc}", flush=True)
        return exc.code
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
