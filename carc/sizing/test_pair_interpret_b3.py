#!/usr/bin/env python3
"""B3 gate: stock-mode wrapper ≡ PAIR_R on synthetic + Swiss (skip xml)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "carc" / "sizing")]
import pair_stream as PS  # noqa: E402
import pair_interpret_b3 as B3  # noqa: E402
import test_pair_stream as T  # noqa: E402


def main() -> int:
    out = Path(os.environ["OUT"])
    out.mkdir(parents=True, exist_ok=True)
    print("s3=false", flush=True)
    print("speed_claim=false", flush=True)
    print("label=exploratory", flush=True)
    print("task=test_pair_interpret_b3_stock", flush=True)
    results = []

    # Reuse synthetic suite files via T.synthetic helpers — run stock B3 vs R on a few cases
    syn = out / "syn"
    syn.mkdir(exist_ok=True)
    cases = []
    fa0 = T.write_fa(syn / "m0.fa", [("A", "AAA"), ("B", "BBB"), ("C", "CCC")])
    fa1 = T.write_fa(syn / "m1.fa", [("A", "AAA"), ("C", "CCC"), ("D", "DDD")])
    cases.append(("ins_del", fa0, fa1, 48, 36))
    fa0 = T.write_fa(syn / "h0.fa", [("UniRef50_P1 Cluster: X\\\\Y n=1", "ACDE")])
    fa1 = T.write_fa(syn / "h1.fa", [("UniRef50_P1 X\\Y n=1", "ACDE")])
    cases.append(("header_format", fa0, fa1, 48, 36))

    swiss0 = os.environ.get("SWISS_2026_01")
    swiss1 = os.environ.get("SWISS_2026_03")
    if swiss0 and swiss1:
        cases.append(("swiss_48_36", Path(swiss0), Path(swiss1), 48, 36))

    for name, a, b, before, after in cases:
        d_s = out / name / "stock"
        d_r = out / name / "ref"
        pair_s = B3.run_mode(a, b, d_s, mode="stock", before=before, after=after, pair_name="PAIR_stock.txt")
        pair_r, _, _ = PS.reference_pair(a, b, None, d_r, before, after, "PAIR_R.txt", skip_xml=True)
        ok = pair_s.read_bytes() == pair_r.read_bytes()
        results.append({"case": name, "ok": ok})
        print(f"case={name} ok={ok}", flush=True)
        if not ok:
            print("MISMATCH", pair_s, pair_r, flush=True)

    summary = {"all_ok": all(r["ok"] for r in results), "results": results}
    (out / "SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if summary["all_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
