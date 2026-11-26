#!/usr/bin/env python3
"""B1: attribute W_header_only_changed fields (exploratory).

s3=false. speed_claim=false. Does not edit frozen or bound pair_stream modules.
Reads 14874901 work/ + the two FASTAs read-only.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import pair_stream as PS  # noqa: E402  bound helper: iter_fasta_records only


# UniRef50 release headers use these trailing key=value fields. Tokens with '='
# that are not these keys stay in name text (e.g. EC= in a cluster name).
_UNIREF_META_KEYS = frozenset({"n", "Tax", "TaxID", "RepID"})


def parse_uniref_header(hdr: str) -> tuple[str, dict[str, str]]:
    """Split UniRef FASTA header into name text and key=value fields.

    First token is the id. Remaining tokens: known UniRef meta keys (n, Tax,
    TaxID, RepID) become fields; everything else is name text (including any
    token that contains '=' but is not a known meta key).
    """
    parts = hdr.split()
    if not parts:
        return "", {}
    name_toks: list[str] = []
    fields: dict[str, str] = {}
    for tok in parts[1:]:
        if "=" in tok:
            k, _, v = tok.partition("=")
            if k in _UNIREF_META_KEYS:
                fields[k] = v
                continue
        if fields:
            # non-meta token after meta started — attach to last meta value
            last = next(reversed(fields))
            fields[last] = fields[last] + " " + tok
        else:
            name_toks.append(tok)
    return " ".join(name_toks), fields


def main() -> int:
    work = Path(os.environ["PRIOR_WORK"])
    fa03 = Path(os.environ["FA03"])
    fa04 = Path(os.environ["FA04"])
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    expect = int(os.environ.get("EXPECT_HEADER_ONLY", "4001496"))

    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print("task=pair_interpret_b1", flush=True)

    # Header-only = Δ accession present in old with same seq_sha and different hdr_sha.
    # Avoid loading all of old (n0≈39M): first collect Δ rows, then join old by accession.
    delta_rows: dict[str, tuple[str, str]] = {}  # acc -> (seq_sha, hdr_sha) from new
    with (work / "w_delta_rows.by_acc").open(encoding="utf-8") as handle:
        for line in handle:
            acc, seq_sha, hdr_sha, _norm, _idx = line.rstrip("\n").split("\t")
            delta_rows[acc] = (seq_sha, hdr_sha)

    header_only_accs: set[str] = set()
    with (work / "old.acc.by_acc").open(encoding="utf-8") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            acc = parts[1]
            row = delta_rows.get(acc)
            if row is None:
                continue
            o_seq, o_hdr = parts[3], parts[4]
            n_seq, n_hdr = row
            if o_seq == n_seq and o_hdr != n_hdr:
                header_only_accs.add(acc)
    del delta_rows

    print(f"header_only_accs={len(header_only_accs)} expect={expect}", flush=True)
    if len(header_only_accs) != expect:
        print(
            f"FINDING: header_only accession count {len(header_only_accs)} != {expect}",
            flush=True,
        )

    # Stream both FASTAs; keep headers for those accessions only.
    old_hdr: dict[str, str] = {}
    new_hdr: dict[str, str] = {}
    need = set(header_only_accs)
    for acc, hdr, _seq in PS.iter_fasta_records(fa03):
        if acc in need:
            old_hdr[acc] = hdr
            if len(old_hdr) == len(need):
                break
    for acc, hdr, _seq in PS.iter_fasta_records(fa04):
        if acc in need:
            new_hdr[acc] = hdr
            if len(new_hdr) == len(need):
                break

    missing_old = need - set(old_hdr)
    missing_new = need - set(new_hdr)
    if missing_old or missing_new:
        print(
            f"FINDING: missing headers old={len(missing_old)} new={len(missing_new)}",
            flush=True,
        )

    field_keys = ("n", "Tax", "TaxID", "RepID")
    c = Counter()
    c_name = 0
    co = Counter()  # frozenset of differing keys including 'name'
    covered: set[str] = set()

    for acc in sorted(need):
        if acc not in old_hdr or acc not in new_hdr:
            continue
        on, of = parse_uniref_header(old_hdr[acc])
        nn, nf = parse_uniref_header(new_hdr[acc])
        diffs: set[str] = set()
        if on != nn:
            c_name += 1
            diffs.add("name")
        all_keys = set(of) | set(nf) | set(field_keys)
        for k in all_keys:
            if of.get(k) != nf.get(k):
                c[k] += 1
                diffs.add(k)
        if diffs:
            covered.add(acc)
            co[frozenset(diffs)] += 1

    union_n = len(covered)
    result = {
        "label": "exploratory",
        "s3": False,
        "speed_claim": False,
        "expect_header_only": expect,
        "header_only_accs": len(header_only_accs),
        "c_name": c_name,
        "c_k": dict(c),
        "co_occurrence": {",".join(sorted(k)) if k else "∅": v for k, v in co.most_common()},
        "union_n": union_n,
        "union_ok": union_n == expect and len(header_only_accs) == expect,
    }
    (out / "B1_HEADER_ATTR.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2), flush=True)
    if not result["union_ok"]:
        print("B1_UNION_FAIL", flush=True)
        return 2
    print("B1_PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
