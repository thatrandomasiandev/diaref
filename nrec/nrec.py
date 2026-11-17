#!/usr/bin/env python3
"""Record-level neighbor invalidation (N_rec). See PROTOCOL.md for the definition and the conditional argument.

Frozen code (engineering/fast_update.py) is imported, never modified. The historical raw-context rule is the
frozen `diff_fast(...)["nchanged"]`; this module adds the whole-record dependency signature sigma_w and an
update path that differs from the frozen `fast_update.update` only in the neighbor-changed set it selects.
"""
from __future__ import annotations

import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engineering"))
import fast_update as F  # noqa: E402  (frozen; checksum verified by the runner)

SIGMA_VERSION = 1


# ------------------------------------------------------------------------------ signature
def sigma(ids: list[bytes], lens: list[int], i: int, before: int = 16, after: int = 32) -> bytes:
    """Whole-record dependency signature of entry i in a release given as ordered identities and lengths.

    Coordinates are those of the raw stream: records in file order joined by exactly one separator, no
    separator before the first record or after the last. The before-region is the `before` positions
    immediately left of entry i's first residue; the after-region is the `after` positions starting
    immediately right of its last residue. Each region is described, left to right, as segments:
      E<n>                      n positions outside the stream (file edge; internal block padding)
      S                         one separator position
      R<id-hex>/<L>/<lo>/<hi>   residues [lo, hi) of the record with identity id and length L
    Serialization: b"B:" + ",".join(before segments) + b";A:" + ",".join(after segments), ASCII.
    The relative position of every segment is the running sum of segment widths (E<n>: n, S: 1, R: hi-lo).
    """
    n = len(ids)
    seg_b: list[str] = []
    rem, k = before, i - 1
    while rem > 0:
        if k < 0:
            seg_b.append(f"E{rem}"); break
        seg_b.append("S"); rem -= 1
        if rem == 0:
            break
        L = lens[k]; take = min(L, rem)
        seg_b.append(f"R{ids[k].hex()}/{L}/{L - take}/{L}"); rem -= take; k -= 1
    seg_a: list[str] = []
    rem, k = after, i + 1
    while rem > 0:
        if k >= n:
            seg_a.append(f"E{rem}"); break
        seg_a.append("S"); rem -= 1
        if rem == 0:
            break
        L = lens[k]; take = min(L, rem)
        seg_a.append(f"R{ids[k].hex()}/{L}/0/{take}"); rem -= take; k += 1
    return ("B:" + ",".join(reversed(seg_b)) + ";A:" + ",".join(seg_a)).encode()


def parse_sigma(sig: bytes) -> tuple[list[tuple], list[tuple]]:
    """Inverse of the serialization (used by tests to check injectivity and to render contexts)."""
    b, a = sig.decode().split(";A:")
    b = b[2:]

    def seg(tok: str) -> tuple:
        if tok == "S":
            return ("S",)
        if tok[0] == "E":
            return ("E", int(tok[1:]))
        h, L, lo, hi = tok[1:].split("/")
        return ("R", bytes.fromhex(h), int(L), int(lo), int(hi))
    return [seg(t) for t in b.split(",") if t], [seg(t) for t in a.split(",") if t]


def render(segs, seq_of: dict, sep: str = F.SEP, edge: str = "") -> str:
    """Bytes a segment list denotes, given a map identity -> sequence (raw rule: edge renders as empty)."""
    out = []
    for s in segs:
        if s[0] == "S":
            out.append(sep)
        elif s[0] == "E":
            out.append(edge * s[1])
        else:
            out.append(seq_of[s[1]][s[3]:s[4]])
    return "".join(out)


# ------------------------------------------------------------------------------ selection
def nrec(oh: list[bytes], olens: list[int], nh: list[bytes], nlens: list[int],
         before: int = 16, after: int = 32) -> set[int]:
    """N_rec = {i retained unchanged in the new release : sigma(i; old) != sigma(i; new)} (new-release indices)."""
    old_pos = {h: j for j, h in enumerate(oh)}
    out = set()
    for i, h in enumerate(nh):
        j = old_pos.get(h)
        if j is None:
            continue                                  # in Delta (new or edited identity)
        if sigma(oh, olens, j, before, after) != sigma(nh, nlens, i, before, after):
            out.add(i)
    return out


def selection(old, new, before: int = 16, after: int = 32) -> dict:
    """Delta, removed, N_raw (frozen rule) and N_rec for two releases given as (id, header, seq) lists."""
    oh, nh = F.hashes(old), F.hashes(new)
    if len(set(oh)) != len(oh) or len(set(nh)) != len(nh):
        raise ValueError("duplicate identities (equal header+sequence hashes) are rejected (O7)")
    if len({e[0] for e in old}) != len(old) or len({e[0] for e in new}) != len(new):
        raise ValueError("duplicate identifiers are rejected (O7)")
    d = F.diff_fast(oh, F.contexts_fast(old, before, after), new, nh, F.contexts_fast(new, before, after))
    nr = nrec(oh, [len(e[2]) for e in old], nh, [len(e[2]) for e in new], before, after)
    return {"delta": d["delta"], "removed": d["removed"], "n_raw": d["nchanged"], "n_rec": nr,
            "cause_raw": d["cause"], "oh": oh, "nh": nh}


