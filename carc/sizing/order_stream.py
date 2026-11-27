#!/usr/bin/env python3
"""Induced order of unchanged UniRef identities (exploratory).

s3=false. speed_claim=false. Does not edit pair_stream.py or frozen modules.
Identity is sha256(utf8(header + '\\n' + sequence)), imported as the same
bytes pair_stream.index_release writes. Neighbour identities are truncated
to 64 bits for the C partition only.

Claim "window-only dominance is explained by Delta density" stays suspended;
this program reports measurements.
"""
from __future__ import annotations

import argparse
import array
import bisect
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import pair_stream as PS  # noqa: E402
from pair_interpret_b1 import parse_uniref_header  # noqa: E402

# Registered UniRef50 2026_03 → 2026_04 gate (PAIR 14874901). Not a fitted constant.
UNIREF_GATE = {
    "n0": 38_840_027,
    "n1": 41_243_524,
    "U": 32_332_822,
    "Delta": 8_910_702,
    "Rm": 6_507_205,
}
WINDOW_ONLY_TARGET = 30_437_034
T3_TRIGGER = 0.99  # run T3 only when a_U < this (prompt)
# Truncation: C(8e7, 2) / 2^64 ≈ 1.7e-4 expected colliding pairs among ~8e7 ids.
TRUNCATION_COLLISION_EXPECTATION = 1.7e-4


