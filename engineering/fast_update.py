#!/usr/bin/env python3
"""Optimized two-axis halo update (engineering). Semantics must equal pilot 4b's arm P exactly.

Changes vs the frozen pilot code (no change to options, radii, selection, ordering, or output format):
  1. diff(): the Δ-hash set used for the diagnostic cause breakdown is built once, not once per
     neighbor-changed entry (profiling: 4.0 s of a 4.3 s diff).
  2. contexts(): sliced from one separator-joined stream instead of per-entry string concatenation.
  3. FASTA parsing: whole-file decompress + split instead of line-by-line iteration.
  4. Optional old-release manifest M0 (hashes, raw contexts, order) bound to the old source checksum,
     schema, identity rule, context representation and radii; replaces parsing/hashing the old release.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import struct
import subprocess
import time
from collections import defaultdict
from pathlib import Path

SEP = "\x00"
SCHEMA = 1
IDENTITY_RULE = "sha256(utf8(header + '\\n' + sequence))"
CONTEXT_REP = "raw residues; records joined by one \\x00 separator; (last B before, first A after)"
ARGV = ["--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
        "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6", "qseqid", "sseqid",
        "pident", "length", "mismatch", "gapopen", "qstart", "qend", "sstart", "send",
        "evalue", "bitscore"]


class ManifestError(Exception):
    pass


# --------------------------------------------------------------------------- parsing
def read_fasta_fast(path: Path) -> list[tuple[str, str, str]]:
    raw = path.read_bytes()
    text = (gzip.decompress(raw) if path.suffix == ".gz" else raw).decode()
    out = []
    for chunk in text.split("\n>"):
        if not chunk:
            continue
        if chunk[0] == ">":
            chunk = chunk[1:]
        head, _, rest = chunk.partition("\n")
        out.append((head.split()[0], head, rest.replace("\n", "")))
    return out


def write_fasta(records, path: Path) -> Path:
    path.write_text("".join(f">{h}\n{s}\n" for _i, h, s in records))
    return path


# ------------------------------------------------------------------ identity + context
def hashes(entries) -> list[bytes]:
    sha = hashlib.sha256
    return [sha((h + "\n" + s).encode()).digest() for _i, h, s in entries]


def contexts_fast(entries, before: int, after: int) -> list[tuple[str, str]]:
    seqs = [e[2] for e in entries]
    stream = SEP.join(seqs)
    out, off = [], 0
    for s in seqs:
        start, end = off, off + len(s)
        out.append((stream[max(0, start - before):start] if before else "",
                    stream[end:end + after] if after else ""))
        off = end + 1
    return out


def halo(entries, keep: set[int], before: int, after: int) -> set[int]:
    n, out = len(entries), set()
    for i in keep:
        got, j = 0, i - 1
        while got < before and j >= 0:
            out.add(j); got += len(entries[j][2]) + 1; j -= 1
        got, j = 0, i + 1
        while got < after and j < n:
            out.add(j); got += len(entries[j][2]) + 1; j += 1
    return out - keep


# ------------------------------------------------------------------------- manifest
def build_manifest(old_fasta: Path, out: Path, before: int = 16, after: int = 32, source_md5: str | None = None) -> dict:
    t0 = time.perf_counter()
    old = read_fasta_fast(old_fasta)
    oh = hashes(old)
    ctx = contexts_fast(old, before, after)
    body = bytearray()
    for h, (b, a) in zip(oh, ctx):
        bb, ab = b.encode(), a.encode()
        body += h + struct.pack("<H", len(bb)) + bb + struct.pack("<H", len(ab)) + ab
    header = {"schema": SCHEMA, "identity_rule": IDENTITY_RULE, "context_representation": CONTEXT_REP,
              "radii": [before, after], "n_entries": len(old),
              "source_md5": source_md5 or hashlib.md5(old_fasta.read_bytes()).hexdigest(),
              "body_sha256": hashlib.sha256(bytes(body)).hexdigest()}
    hb = json.dumps(header, sort_keys=True).encode()
    out.write_bytes(struct.pack("<I", len(hb)) + hb + bytes(body))
    return {"build_s": time.perf_counter() - t0, "bytes": out.stat().st_size, "header": header}


def load_manifest(path: Path, expect_source_md5: str, before: int = 16, after: int = 32):
    raw = path.read_bytes()
    (hl,) = struct.unpack_from("<I", raw, 0)
    header = json.loads(raw[4:4 + hl])
    body = memoryview(raw)[4 + hl:]
    want = {"schema": SCHEMA, "identity_rule": IDENTITY_RULE, "context_representation": CONTEXT_REP,
            "radii": [before, after], "source_md5": expect_source_md5}
    for k, v in want.items():
        if header.get(k) != v:
            raise ManifestError(f"incompatible manifest: {k}={header.get(k)!r}, expected {v!r}")
    if hashlib.sha256(body).hexdigest() != header["body_sha256"]:
        raise ManifestError("manifest body checksum mismatch")
    oh, ctx, p = [], [], 0
    for _ in range(header["n_entries"]):
        h = bytes(body[p:p + 32]); p += 32
        (lb,) = struct.unpack_from("<H", body, p); p += 2
        b = bytes(body[p:p + lb]).decode(); p += lb
        (la,) = struct.unpack_from("<H", body, p); p += 2
        a = bytes(body[p:p + la]).decode(); p += la
        oh.append(h); ctx.append((b, a))
    if p != len(body):
        raise ManifestError("manifest length mismatch")
    return oh, ctx, header


# ----------------------------------------------------------------------------- diff
def diff_fast(oh, octx, new, nh, nctx) -> dict:
    old_pos = {h: i for i, h in enumerate(oh)}
    new_set = set(nh)
    delta = {i for i, h in enumerate(nh) if h not in old_pos}
    removed = [i for i, h in enumerate(oh) if h not in new_set]
    delta_hashes = {nh[k] for k in delta}            # invariant: built once
    nchanged, cause = set(), defaultdict(int)
    n_new, n_old = len(nh), len(oh)
    for i, h in enumerate(nh):
        if i in delta:
            continue
        j = old_pos[h]
        if octx[j] != nctx[i]:
            nchanged.add(i)
            nb = {nh[k] for k in (i - 1, i + 1) if 0 <= k < n_new}
            ob = {oh[k] for k in (j - 1, j + 1) if 0 <= k < n_old}
            if nb & delta_hashes:
                cause["next_to_changed_or_inserted"] += 1
            elif ob - nb:
                cause["neighbor_removed_or_moved"] += 1
            else:
                cause["short_entry_transitive"] += 1
    return {"delta": delta, "removed": removed, "nchanged": nchanged, "cause": dict(cause)}


# --------------------------------------------------------------------------- update
class Stages:
    def __init__(self):
        self.t = defaultdict(float)

    def __call__(self, stage):
        st = self

        class _C:
            def __enter__(s): s.t0 = time.perf_counter()
            def __exit__(s, *a): st.t[stage] += time.perf_counter() - s.t0
        return _C()


def _diamond(binary: Path, argv) -> None:
    p = subprocess.run([str(binary), *argv], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"diamond failed: {p.stderr.decode()[-400:]}")


def update(*, diamond: Path, new_fasta: Path, query: Path, cache_rows: list[str], work: Path,
           manifest: Path | None = None, old_source_md5: str | None = None, old_fasta: Path | None = None,
           before: int = 16, after: int = 32) -> dict:
    """Run the two-axis halo update from the new-release FASTA to final output. Returns stages + artifacts."""
    work.mkdir(parents=True, exist_ok=True)
    S = Stages()
    t0 = time.perf_counter()
    with S("manifest_load_validate" if manifest else "parse_old"):
        if manifest:
            oh, octx, _hdr = load_manifest(manifest, old_source_md5, before, after)
        else:
            old = read_fasta_fast(old_fasta)
    if not manifest:
        with S("diff"):
            oh, octx = hashes(old), contexts_fast(old, before, after)
    with S("parse_new"):
        new = read_fasta_fast(new_fasta)
    with S("diff"):
        nh = hashes(new)
        nctx = contexts_fast(new, before, after)
        d = diff_fast(oh, octx, new, nh, nctx)
    with S("select"):
        sel = d["delta"] | d["nchanged"]
        sel_names = {new[i][0] for i in sel}
        pos = {e[0]: i for i, e in enumerate(new)}
        letters = sum(len(e[2]) for e in new)
    with S("halo"):
        disc_idx = sorted(sel | halo(new, sel, before, after))
    with S("write"):
        disc_fa = write_fasta([new[i] for i in disc_idx], work / "P_disc.faa")
    with S("build"):
        _diamond(diamond, ["makedb", "--in", str(disc_fa), "--db", str(work / "P_disc"), "--threads", "8"])
    with S("search"):
        _diamond(diamond, ["blastp", "--db", str(work / "P_disc"), "--query", str(query), "--out",
                           str(work / "P_disc.m8"), "--tmpdir", str(work), *ARGV, "--dbsize", str(letters)])
    with S("filter"):
        discovered = [r for r in (work / "P_disc.m8").read_text().splitlines()
                      if r.strip() and r.split("\t")[1] in sel_names]
    with S("select"):
        delta_names = {new[i][0] for i in d["delta"]}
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
        qrecs = read_fasta_fast(query)
        qnames = [r[0] for r in qrecs]
        keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
    with S("halo"):
        qh = halo(qrecs, keep_q, before, after)
        rep_idx = sorted(U | halo(new, U, before, after))
    with S("write"):
        rq = write_fasta([qrecs[i] for i in sorted(keep_q | qh)], work / "P_q.faa")
        rep_fa = write_fasta([new[i] for i in rep_idx], work / "P_rep.faa")
    with S("build"):
        _diamond(diamond, ["makedb", "--in", str(rep_fa), "--db", str(work / "P_rep"), "--threads", "8"])
    with S("search"):
        _diamond(diamond, ["blastp", "--db", str(work / "P_rep"), "--query", str(rq), "--out",
                           str(work / "P_rep.m8"), "--tmpdir", str(work), *ARGV, "--dbsize", str(letters)])
    with S("filter"):
        cq = {qnames[i] for i in keep_q}
        rows = [r for r in (work / "P_rep.m8").read_text().splitlines()
                if r.strip() and r.split("\t")[0] in cq and r.split("\t")[1] in U_names]
        trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])
    with S("write"):
        out = work / "update_output.m8"
        out.write_text("".join(r + "\n" for r in rows))
    total = time.perf_counter() - t0
    return {"stages_s": dict(S.t), "summed_s": sum(S.t.values()), "total_s": total,
            "tripwire": trip, "output": out, "delta": d["delta"], "nchanged": d["nchanged"],
            "cause": d["cause"], "candidates": {q: sorted(v) for q, v in cand.items()},
            "files": {"P_disc.faa": disc_fa, "P_q.faa": rq, "P_rep.faa": rep_fa}}