# --------------------------------------------------------------------------------- update
def _diamond_logged(binary: Path, argv) -> str:
    p = subprocess.run([str(binary), *argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"diamond failed: {p.stderr.decode()[-400:]}")
    return p.stderr.decode()


def layout_facts(log: str) -> dict:
    """Instrumentation only: algorithm and block lines DIAMOND prints at default verbosity."""
    lines = log.splitlines()
    return {"algorithm": sorted({l.split(":", 1)[1].strip() for l in lines if l.startswith("Algorithm:")}),
            "blocks": sorted({", ".join(p.strip() for p in l.split(",")[:2])
                              for l in lines if l.startswith("Processing query block")})}


def update(*, rule: str, diamond: Path, old_fasta: Path, new_fasta: Path, query: Path, cache_rows: list[str],
           work: Path, before: int = 16, after: int = 32) -> dict:
    """Two-axis halo update; identical to frozen fast_update.update (old-FASTA path) except that
    rule='rec' selects Delta+ = Delta ∪ N_rec instead of Delta ∪ N_raw. rule='raw' reproduces the frozen
    selection through this code path (used as an instrumentation control)."""
    if rule not in ("raw", "rec"):
        raise ValueError(rule)
    work.mkdir(parents=True, exist_ok=True)
    S = F.Stages()
    t0 = time.perf_counter()
    with S("parse_old"):
        old = F.read_fasta_fast(old_fasta)
    with S("parse_new"):
        new = F.read_fasta_fast(new_fasta)
    with S("diff"):
        sel_info = selection(old, new, before, after)
    with S("select"):
        nset = sel_info["n_rec"] if rule == "rec" else sel_info["n_raw"]
        sel = sel_info["delta"] | nset
        sel_names = {new[i][0] for i in sel}
        pos = {e[0]: i for i, e in enumerate(new)}
        letters = sum(len(e[2]) for e in new)
    with S("halo"):
        disc_idx = sorted(sel | F.halo(new, sel, before, after))
    with S("write"):
        disc_fa = F.write_fasta([new[i] for i in disc_idx], work / "P_disc.faa")
    logs = {}
    with S("build"):
        F._diamond(diamond, ["makedb", "--in", str(disc_fa), "--db", str(work / "P_disc"), "--threads", "8"])
    with S("search"):
        logs["disc"] = _diamond_logged(diamond, ["blastp", "--db", str(work / "P_disc"), "--query", str(query), "--out",
                                                 str(work / "P_disc.m8"), "--tmpdir", str(work), *F.ARGV,
                                                 "--dbsize", str(letters)])
    with S("filter"):
        discovered = [r for r in (work / "P_disc.m8").read_text().splitlines()
                      if r.strip() and r.split("\t")[1] in sel_names]
    with S("select"):
        delta_names = {new[i][0] for i in sel_info["delta"]}
        stable_ok = {e[0] for e in new} - sel_names - delta_names
        cand: dict[str, set[str]] = defaultdict(set)
        for r in cache_rows:
            q, s = r.split("\t")[:2]
            if s in stable_ok:
                cand[q].add(s)
        for r in discovered:
            q, s = r.split("\t")[:2]
            cand[q].add(s)
        U = {pos[s] for ss in cand.values() for s in ss}
        U_names = {new[i][0] for i in U}
        qrecs = F.read_fasta_fast(query)
        qnames = [r[0] for r in qrecs]
        keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
    with S("halo"):
        qh = F.halo(qrecs, keep_q, before, after)
        rep_idx = sorted(U | F.halo(new, U, before, after))
    with S("write"):
        rq = F.write_fasta([qrecs[i] for i in sorted(keep_q | qh)], work / "P_q.faa")
        rep_fa = F.write_fasta([new[i] for i in rep_idx], work / "P_rep.faa")
    with S("build"):
        F._diamond(diamond, ["makedb", "--in", str(rep_fa), "--db", str(work / "P_rep"), "--threads", "8"])
    with S("search"):
        logs["rep"] = _diamond_logged(diamond, ["blastp", "--db", str(work / "P_rep"), "--query", str(rq), "--out",
                                                str(work / "P_rep.m8"), "--tmpdir", str(work), *F.ARGV,
                                                "--dbsize", str(letters)])
    with S("filter"):
        cq = {qnames[i] for i in keep_q}
        rows = [r for r in (work / "P_rep.m8").read_text().splitlines()
                if r.strip() and r.split("\t")[0] in cq and r.split("\t")[1] in U_names]
        trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])
    with S("write"):
        out = work / "update_output.m8"
        out.write_text("".join(r + "\n" for r in rows))
    total = time.perf_counter() - t0
    return {"stages_s": dict(S.t), "summed_s": sum(S.t.values()), "total_s": total, "tripwire": trip,
            "output": out, "delta": sel_info["delta"], "nchanged": nset, "n_raw": sel_info["n_raw"],
            "n_rec": sel_info["n_rec"], "removed": sel_info["removed"], "cause": sel_info["cause_raw"],
            "candidates": {q: sorted(v) for q, v in cand.items()},
            "files": {"P_disc.faa": disc_fa, "P_q.faa": rq, "P_rep.faa": rep_fa},
            "layout": {k: layout_facts(v) for k, v in logs.items()},
            "sizes": {"disc_entries": len(disc_idx), "disc_letters": sum(len(new[i][2]) for i in disc_idx),
                      "rep_entries": len(rep_idx), "rep_letters": sum(len(new[i][2]) for i in rep_idx),
                      "U": len(U), "queries_with_candidates": len(keep_q), "query_halo": len(qh),
                      "query_records_searched": len(keep_q | qh), "new_entries": len(new), "new_letters": letters}}
