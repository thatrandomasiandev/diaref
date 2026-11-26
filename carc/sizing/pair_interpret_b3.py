#!/usr/bin/env python3
"""B3: counterfactual identity h' = SHA256(id + '\\n' + seq) (exploratory).

counterfactual_identity=true when --mode cf.
When --mode stock, identity is the method rule sha256(header + '\\n' + seq);
that mode must reproduce PAIR_R on §6 cases.

Does not edit frozen modules or bound pair_stream.py; imports helpers only.
s3=false. speed_claim=false.
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import pair_stream as PS  # noqa: E402


DIGEST = 32


def identity_stock(acc: str, hdr: str, seq: str) -> bytes:
    return hashlib.sha256((hdr + "\n" + seq).encode()).digest()


def identity_cf(acc: str, hdr: str, seq: str) -> bytes:
    """Counterfactual: accession + sequence only."""
    return hashlib.sha256((acc + "\n" + seq).encode()).digest()


def index_release_mode(path: Path, work: Path, tag: str, id_fn) -> PS.ReleaseIndex:
    PS._mark(f"stage_index_{tag}_start")
    t0 = time.perf_counter()
    work.mkdir(parents=True, exist_ok=True)
    digests = bytearray()
    lens = array.array("I")
    acc_tsv = work / f"{tag}.acc.tsv"
    md5 = hashlib.md5()
    with path.open("rb") as raw:
        for chunk in iter(lambda: raw.read(1 << 20), b""):
            md5.update(chunk)
    n = 0
    L = 0
    with acc_tsv.open("w", encoding="utf-8") as acc_out:
        for acc, hdr, seq in PS.iter_fasta_records(path):
            identity = id_fn(acc, hdr, seq)
            seq_sha = hashlib.sha256(seq.encode()).digest()
            hdr_sha = hashlib.sha256(hdr.encode()).digest()
            norm_sha = hashlib.sha256(PS.norm_header(hdr).encode()).digest()
            digests.extend(identity)
            lens.append(len(seq))
            L += len(seq)
            acc_out.write(
                f"{n}\t{acc}\t{identity.hex()}\t{seq_sha.hex()}\t{hdr_sha.hex()}\t{norm_sha.hex()}\n"
            )
            n += 1
            if n % 2_000_000 == 0:
                PS._mark(f"stage_index_{tag}_progress n={n}")
    elapsed = time.perf_counter() - t0
    meta = {"n": n, "L": L, "md5": md5.hexdigest(), "wall_s": elapsed, "digest_bytes": len(digests)}
    PS._atomic_write_text(work / f"stage_index_{tag}.json", json.dumps(meta, indent=2) + "\n")
    PS._mark(f"stage_index_{tag}_end n={n} L={L} wall_s={elapsed:.3f}")
    return PS.ReleaseIndex(n, L, digests, lens, md5.hexdigest(), acc_tsv, path)


def run_mode(
    fa03: Path,
    fa04: Path,
    out_dir: Path,
    *,
    mode: str,
    before: int,
    after: int,
    pair_name: str,
) -> Path:
    assert mode in ("stock", "cf")
    id_fn = identity_stock if mode == "stock" else identity_cf
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    PS._mark("s3=false")
    PS._mark("speed_claim=false")
    PS._mark("label=exploratory")
    PS._mark(f"counterfactual_identity={'true' if mode == 'cf' else 'false'}")
    PS._mark(f"identity_mode={mode}")
    xml = {
        "xml03_names": 0,
        "xml03_not_starting_Cluster": 0,
        "xml03_containing_doubled_backslash": 0,
    }
    PS._atomic_write_text(work / "stage_xml03.json", json.dumps(xml, indent=2) + "\n")
    old = index_release_mode(fa03, work, "old", id_fn)
    new = index_release_mode(fa04, work, "new", id_fn)
    PS.check_o7(old, "old", work)
    PS.check_o7(new, "new", work)
    delta, n_rec = PS.compute_delta_nrec(old, new, before, after, work)
    ac = PS.accession_churn(old, new, work)
    w = PS.classify_w(old, new, delta, n_rec, work)
    pair_path = out_dir / pair_name
    PS.write_pair_report(pair_path, n0=old.n, L0=old.L, md5_03=old.md5, xml=xml, ac=ac, w=w)
    summary = {
        "mode": mode,
        "counterfactual_identity": mode == "cf",
        "before": before,
        "after": after,
        "delta_n": len(delta),
        "n_rec_n": len(n_rec),
        "W_abs": w["W_abs"],
        "n0": old.n,
        "n1": new.n,
        "W_over_n1": w["W_abs"] / new.n if new.n else None,
        "AC": ac,
        "W": w,
    }
    PS._atomic_write_text(out_dir / "B3_SUMMARY.json", json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)
    return pair_path


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fa03", type=Path, required=True)
    p.add_argument("--fa04", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--mode", choices=("stock", "cf"), required=True)
    p.add_argument("--before", type=int, default=48)
    p.add_argument("--after", type=int, default=36)
    p.add_argument("--pair-name", default="PAIR_B3.txt")
    args = p.parse_args(argv)
    run_mode(
        args.fa03,
        args.fa04,
        args.out,
        mode=args.mode,
        before=args.before,
        after=args.after,
        pair_name=args.pair_name,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
