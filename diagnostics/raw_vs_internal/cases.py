"""Registered case matrix for the raw-vs-internal context investigation. Deterministic; no search outputs used
except the validation oracle (produced before this investigation) to choose boundary-touching focal records."""
from __future__ import annotations

import random
from pathlib import Path

import diag_lib as L

MOTIFS = ["Q", "AP", "SGG", "PEPE", "KKE", "ST"]
SH_MOTIFS = ["AP", "Q"]
REPL = "WHMC"
SEED_FOCAL = {"reference": 20261121, "query": 20261122}
SEED_FILLER, SEED_BODY = 20261123, 20261124
# Exploratory geometries already run before registration (explore2.py): disclosed, reported separately.
EXPLORED = {("LC", "before", m, 20, 17) for m in ["Q", "AP", "SGG", "PEPE"]}


def repl(c: str) -> str:
    return next(r for r in REPL if r != c)


def edit(seq: str, idx: int) -> str:
    return seq[:idx] + repl(seq[idx]) + seq[idx + 1:]


def matrix() -> list[dict]:
    """Case specs (no sequences yet). side='before' edits the predecessor(s); 'after' the successor(s)."""
    cs = []
    for m in MOTIFS:                                    # LC before: repeat tail straddles the 16-residue boundary
        for k in (18, 20, 22, 26):
            for dist in (17, 18, 20):
                if dist <= k:
                    cs.append(dict(cat="LC", side="before", motif=m, k=k, pos=dist))
    for m in MOTIFS:                                    # LC after: repeat head straddles the 31-residue boundary
        for k in (33, 36, 40, 46):
            for idx in (31, 32, 34):
                cs.append(dict(cat="LC", side="after", motif=m, k=k, pos=idx))
    for n in range(6):                                  # MX: real mixed-composition neighbors
        for dist in (17, 24, 40, 64):
            cs.append(dict(cat="MX", side="before", nbr=n, pos=dist))
        for idx in (31, 40, 64, 100):
            cs.append(dict(cat="MX", side="after", nbr=n, pos=idx))
    for m in SH_MOTIFS:                                 # SH: short neighbor, context continues into the next record
        for ls in (3, 6, 9):
            for j in (0, 2):
                cs.append(dict(cat="SH", side="before", motif=m, ls=ls, pos=(14 - ls) + 1 + j))
        for ls in (3, 6, 9, 12):
            for j in (0, 2):
                cs.append(dict(cat="SH", side="after", motif=m, ls=ls, pos=(30 - ls) + j))
    for n in range(6):                                  # positive controls: edit INSIDE the context
        cs.append(dict(cat="PC", side="before", nbr=n, pos=1))
    for i, c in enumerate(cs):
        c["case"] = i
        c["explored_geometry"] = (c["cat"], c["side"], c.get("motif"), c.get("k"), c.get("pos")) in EXPLORED
    return cs


def build(axis: str, focal_pool: list, sp: list, exclude: set) -> tuple[list, list, list, list]:
    """Return (X0 records, X1 records, per-case info, layout check data). Focal records are byte-identical."""
    cs = matrix()
    focal = random.Random(SEED_FOCAL[axis]).sample(sorted(focal_pool, key=lambda r: r[0]), len(cs))
    pool = [e for e in sp if e[0] not in exclude and len(e[2]) >= 120]
    fill = random.Random(SEED_FILLER).sample(pool, 2 * len(cs) + 1)
    bodies = random.Random(SEED_BODY).sample([e for e in pool if e not in fill], 6 + len(cs))
    X0, X1, info = [], [], []

    def add(name, s0, s1=None):
        X0.append((name, name, s0)); X1.append((name, name, s0 if s1 is None else s1))

    for c in cs:
        i = c["case"]
        f1, f2 = fill[2 * i], fill[2 * i + 1]
        add(f"c{i}_F", f1[2])
        body = bodies[6 + i][2][:80]
        if c["cat"] in ("MX", "PC"):
            nb = bodies[c["nbr"]][2]
            if c["side"] == "before":
                add(f"c{i}_P", nb, edit(nb, len(nb) - c["pos"]))
            else:
                add(f"c{i}_P", f2[2])
        elif c["cat"] == "LC" and c["side"] == "before":
            p = body + (c["motif"] * 50)[:c["k"]]
            add(f"c{i}_P", p, edit(p, len(p) - c["pos"]))
        elif c["cat"] == "SH" and c["side"] == "before":
            pp = body + (c["motif"] * 50)[:20]
            add(f"c{i}_PP", pp, edit(pp, len(pp) - c["pos"]))
            add(f"c{i}_P", f2[2][:c["ls"]])
        else:
            add(f"c{i}_P", f2[2])
        fi = len(X0)
        X0.append(focal[i]); X1.append(focal[i])
        if c["side"] == "after":
            if c["cat"] == "MX":
                nb = bodies[c["nbr"]][2]
                add(f"c{i}_S", nb, edit(nb, c["pos"]))
            elif c["cat"] == "LC":
                s = (c["motif"] * 50)[:c["k"]] + body
                add(f"c{i}_S", s, edit(s, c["pos"]))
            else:  # SH after
                add(f"c{i}_S", bodies[6 + i][2][80:80 + c["ls"]] or "MKV"[:c["ls"]])
                ss = (c["motif"] * 50)[:40] + body
                add(f"c{i}_SS", ss, edit(ss, c["pos"]))
        else:
            add(f"c{i}_S", f1[2][::-1][:120])
        info.append(dict(c, focal_index=fi, focal_id=focal[i][0], focal_len=len(focal[i][2])))
    add("tail_F", fill[-1][2])
    return X0, X1, info, cs


def check(X0, X1, info) -> list[str]:
    """Mechanical construction assertions. Returns a list of violations (empty = valid)."""
    bad = []
    if [r[0] for r in X0] != [r[0] for r in X1]:
        bad.append("identities/order differ")
    if len({r[0] for r in X0}) != len(X0):
        bad.append("duplicate identifiers")
    if [len(r[2]) for r in X0] != [len(r[2]) for r in X1]:
        bad.append("edit not length-preserving")
    for c in info:
        i = c["focal_index"]
        if X0[i] != X1[i]:
            bad.append(f"case {c['case']}: focal differs")
        same = L.raw_context(X0, i) == L.raw_context(X1, i)
        if c["cat"] == "PC" and same:
            bad.append(f"case {c['case']}: positive control has equal raw context")
        if c["cat"] != "PC" and not same:
            bad.append(f"case {c['case']}: raw context differs")
    if X0 == X1:
        bad.append("no edits")
    return bad
