#!/usr/bin/env python3
"""Update CLI for the frozen benchmark: new-release FASTA → final output, using the optimized path.

Usage: python3 -I benchmark/run_update.py --new NEW.fasta.gz --query Q.faa --cache S_old.m8
         --cache-meta cache_meta.json --manifest M0.manifest --diamond BIN --work DIR
Writes DIR/update_output.m8 and DIR/update.json (stages, tripwire). Exit 2 on manifest/cache rejection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engineering"))
import fast_update as F  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    for a in ("--new", "--query", "--cache", "--cache-meta", "--manifest", "--diamond", "--work"):
        ap.add_argument(a, type=Path, required=True)
    a = ap.parse_args()
    meta = json.loads(a.cache_meta.read_text())
    raw = a.cache.read_bytes()
    if hashlib.md5(raw).hexdigest() != meta["cache_md5"]:
        print("cache does not match its metadata", file=sys.stderr); return 2
    cache = [l for l in raw.decode().splitlines() if l.strip()]
    try:
        u = F.update(diamond=a.diamond, new_fasta=a.new, query=a.query, cache_rows=cache, work=a.work,
                     manifest=a.manifest, old_source_md5=meta["old_source_md5"])
    except F.ManifestError as e:
        print(f"manifest rejected: {e}", file=sys.stderr); return 2
    (a.work / "update.json").write_text(json.dumps(
        {"stages_s": u["stages_s"], "summed_s": u["summed_s"], "in_process_total_s": u["total_s"],
         "tripwire": u["tripwire"], "delta": len(u["delta"]), "nchanged": len(u["nchanged"])}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
