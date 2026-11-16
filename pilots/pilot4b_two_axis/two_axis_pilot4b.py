#!/usr/bin/env python3
"""Pilot 4b: cross-release replay with reference and query halos. See PROTOCOL.md.

Usage: python3 -I two_axis_pilot4b.py [--inputs ../pilot1_halo/inputs] [--work work]
Output: work/pilot4b.json (PILOT / not_a_result).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pilot1_halo"))
from halo_pilot1 import Diamond, body, compare, halo, md5, read_fasta, write_fasta  # noqa: E402

EXPECT = {
    "old": {"md5": "5245b19456d9a063b13c46602269bc5f", "entries": 574_627, "letters": 208_482_574},
    "new": {"md5": "bc9d398533e6df582b563c6c03093bd0", "entries": 575_748, "letters": 209_017_843},
    "genome_md5": "b170d133266427c46d87d99284e1fda3",
}
PILOT1_SEED, PILOT4_SEED, QUERY_SEED, N_QUERIES = 20261017, 20261202, 20261117, 1000
DIAMOND_MD5 = "f2671a9f9a3ab3e42c8e65bea223212b"
SEP = "\x00"  # stands in for DIAMOND's one-byte delimiter; only equality matters here


# ------------------------------------------------------------ diff + context
def ehash(e) -> str:
    return hashlib.sha256((e[1] + "\n" + e[2]).encode()).hexdigest()


def contexts(entries, before: int, after: int) -> list[tuple[str, str]]:
    """(B residues before, A residues after) of each entry in the separator-joined stream."""
    n, out = len(entries), []
    for i in range(n):
        b, j = "", i - 1
        while len(b) < before and j >= 0:
            b = entries[j][2] + SEP + b
            j -= 1
        a, j = "", i + 1
        while len(a) < after and j < n:
            a = a + SEP + entries[j][2]
            j += 1
        out.append((b[-before:] if before else "", a[:after] if after else ""))
    return out


def diff(old, new, before: int, after: int) -> dict:
    oh = [ehash(e) for e in old]
    nh = [ehash(e) for e in new]
    old_pos = {h: i for i, h in enumerate(oh)}
    new_set = set(nh)
    delta = {i for i, h in enumerate(nh) if h not in old_pos}
    removed = [i for i, h in enumerate(oh) if h not in new_set]
    octx, nctx = contexts(old, before, after), contexts(new, before, after)
    nchanged, cause = set(), defaultdict(int)
    for i, h in enumerate(nh):
        if i in delta:
            continue
        j = old_pos[h]
        if octx[j] != nctx[i]:
            nchanged.add(i)
            nb = {nh[k] for k in (i - 1, i + 1) if 0 <= k < len(nh)}
            ob = {oh[k] for k in (j - 1, j + 1) if 0 <= k < len(oh)}
            if nb & {nh[k] for k in delta}:
                cause["next_to_changed_or_inserted"] += 1
            elif ob - nb:
                cause["neighbor_removed_or_moved"] += 1
            else:
                cause["short_entry_transitive"] += 1
    return {"delta": delta, "removed": removed, "nchanged": nchanged, "cause": dict(cause)}


# ------------------------------------------------------------- one replay arm
def replay_arm(dmd, new, cache_rows, query, qnames, d, work, name, stock, *,
               use_dplus=True, use_halo=True, use_query_halo=True, before=16, after=32, naive=False):
    arm_t0 = time.monotonic()  # end-to-end update wall for this arm (prep + builds + searches + filter)
    pin = EXPECT["new"]["letters"]
    sel = (d["delta"] | d["nchanged"]) if use_dplus else set(d["delta"])
    pos = {e[0]: i for i, e in enumerate(new)}
    t = {}

    def build(keep: set[int], tag: str) -> Path:
        extra = halo(new, keep, before, after) if use_halo else set()
        idx = sorted(keep | extra)
        fa = write_fasta([new[i] for i in idx], work / f"{name}_{tag}.faa")
        t0 = time.monotonic(); db = dmd.makedb(fa); t[f"makedb_{tag}_s"] = time.monotonic() - t0
        return db, len(idx), sum(len(new[i][2]) for i in idx)

    # Discovery
    sel_names = {new[i][0] for i in sel}
    disc_db, disc_n, disc_l = build(sel, "disc")
    out = work / f"{name}_disc.m8"
    t["search_disc_s"] = dmd.search(disc_db, query, out, pin)
    discovered = [r for r in body(out) if r.split("\t")[1] in sel_names]

    # Candidates
    stable_ok = {new[i][0] for i in range(len(new))} - sel_names - {new[i][0] for i in d["delta"]}
    cand: dict[str, set[str]] = defaultdict(set)
    cached_kept = []
    for r in cache_rows:
        q, s = r.split("\t")[:2]
        if s in stable_ok:
            cand[q].add(s); cached_kept.append(r)
    for r in discovered:
        q, s = r.split("\t")[:2]
        cand[q].add(s)

    if naive:  # reuse cached rows as-is + discovered rows, in query order
        by_q = defaultdict(list)
        for r in cached_kept + discovered:
            by_q[r.split("\t")[0]].append(r)
        rows = [r for q in qnames for r in by_q.get(q, [])]
        return compare(stock, rows) | {"note": "no replay; cached rows reused unchanged"}

    (work / f"{name}_candidates.json").write_text(
        json.dumps({q: sorted(ss) for q, ss in cand.items()}, indent=2))
    U = {pos[s] for ss in cand.values() for s in ss}
    U_names = {new[i][0] for i in U}
    rq = work / f"{name}_q.faa"
    qrecs = read_fasta(query)
    keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
    qh = halo(qrecs, keep_q, before, after) if use_query_halo else set()
    write_fasta([qrecs[i] for i in sorted(keep_q | qh)], rq)
    candidate_queries = {qnames[i] for i in keep_q}
    rep_db, rep_n, rep_l = build(U, "rep")
    out = work / f"{name}_rep.m8"
    t["search_rep_s"] = dmd.search(rep_db, rq, out, pin) if U and keep_q else 0.0
    raw = body(out) if U and keep_q else []
    rows = [r for r in raw if r.split("\t")[0] in candidate_queries
            and r.split("\t")[1] in U_names]
    t["arm_wall_s"] = time.monotonic() - arm_t0  # stops before any comparison against stock
    (work / f"{name}_filtered.m8").write_text("".join(r + "\n" for r in rows))
    from collections import Counter
    missing, extra = Counter(stock) - Counter(rows), Counter(rows) - Counter(stock)
    (work / f"{name}_missing.m8").write_text("".join(r + "\n" for r in missing.elements()))
    (work / f"{name}_extra.m8").write_text("".join(r + "\n" for r in extra.elements()))
    trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])

    res = compare(stock, rows)
    res.update({"selection": "delta_plus" if use_dplus else "delta", "halo": use_halo, "query_halo": use_query_halo,
                "query_halo_entries": len(qh), "query_records_searched": len(keep_q | qh),
                "radius": [before, after], "selected_entries": len(sel),
                "discovery_db": {"entries": disc_n, "letters": disc_l},
                "replay_db": {"entries": rep_n, "letters": rep_l},
                "queries_replayed": sum(1 for q in qnames if cand.get(q)),
                "tripwire_noncandidate_rows": trip, "timing": t})
    return res


# ---------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=HERE.parent / "pilot1_halo" / "inputs")
    ap.add_argument("--work", type=Path, default=HERE / "work")
    a = ap.parse_args()
    inp, work = a.inputs.resolve(), a.work.resolve()
    # Prevent stale database reuse and accidental overwriting of an earlier draw.
    if work.exists() and any(work.iterdir()):
        ap.error("work directory must be empty; choose a new --work directory")
    work.mkdir(parents=True, exist_ok=True)
    dmd = Diamond(inp / "diamond", work)
    R: dict = {"label": "PILOT", "not_a_result": True, "protocol": "PROTOCOL.md",
               "started_utc": datetime.now(timezone.utc).isoformat(),
               "host": platform.node(), "platform": platform.platform(),
               "diamond_md5": md5(dmd.bin)}

    def finish(outcome, why):
        R.update({"outcome": outcome, "reason": why,
                  "finished_utc": datetime.now(timezone.utc).isoformat()})
        (work / "pilot4b.json").write_text(json.dumps(R, indent=2, default=list))
        print(outcome, why)
        return 0 if outcome in ("PASS", "KILL", "INCONCLUSIVE") else 1

    R["source_sha256"] = {
        str(p.relative_to(HERE.parent.parent)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (Path(__file__).resolve(), HERE / "PROTOCOL.md",
                  HERE.parent / "pilot1_halo" / "halo_pilot1.py")}
    if R["diamond_md5"] != DIAMOND_MD5:
        return finish("CONTROLS_FAILED", "DIAMOND binary md5")

    rel, t_parse = {}, {}
    for tag, fname in (("old", "uniprot_sprot_2026_01.fasta.gz"), ("new", "uniprot_sprot_2026_03.fasta.gz")):
        p = inp / fname
        if md5(p) != EXPECT[tag]["md5"]:
            return finish("CONTROLS_FAILED", f"{tag} md5")
        t0 = time.monotonic()
        rel[tag] = read_fasta(p)
        t_parse[tag] = time.monotonic() - t0
        n, l = len(rel[tag]), sum(len(e[2]) for e in rel[tag])
        if (n, l) != (EXPECT[tag]["entries"], EXPECT[tag]["letters"]):
            return finish("CONTROLS_FAILED", f"{tag} entries/letters {n}/{l}")
    old, new = rel["old"], rel["new"]

    # Fresh draw, disjoint from both pilot 1 and pilot 4
    gpath = inp / "GCF_002853805.1_protein.faa.gz"
    if md5(gpath) != EXPECT["genome_md5"]:
        return finish("CONTROLS_FAILED", "genome md5")
    genome = read_fasta(gpath)
    p1 = set(random.Random(PILOT1_SEED).sample(range(len(genome)), 300))
    rest = [i for i in range(len(genome)) if i not in p1]
    p4 = set(random.Random(PILOT4_SEED).sample(rest, 1000))
    remaining = [i for i in rest if i not in p4]
    if len(remaining) < N_QUERIES:
        return finish("CONTROLS_FAILED", "insufficient disjoint queries")
    pick = sorted(random.Random(QUERY_SEED).sample(remaining, N_QUERIES))
    (work / "query_indices.json").write_text(json.dumps(pick))
    query = write_fasta([genome[i] for i in pick], work / "q1000.faa")
    qnames = [genome[i][0] for i in pick]
    R["query"] = {"n": len(pick), "md5": md5(query), "seed": QUERY_SEED, "disjoint_from_pilot1": not (set(pick) & p1),
                  "disjoint_from_pilot4": not (set(pick) & p4)}

    for tag, recs in (("old", old), ("new", new), ("queries", [genome[i] for i in pick])):
        if len({e[0] for e in recs}) != len(recs):
            return finish("CONTROLS_FAILED", f"duplicate identifiers: {tag}")

    # Stock searches
    dbs, t_stock_build = {}, {}
    for tag, rec in (("old", old), ("new", new)):
        fa = work / f"full_{tag}.faa"
        t0 = time.monotonic()
        if not fa.is_file():
            write_fasta(rec, fa)
        dbs[tag] = dmd.makedb(fa)
        t_stock_build[tag] = time.monotonic() - t0  # FASTA write + makedb of the full release
    t_old = dmd.search(dbs["old"], query, work / "S_old.m8", None)
    t_new = dmd.search(dbs["new"], query, work / "S_new.m8", None)
    dmd.search(dbs["new"], query, work / "S_new2.m8", None)
    cache, stock = body(work / "S_old.m8"), body(work / "S_new.m8")
    R["stock"] = {"old_rows": len(cache), "new_rows": len(stock), "old_wall_s": t_old,
                  "new_wall_s": t_new, "new_md5": md5(work / "S_new.m8")}
    if stock != body(work / "S_new2.m8"):
        return finish("CONTROLS_FAILED", "S_new != S_new2")

    # Diff (timed: part of the update path)
    t0 = time.monotonic()
    d = diff(old, new, 16, 32)
    t_diff = time.monotonic() - t0
    d48 = diff(old, new, 48, 48)
    N = len(new)
    R["diff"] = {"delta": len(d["delta"]), "removed": len(d["removed"]),
                 "neighbor_changed_16_32": len(d["nchanged"]), "neighbor_changed_48_48": len(d48["nchanged"]),
                 "f_delta": len(d["delta"]) / N, "f_delta_plus": len(d["delta"] | d["nchanged"]) / N,
                 "nchanged_cause": d["cause"]}

    args = dict(dmd=dmd, new=new, cache_rows=cache, query=query, qnames=qnames, work=work, stock=stock)
    # Four halo combinations (reference x query), all with D+ selection at 16/32.
    R["P"] = replay_arm(d=d, name="P", **args)                                          # both
    R["P_noquery"] = replay_arm(d=d, name="Pnq", use_query_halo=False, **args)          # reference only
    R["P_nohalo"] = replay_arm(d=d, name="Pn", use_halo=False, **args)                  # query only
    R["P_neither"] = replay_arm(d=d, name="Pnn", use_halo=False, use_query_halo=False, **args)  # neither
    # Descriptive only
    R["P_delta"] = replay_arm(d=d, name="Pd", use_dplus=False, **args)
    R["P_48"] = replay_arm(d=d48, name="P48", before=48, after=48, **args)
    R["Naive"] = replay_arm(d=d, name="Nv", naive=True, **args)
    R["halo_matrix"] = {k: {"ref_halo": R[k]["halo"], "query_halo": R[k]["query_halo"],
                            "bodies_equal": R[k]["bodies_equal"],
                            "missing_pairs": R[k]["missing_pairs"], "extra_pairs": R[k]["extra_pairs"],
                            "tripwire": R[k]["tripwire_noncandidate_rows"]}
                        for k in ("P", "P_noquery", "P_nohalo", "P_neither")}

    # Timing: search-only, search+subset builds, and the full update path.
    tp = R["P"]["timing"]
    srch = tp["search_disc_s"] + tp["search_rep_s"]
    builds = tp["makedb_disc_s"] + tp["makedb_rep_s"]
    full_update = t_parse["new"] + t_diff + tp["arm_wall_s"]
    full_update_with_old_parse = full_update + t_parse["old"]
    stock_total = t_stock_build["new"] + t_new
    R["timing"] = {
        "stock_new": {"search_s": t_new, "fasta_write_and_makedb_s": t_stock_build["new"], "total_s": stock_total},
        "update_P": {"searches_s": srch, "subset_builds_s": builds, "arm_wall_s": tp["arm_wall_s"],
                     "parse_new_s": t_parse["new"], "parse_old_s": t_parse["old"], "diff_s": t_diff,
                     "full_update_s": full_update, "full_update_with_old_parse_s": full_update_with_old_parse},
        "excluded": "cache fill (S_old), stock comparison, arms other than P, d48 diff",
    }
    R["speedup_indicative"] = {
        "searches_only": t_new / srch,
        "with_subset_builds": t_new / (srch + builds),
        "full_update_vs_stock_total": stock_total / full_update,
        "full_update_with_old_parse_vs_stock_total": stock_total / full_update_with_old_parse,
    }

    outcome, reason = classify(R)
    return finish(outcome, reason)


def classify(result):
    # A failure of the main method takes priority over an unexercised ablation.
    if not result["P"]["bodies_equal"] or result["P"]["tripwire_noncandidate_rows"]:
        return "KILL", "two-axis replay differs from stock or tripwire fired"
    if result["stock"]["new_rows"] < 10_000:
        return "INCONCLUSIVE", "S_new < 10,000 rows"
    # Each axis counts as exposed only if dropping that axis's halo (keeping the other) breaks exactness.
    unexposed = []
    if result["P_noquery"]["bodies_equal"]:
        unexposed.append("query axis (reference-only arm exact)")
    if result["P_nohalo"]["bodies_equal"]:
        unexposed.append("reference axis (query-only arm exact)")
    if result["P_neither"]["bodies_equal"]:
        unexposed.append("any axis (neither-halo arm exact)")
    if unexposed:
        return "INCONCLUSIVE", "neighbor coupling not exposed on: " + "; ".join(unexposed)
    return "PASS", "two-axis replay exact; tripwire 0; each single-axis and neither-halo arm differs"



if __name__ == "__main__":
    sys.exit(main())
