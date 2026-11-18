"""Indexed Halo update against a schema-2 release index.

The old schema-2 file is built outside this function. The wall of that build
is not part of this update. Inside the update the old FASTA is hashed and is
not parsed.

Stages
------
load
    The maintained cache, binary, and θ checks, then the live old-file hash and
    ``meta_v2.load_schema2``. A failed load does not parse the old FASTA.
scan
    One read of the new release. That buffer is hashed and passed to
    ``parse_captured`` and ``bind``. No snapshot of the new release is written.
query
    One read of the query. The cache query digest is that buffer's digest.
    The same buffer is written for the search. ``check_records(..., hashes=False)``
    only: the query is not entry-hashed.
selection
    ``ri_format.select_sets`` on the logical arrays. Full selection only.
    There is no frontier mode and no grouping.
select
    The maintained name sets and the cache/discovery candidate assembly.
halo, write, build, search, filter
    Discovery, replay, both filters, and the tripwire, in the same order as
    ``ri_update``. Discovery searches the query snapshot.
publish
    Provisional m8 and next schema-2 index, validation, both renames, then the
    completion marker. ``status`` is ``PUBLISHED`` only after ``load_completed``
    has hashed the durable m8 and the durable schema-2 index.

This module does not call ``read_fasta_fast`` and does not modify the
qualified ``ri_update`` path. θ is the list the caller passes.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import contract as C  # noqa: E402
import fast_update as F  # noqa: E402
import meta_v2  # noqa: E402
import ri_format  # noqa: E402
import update as U  # noqa: E402

B, A = 16, 32

_M8 = "update_output.m8"
_INDEX = "release_index.idx"
_MARKER = "completion.json"
_JSON = {"sort_keys": True, "separators": (",", ":"), "ensure_ascii": True}


def _fsync_write(path: Path, data: bytes) -> None:
    with path.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _discard(paths: list[Path]) -> None:
    for path in paths:
        try:
            path.unlink()
        except OSError:
            continue


def load_completed(work: Path) -> dict:
    """Open only work/completion.json. Verify kind release_index_completion, schema 2,
    and that update_output.m8 and release_index.idx exist and match the stored sha256.
    Else raise ContractError. Return the marker dict."""
    try:
        text = (Path(work) / _MARKER).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise C.ContractError(f"completion marker missing or unreadable: {exc}") from exc
    try:
        marker = json.loads(text)
    except json.JSONDecodeError as exc:
        raise C.ContractError(f"completion marker: {exc}") from exc
    if type(marker) is not dict:
        raise C.ContractError("completion marker is not an object")
    if marker.get("kind") != "release_index_completion":
        raise C.ContractError("completion marker kind")
    if type(marker.get("schema")) is not int or marker.get("schema") != 2:
        raise C.ContractError("completion marker schema")
    if marker.get("output") != _M8 or marker.get("next_index") != _INDEX:
        raise C.ContractError("completion marker does not name the durable artifacts")
    for name, key in ((_M8, "output_sha256"), (_INDEX, "next_index_sha256")):
        digest = marker.get(key)
        artifact = Path(work) / name
        if type(digest) is not str or not artifact.is_file():
            raise C.ContractError(f"completion marker artifact missing: {name}")
        try:
            observed = U.sha256(artifact)
        except OSError as exc:
            raise C.ContractError(f"completion marker artifact unreadable: {name}: {exc}") from exc
        if observed != digest:
            raise C.ContractError(f"completion marker checksum mismatch: {name}")
    return marker


def update(*, diamond: Path, old_fasta: Path, index: Path, new_fasta: Path, query: Path,
           cache: Path, cache_meta: dict, work: Path, theta: list = C.THETA) -> dict:
    """Publish update_output.m8 and a schema-2 release_index.idx only after completion.json is renamed.

    The live hash of old_fasta is sha256 of its bytes, inside the update timer.
    That read is not a parse. Selection is ``ri_format.select_sets`` only.
    ``theta`` is the list the caller passes.
    """
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    S = F.Stages()
    # publish ⇒ I ∧ A ∧ K ∧ (τ = 0) ∧ completed, and then the completion marker.
    P = {"I": False, "A": False, "K": False, "tau0": False, "completed": False}
    status: dict = {"status": "REFUSED", "reasons": [], "predicates": P}
    created: list[Path] = []
    durable = False
    t0 = time.perf_counter()
    try:
        snap = work / "snap"
        with S("load"):
            binary_sha = U.sha256(diamond)
            if theta not in C.CONFIGS.values():
                raise C.ContractError(f"unsupported configuration {theta}")
            if cache_meta.get("binary_sha256") != binary_sha or cache_meta.get("theta") != theta:
                raise C.ContractError("cache was not produced by this binary and θ")
            if cache_meta.get("cache_sha256") != U.sha256(cache):
                raise C.ContractError("cache or query file differs from the cache metadata")
            C.verify_facts(cache_meta.get("stock_layout"), "cache stock run")
            ref_sha = cache_meta.get("reference_sha256")
            ref_n = cache_meta.get("reference_n")
            if type(ref_sha) is not str or not ref_sha:
                raise C.ContractError("cache metadata missing reference_sha256")
            if type(ref_n) is not int:
                raise C.ContractError("cache metadata missing reference_n")
            live_sha = U.sha256(old_fasta)
            live_gz = old_fasta.suffix == ".gz"
            if live_sha != ref_sha:
                raise C.ContractError("old release digest differs from cache reference_sha256")
            old = meta_v2.load_schema2(
                index, live_sha256=live_sha, live_suffix_gz=live_gz, reference_n=ref_n,
            )
        with S("scan"):
            raw_new = Path(new_fasta).read_bytes()
            new_sha = hashlib.sha256(raw_new).hexdigest()
            new_gz = new_fasta.suffix == ".gz"
            new = meta_v2.parse_captured(raw_new, gzip_suffix=new_gz)
            new_ids, new_digests, new_lengths = meta_v2.bind(new, "new release")
        with S("query"):
            raw_q = Path(query).read_bytes()
            query_sha = hashlib.sha256(raw_q).hexdigest()
            snap.mkdir(parents=True, exist_ok=True)
            query_snap = snap / ("query" + query.suffix)
            query_snap.write_bytes(raw_q)
            qrecs = meta_v2.parse_captured(raw_q, gzip_suffix=query.suffix == ".gz")
            if cache_meta.get("query_sha256") != query_sha:
                raise C.ContractError("cache or query file differs from the cache metadata")
            C.check_records(qrecs, "queries", hashes=False)
        P["I"] = True
        with S("selection"):
            chosen = ri_format.select_sets(old, new_digests, new_lengths)
        with S("select"):
            sel = chosen["delta"] | chosen["n_rec"]
            sel_names = {new[i][0] for i in sel}
            pos = {e[0]: i for i, e in enumerate(new)}
            letters = sum(len(e[2]) for e in new)
            q_letters = sum(len(q[2]) for q in qrecs)
        with S("halo"):
            disc_idx = sorted(sel | F.halo(new, sel, B, A))
        layouts: dict = {}
        with S("write"):
            disc_fa = F.write_fasta([new[i] for i in disc_idx], work / "P_disc.faa")
        C.check_preconditions(sum(len(new[i][2]) for i in disc_idx), q_letters, "discovery")
        with S("build"):
            U.run_diamond(diamond, ["makedb", "--in", disc_fa, "--db", work / "P_disc", "--threads", "8"])
        with S("search"):
            log = U.run_diamond(
                diamond,
                ["blastp", "--db", work / "P_disc", "--query", query_snap, "--out", work / "P_disc.m8",
                 "--tmpdir", work, *theta, "--dbsize", letters],
                work / "P_disc.log",
            )
        layouts["discovery"] = C.check_log(log, "discovery")
        with S("filter"):
            discovered = [r for r in (work / "P_disc.m8").read_text().splitlines()
                          if r.strip() and r.split("\t")[1] in sel_names]
        with S("select"):
            delta_names = {new[i][0] for i in chosen["delta"]}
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
            used = {pos[s] for ss in cand.values() for s in ss}
            used_names = {new[i][0] for i in used}
            qnames = [r[0] for r in qrecs]
            keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
        with S("halo"):
            qh = F.halo(qrecs, keep_q, B, A)
            rep_idx = sorted(used | F.halo(new, used, B, A))
        with S("write"):
            rq_idx = sorted(keep_q | qh)
            rq = F.write_fasta([qrecs[i] for i in rq_idx], work / "P_q.faa")
            rep_fa = F.write_fasta([new[i] for i in rep_idx], work / "P_rep.faa")
        if rep_idx:
            C.check_preconditions(
                sum(len(new[i][2]) for i in rep_idx), sum(len(qrecs[i][2]) for i in rq_idx), "replay",
            )
            with S("build"):
                U.run_diamond(diamond, ["makedb", "--in", rep_fa, "--db", work / "P_rep", "--threads", "8"])
            with S("search"):
                log = U.run_diamond(
                    diamond,
                    ["blastp", "--db", work / "P_rep", "--query", rq, "--out", work / "P_rep.m8",
                     "--tmpdir", work, *theta, "--dbsize", letters],
                    work / "P_rep.log",
                )
            layouts["replay"] = C.check_log(log, "replay")
            raw_rows = [r for r in (work / "P_rep.m8").read_text().splitlines() if r.strip()]
        else:
            raw_rows = []
        # Every search of this update passed check_log (A: algorithm; K: blocks) and its preconditions.
        P["A"] = P["K"] = True
        with S("filter"):
            cq = {qnames[i] for i in keep_q}
            rows = [r for r in raw_rows if r.split("\t")[0] in cq and r.split("\t")[1] in used_names]
            trip = sum(1 for r in rows if r.split("\t")[1] not in cand[r.split("\t")[0]])
            dropped_halo_rows = len(raw_rows) - len(rows)
        with S("publish"):
            payload = "".join(r + "\n" for r in rows).encode("utf-8")
            m8_sha = hashlib.sha256(payload).hexdigest()
            prov_m8 = work / "update_output.provisional.m8"
            _fsync_write(prov_m8, payload)
            created.append(prov_m8)
            if U.sha256(prov_m8) != m8_sha:
                raise C.ContractError("provisional m8 sha256 mismatch")
            blob = meta_v2.encode_schema2(new_sha, new_gz, new_ids, new_digests, new_lengths)
            idx_sha = hashlib.sha256(blob).hexdigest()
            prov_idx = work / "release_index.provisional"
            _fsync_write(prov_idx, blob)
            created.append(prov_idx)
            if U.sha256(prov_idx) != idx_sha:
                raise C.ContractError("provisional index sha256 mismatch")
            checked = meta_v2.load_schema2(
                prov_idx, live_sha256=new_sha, live_suffix_gz=new_gz, reference_n=len(new_ids),
            )
            if checked.identities != new_digests or checked.lengths != new_lengths or checked.ids != new_ids:
                raise C.ContractError("provisional index body does not match the scan")
            if trip:
                raise C.ContractError(f"tripwire {trip}")
            P["tau0"] = True
            P["completed"] = True
            if not all(P.values()):
                raise C.ContractError(f"publication predicates not all true: {P}")
            os.replace(prov_m8, work / _M8)
            durable = True
            os.replace(prov_idx, work / _INDEX)
            marker = {
                "kind": "release_index_completion",
                "schema": 2,
                "output": _M8,
                "output_sha256": m8_sha,
                "next_index": _INDEX,
                "next_index_sha256": idx_sha,
            }
            marker_bytes = json.dumps(marker, **_JSON).encode("ascii")
            marker_sha = hashlib.sha256(marker_bytes).hexdigest()
            prov_marker = work / "completion.provisional"
            _fsync_write(prov_marker, marker_bytes)
            created.append(prov_marker)
            if U.sha256(prov_marker) != marker_sha:
                raise C.ContractError("completion provisional sha256 mismatch")
            os.replace(prov_marker, work / _MARKER)
            load_completed(work)
        status = {
            "status": "PUBLISHED",
            "reasons": [],
            "predicates": P,
            "index_schema": 2,
            "theta": theta,
            "output": _M8,
            "output_sha256": m8_sha,
            "next_index": _INDEX,
            "next_index_sha256": idx_sha,
            "marker_sha256": marker_sha,
            "tripwire": trip,
            "dropped_halo_or_nonA_rows": dropped_halo_rows,
            "layouts": layouts,
            "delta": len(chosen["delta"]),
            "n_rec": len(chosen["n_rec"]),
            "removed": len(chosen["removed"]),
            "delta_set": sorted(chosen["delta"]),
            "n_rec_set": sorted(chosen["n_rec"]),
            "removed_set": list(chosen["removed"]),
            "sigma_calls": chosen["sigma_calls"],
            "operations": {
                "sigma_calls": chosen["sigma_calls"],
                "new_entry_hash": len(new_digests),
                "query_entry_hash": 0,
                "old_release_parsed": False,
            },
            "candidate_pairs": sum(len(v) for v in cand.values()),
            "candidates": sorted([q, s] for q, ss in cand.items() for s in ss),
            "sizes": {
                "disc_entries": len(disc_idx),
                "rep_entries": len(rep_idx),
                "U": len(used),
                "queries_with_candidates": len(keep_q),
                "query_halo": len(qh),
            },
        }
    except (C.ContractError, RuntimeError, OSError, ValueError) as exc:
        status["reasons"].append(f"{type(exc).__name__}: {exc}")
        if durable:
            status["status"] = "INCOMPLETE"
            status["refusal_kind"] = "INCOMPLETE" if isinstance(exc, C.ContractError) else "EXECUTION_FAILURE"
        else:
            status["status"] = "REFUSED"
            status["refusal_kind"] = "CONTRACT_REFUSAL" if isinstance(exc, C.ContractError) else "EXECUTION_FAILURE"
        _discard(created)
    status["stages_s"] = dict(S.t)
    status["total_s"] = time.perf_counter() - t0
    bulk = {"candidates", "delta_set", "n_rec_set", "removed_set"}
    try:
        (work / "status.json").write_text(json.dumps({k: v for k, v in status.items() if k not in bulk}, indent=1))
    except OSError as exc:
        status["status_json_error"] = f"{type(exc).__name__}: {exc}"
    return status
