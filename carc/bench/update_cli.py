#!/usr/bin/env python3
"""Timed update arm (one process): maintained halo.update under θ_nr, from the persistent state to published,
contract-checked output. Persistent state at start: old-release FASTA, new-release FASTA, query FASTA, cache rows
and cache metadata (JSON), DIAMOND binary. No manifest (the maintained implementation parses the old release).

Usage: python3 -I carc/bench/update_cli.py --old OLD --new NEW --query Q --cache S0 --cache-meta META --diamond BIN --work DIR
Exit 0 = PUBLISHED; 2 = REFUSED (status.json says why).
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))
import contract as C  # noqa: E402
import update as U  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    for a in ("--old", "--new", "--query", "--cache", "--cache-meta", "--diamond", "--work"):
        ap.add_argument(a, type=Path, required=True)
    a = ap.parse_args()
    meta = json.loads(a.cache_meta.read_text())               # cache metadata load + validation are inside update()
    st = U.update(diamond=a.diamond, old_fasta=a.old, new_fasta=a.new, query=a.query, cache=a.cache, cache_meta=meta,
                  work=a.work, theta=C.THETA_NR)
    cand = st.pop("candidates", [])
    (a.work / "candidates.json").write_text(json.dumps(cand))
    st["rusage_self_maxrss_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    st["rusage_children_maxrss_kb"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    (a.work / "status.json").write_text(json.dumps(st, indent=1, default=str))
    return 0 if st["status"] == "PUBLISHED" else 2


if __name__ == "__main__":
    sys.exit(main())
