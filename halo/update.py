"""Maintained Halo update: two-axis halo replay with record-level selection (Δ ∪ N_rec) and contract guards.

Relative to the registered nrec.update(rule="rec") (which is unchanged), this adds:
  * O7: identity checks on the old release, the new release and the queries before any id/hash-indexed
    structure is built (contract.check_records);
  * O4/O6: single-block and algorithm preconditions before every search, and log verification after it
    (contract.check_preconditions / check_log);
  * cache binding: the cache must come from stock under the same binary and θ;
  * publication: the result is written as update_output.provisional.m8 and renamed to update_output.m8 only
    if every check passed and the tripwire is 0. Otherwise status = REFUSED and nothing is published.
The frozen helpers in engineering/fast_update.py and nrec/nrec.py are imported, never modified.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "nrec"))
import fast_update as F  # noqa: E402
import nrec as R  # noqa: E402

from contract import CONFIGS, THETA, ContractError, check_log, check_preconditions, check_records, verify_facts  # noqa: E402

B, A = 16, 32


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_diamond(binary: Path, argv: list, log_path: Path | None = None) -> str:
    p = subprocess.run([str(binary), *map(str, argv)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if log_path:
        log_path.write_bytes(p.stderr)
    if p.returncode != 0:
        raise RuntimeError(f"diamond failed ({p.returncode}): {p.stderr.decode()[-400:]}")
    return p.stderr.decode()


def stock(binary: Path, db_fasta: Path, query: Path, out: Path, work: Path, theta: list = THETA) -> dict:
    """O_stock(Q, E; θ): makedb + search with θ (no --dbsize). Contract-checked; returns facts."""
    work.mkdir(parents=True, exist_ok=True)
    E, Q = F.read_fasta_fast(db_fasta), F.read_fasta_fast(query)
    check_records(E, f"stock reference {db_fasta.name}", hashes=False)
    check_records(Q, f"stock query {query.name}", hashes=False)
    check_preconditions(sum(len(e[2]) for e in E), sum(len(q[2]) for q in Q), "stock")
    db = work / (out.stem + "_db")
    run_diamond(binary, ["makedb", "--in", db_fasta, "--db", db, "--threads", "8"])
    t = time.perf_counter()
    log = run_diamond(binary, ["blastp", "--db", db, "--query", query, "--out", out, "--tmpdir", work, *theta],
                      out.with_suffix(".log"))
    return {"search_s": time.perf_counter() - t, "layout": check_log(log, "stock"), "n_ref": len(E), "n_query": len(Q)}


def update(*, diamond: Path, old_fasta: Path, new_fasta: Path, query: Path, cache: Path, cache_meta: dict,
           work: Path, theta: list = THETA) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    S = F.Stages()
    # publish ⇒ I ∧ A ∧ K ∧ (τ = 0) ∧ completed. Each predicate starts False and is set only by its check.
    P = {"I": False, "A": False, "K": False, "tau0": False, "completed": False}
    status = {"status": "REFUSED", "reasons": [], "predicates": P}
    t0 = time.perf_counter()
    try:
        binary_sha = sha256(diamond)
        if theta not in CONFIGS.values():
            raise ContractError(f"unsupported configuration {theta}")
        if cache_meta.get("binary_sha256") != binary_sha or cache_meta.get("theta") != theta:
            raise ContractError("cache was not produced by this binary and θ")
        if cache_meta.get("cache_sha256") != sha256(cache) or cache_meta.get("query_sha256") != sha256(query):
            raise ContractError("cache or query file differs from the cache metadata")
        verify_facts(cache_meta.get("stock_layout"), "cache stock run")   # A and K for the run behind the cache
        with S("parse"):
            old, new, qrecs = F.read_fasta_fast(old_fasta), F.read_fasta_fast(new_fasta), F.read_fasta_fast(query)
        with S("identity_checks"):                                   # O7: before any indexed structure
            check_records(old, "old release", hashes=True)
            check_records(new, "new release", hashes=True)
            check_records(qrecs, "queries", hashes=False)
        P["I"] = True
        with S("diff"):
            sel_info = R.selection(old, new, B, A)
        with S("select"):
            sel = sel_info["delta"] | sel_info["n_rec"]
            sel_names = {new[i][0] for i in sel}
            pos = {e[0]: i for i, e in enumerate(new)}
            letters = sum(len(e[2]) for e in new)
            q_letters = sum(len(q[2]) for q in qrecs)
        with S("halo"):
            disc_idx = sorted(sel | F.halo(new, sel, B, A))
        layouts = {}
        with S("write"):
            disc_fa = F.write_fasta([new[i] for i in disc_idx], work / "P_disc.faa")
        check_preconditions(sum(len(new[i][2]) for i in disc_idx), q_letters, "discovery")
        with S("build"):
            run_diamond(diamond, ["makedb", "--in", disc_fa, "--db", work / "P_disc", "--threads", "8"])
        with S("search"):
            log = run_diamond(diamond, ["blastp", "--db", work / "P_disc", "--query", query, "--out", work / "P_disc.m8",
                                        "--tmpdir", work, *theta, "--dbsize", letters], work / "P_disc.log")
        layouts["discovery"] = check_log(log, "discovery")
        with S("filter"):
            discovered = [r for r in (work / "P_disc.m8").read_text().splitlines()
                          if r.strip() and r.split("\t")[1] in sel_names]
        with S("select"):
            delta_names = {new[i][0] for i in sel_info["delta"]}
            stable_ok = {e[0] for e in new} - sel_names - delta_names
            cand: dict[str, set[str]] = defaultdict(set)
            for r in cache.read_text().splitlines():
                if r.strip():
                    q, s = r.split("\t")[:2]
                    if s in stable_ok:
                        cand[q].add(s)
            for r in discovered:
                q, s = r.split("\t")[:2]
                cand[q].add(s)
            U = {pos[s] for ss in cand.values() for s in ss}
            U_names = {new[i][0] for i in U}
            qnames = [r[0] for r in qrecs]
            keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
        with S("halo"):
            qh = F.halo(qrecs, keep_q, B, A)
            rep_idx = sorted(U | F.halo(new, U, B, A))
        with S("write"):
            rq_idx = sorted(keep_q | qh)
            rq = F.write_fasta([qrecs[i] for i in rq_idx], work / "P_q.faa")
            rep_fa = F.write_fasta([new[i] for i in rep_idx], work / "P_rep.faa")
        if rep_idx:
            check_preconditions(sum(len(new[i][2]) for i in rep_idx), sum(len(qrecs[i][2]) for i in rq_idx), "replay")
            with S("build"):
                run_diamond(diamond, ["makedb", "--in", rep_fa, "--db", work / "P_rep", "--threads", "8"])
            with S("search"):
                log = run_diamond(diamond, ["blastp", "--db", work / "P_rep", "--query", rq, "--out", work / "P_rep.m8",
                                            "--tmpdir", work, *theta, "--dbsize", letters], work / "P_rep.log")
            layouts["replay"] = check_log(log, "replay")
            raw_rows = [r for r in (work / "P_rep.m8").read_text().splitlines() if r.strip()]
        else:
            raw_rows = []
        # Every DIAMOND search of this update passed check_log (A: algorithm; K: blocks) and its preconditions.
        P["A"] = P["K"] = True
        with S("filter"):
            cq = {qnames[i] for i in keep_q}
            rows = [r for r in raw_rows if r.split("\t")[0] in cq and r.split("\t")[1] in U_names]
            trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])
            dropped_halo_rows = len(raw_rows) - len(rows)
        prov = work / "update_output.provisional.m8"
        prov.write_text("".join(r + "\n" for r in rows))
        if trip:
            raise ContractError(f"tripwire {trip}")
        P["tau0"] = True
        P["completed"] = True
        if not all(P.values()):
            raise ContractError(f"publication predicates not all true: {P}")
        final = work / "update_output.m8"
        prov.rename(final)
        status = {"status": "PUBLISHED", "reasons": [], "predicates": P, "theta": theta, "output": str(final), "output_sha256": sha256(final)}
        status.update({"tripwire": trip, "dropped_halo_or_nonA_rows": dropped_halo_rows, "layouts": layouts,
                       "delta": len(sel_info["delta"]), "n_rec": len(sel_info["n_rec"]), "n_raw": len(sel_info["n_raw"]),
                       "candidate_pairs": sum(len(v) for v in cand.values()),
                       "candidates": sorted([q, s] for q, ss in cand.items() for s in ss),
                       "sizes": {"disc_entries": len(disc_idx), "rep_entries": len(rep_idx), "U": len(U),
                                 "queries_with_candidates": len(keep_q), "query_halo": len(qh)}})
    except (ContractError, RuntimeError, OSError, ValueError) as e:
        status["reasons"].append(f"{type(e).__name__}: {e}")
        status["refusal_kind"] = "CONTRACT_REFUSAL" if isinstance(e, ContractError) else "EXECUTION_FAILURE"
    status["stages_s"] = dict(S.t)
    status["total_s"] = time.perf_counter() - t0
    (work / "status.json").write_text(json.dumps({k: v for k, v in status.items() if k != "candidates"}, indent=1))
    return status
