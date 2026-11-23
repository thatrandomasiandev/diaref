#!/usr/bin/env python3
"""Stream-compare official UniRef FASTA vs converter output. Exploratory. Not S3.

Reports counts of records differing in (a) first token, (b) header text after
the first token, (c) sequence, (d) order. For (b), counts per distinct
difference pattern with up to 3 examples each. No early stop.

Usage:
  python3 -I carc/sizing/scan_fasta_diff.py OFFICIAL.fasta[.gz] CONVERTED.fasta OUT_DIR
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def open_text(path: Path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", newline="")
    return path.open("rt", encoding="utf-8", newline="")


def iter_records(path: Path):
    """Yield (first_token, header_rest, sequence) in file order. Header is without '>'."""
    token = None
    header = None
    chunks: list[str] = []
    with open_text(path) as handle:
        for line in handle:
            if line.startswith(">"):
                if token is not None:
                    yield token, header, "".join(chunks)
                raw = line[1:].rstrip("\r\n")
                parts = raw.split(" ", 1)
                token = parts[0]
                header = parts[1] if len(parts) > 1 else ""
                chunks = []
            else:
                chunks.append(line.rstrip("\r\n"))
        if token is not None:
            yield token, header, "".join(chunks)


_BACKSLASH_RUN = re.compile(r"\\+")


def header_diff_pattern(official_rest: str, converted_rest: str) -> str:
    """Classify a header-rest difference into a formatting pattern label."""
    if official_rest == converted_rest:
        return "identical"
    # Cluster: already stripped in converter; residual patterns:
    if converted_rest.replace("\\\\", "\\") == official_rest and "\\" in official_rest:
        return "backslash_doubled_in_converted"
    if official_rest.replace("\\\\", "\\") == converted_rest and "\\" in converted_rest:
        return "backslash_doubled_in_official"
    # Character-level: only backslash multiplicity differs
    o_plain = _BACKSLASH_RUN.sub(lambda m: "\\" * ((len(m.group(0)) + 1) // 2), converted_rest)
    if o_plain == official_rest:
        return "backslash_runs_halved_matches_official"
    # Generic edit script summary
    if len(official_rest) != len(converted_rest):
        return f"length_mismatch_off{len(official_rest)}_conv{len(converted_rest)}"
    # Same length: positions that differ
    diffs = [i for i, (a, b) in enumerate(zip(official_rest, converted_rest)) if a != b]
    chars = sorted({(official_rest[i], converted_rest[i]) for i in diffs[:50]})
    return "same_len_char_subs:" + ",".join(f"{a!r}->{b!r}" for a, b in chars[:8])


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: scan_fasta_diff.py OFFICIAL CONVERTED OUT_DIR", file=sys.stderr)
        return 2
    official = Path(argv[0])
    converted = Path(argv[1])
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)

    a_tok = b_hdr = c_seq = 0
    n_off = n_conv = 0
    order_ok = True
    pattern_counts: Counter[str] = Counter()
    pattern_examples: dict[str, list[dict]] = defaultdict(list)

    off_iter = iter_records(official)
    conv_iter = iter_records(converted)
    while True:
        try:
            ot, oh, os_ = next(off_iter)
            n_off += 1
        except StopIteration:
            ot = None
        try:
            ct, ch, cs = next(conv_iter)
            n_conv += 1
        except StopIteration:
            ct = None
        if ot is None and ct is None:
            break
        if ot is None or ct is None:
            order_ok = False
            # drain remainder counts as order + token mismatch
            if ot is not None:
                a_tok += 1
                for _ in off_iter:
                    n_off += 1
                    a_tok += 1
            if ct is not None:
                a_tok += 1
                for _ in conv_iter:
                    n_conv += 1
                    a_tok += 1
            break
        if ot != ct:
            a_tok += 1
            order_ok = False
        if oh != ch:
            b_hdr += 1
            pat = header_diff_pattern(oh, ch)
            pattern_counts[pat] += 1
            if len(pattern_examples[pat]) < 3:
                pattern_examples[pat].append(
                    {
                        "token_official": ot,
                        "token_converted": ct,
                        "official_rest": oh[:200],
                        "converted_rest": ch[:200],
                    }
                )
        if os_ != cs:
            c_seq += 1
        if n_off % 1_000_000 == 0:
            print(f"scanned {n_off}", file=sys.stderr, flush=True)

    d_order = 0 if order_ok and n_off == n_conv else 1
    # If tokens mismatched mid-stream, treat as order failure even if lengths match.
    if a_tok and order_ok:
        d_order = 1

    report = {
        "label": "exploratory",
        "task": "scan_fasta_diff_2026_04",
        "n_official": n_off,
        "n_converted": n_conv,
        "a_first_token_diffs": a_tok,
        "b_header_rest_diffs": b_hdr,
        "c_sequence_diffs": c_seq,
        "d_order_differ": bool(d_order),
        "b_patterns": dict(pattern_counts.most_common()),
        "b_examples": {k: v for k, v in pattern_examples.items()},
    }
    (out / "SCAN.txt").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
