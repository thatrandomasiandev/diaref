#!/usr/bin/env python3
"""Semantic equivalence of the optimized update vs the frozen pilot 4b arm P (engineering check).

Requires, for the same inputs: Δ_new = Δ_old, N_new = N_old, C_q equal for all q, identical ordered
query/reference subset files, byte-identical final output vs stock, tripwire 0. Also checks parser and
context equality on full releases and that incompatible manifests are rejected.
Usage: python3 -I engineering/equivalence.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engineering"))
import fast_update as F  # noqa: E402

P4B = ROOT / "pilots" / "pilot4b_two_axis"
spec = importlib.util.spec_from_file_location("p4b", P4B / "two_axis_pilot4b.py")
p4b = importlib.util.module_from_spec(spec); spec.loader.exec_module(p4b)
INP = ROOT / "pilots" / "pilot1_halo" / "inputs"
OLD, NEW = INP / "uniprot_sprot_2026_01.fasta.gz", INP / "uniprot_sprot_2026_03.fasta.gz"
OLD_MD5 = "5245b19456d9a063b13c46602269bc5f"
WORK = ROOT / "engineering" / "work_equivalence"


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def main() -> int:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    R, ok = {}, True

    def check(name, cond):
        nonlocal ok
        R[name] = bool(cond); ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    # Parsers and contexts on the full releases and the query file
    old_ref, new_ref = p4b.read_fasta(OLD), p4b.read_fasta(NEW)
    old_fast, new_fast = F.read_fasta_fast(OLD), F.read_fasta_fast(NEW)
    check("parse_old_equal", old_ref == old_fast)
    check("parse_new_equal", new_ref == new_fast)
    q = P4B / "work" / "q1000.faa"
    check("parse_query_equal", p4b.read_fasta(q) == F.read_fasta_fast(q))
    check("contexts_old_equal", p4b.contexts(old_ref, 16, 32) == F.contexts_fast(old_fast, 16, 32))
    check("contexts_new_equal", p4b.contexts(new_ref, 16, 32) == F.contexts_fast(new_fast, 16, 32))
    check("halo_equal_sample", p4b.halo(new_ref, set(range(0, 575748, 97)), 16, 32)
          == F.halo(new_fast, set(range(0, 575748, 97)), 16, 32))

    # Frozen reference values
    d_ref = p4b.diff(old_ref, new_ref, 16, 32)
    cand_ref = json.loads((P4B / "work" / "P_candidates.json").read_text())
    stock = (P4B / "work" / "S_new.m8").read_bytes()
    cache = p4b.body(P4B / "work" / "S_old.m8")

    # Manifest build, then rejection tests
    man = WORK / "M0.manifest"
    info = F.build_manifest(OLD, man, 16, 32, source_md5=OLD_MD5)
    R["manifest_bytes"] = info["bytes"]
    for label, kwargs in (("wrong_source", dict(expect_source_md5="0" * 32)),
                          ("wrong_radii", dict(expect_source_md5=OLD_MD5, before=48, after=48))):
        try:
            F.load_manifest(man, **kwargs); check(f"manifest_rejects_{label}", False)
        except F.ManifestError:
            check(f"manifest_rejects_{label}", True)
    bad = WORK / "M0_corrupt.manifest"
    raw = bytearray(man.read_bytes()); raw[-1] ^= 0xFF; bad.write_bytes(bytes(raw))
    try:
        F.load_manifest(bad, OLD_MD5); check("manifest_rejects_corrupt", False)
    except F.ManifestError:
        check("manifest_rejects_corrupt", True)

    # Optimized update, with and without manifest
    for variant, kw in (("warm_manifest", dict(manifest=man, old_source_md5=OLD_MD5)),
                        ("no_manifest", dict(old_fasta=OLD))):
        u = F.update(diamond=INP / "diamond", new_fasta=NEW, query=q, cache_rows=cache,
                     work=WORK / variant, **kw)
        check(f"{variant}:delta_equal", u["delta"] == d_ref["delta"])
        check(f"{variant}:N_equal", u["nchanged"] == d_ref["nchanged"])
        check(f"{variant}:cause_equal", u["cause"] == d_ref["cause"])
        check(f"{variant}:C_q_equal_all", u["candidates"] == cand_ref)
        for name, path in u["files"].items():
            check(f"{variant}:{name}_identical", md5(path) == md5(P4B / "work" / name))
        check(f"{variant}:output_equals_stock", u["output"].read_bytes() == stock)
        check(f"{variant}:tripwire_zero", u["tripwire"] == 0)
        R[f"{variant}_stages_s"] = u["stages_s"]; R[f"{variant}_total_s"] = u["total_s"]

    R["all_equivalent"] = ok
    (WORK / "equivalence.json").write_text(json.dumps(R, indent=2))
    print("ALL EQUIVALENT" if ok else "EQUIVALENCE FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
