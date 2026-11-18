#!/usr/bin/env python3
"""Registered qualification of the release index. Run only under Slurm.

A time is not a pass. This script does not claim a speedup. Development
checks are not in this file: every case below is systematic, and it runs
only when carc/ri/REGISTERED.json matches the files on disk.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import random
import shutil
import struct
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "halo"))
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(ROOT / "engineering"))

import contract as C  # noqa: E402
import fast_update as F  # noqa: E402
import nrec as R  # noqa: E402
import ri_format  # noqa: E402
import ri_update  # noqa: E402
import test_nrec as TN  # noqa: E402
import update as HU  # noqa: E402

HALO = Path(os.environ["HALO_ROOT"])
REL0 = HALO / "inputs/uniprot_sprot_2026_01.fasta.gz"
REL1 = HALO / "inputs/uniprot_sprot_2026_03.fasta.gz"
QUERY = HALO / "transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
REF_M8 = HALO / "experiments/bench-14309142/W1_dev/pair_0/F/out.m8"
REF_M8_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
BINARY_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
W1_DELTA, W1_REMOVED, W1_NREC = 10239, 9118, 16855
MD5 = {
    REL0.name: "5245b19456d9a063b13c46602269bc5f",
    REL1.name: "bc9d398533e6df582b563c6c03093bd0",
    QUERY.name: "73885735a402007a416ddcc7ef8b694a",
}
FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
REG_FILES = [
    "halo/ri_format.py", "halo/ri_update.py", "halo/release_index.py",
    *FROZEN, "carc/ri/qualify.py", "carc/ri/PROTOCOL.md", "carc/jobs/ri_qualify.sbatch",
]
FASTA_NAMES = ("P_disc.faa", "P_q.faa", "P_rep.faa")


class CaseFailure(Exception):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5(path: Path) -> str:
    h = hashlib.md5()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise CaseFailure(msg)


def run_case(name: str, fn) -> dict:
    try:
        return {"name": name, "passed": True, "detail": fn()}
    except CaseFailure as exc:
        return {"name": name, "passed": False, "detail": str(exc)}
    except Exception:
        return {"name": name, "passed": False, "detail": traceback.format_exc()}


def reasons(status: dict) -> str:
    return " ".join(status.get("reasons") or [])


def no_publication(work: Path) -> None:
    check(not (work / "completion.json").exists(), f"{work.name}: completion marker exists")
    check(not (work / "update_output.m8").exists(), f"{work.name}: durable m8 exists")
    check((work / "status.json").exists(), f"{work.name}: status.json missing")
    body = json.loads((work / "status.json").read_text())
    check(body.get("status") != "PUBLISHED", f"{work.name}: status.json says PUBLISHED")


def meta_for(binary: Path, old_fa: Path, query: Path, cache: Path, layout: dict, n_ref: int) -> dict:
    return {
        "binary_sha256": sha256(binary),
        "theta": C.THETA_NR,
        "cache_sha256": sha256(cache),
        "query_sha256": sha256(query),
        "stock_layout": layout,
        "reference_sha256": sha256(old_fa),
        "reference_n": n_ref,
    }


def watch_parse(fn):
    """Count parser and entry_hash calls without replacing either function.

    ``source_pins`` hashes ``inspect.getsource`` of the running functions. A
    wrapper installed in their place is a different source and the index
    correctly refuses it. A thread tracer observes the original code objects.
    """
    seen: list[Path] = []
    hashes = {"n": 0}
    parse_code = ri_format.fast_update.read_fasta_fast.__code__
    hash_code = ri_format.entry_hash.__code__

    def tracer(frame, event, _arg):
        if event in ("return", "exception"):
            code = frame.f_code
            if code is parse_code:
                path = frame.f_locals.get("path")
                if path is not None:
                    seen.append(Path(path).resolve())
            elif event == "return" and code is hash_code:
                hashes["n"] += 1
        return tracer

    previous = sys.gettrace()
    sys.settrace(tracer)
    try:
        status = fn()
    finally:
        sys.settrace(previous)
    return status, seen, hashes["n"]


def pure(work: Path) -> list[dict]:
    work.mkdir(parents=True)
    text = b">a comment\nACDEFGHIKLMNPQRSTVWY\n>b\nMKVLAAGIVGLL\n"

    def equivalence():
        plain = work / "plain.faa"
        plain.write_bytes(text)
        raw, digest, recs = ri_format.capture(plain, work / "cap", "plain")
        snap = work / "cap" / "plain.faa"
        check(raw == text and snap.read_bytes() == text, "snapshot is not the hashed buffer")
        check(digest == hashlib.sha256(text).hexdigest(), "digest is not SHA-256 of the buffer")
        check(recs == F.read_fasta_fast(plain), "capture records differ from read_fasta_fast")
        gz = work / "plain.faa.gz"
        gz.write_bytes(gzip.compress(text))
        _raw, gdigest, grecs = ri_format.capture(gz, work / "cap", "gz")
        check(gdigest == sha256(gz), "gzip digest mismatch")
        check(grecs == F.read_fasta_fast(gz) == recs, "gzip capture does not follow the frozen parser")
        disguised = work / "gzip_bytes.faa"
        disguised.write_bytes(gz.read_bytes())
        same = True
        try:
            same = ri_format.capture(disguised, work / "cap", "disguised")[2] == grecs
        except (UnicodeDecodeError, gzip.BadGzipFile, OSError):
            same = False
        check(not same, "non-.gz suffix followed the gzip branch")
        upper = work / "plain.faa.GZ"
        upper.write_bytes(gz.read_bytes())
        upper_same = True
        try:
            upper_same = ri_format.capture(upper, work / "cap", "upper")[2] == grecs
        except (UnicodeDecodeError, gzip.BadGzipFile, OSError):
            upper_same = False
        check(not upper_same, "uppercase .GZ followed the gzip branch")
        return {"records": len(recs)}

    def packer():
        plain = work / "plain.faa"
        idx = work / "plain.idx"
        built = ri_format.build_index(plain, idx, work / "pack")
        recs = F.read_fasta_fast(plain)
        ids, digests, lengths = ri_format.bind_records(recs, "release")
        blob = ri_format.encode_index(sha256(plain), False, ids, digests, lengths)
        check(blob == idx.read_bytes(), "encode_index bytes differ from build_index")
        loaded = ri_format.load_index(idx, live_sha256=sha256(plain), live_suffix_gz=False, reference_n=built["n"])
        check(loaded.identities == digests and loaded.lengths == lengths, "load does not return the packed arrays")
        return {"n": built["n"], "bytes": len(blob)}

    def corrupt():
        idx = work / "plain.idx"
        raw = idx.read_bytes()
        live = sha256(work / "plain.faa")
        base = dict(live_sha256=live, live_suffix_gz=False, reference_n=2)

        def fails(blob: bytes, label: str) -> None:
            path = work / f"bad_{label}.idx"
            path.write_bytes(blob)
            try:
                ri_format.load_index(path, **base)
            except C.ContractError:
                return
            raise CaseFailure(f"{label} was accepted")

        fails(b"NOPE" + raw[4:], "magic")
        fails(raw[:24], "truncated")
        flipped = bytearray(raw)
        flipped[-1] ^= 0xFF
        fails(bytes(flipped), "flipped")
        (n,) = struct.unpack_from("<I", raw, 8)
        header = json.loads(raw[12:12 + n])
        body = raw[12 + n:]
        for label, key, value in (
            ("schema", "schema", 2),
            ("radii", "radii", [8, 16]),
            ("pin", "src_sigma", "0" * 64),
        ):
            edited = dict(header, **{key: value})
            encoded = json.dumps(edited, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
            fails(ri_format.MAGIC + struct.pack("<I", len(encoded)) + encoded + body, label)
        try:
            ri_format.load_index(idx, live_sha256="ab" * 32, live_suffix_gz=False, reference_n=2)
        except C.ContractError:
            pass
        else:
            raise CaseFailure("replaced source hash was accepted")
        try:
            ri_format.load_index(idx, live_sha256=live, live_suffix_gz=True, reference_n=2)
        except C.ContractError:
            pass
        else:
            raise CaseFailure("suffix flag mismatch was accepted")
        try:
            ri_format.load_index(idx, live_sha256=live, live_suffix_gz=False, reference_n=1)
        except C.ContractError:
            pass
        else:
            raise CaseFailure("reference_n mismatch was accepted")
        return {"mutations": 8}

    def forced_collision():
        recs = [("a", "a", "AC"), ("b", "b", "DE")]
        C.check_records(recs, "collision", hashes=False)
        saved_c, saved_r = C.entry_hash, ri_format.entry_hash

        def fixed(_header, _seq):
            return b"\xab" * 32

        C.entry_hash = ri_format.entry_hash = fixed
        try:
            try:
                C.check_records(recs, "collision", hashes=True)
            except C.ContractError as exc:
                check("duplicate entry hash" in str(exc), f"hashes=True message: {exc}")
            else:
                raise CaseFailure("hashes=True accepted a forced collision")
            try:
                ri_format.bind_records(recs, "collision")
            except C.ContractError as exc:
                check("duplicate entry hash" in str(exc), f"bind_records message: {exc}")
            else:
                raise CaseFailure("bind_records accepted a forced collision")
        finally:
            C.entry_hash = saved_c
            ri_format.entry_hash = saved_r
        return {"patched": True}

    return [run_case(name, fn) for name, fn in (
        ("capture_equivalence", equivalence),
        ("packer_roundtrip", packer),
        ("index_corruption", corrupt),
        ("forced_duplicate_hash", forced_collision),
    )]


def fixture_pair(name: str, old, new, work: Path, focal: str | None, raw_member: bool | None) -> dict:
    w = work / name
    w.mkdir(parents=True)
    old_fa = F.write_fasta(old, w / "old.faa")
    new_fa = F.write_fasta(new, w / "new.faa")
    built = ri_format.build_index(old_fa, w / "old.idx", w / "scratch")
    parsed_old = F.read_fasta_fast(old_fa)
    parsed_new = F.read_fasta_fast(new_fa)
    loaded = ri_format.load_index(
        w / "old.idx", live_sha256=sha256(old_fa), live_suffix_gz=False, reference_n=built["n"],
    )
    oh = F.hashes(parsed_old)
    olens = [len(rec[2]) for rec in parsed_old]
    check(loaded.identities == oh and loaded.lengths == olens, f"{name}: index arrays differ from the parsed release")
    for j in range(len(parsed_old)):
        left = R.sigma(loaded.identities, loaded.lengths, j, 16, 32)
        right = R.sigma(oh, olens, j, 16, 32)
        check(left == right, f"{name}: sigma mismatch at {j}")
    _ids, digests, lengths = ri_format.bind_records(parsed_new, "new release")
    got = ri_format.select_sets(loaded, digests, lengths)
    oracle = R.selection(parsed_old, parsed_new, 16, 32)
    check(got["delta"] == oracle["delta"], f"{name}: delta {sorted(got['delta'])} != {sorted(oracle['delta'])}")
    check(got["n_rec"] == oracle["n_rec"], f"{name}: n_rec mismatch")
    check(got["removed"] == oracle["removed"], f"{name}: removed {got['removed']} != {oracle['removed']}")
    check(got["sigma_calls"] == 2 * (len(parsed_new) - len(got["delta"])), f"{name}: sigma call count")
    detail = {"n": len(parsed_old), "delta": len(got["delta"]), "n_rec": len(got["n_rec"]), "removed": len(got["removed"])}
    if focal is not None:
        raw_names = {parsed_new[k][0] for k in oracle["n_raw"]}
        rec_names = {parsed_new[k][0] for k in got["n_rec"]}
        check((focal in raw_names) is raw_member, f"{name}: oracle N_raw membership of {focal}")
        if raw_member is False:
            check(focal in rec_names, f"{name}: {focal} missing from indexed N_rec")
    return detail


def fixtures(work: Path) -> list[dict]:
    work.mkdir(parents=True)
    sc = TN.Scenarios()
    base = sc.base()
    inserted = base[:2] + TN.rel(("ins", TN.filler("ins"))) + base[2:]
    deleted = base[:1] + base[2:]
    moved = base[:1] + TN.rel(("p2", base[1][2])) + base[2:] + TN.rel(("p", TN.filler("pp")))
    rep = TN.filler("rep")
    swapped_old = TN.rel(("a", TN.filler("a")), ("r1", rep), ("x", TN.filler("x")), ("r2", rep), ("z", TN.filler("z")))
    swapped_new = TN.rel(("a", TN.filler("a")), ("r2", rep), ("x", TN.filler("x")), ("r1", rep), ("z", TN.filler("z")))
    short = [("t%d" % k, TN.filler("t%d" % k, 3)) for k in range(6)]
    short_old = TN.rel(("a", TN.filler("a")), *short, ("x", TN.filler("x")), ("z", TN.filler("z")))
    short_new = list(short_old)
    short_new[3] = ("t2", "t2", "W" + short_old[3][2])
    masked = list(base)
    masked[1] = ("p", "p", "W" + base[1][2][1:])
    longer = list(base)
    longer[1] = ("p", "p", "MKV" + base[1][2])
    header = list(base)
    header[1] = ("p", "p renamed", base[1][2])
    tiny = TN.rel(("x", "MK"), ("s", "AC"))
    tiny_new = TN.rel(("x", "MK"), ("s2", "AC"))
    specs = [
        ("identical", base, list(base), None, None),
        ("insertion", base, inserted, "x", True),
        ("deletion", base, deleted, "x", True),
        ("move", base, moved, "x", False),
        ("swap", swapped_old, swapped_new, "x", False),
        ("short_record", short_old, short_new, "x", False),
        ("masking_outside_raw", base, masked, "x", False),
        ("length_far_side", base, longer, "x", False),
        ("header_only", base, header, "x", False),
        ("file_edge", tiny, tiny_new, "x", False),
    ]

    def one(spec):
        name, old, new, focal, raw_member = spec
        detail = fixture_pair(name, old, new, work, focal, raw_member)
        if name == "file_edge":
            old_fa = work / name / "old.faa"
            loaded = ri_format.load_index(
                work / name / "old.idx", live_sha256=sha256(old_fa), live_suffix_gz=False, reference_n=2,
            )
            before, after = R.parse_sigma(R.sigma(loaded.identities, loaded.lengths, 0, 16, 32))
            check(before == [("E", 16)], f"file edge before {before}")
            check(after[0] == ("S",) and after[-1] == ("E", 29), f"file edge after {after}")
            detail["edge"] = True
        return detail

    return [run_case(spec[0], lambda spec=spec: one(spec)) for spec in specs]


def stock_pair(binary: Path, old_fa: Path, new_fa: Path, query: Path, work: Path) -> dict:
    work.mkdir(parents=True)
    t0 = time.perf_counter()
    stock = HU.stock(binary, old_fa, query, work / "S0.m8", work / "stock", C.THETA_NR)
    return {
        "stock_s": time.perf_counter() - t0,
        "stock": stock,
        "meta": meta_for(binary, old_fa, query, work / "S0.m8", stock["layout"], stock["n_ref"]),
        "cache": work / "S0.m8",
    }


def differential(binary: Path, old_fa: Path, new_fa: Path, query: Path, prepared: dict, work: Path,
                 index: Path | None = None, trace: bool = True) -> dict:
    work.mkdir(parents=True)
    if index is None:
        t_index = time.perf_counter()
        ri_format.build_index(old_fa, work / "I0.idx", work / "build")
        index_s = time.perf_counter() - t_index
        index = work / "I0.idx"
    else:
        index_s = None
    maintained_dir = work / "maintained"
    t0 = time.perf_counter()
    maintained = HU.update(
        diamond=binary, old_fasta=old_fa, new_fasta=new_fa, query=query,
        cache=prepared["cache"], cache_meta=prepared["meta"], work=maintained_dir, theta=C.THETA_NR,
    )
    maintained_s = time.perf_counter() - t0
    indexed_dir = work / "indexed"

    def call():
        return ri_update.update(
            diamond=binary, old_fasta=old_fa, index=index, new_fasta=new_fa, query=query,
            cache=prepared["cache"], cache_meta=prepared["meta"], work=indexed_dir, theta=C.THETA_NR,
        )

    if trace:
        indexed, seen, n_hash = watch_parse(call)
        old_resolved = old_fa.resolve()
        check(len(seen) == 2, f"expected the new and query snapshots, saw {seen}")
        check(all(path != old_resolved for path in seen), f"parsed the old release: {seen}")
        check(all(path.name.startswith(("new", "query")) for path in seen), f"parsed something other than the snapshots: {seen}")
    else:
        indexed = call()
        seen, n_hash = [], indexed.get("operations", {}).get("new_entry_hash")
    check(indexed.get("status") == "PUBLISHED", f"indexed status {indexed.get('status')} {reasons(indexed)}")
    check(maintained.get("status") == "PUBLISHED", f"maintained status {maintained.get('status')} {reasons(maintained)}")
    marker = ri_update.load_completed(indexed_dir)
    check(marker["output_sha256"] == indexed["output_sha256"], "marker output checksum")
    check(marker["next_index_sha256"] == indexed["next_index_sha256"], "marker index checksum")
    oracle = R.selection(F.read_fasta_fast(old_fa), F.read_fasta_fast(new_fa), 16, 32)
    check(indexed["delta_set"] == sorted(oracle["delta"]), "delta set")
    check(indexed["n_rec_set"] == sorted(oracle["n_rec"]), "n_rec set")
    check(indexed["removed_set"] == list(oracle["removed"]), "removed set")
    check(set(map(tuple, indexed["candidates"])) == set(map(tuple, maintained["candidates"])), "candidate pairs")
    for name in FASTA_NAMES:
        check((maintained_dir / name).read_bytes() == (indexed_dir / name).read_bytes(), f"{name} bytes")
    m8_m = (maintained_dir / "update_output.m8").read_bytes()
    m8_i = (indexed_dir / "update_output.m8").read_bytes()
    check(m8_m == m8_i, "m8 bytes")
    check(indexed.get("tripwire") == 0 and maintained.get("tripwire") == 0, "tripwire")
    n_new = len(oracle["nh"])
    check(indexed["sigma_calls"] == 2 * (n_new - len(oracle["delta"])), "sigma calls vs retained")
    check(n_hash == n_new, f"entry_hash calls {n_hash} != {n_new}")
    check(indexed["operations"]["query_entry_hash"] == 0, "query was entry-hashed")
    check(indexed["operations"]["old_release_parsed"] is False, "operations flag")
    t_rebuild = time.perf_counter()
    fresh = ri_format.build_index(new_fa, work / "I1.idx", work / "rebuild")
    rebuild_s = time.perf_counter() - t_rebuild
    got = (indexed_dir / "release_index.idx").read_bytes()
    expect = (work / "I1.idx").read_bytes()
    check(got == expect, f"next index differs from a from-scratch index at byte {first_diff(got, expect)} ({fresh['n']})")
    return {
        "index_build_s": index_s,
        "maintained_s": maintained_s,
        "indexed_total_s": indexed["total_s"],
        "stages_s": indexed["stages_s"],
        "rebuild_s": rebuild_s,
        "sigma_calls": indexed["sigma_calls"],
        "entry_hash_calls": n_hash,
        "parse_calls": [path.name for path in seen],
        "delta": len(oracle["delta"]),
        "removed": len(oracle["removed"]),
        "n_rec": len(oracle["n_rec"]),
        "m8_sha256": hashlib.sha256(m8_i).hexdigest(),
        "tripwire": indexed["tripwire"],
    }


def first_diff(left: bytes, right: bytes):
    n = min(len(left), len(right))
    for i in range(n):
        if left[i] != right[i]:
            return i
    return None if len(left) == len(right) else n


def refusals(binary: Path, old_fa: Path, new_fa: Path, query: Path, prepared: dict, old, new, work: Path) -> list[dict]:
    """Guard outcomes. None of these may publish a marker or a durable m8."""
    work.mkdir(parents=True)
    parent = work / "parent.idx"
    ri_format.build_index(old_fa, parent, work / "build")
    meta = prepared["meta"]
    cache = prepared["cache"]

    def invoke(name: str, **kw) -> dict:
        dest = work / name
        args = dict(
            diamond=binary, old_fasta=old_fa, index=parent, new_fasta=new_fa, query=query,
            cache=cache, cache_meta=meta, work=dest, theta=C.THETA_NR,
        )
        args.update(kw)
        status, seen, _n = watch_parse(lambda: ri_update.update(**args))
        return status, seen, dest

    def replaced_source():
        path = work / "replaced.faa"
        shutil.copyfile(old_fa, path)
        idx = work / "replaced.idx"
        ri_format.build_index(path, idx, work / "replaced_build")
        original = sha256(path)
        path.write_bytes(path.read_bytes() + b">z\nACDEFGHIKLMNPQRSTVWY\n")
        check(sha256(path) != original, "replacement did not change the bytes")
        local = dict(meta, reference_sha256=original, reference_n=len(old))
        status, seen, dest = invoke(
            "replaced", old_fasta=path, index=idx, cache_meta=local,
        )
        check(status["status"] == "REFUSED", reasons(status))
        check(status["refusal_kind"] == "CONTRACT_REFUSAL", status["refusal_kind"])
        check("differs from cache reference_sha256" in reasons(status), reasons(status))
        check(all(p != path.resolve() for p in seen), "source replacement parsed the old file")
        no_publication(dest)
        return {"reasons": status["reasons"]}

    def failed_load():
        blob = bytearray(parent.read_bytes())
        blob[-1] ^= 0x5A
        bad = work / "corrupt.idx"
        bad.write_bytes(blob)
        status, seen, dest = invoke("corrupt_load", index=bad)
        check(status["status"] == "REFUSED" and status["refusal_kind"] == "CONTRACT_REFUSAL", reasons(status))
        check("checksum" in reasons(status), reasons(status))
        check(seen == [], f"failed load parsed something: {seen}")
        no_publication(dest)
        return {"parse_calls": 0}

    def duplicate_ids():
        dup = F.write_fasta(list(new) + [new[0]], work / "dup.faa")
        status, seen, dest = invoke("duplicate_id", new_fasta=dup)
        check(status["status"] == "REFUSED", reasons(status))
        check("duplicate identifier" in reasons(status), reasons(status))
        check(all(p != old_fa.resolve() for p in seen), "duplicate-id path parsed the old release")
        no_publication(dest)
        maintained = HU.update(
            diamond=binary, old_fasta=old_fa, new_fasta=dup, query=query, cache=cache,
            cache_meta=meta, work=work / "duplicate_id_maintained", theta=C.THETA_NR,
        )
        check(maintained["status"] == "REFUSED", f"maintained accepted duplicate ids: {reasons(maintained)}")
        return {"both_refused": True}

    def duplicate_query():
        qr = F.read_fasta_fast(query)
        dup = F.write_fasta(qr + [qr[0]], work / "dupq.faa")
        local = dict(meta, query_sha256=sha256(dup))
        status, _seen, dest = invoke("duplicate_query", query=dup, cache_meta=local)
        check(status["status"] == "REFUSED", reasons(status))
        check("duplicate identifier" in reasons(status), reasons(status))
        check(not (dest / "P_disc.faa").exists(), "discovery FASTA was written")
        no_publication(dest)
        return {"diamond_fasta": False}

    def empty_sequence():
        bad = work / "empty.faa"
        bad.write_bytes(b">a\n\n>b\nACDEFGHIKLMNPQRSTVWY\n")
        status, _seen, dest = invoke("empty_sequence", new_fasta=bad)
        check(status["status"] == "REFUSED" and "empty sequence" in reasons(status), reasons(status))
        no_publication(dest)
        return {"reasons": status["reasons"]}

    def ctrl_a():
        bad = work / "ctrl.faa"
        bad.write_bytes(b">ab\x01cd\nACDEFGHIKLMNPQRSTVWY\n")
        status, _seen, dest = invoke("ctrl_a", new_fasta=bad)
        check(status["status"] == "REFUSED", reasons(status))
        check("printed id" in reasons(status), reasons(status))
        no_publication(dest)
        return {"reasons": status["reasons"]}

    def empty_header():
        bad = work / "empty_header.faa"
        bad.write_bytes(b">\nACDEFGHIKLMNPQRSTVWY\n")
        dest = work / "empty_header"
        try:
            ri_update.update(
                diamond=binary, old_fasta=old_fa, index=parent, new_fasta=bad, query=query,
                cache=cache, cache_meta=meta, work=dest, theta=C.THETA_NR,
            )
        except IndexError as exc:
            check(not (dest / "completion.json").exists(), "empty header published a marker")
            check(not (dest / "update_output.m8").exists(), "empty header published an m8")
            return {"exception": type(exc).__name__}
        raise CaseFailure("empty header did not raise IndexError")

    def metadata():
        missing = dict(meta)
        missing.pop("reference_sha256")
        status, seen, dest = invoke("meta_missing", cache_meta=missing)
        check(status["status"] == "REFUSED" and seen == [] and "reference_sha256" in reasons(status), reasons(status))
        no_publication(dest)
        wrong_n = dict(meta, reference_n=meta["reference_n"] + 1)
        status, seen, dest = invoke("meta_n", cache_meta=wrong_n)
        check(status["status"] == "REFUSED" and seen == [] and "reference_n" in reasons(status), reasons(status))
        no_publication(dest)
        wrong_type = dict(meta, reference_n=str(meta["reference_n"]))
        status, seen, dest = invoke("meta_type", cache_meta=wrong_type)
        check(status["status"] == "REFUSED" and seen == [] and "reference_n" in reasons(status), reasons(status))
        no_publication(dest)
        return {"three": True}

    def interrupted():
        dest = work / "interrupted"
        real = os.replace

        def boom(src, dst):
            if Path(dst).name == "completion.json":
                raise OSError("interrupted before marker")
            return real(src, dst)

        os.replace = boom
        try:
            status = ri_update.update(
                diamond=binary, old_fasta=old_fa, index=parent, new_fasta=new_fa, query=query,
                cache=cache, cache_meta=meta, work=dest, theta=C.THETA_NR,
            )
        finally:
            os.replace = real
        check(status["status"] == "INCOMPLETE", f"{status.get('status')} {reasons(status)}")
        check(status["status"] != "PUBLISHED", "interrupted run reported PUBLISHED")
        check((dest / "update_output.m8").is_file(), "interrupted run lost the m8 bytes")
        check(not (dest / "completion.json").exists(), "interrupted run published the marker")
        try:
            ri_update.load_completed(dest)
        except C.ContractError:
            pass
        else:
            raise CaseFailure("load_completed accepted an interrupted generation")
        return {"status": status["status"], "m8_bytes": (dest / "update_output.m8").stat().st_size}

    def deleted_marker(done: Path):
        dest = work / "deleted_marker"
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(done, dest)
        (dest / "completion.json").unlink()
        try:
            ri_update.load_completed(dest)
        except C.ContractError:
            pass
        else:
            raise CaseFailure("load_completed accepted a deleted marker")
        check((dest / "update_output.m8").is_file(), "deleting the marker deleted the m8")
        return {"m8_kept": True}

    def tripwire():
        info = R.selection(old, new, 16, 32)
        dplus = {new[i][0] for i in info["delta"] | info["n_rec"]}
        rows = [line for line in cache.read_text().splitlines() if line.strip()]
        subj_q, q_rows = {}, {}
        for line in rows:
            q, s = line.split("\t")[:2]
            subj_q.setdefault(s, set()).add(q)
            q_rows[q] = q_rows.get(q, 0) + 1
        newids = {rec[0] for rec in new}
        pick = next((line for line in rows if line.split("\t")[1] in newids and line.split("\t")[1] not in dplus
                     and len(subj_q[line.split("\t")[1]]) >= 2 and q_rows[line.split("\t")[0]] >= 2), None)
        check(pick is not None, "no stable cache row was eligible for the tripwire")
        cut = work / "cache_minus.m8"
        cut.write_text("".join(line + "\n" for line in rows if line != pick))
        local = dict(meta, cache_sha256=sha256(cut))
        status, _seen, dest = invoke("tripwire", cache=cut, cache_meta=local)
        check(status["status"] == "REFUSED" and "tripwire" in reasons(status), reasons(status))
        no_publication(dest)
        maintained = HU.update(
            diamond=binary, old_fasta=old_fa, new_fasta=new_fa, query=query, cache=cut,
            cache_meta=local, work=work / "tripwire_maintained", theta=C.THETA_NR,
        )
        check(maintained["status"] == "REFUSED" and "tripwire" in reasons(maintained), reasons(maintained))
        return {"removed": pick.split("\t")[:2]}

    out = [run_case(name, fn) for name, fn in (
        ("source_replacement", replaced_source),
        ("failed_load_no_parse", failed_load),
        ("duplicate_ids", duplicate_ids),
        ("duplicate_query", duplicate_query),
        ("empty_sequence", empty_sequence),
        ("diamond_id_ctrl_a", ctrl_a),
        ("empty_header", empty_header),
        ("malformed_metadata", metadata),
        ("interrupted_publication", interrupted),
    )]
    # The marker-deletion case needs the completed indexed directory from the differential.
    return out, deleted_marker, tripwire


def sigma_gate(index: Path, fasta: Path, n: int) -> dict:
    t0 = time.perf_counter()
    loaded = ri_format.load_index(
        index, live_sha256=sha256(fasta), live_suffix_gz=fasta.suffix == ".gz", reference_n=n,
    )
    recs = F.read_fasta_fast(fasta)
    oh = F.hashes(recs)
    olens = [len(rec[2]) for rec in recs]
    check(loaded.identities == oh and loaded.lengths == olens, "I(E0) arrays differ from the parsed release")
    for j in range(len(recs)):
        if R.sigma(loaded.identities, loaded.lengths, j, 16, 32) != R.sigma(oh, olens, j, 16, 32):
            raise CaseFailure(f"W1 sigma mismatch at {j}")
    elapsed = time.perf_counter() - t0
    n = len(recs)
    del recs, oh, olens
    return {"n": n, "sigma_check_s": elapsed}


def identities(binary: Path) -> dict:
    found = {
        "binary_sha256": sha256(binary),
        "md5": {path.name: md5(path) for path in (REL0, REL1, QUERY)},
        "frozen_sha256": {rel: sha256(ROOT / rel) for rel in FROZEN},
        "reference_m8_sha256": sha256(REF_M8),
    }
    check(found["binary_sha256"] == BINARY_SHA, "binary sha256")
    check(found["md5"] == {path.name: MD5[path.name] for path in (REL0, REL1, QUERY)}, f"input md5 {found['md5']}")
    check(found["frozen_sha256"] == FROZEN, "frozen file sha256")
    check(found["reference_m8_sha256"] == REF_M8_SHA, "frozen W1 m8 sha256")
    return found


def registration() -> dict:
    path = ROOT / "carc/ri/REGISTERED.json"
    check(path.is_file(), "REGISTERED.json is missing")
    recorded = json.loads(path.read_text())
    got = {rel: sha256(ROOT / rel) for rel in recorded["sha256"]}
    bad = [rel for rel, digest in recorded["sha256"].items() if got.get(rel) != digest]
    check(not bad, f"registration mismatch: {bad}")
    check(recorded.get("label") == "REGISTERED_QUALIFICATION", "registration label")
    for rel, digest in FROZEN.items():
        check(recorded["sha256"].get(rel) == digest, f"registration moved the frozen pin {rel}")
    return {"files": len(got), "implementation_commit": recorded.get("implementation_commit")}


def main() -> int:
    out = Path(sys.argv[1]).resolve()
    binary = Path(sys.argv[2]).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True)
    doc: dict = {
        "label": "UNREGISTERED",
        "job": os.environ.get("SLURM_JOB_ID"),
        "host": os.uname().nodename,
        "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    path = out / "qualify.json"

    def save() -> None:
        path.write_text(json.dumps(doc, indent=1, default=str))

    try:
        doc["registration"] = registration()
    except CaseFailure as exc:
        doc["label"] = "REGISTRATION_MISMATCH"
        doc["outcome"] = "REGISTRATION_MISMATCH"
        doc["error"] = str(exc)
        save()
        print(doc["error"], file=sys.stderr)
        return 2
    doc["label"] = "REGISTERED_QUALIFICATION"
    try:
        doc["identities"] = identities(binary)
    except CaseFailure as exc:
        doc["outcome"] = "IDENTITY_FAILURE"
        doc["error"] = str(exc)
        save()
        print(doc["error"], file=sys.stderr)
        return 2
    save()
    try:
        doc["pure"] = pure(out / "pure")
        doc["fixtures"] = fixtures(out / "fixtures")
        save()
        small = prepare_small(out / "small_src")
        prepared = stock_pair(binary, small["old_fa"], small["new_fa"], small["query"], out / "small_stock")
        doc["small_stock_s"] = prepared["stock_s"]
        save()
        try:
            doc["small"] = differential(
                binary, small["old_fa"], small["new_fa"], small["query"], prepared, out / "small_diff",
            )
        except CaseFailure as exc:
            doc["small_error"] = str(exc)
        guard_rows, deleted_marker, tripwire = refusals(
            binary, small["old_fa"], small["new_fa"], small["query"], prepared,
            small["old"], small["new"], out / "guards",
        )
        done = out / "small_diff" / "indexed"
        if (done / "completion.json").is_file():
            guard_rows.append(run_case("deleted_marker", lambda: deleted_marker(done)))
        else:
            guard_rows.append({
                "name": "deleted_marker", "passed": False, "detail": "no completed small generation",
            })
        guard_rows.append(run_case("tripwire", tripwire))
        doc["guards"] = guard_rows
        save()
    except CaseFailure as exc:
        doc["outcome"] = "FAIL"
        doc["error"] = str(exc)
        save()
        print(doc["error"], file=sys.stderr)
        return 1
    except Exception:
        doc["outcome"] = "FAIL"
        doc["error"] = traceback.format_exc()
        save()
        print(doc["error"], file=sys.stderr)
        return 1

    failed = [row["name"] for group in ("pure", "fixtures", "guards") for row in doc.get(group, []) if not row["passed"]]
    if failed or "small" not in doc:
        doc["outcome"] = "FAIL"
        doc["failed"] = failed
        doc["w1"] = {"skipped": True, "reason": "an earlier systematic case failed"}
        save()
        print("FAIL", failed, file=sys.stderr)
        return 1
    try:
        doc["w1"] = w1(binary, out / "w1")
    except (CaseFailure, Exception) as exc:  # noqa: BLE001 — the result file is the record
        doc["outcome"] = "FAIL"
        doc["w1_error"] = str(exc) if isinstance(exc, CaseFailure) else traceback.format_exc()
        save()
        print(doc["w1_error"], file=sys.stderr)
        return 1
    doc["outcome"] = "PASS"
    doc["remaining_bottleneck"] = bottleneck(doc["w1"]["stages_s"])
    save()
    print("PASS", doc["remaining_bottleneck"])
    return 0


def prepare_small(work: Path) -> dict:
    work.mkdir(parents=True)
    sp = F.read_fasta_fast(REL0)[:3000]
    rng = random.Random(20261116)
    new = [rec for i, rec in enumerate(sp) if i % 11 != 5]
    for j in rng.sample(range(len(new)), 20):
        ident, header, seq = new[j]
        p = rng.randrange(len(seq))
        new[j] = (ident, header, seq[:p] + ("W" if seq[p] != "W" else "Y") + seq[p + 1:])
    qr = F.read_fasta_fast(QUERY)[:60]
    tail = []
    for k, (ident, _header, seq) in enumerate(qr[:6]):
        for tag in ("a", "b"):
            sid = f"spacer_{k}_{tag}"
            tail.append((sid, sid, "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(60))))
            tail.append((f"ref_copy_{k}_{tag}", f"ref_copy_{k}_{tag} copy of {ident}", seq))
    tail.append(("spacer_end", "spacer_end", "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(60))))
    sp = sp + tail
    new = new + tail
    qr = qr + [(f"qcopy_{k}", f"qcopy_{k} copy of {ident}", seq) for k, (ident, _h, seq) in enumerate(qr[:3])]
    return {
        "old": sp,
        "new": new,
        "old_fa": F.write_fasta(sp, work / "E0.faa"),
        "new_fa": F.write_fasta(new, work / "E1.faa"),
        "query": F.write_fasta(qr, work / "Q.faa"),
    }


def w1(binary: Path, work: Path) -> dict:
    work.mkdir(parents=True)
    check(REL0.suffix == ".gz" and REL1.suffix == ".gz", "W1 releases are not .gz")
    t0 = time.perf_counter()
    built = ri_format.build_index(REL0, work / "I0.idx", work / "build0")
    t_index0 = time.perf_counter() - t0
    gate = sigma_gate(work / "I0.idx", REL0, built["n"])
    check(gate["n"] == built["n"] == 574627, f"E0 n {gate['n']}")
    prepared = stock_pair(binary, REL0, REL1, QUERY, work / "stock")
    diff = differential(
        binary, REL0, REL1, QUERY, prepared, work / "diff", index=work / "I0.idx", trace=False,
    )
    check(diff["delta"] == W1_DELTA, f"delta {diff['delta']}")
    check(diff["removed"] == W1_REMOVED, f"removed {diff['removed']}")
    check(diff["n_rec"] == W1_NREC, f"n_rec {diff['n_rec']}")
    check(diff["m8_sha256"] == REF_M8_SHA, f"m8 {diff['m8_sha256']}")
    check(diff["sigma_calls"] == 2 * (575748 - W1_DELTA), f"sigma_calls {diff['sigma_calls']}")
    check(diff["entry_hash_calls"] == 575748, f"entry_hash {diff['entry_hash_calls']}")
    return {
        "T_index0_s": t_index0,
        "sigma_check_s": gate["sigma_check_s"],
        "stock_s": prepared["stock_s"],
        "T_U_s": diff["indexed_total_s"],
        "stages_s": diff["stages_s"],
        "maintained_oracle_s": diff["maintained_s"],
        "next_index_rebuild_s": diff["rebuild_s"],
        "operations": {
            "sigma_calls": diff["sigma_calls"],
            "entry_hash_calls": diff["entry_hash_calls"],
            "parse_calls": diff["parse_calls"],
            "old_release_parsed": False,
        },
        "sets": {"delta": diff["delta"], "removed": diff["removed"], "n_rec": diff["n_rec"]},
        "m8_sha256": diff["m8_sha256"],
        "tripwire": diff["tripwire"],
    }


def bottleneck(stages: dict) -> dict:
    name = max(stages, key=stages.get)
    return {
        "stage": name,
        "seconds": stages[name],
        "stages_s": stages,
        "statement": "Largest indexed-update stage on this run. Not a speedup claim.",
    }


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
