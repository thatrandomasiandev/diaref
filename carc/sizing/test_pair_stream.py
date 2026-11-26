#!/usr/bin/env python3
"""Registered equivalence tests for pair_stream vs in-memory R.

s3=false. speed_claim=false. label=exploratory.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import struct
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "engineering"), str(ROOT / "nrec"), str(ROOT / "carc" / "sizing")]
import fast_update as F  # noqa: E402
import pair_stream as PS  # noqa: E402


def write_fa(path: Path, records: list[tuple[str, str]], gzip_out: bool = False) -> Path:
    """records: list of (header_without_gt, sequence)."""
    body = "".join(f">{h}\n{s}\n" for h, s in records)
    if gzip_out:
        path = path if str(path).endswith(".gz") else Path(str(path) + ".gz")
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            handle.write(body)
    else:
        path.write_text(body, encoding="utf-8")
    return path


def sha_indices(idxs: set[int]) -> str:
    h = hashlib.sha256()
    for i in sorted(idxs):
        h.update(struct.pack("<I", i))
    return h.hexdigest()


def compare_pair_files(a: Path, b: Path) -> None:
    ba, bb = a.read_bytes(), b.read_bytes()
    if ba != bb:
        raise AssertionError(f"PAIR byte mismatch\n--- stream ---\n{ba!r}\n--- R ---\n{bb!r}")


def run_case(name: str, fa0: Path, fa1: Path, before: int, after: int, work: Path, expect_refuse: str | None = None) -> dict:
    out_s = work / name / "stream"
    out_r = work / name / "ref"
    out_s.mkdir(parents=True, exist_ok=True)
    out_r.mkdir(parents=True, exist_ok=True)
    result = {"case": name, "ok": False}
    try:
        if expect_refuse:
            refused_s = refused_r = False
            reason_s = reason_r = ""
            try:
                PS.run_pair(fa0, fa1, None, out_s, before, after, "PAIR_stream.txt", skip_xml=True)
            except ValueError as e:
                refused_s = True
                reason_s = str(e)
            try:
                PS.reference_pair(fa0, fa1, None, out_r, before, after, "PAIR_R.txt", skip_xml=True)
            except ValueError as e:
                refused_r = True
                reason_r = str(e)
            if refused_s != refused_r or (expect_refuse not in reason_s) or (expect_refuse not in reason_r):
                raise AssertionError(
                    f"refuse mismatch stream={refused_s!r}/{reason_s!r} ref={refused_r!r}/{reason_r!r}"
                )
            result["ok"] = True
            result["refused"] = True
            result["reason"] = reason_s
            return result

        pair_s = PS.run_pair(fa0, fa1, None, out_s, before, after, "PAIR_stream.txt", skip_xml=True)
        pair_r, delta_r, nrec_r = PS.reference_pair(
            fa0, fa1, None, out_r, before, after, "PAIR_R.txt", skip_xml=True
        )
        compare_pair_files(pair_s, pair_r)
        meta = json.loads((out_s / "work" / "stage_delta_nrec.json").read_text())
        if meta["delta_sha256"] != sha_indices(delta_r):
            raise AssertionError("delta sha mismatch")
        if meta["n_rec_sha256"] != sha_indices(nrec_r):
            raise AssertionError("n_rec sha mismatch")
        # parser check
        if not PS.records_equal_to_read_fasta_fast(fa0):
            raise AssertionError("parser != read_fasta_fast on fa0")
        if not PS.records_equal_to_read_fasta_fast(fa1):
            raise AssertionError("parser != read_fasta_fast on fa1")
        result["ok"] = True
        result["delta_sha256"] = meta["delta_sha256"]
        result["n_rec_sha256"] = meta["n_rec_sha256"]
        result["PAIR_bytes_equal"] = True
        return result
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {e}"
        result["traceback"] = traceback.format_exc()
        return result


def synthetic_suite(work: Path) -> list[dict]:
    results = []
    # empty → single
    d = work / "syn"
    d.mkdir(parents=True, exist_ok=True)
    fa0 = write_fa(d / "empty.fa", [])
    fa1 = write_fa(d / "one.fa", [("A0001 long header", "ACDEF")])
    results.append(run_case("empty_to_one", fa0, fa1, 48, 36, work))

    # short records (sigma transitive): lengths < B,A
    fa0 = write_fa(d / "short0.fa", [("S1 h", "A"), ("S2 h", "C"), ("S3 h", "D")])
    fa1 = write_fa(d / "short1.fa", [("S1 h", "A"), ("S2X h", "C"), ("S3 h", "D")])  # middle identity change
    results.append(run_case("short_records", fa0, fa1, 48, 36, work))

    # edge records
    fa0 = write_fa(d / "edge0.fa", [("E1", "GGGG"), ("E2", "AAAA"), ("E3", "TTTT")])
    fa1 = write_fa(d / "edge1.fa", [("E1", "GGGG"), ("E2", "AAAA"), ("E3", "TTTT"), ("E4", "CCCC")])
    results.append(run_case("edge_insert", fa0, fa1, 48, 36, work))

    # insertions, deletions, moves (reorder = delete+insert for identity hashes)
    fa0 = write_fa(d / "m0.fa", [("A", "AAA"), ("B", "BBB"), ("C", "CCC")])
    fa1 = write_fa(d / "m1.fa", [("A", "AAA"), ("C", "CCC"), ("D", "DDD")])  # B deleted, D added
    results.append(run_case("ins_del", fa0, fa1, 48, 36, work))

    # header-only + Cluster: + doubled backslash
    fa0 = write_fa(d / "h0.fa", [("UniRef50_P1 Cluster: X\\\\Y n=1", "ACDE")])
    fa1 = write_fa(d / "h1.fa", [("UniRef50_P1 X\\Y n=1", "ACDE")])  # format_only after norm
    results.append(run_case("header_format_only", fa0, fa1, 48, 36, work))

    fa0 = write_fa(d / "h2.fa", [("UniRef50_P1 nameA", "ACDE")])
    fa1 = write_fa(d / "h3.fa", [("UniRef50_P1 nameB", "ACDE")])
    results.append(run_case("header_only", fa0, fa1, 48, 36, work))

    # CRLF
    crlf = d / "crlf.fa"
    crlf.write_bytes(b">A1 hdr\r\nACDE\r\n>A2 hdr\r\nGG\r\n")
    crlf2 = d / "crlf2.fa"
    crlf2.write_bytes(b">A1 hdr\r\nACDE\r\n>A2 hdr\r\nGG\r\n>A3 hdr\r\nTT\r\n")
    results.append(run_case("crlf", crlf, crlf2, 48, 36, work))

    # missing final newline
    m0 = d / "nofinal0.fa"
    m0.write_bytes(b">A1 hdr\nACDE\n>A2 hdr\nGG")
    m1 = d / "nofinal1.fa"
    m1.write_bytes(b">A1 hdr\nACDE\n>A2 hdr\nGG")
    results.append(run_case("no_final_nl", m0, m1, 48, 36, work))

    # duplicate identity refuse
    dup = write_fa(d / "dup_id.fa", [("A1 h", "AAA"), ("A2 h", "AAA")])  # same hdr+seq? different hdr
    # same header+seq for true identity dup:
    dup = write_fa(d / "dup_id.fa", [("SAME", "AAA"), ("SAME", "AAA")])
    results.append(run_case("dup_identity", dup, dup, 48, 36, work, expect_refuse="duplicate"))

    # duplicate accession different seq
    dupa = write_fa(d / "dup_acc.fa", [("ACC1 h1", "AAA"), ("ACC1 h2", "BBB")])
    results.append(run_case("dup_accession", dupa, dupa, 48, 36, work, expect_refuse="duplicate"))

    # gzip input
    gz0 = write_fa(d / "g0.fa", [("G1", "ACDE"), ("G2", "FFFF")], gzip_out=True)
    gz1 = write_fa(d / "g1.fa", [("G1", "ACDE"), ("G2", "FFFF"), ("G3", "QQ")], gzip_out=True)
    results.append(run_case("gzip", gz0, gz1, 48, 36, work))

    return results


def swissprot(work: Path) -> list[dict]:
    fa0 = Path(os.environ["SWISS_2026_01"])
    fa1 = Path(os.environ["SWISS_2026_03"])
    out = []
    for before, after in ((48, 36), (16, 32)):
        name = f"swiss_{before}_{after}"
        out.append(run_case(name, fa0, fa1, before, after, work))
    return out


def prefix_pair(work: Path, m: int) -> list[dict]:
    fa03 = Path(os.environ["UNIREF_FA03"])
    fa04 = Path(os.environ["UNIREF_FA04"])
    pref = work / "prefix"
    pref.mkdir(parents=True, exist_ok=True)
    p0 = pref / f"old_{m}.fa"
    p1 = pref / f"new_{m}.fa"

    def take(src: Path, dst: Path, n: int) -> None:
        count = 0
        with dst.open("w", encoding="utf-8") as out:
            for acc, hdr, seq in PS.iter_fasta_records(src):
                out.write(f">{hdr}\n{seq}\n")
                count += 1
                if count >= n:
                    break
        if count < n:
            raise SystemExit(f"prefix short: got {count} from {src}")

    take(fa03, p0, m)
    take(fa04, p1, m)
    # parser on prefix vs read_fasta_fast
    if not PS.records_equal_to_read_fasta_fast(p0):
        raise SystemExit("prefix parser mismatch old")
    if not PS.records_equal_to_read_fasta_fast(p1):
        raise SystemExit("prefix parser mismatch new")
    # also check real-file prefix equality for first m of live files without materializing all
    # (already writing prefix via stream)
    r = run_case(f"prefix_{m}", p0, p1, 48, 36, work)
    return [r]


def main() -> int:
    work = Path(os.environ["OUT"])
    work.mkdir(parents=True, exist_ok=True)
    suite = os.environ.get("SUITE", "synthetic")
    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print(f"suite={suite}", flush=True)
    if suite == "synthetic":
        results = synthetic_suite(work)
    elif suite == "swiss":
        results = swissprot(work)
    elif suite == "prefix":
        m = int(os.environ.get("PREFIX_M", "2000000"))
        results = prefix_pair(work, m)
    else:
        raise SystemExit(suite)
    summary = {"suite": suite, "results": results, "all_ok": all(r.get("ok") for r in results)}
    (work / "SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)
    if not summary["all_ok"]:
        return 2
    print("ALL_OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