class OrderFailure(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def _mark(msg: str) -> None:
    print(msg, flush=True)


def file_digest(path: Path, kind: str) -> str:
    h = hashlib.sha256() if kind == "sha256" else hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sort(src: Path, dst: Path, key: str, work: Path) -> None:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    subprocess.run(
        ["sort", "-t", "\t", "-k", key, "-S", "2G", "-T", str(work), "-o", str(dst), str(src)],
        check=True,
        env=env,
    )


def emit_release(path: Path, dest: Path) -> dict:
    """Stream records. Row: ord, digest, length, λ64, ρ64, acc, n=."""
    n = 0
    total_L = 0
    short = 0
    pending: dict | None = None
    t0 = time.perf_counter()
    with dest.open("w", encoding="utf-8") as out:
        for acc, hdr, seq in PS.iter_fasta_records(path):
            raw = hashlib.sha256((hdr + "\n" + seq).encode()).digest()
            digest = raw.hex()
            d64 = raw[:8].hex()
            length = len(seq)
            _name, fields = parse_uniref_header(hdr)
            nval = fields.get("n", "")
            if length < 48:
                short += 1
            total_L += length
            lam = "" if pending is None else pending["d64"]
            if pending is not None:
                pending["rho"] = d64
                _write_row(out, pending)
            pending = {
                "ord": n,
                "digest": digest,
                "length": length,
                "lam": lam,
                "rho": "",
                "d64": d64,
                "acc": acc,
                "n": nval,
            }
            n += 1
            if n % 2_000_000 == 0:
                _mark(f"emit_progress path={path.name} n={n}")
        if pending is not None:
            _write_row(out, pending)
    return {
        "n": n,
        "L": total_L,
        "short": short,
        "q": (short / n) if n else None,
        "wall_s": time.perf_counter() - t0,
    }


def _write_row(out, row: dict) -> None:
    out.write(
        f"{row['ord']}\t{row['digest']}\t{row['length']}\t{row['lam']}\t{row['rho']}\t"
        f"{row['acc']}\t{row['n']}\n"
    )


def _parse_row(line: str) -> dict:
    ord_s, digest, length, lam, rho, acc, nval = line.rstrip("\n").split("\t")
    return {
        "ord": int(ord_s),
        "digest": digest,
        "length": int(length),
        "lam": lam,
        "rho": rho,
        "acc": acc,
        "n": nval,
    }


def _advance(handle, prev: str | None) -> dict | None:
    line = handle.readline()
    if not line:
        return None
    row = _parse_row(line)
    if prev is not None and row["digest"] == prev:
        raise OrderFailure(2, f"duplicate digest {row['digest']}")
    return row


def merge_sets(old_sorted: Path, new_sorted: Path, work: Path) -> dict:
    """Full-digest merge. Writes U neighbour rows and 64-bit Delta/Rm lists."""
    u_path = work / "u_neighbors.tsv"
    delta_path = work / "delta64.txt"
    rm_path = work / "rm64.txt"
    n_u = n_delta = n_rm = 0
    u_n_mismatch = 0
    with (
        old_sorted.open(encoding="utf-8") as fo,
        new_sorted.open(encoding="utf-8") as fn,
        u_path.open("w", encoding="utf-8") as fu,
        delta_path.open("w", encoding="utf-8") as fd,
        rm_path.open("w", encoding="utf-8") as fr,
    ):
        lo = _advance(fo, None)
        ln = _advance(fn, None)
        while lo is not None or ln is not None:
            if lo is not None and ln is not None and lo["digest"] == ln["digest"]:
                n_u += 1
                if lo["n"] != ln["n"]:
                    u_n_mismatch += 1
                fu.write(
                    f"{lo['ord']}\t{ln['ord']}\t{lo['lam']}\t{lo['rho']}\t"
                    f"{ln['lam']}\t{ln['rho']}\t{lo['n']}\t{ln['n']}\t{lo['acc']}\n"
                )
                prev = lo["digest"]
                lo = _advance(fo, prev)
                ln = _advance(fn, prev)
            elif ln is None or (lo is not None and lo["digest"] < ln["digest"]):
                n_rm += 1
                fr.write(lo["digest"][:16] + "\n")
                lo = _advance(fo, lo["digest"])
            else:
                n_delta += 1
                fd.write(ln["digest"][:16] + "\n")
                ln = _advance(fn, ln["digest"])
    return {
        "U": n_u,
        "Delta": n_delta,
        "Rm": n_rm,
        "u_n_mismatch": u_n_mismatch,
        "u_path": u_path,
        "delta_path": delta_path,
        "rm_path": rm_path,
    }


def load_u64(path: Path) -> array.array:
    out = array.array("Q")
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                out.append(int(line, 16))
    out_list = sorted(out)
    packed = array.array("Q", out_list)
    return packed


def _in_sorted(sorted_u64: array.array, hex64: str) -> bool:
    if not hex64:
        return False
    key = int(hex64, 16)
    i = bisect.bisect_left(sorted_u64, key)
    return i < len(sorted_u64) and sorted_u64[i] == key


def classify_record(n0: tuple[str, str], n1: tuple[str, str], delta: array.array, rm: array.array) -> str:
    """Return C0, Cdelta, or CR. Empty string is the file-edge sentinel ⊥."""
    if n0 == n1:
        return "C0"
    hit_delta = _in_sorted(delta, n1[0]) or _in_sorted(delta, n1[1])
    hit_rm = _in_sorted(rm, n0[0]) or _in_sorted(rm, n0[1])
    if hit_delta or hit_rm:
        return "Cdelta"
    return "CR"


def classify_reasons(n0: tuple[str, str], n1: tuple[str, str], delta: array.array, rm: array.array) -> tuple[str, bool, bool]:
    if n0 == n1:
        return "C0", False, False
    hit_delta = _in_sorted(delta, n1[0]) or _in_sorted(delta, n1[1])
    hit_rm = _in_sorted(rm, n0[0]) or _in_sorted(rm, n0[1])
    if hit_delta or hit_rm:
        return "Cdelta", hit_delta, hit_rm
    return "CR", False, False


def adjacency_and_lis(ranks: array.array) -> tuple[float, float, int, int]:
    """a_U and ℓ on ρ in o0 order. |U|<2: a_U=1 and ℓ=1 by vacuity (no pair / no inversion)."""
    n = len(ranks)
    if n < 2:
        return 1.0, 1.0, 0, n
    adj = 0
    for i in range(n - 1):
        if ranks[i + 1] == ranks[i] + 1:
            adj += 1
    a_u = adj / (n - 1)
    tails: array.array = array.array("I")
    for x in ranks:
        j = bisect.bisect_left(tails, x)
        if j == len(tails):
            tails.append(x)
        else:
            tails[j] = x
    lis = len(tails)
    return a_u, lis / n, adj, lis


def compute_t1(u_path: Path, work: Path) -> dict:
    by_o1 = work / "u_by_o1.tsv"
    _sort(u_path, by_o1, "2,2n", work)
    rank_pairs = work / "o0_rank.tsv"
    n = 0
    with by_o1.open(encoding="utf-8") as fin, rank_pairs.open("w", encoding="utf-8") as fout:
        for line in fin:
            o0 = line.split("\t", 1)[0]
            fout.write(f"{o0}\t{n}\n")
            n += 1
    by_o0 = work / "o0_rank_by_o0.tsv"
    _sort(rank_pairs, by_o0, "1,1n", work)
    ranks: array.array = array.array("I")
    with by_o0.open(encoding="utf-8") as handle:
        for line in handle:
            _o0, rank_s = line.rstrip("\n").split("\t")
            ranks.append(int(rank_s))
    if len(ranks) != n:
        raise OrderFailure(2, f"rank count {len(ranks)} != |U| {n}")
    a_u, ell, adj, lis = adjacency_and_lis(ranks)
    return {"a_U": a_u, "ell": ell, "adj": adj, "lis": lis, "U_ranked": n}


def compute_t2(u_path: Path, delta: array.array, rm: array.array) -> dict:
    c0 = cdelta = cr = 0
    via_delta = via_rm = via_both = 0
    left_edge = right_edge = 0
    with u_path.open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            # o0, o1, lam0, rho0, lam1, rho1, ...
            n0 = (parts[2], parts[3])
            n1 = (parts[4], parts[5])
            if n0[0] == "" or n1[0] == "":
                left_edge += 1
            if n0[1] == "" or n1[1] == "":
                right_edge += 1
            label, hit_d, hit_r = classify_reasons(n0, n1, delta, rm)
            if label == "C0":
                c0 += 1
            elif label == "Cdelta":
                cdelta += 1
                if hit_d and hit_r:
                    via_both += 1
                elif hit_d:
                    via_delta += 1
                else:
                    via_rm += 1
            else:
                cr += 1
    return {
        "C0": c0,
        "Cdelta": cdelta,
        "CR": cr,
        "via_delta_only": via_delta,
        "via_rm_only": via_rm,
        "via_both": via_both,
        "left_edge": left_edge,
        "right_edge": right_edge,
    }


def _key_tie(m: int, length: int, acc: str) -> tuple:
    """Descending n, then descending length, then ascending accession."""
    return (-m, -length, acc)


def compute_t3(raw0: Path, raw1: Path, work: Path, u_n_mismatch: int, n_u: int) -> dict:
    """Sort-key checks. Tie-break is the registered K = (-n, -length, accession)."""

    def scan(path: Path) -> dict:
        n_pairs = 0
        ge_n = 0
        tie_ok = 0
        missing = 0
        prev = None
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                row = _parse_row(line)
                if prev is not None:
                    n_pairs += 1
                    if prev["n"] == "" or row["n"] == "" or not prev["n"].isdigit() or not row["n"].isdigit():
                        missing += 1
                    else:
                        pm = int(prev["n"])
                        cm = int(row["n"])
                        if pm >= cm:
                            ge_n += 1
                        if _key_tie(pm, prev["length"], prev["acc"]) <= _key_tie(cm, row["length"], row["acc"]):
                            tie_ok += 1
                prev = row
        return {
            "pairs": n_pairs,
            "ge_n": ge_n,
            "tie_ok": tie_ok,
            "missing_pairs": missing,
            "s": (ge_n / n_pairs) if n_pairs else None,
            "s_tie": (tie_ok / n_pairs) if n_pairs else None,
        }

    s0 = scan(raw0)
    s1 = scan(raw1)
    # Accession-level n= disagreement (header-level). Accessions are unique under O7;
    # a duplicate aborts this comparison and is reported.
    acc0 = work / "acc0.tsv"
    acc1 = work / "acc1.tsv"
    _sort(raw0, acc0, "6,6", work)
    _sort(raw1, acc1, "6,6", work)
    both = n_diff = dup0 = dup1 = 0
    with acc0.open(encoding="utf-8") as f0, acc1.open(encoding="utf-8") as f1:
        line0 = f0.readline()
        line1 = f1.readline()
        prev0 = prev1 = None
        r0 = _parse_row(line0) if line0 else None
        r1 = _parse_row(line1) if line1 else None
        while r0 is not None or r1 is not None:
            if r0 is not None and prev0 == r0["acc"]:
                dup0 += 1
            if r1 is not None and prev1 == r1["acc"]:
                dup1 += 1
            if r0 is not None and r1 is not None and r0["acc"] == r1["acc"]:
                both += 1
                if r0["n"] != r1["n"]:
                    n_diff += 1
                prev0, prev1 = r0["acc"], r1["acc"]
                line0 = f0.readline()
                line1 = f1.readline()
                r0 = _parse_row(line0) if line0 else None
                r1 = _parse_row(line1) if line1 else None
            elif r1 is None or (r0 is not None and r0["acc"] < r1["acc"]):
                prev0 = r0["acc"]
                line0 = f0.readline()
                r0 = _parse_row(line0) if line0 else None
            else:
                prev1 = r1["acc"]
                line1 = f1.readline()
                r1 = _parse_row(line1) if line1 else None
    return {
        "s0": s0,
        "s1": s1,
        "U_n_mismatch": u_n_mismatch,
        "U_n_mismatch_fraction": (u_n_mismatch / n_u) if n_u else None,
        "acc_in_both": both,
        "acc_n_diff": n_diff,
        "acc_dup0": dup0,
        "acc_dup1": dup1,
        "b1_c_n": 3_125_107,
    }


def _check_inputs(fa0: Path, fa1: Path, args) -> dict:
    size0 = fa0.stat().st_size
    size1 = fa1.stat().st_size
    sha0 = file_digest(fa0, "sha256")
    md5_1 = file_digest(fa1, "md5")
    info = {"size0": size0, "size1": size1, "sha256_0": sha0, "md5_1": md5_1}
    _mark(f"input size0={size0} sha256_0={sha0}")
    _mark(f"input size1={size1} md5_1={md5_1}")
    mismatches = []
    if args.expect_size_0 is not None and size0 != args.expect_size_0:
        mismatches.append(f"size0 {size0} != {args.expect_size_0}")
    if args.expect_size_1 is not None and size1 != args.expect_size_1:
        mismatches.append(f"size1 {size1} != {args.expect_size_1}")
    if args.expect_sha256_0 is not None and sha0 != args.expect_sha256_0:
        mismatches.append(f"sha256_0 {sha0} != {args.expect_sha256_0}")
    if args.expect_md5_1 is not None and md5_1 != args.expect_md5_1:
        mismatches.append(f"md5_1 {md5_1} != {args.expect_md5_1}")
    if mismatches:
        raise OrderFailure(2, "INPUT_MISMATCH " + "; ".join(mismatches))
    return info


def _section1(meta0: dict, meta1: dict, merged: dict, uniref_gate: bool) -> dict:
    n0, n1 = meta0["n"], meta1["n"]
    u, delta, rm = merged["U"], merged["Delta"], merged["Rm"]
    checks = {
        "n0": n0,
        "n1": n1,
        "L0": meta0["L"],
        "L1": meta1["L"],
        "q0": meta0["q"],
        "q1": meta1["q"],
        "short0": meta0["short"],
        "short1": meta1["short"],
        "U": u,
        "Delta": delta,
        "Rm": rm,
        "sum_U_Delta_eq_n1": u + delta == n1,
        "sum_U_Rm_eq_n0": u + rm == n0,
        "mult_ok": True,
    }
    if not checks["sum_U_Delta_eq_n1"] or not checks["sum_U_Rm_eq_n0"]:
        checks["ok"] = False
        return checks
    if uniref_gate:
        ok = (
            n0 == UNIREF_GATE["n0"]
            and n1 == UNIREF_GATE["n1"]
            and u == UNIREF_GATE["U"]
            and delta == UNIREF_GATE["Delta"]
            and rm == UNIREF_GATE["Rm"]
        )
        checks["ok"] = ok
        checks["L0_bar"] = meta0["L"] / n0 if n0 else None
        checks["L0_registered_numerator"] = 12_182_780_325
        checks["L0_matches_pair"] = meta0["L"] == 12_182_780_325
    else:
        checks["ok"] = True
    return checks


def run(fa0: Path, fa1: Path, out: Path, args) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    _mark("s3=false")
    _mark("speed_claim=false")
    _mark("label=exploratory")
    _mark("task=order_stream")
    inputs = _check_inputs(fa0, fa1, args)
    meta0 = emit_release(fa0, work / "raw0.tsv")
    meta1 = emit_release(fa1, work / "raw1.tsv")
    _mark(f"emit_done n0={meta0['n']} n1={meta1['n']} q0={meta0['q']} q1={meta1['q']}")
    _sort(work / "raw0.tsv", work / "old.by_digest.tsv", "2,2", work)
    _sort(work / "raw1.tsv", work / "new.by_digest.tsv", "2,2", work)
    merged = merge_sets(work / "old.by_digest.tsv", work / "new.by_digest.tsv", work)
    sec = _section1(meta0, meta1, merged, args.uniref_gate)
    summary = {
        "label": "exploratory",
        "s3": False,
        "speed_claim": False,
        "inputs": inputs,
        "section1": sec,
        "truncation_collision_expectation": TRUNCATION_COLLISION_EXPECTATION,
        "u_n_mismatch_during_merge": merged["u_n_mismatch"],
    }
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")
    _mark(
        f"section1 U={sec['U']} Delta={sec['Delta']} Rm={sec['Rm']} "
        f"sums={sec['sum_U_Delta_eq_n1']},{sec['sum_U_Rm_eq_n0']} ok={sec['ok']}"
    )
    if not sec["ok"]:
        raise OrderFailure(2, "SECTION1_FAIL " + json.dumps(sec))
    t1 = compute_t1(merged["u_path"], work)
    _mark(f"T1 a_U={t1['a_U']} ell={t1['ell']} lis={t1['lis']}")
    delta = load_u64(merged["delta_path"])
    rm = load_u64(merged["rm_path"])
    t2 = compute_t2(merged["u_path"], delta, rm)
    part = t2["C0"] + t2["Cdelta"] + t2["CR"]
    if part != sec["U"]:
        raise OrderFailure(2, f"PARTITION_FAIL {part} != {sec['U']}")
    changed = t2["Cdelta"] + t2["CR"]
    tol = sec["n1"] * ((sec["q0"] or 0) + (sec["q1"] or 0))
    t2_diff = abs(changed - WINDOW_ONLY_TARGET)
    t2["changed_neighbors"] = changed
    t2["window_only_target"] = WINDOW_ONLY_TARGET
    t2["abs_diff"] = t2_diff
    t2["tolerance"] = tol
    t2["within_tolerance"] = t2_diff <= tol
    _mark(
        f"T2 C0={t2['C0']} Cdelta={t2['Cdelta']} CR={t2['CR']} "
        f"diff={t2_diff} tol={tol} ok={t2['within_tolerance']}"
    )
    summary["T1"] = t1
    summary["T2"] = t2
    if t1["a_U"] < T3_TRIGGER:
        _mark("T3_start")
        summary["T3"] = compute_t3(
            work / "raw0.tsv", work / "raw1.tsv", work, merged["u_n_mismatch"], sec["U"]
        )
        _mark(
            f"T3 s0={summary['T3']['s0']['s']} s1={summary['T3']['s1']['s']} "
            f"acc_n_diff={summary['T3']['acc_n_diff']}"
        )
    else:
        summary["T3"] = None
        _mark("T3_skipped a_U>=0.99")
    summary["wall_s"] = time.perf_counter() - t0
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")
    _mark("order_stream_done")
    return summary


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fa0", type=Path, required=True)
    p.add_argument("--fa1", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--uniref-gate", action="store_true")
    p.add_argument("--expect-sha256-0", default=None)
    p.add_argument("--expect-md5-1", default=None)
    p.add_argument("--expect-size-0", type=int, default=None)
    p.add_argument("--expect-size-1", type=int, default=None)
    args = p.parse_args(argv)
    try:
        run(args.fa0, args.fa1, args.out, args)
    except OrderFailure as exc:
        _mark(f"ORDER_FAIL code={exc.code} {exc}")
        return exc.code
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
