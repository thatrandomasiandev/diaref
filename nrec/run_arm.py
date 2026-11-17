#!/usr/bin/env python3
"""One update arm in its own process (so peak memory is per arm). Called by run_evaluation.py.

Rules: raw_frozen = frozen engineering/fast_update.update (old-FASTA path, no manifest);
       raw_newpath = nrec.update(rule='raw') (instrumentation control: must equal raw_frozen);
       rec = nrec.update(rule='rec').
Writes WORK/arm.json, WORK/candidates.json (sorted [q, s] pairs), WORK/selected_N.json (new-release indices).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nrec as R  # noqa: E402
F = R.F


def fasta_stats(p: Path) -> tuple[int, int]:
    recs = F.read_fasta_fast(p)
    return len(recs), sum(len(r[2]) for r in recs)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rule", choices=["raw_frozen", "raw_newpath", "rec"], required=True)
    for a in ("--old", "--new", "--query", "--cache", "--diamond", "--work"):
        ap.add_argument(a, type=Path, required=True)
    ap.add_argument("--cache-md5", required=True)
    a = ap.parse_args()
    raw = a.cache.read_bytes()
    if hashlib.md5(raw).hexdigest() != a.cache_md5:
        print("cache does not match its recorded md5", file=sys.stderr); return 2
    cache = [l for l in raw.decode().splitlines() if l.strip()]
    t0 = time.perf_counter()
    if a.rule == "raw_frozen":
        u = F.update(diamond=a.diamond, new_fasta=a.new, query=a.query, cache_rows=cache, work=a.work, old_fasta=a.old)
        extra = {}
    else:
        u = R.update(rule="raw" if a.rule == "raw_newpath" else "rec", diamond=a.diamond, old_fasta=a.old,
                     new_fasta=a.new, query=a.query, cache_rows=cache, work=a.work)
        extra = {"n_raw": len(u["n_raw"]), "n_rec": len(u["n_rec"]), "n_rec_minus_n_raw": len(u["n_rec"] - u["n_raw"]),
                 "n_raw_minus_n_rec": len(u["n_raw"] - u["n_rec"]), "removed": len(u["removed"]),
                 "layout": u["layout"], "sizes_internal": u["sizes"]}
    in_proc = time.perf_counter() - t0
    pairs = sorted([q, s] for q, ss in u["candidates"].items() for s in ss)
    (a.work / "candidates.json").write_text(json.dumps(pairs))
    (a.work / "selected_N.json").write_text(json.dumps(sorted(u["nchanged"])))
    de, dl = fasta_stats(u["files"]["P_disc.faa"])
    re_, rl = fasta_stats(u["files"]["P_rep.faa"])
    qn, ql = fasta_stats(u["files"]["P_q.faa"])
    nq_cand = len(u["candidates"])
    out = {"rule": a.rule, "in_process_s": in_proc, "stages_s": u["stages_s"], "tripwire": u["tripwire"],
           "delta": len(u["delta"]), "N_selected": len(u["nchanged"]), "delta_plus": len(u["delta"] | u["nchanged"]),
           "candidate_pairs": len(pairs), "queries_with_candidates": nq_cand,
           "candidate_subjects": len({s for _q, s in pairs}),
           "discovery_db": {"entries": de, "letters": dl, "reference_halo_entries": de - len(u["delta"] | u["nchanged"])},
           "replay_db": {"entries": re_, "letters": rl,
                         "reference_halo_entries": re_ - len({s for _q, s in pairs})},
           "replay_queries": {"records": qn, "letters": ql, "query_halo_entries": qn - nq_cand},
           "file_sha256": {k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in u["files"].items()},
           "output_sha256": hashlib.sha256(Path(u["output"]).read_bytes()).hexdigest(),
           "peak_rss_bytes": {"self": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                              "children_max": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},
           **extra}
    (a.work / "arm.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
