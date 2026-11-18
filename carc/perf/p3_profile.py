#!/usr/bin/env python3
"""EXPLORATORY_INDEXED_PROFILE.

Observe the qualified indexed update. Do not change its results.
Timing repetitions do not wrap sigma or entry_hash. Those counts use a
call tracer on a separate pass. Nested times are not added into T_U.
"""
from __future__ import annotations

import hashlib
import json
import os
import statistics
import struct
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "engineering"), str(ROOT / "nrec"), str(ROOT / "halo")]

import contract as C  # noqa: E402
import fast_update as F  # noqa: E402
import gzip  # noqa: E402
import nrec  # noqa: E402
import ri_format  # noqa: E402
import ri_update  # noqa: E402
import update as U  # noqa: E402

LABEL = "EXPLORATORY_INDEXED_PROFILE"
T_STAR = 21.924 / 3
EPS_TOL = 0.050
SUB_TOL = 0.020
OVER_ABS = 0.500
OVER_REL = 0.05
N_DELTA, N_REMOVED, N_NREC = 10239, 9118, 16855
N_SIGMA, N_ENTRY = 1131018, 575748
N_OLD = 574627
M8_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
PINS = {
    "halo/ri_format.py": "cf9c2bf1729f591d3a6fcbb04790a75bc0c85ac9b009d3fb2c20f9b71772a167",
    "halo/ri_update.py": "0dcafa0040feab452d0f38bb3184caba3b437c161a793fd21b9266e5e1183db8",
    "halo/release_index.py": "96835d7a7155cfe32aac1d4a289dbb1726bbcdd9be777c5591c0190662c3ba25",
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
FASTAS = ("P_disc.faa", "P_q.faa", "P_rep.faa")
CATS = (
    "validation_load", "scan", "selection", "prepare",
    "b_d", "s_d", "b_r", "s_r",
    "filter_output", "next_index", "commit",
)
STAGE_OF = {
    "load": "validation_load", "query": "validation_load", "scan": "scan",
    "selection": "selection", "select": "prepare", "halo": "prepare",
    "write": "prepare", "filter": "filter_output",
}
GAP = {
    ("load", "scan"): "validation_load",
    ("scan", "query"): "validation_load",
    ("query", "selection"): "validation_load",
    ("selection", "select"): "selection",
    ("write", "build"): "prepare",
    ("search", "filter"): "filter_output",
    ("filter", "select"): "prepare",
    ("filter", "publish"): "filter_output",
}
DUP_SHA = {
    "update_output.provisional.m8",
    "release_index.provisional",
    "completion.provisional",
    "update_output.m8",
    "release_index.idx",
}
TRACE = {
    nrec.sigma.__code__: "sigma",
    ri_format.entry_hash.__code__: "entry_hash",
    F.read_fasta_fast.__code__: "read_fasta_fast",
}


def file_sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin_now() -> dict:
    return {rel: file_sha(ROOT / rel) for rel in PINS}


def index_header(path: Path) -> dict:
    with Path(path).open("rb") as handle:
        magic = handle.read(8)
        (nlen,) = struct.unpack("<I", handle.read(4))
        header = json.loads(handle.read(nlen))
    if magic != b"HRIDX001" or type(header) is not dict:
        raise RuntimeError(f"not a release index: {path}")
    return header


def diamond_internal(log: str):
    found = None
    for line in log.splitlines():
        text = line.strip()
        if text.startswith("Total time = ") and text.endswith("s"):
            try:
                found = float(text[len("Total time = "):-1])
            except ValueError:
                continue
    return found


def role_of(argv) -> str:
    command = str(argv[0])
    blob = " ".join(str(part) for part in argv)
    if command == "makedb" and "P_disc" in blob:
        return "b_d"
    if command == "blastp" and "P_disc" in blob:
        return "s_d"
    if command == "makedb" and "P_rep" in blob:
        return "b_r"
    if command == "blastp" and "P_rep" in blob:
        return "s_r"
    return "other"


def gap_category(prev: str, nxt: str, builds: int) -> str | None:
    if prev == "build" and nxt == "search":
        if builds == 1:
            return "b_d"
        if builds == 2:
            return "b_r"
        return None
    named = GAP.get((prev, nxt))
    if named:
        return named
    left, right = STAGE_OF.get(prev), STAGE_OF.get(nxt)
    if left is not None and left == right:
        return left
    return None


def split_publish(start: float, end: float, events: list) -> dict | None:
    encodes = [ev for ev in events if ev["kind"] == "encode" and start <= ev["t0"] <= end]
    loads = [ev for ev in events if ev["kind"] == "load_index" and start <= ev["t0"] <= end]
    renames = [
        ev for ev in events
        if ev["kind"] == "replace" and ev["name"] == "update_output.m8" and start <= ev["t0"] <= end
    ]
    if len(encodes) != 1 or len(loads) != 1 or len(renames) != 1:
        return None
    encode_at = encodes[0]["t0"]
    loaded = loads[0]["t1"]
    rename_at = renames[0]["t0"]
    if not (start <= encode_at <= loaded <= rename_at <= end):
        return None
    return {
        "m8": encode_at - start,
        "next_index": loaded - encode_at,
        "after_load": rename_at - loaded,
        "commit": end - rename_at,
    }


def partition(intervals: list, events: list, total: float) -> dict:
    cats = {name: 0.0 for name in CATS}
    unassigned = 0.0
    publish = None
    if not intervals:
        return {
            "categories_s": cats, "unassigned_s": total, "publish": None,
            "builds": 0, "searches": 0, "covered_window_s": 0.0,
        }
    builds = searches = 0
    for index, (name, start, end) in enumerate(intervals):
        duration = end - start
        if name == "publish":
            publish = split_publish(start, end, events)
            if publish is None:
                unassigned += duration
            else:
                cats["filter_output"] += publish["m8"]
                cats["next_index"] += publish["next_index"] + publish["after_load"]
                cats["commit"] += publish["commit"]
        else:
            if name == "build":
                key = "b_d" if builds == 0 else "b_r" if builds == 1 else None
                builds += 1
            elif name == "search":
                key = "s_d" if searches == 0 else "s_r" if searches == 1 else None
                searches += 1
            else:
                key = STAGE_OF.get(name)
            if key is None:
                unassigned += duration
            else:
                cats[key] += duration
        if index + 1 < len(intervals):
            gap = intervals[index + 1][1] - end
            key = gap_category(name, intervals[index + 1][0], builds)
            if key is None:
                unassigned += gap
            else:
                cats[key] += gap
    return {
        "categories_s": cats,
        "unassigned_s": unassigned,
        "publish": publish,
        "builds": builds,
        "searches": searches,
        "covered_window_s": intervals[-1][2] - intervals[0][1],
    }


def digest_rows(rows) -> str:
    blob = "\n".join(f"{q}\t{s}" for q, s in rows).encode()
    return hashlib.sha256(blob).hexdigest()


def digest_ids(values) -> str:
    return hashlib.sha256(",".join(map(str, values)).encode()).hexdigest()


class Observe:
    """Patches live only for one update() call. restore() runs in finally."""

    def __init__(self, mode: str):
        self.mode = mode
        self.intervals: list = []
        self.diamonds: list = []
        self.events: list = []
        self.reads: list = []
        self.file_shas: list = []
        self.buf_sha_n = 0
        self.buf_sha_bytes = 0
        self.buf_sha_s = 0.0
        self.buf_events: list = []
        self.counts: Counter = Counter()
        self.trace_s: Counter = Counter()
        self._saved: list = []
        self._in_file_sha = 0
        self._inside = None
        self._old_profile = None

    def install(self) -> None:
        if self.mode == "bare":
            return
        if self.mode in ("minimal", "detailed"):
            self._stages()
            self._diamond()
            self._publish_markers()
        if self.mode in ("count", "detailed"):
            self._io()
            self._trace()
        if self.mode == "count":
            self._publish_markers()

    def restore(self) -> None:
        sys.setprofile(self._old_profile)
        for obj, name, old in reversed(self._saved):
            setattr(obj, name, old)
        self._saved.clear()

    def _bind(self, obj, name, fn) -> None:
        self._saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, fn)

    def _stages(self) -> None:
        obs = self

        def call(self, stage):
            holder = self

            class _C:
                def __enter__(s):
                    s.t0 = time.perf_counter()

                def __exit__(s, *args):
                    t1 = time.perf_counter()
                    holder.t[stage] += t1 - s.t0
                    obs.intervals.append((stage, s.t0, t1))

            return _C()

        self._bind(F.Stages, "__call__", call)

    def _diamond(self) -> None:
        obs = self
        orig = U.run_diamond

        def run(binary, argv, log_path=None):
            t0 = time.perf_counter()
            log = orig(binary, argv, log_path)
            t1 = time.perf_counter()
            obs.diamonds.append({
                "role": role_of(argv),
                "command": str(argv[0]),
                "subprocess_s": t1 - t0,
                "log": log,
            })
            return log

        self._bind(U, "run_diamond", run)

    def _publish_markers(self) -> None:
        obs = self
        encode, load, replace, completed = (
            ri_format.encode_index, ri_format.load_index, os.replace, ri_update.load_completed,
        )

        def enc(*args, **kwargs):
            t0 = time.perf_counter()
            try:
                return encode(*args, **kwargs)
            finally:
                obs.events.append({"kind": "encode", "t0": t0, "t1": time.perf_counter(), "name": "index"})
                obs.counts["encode_index"] += 1

        def loaded(path, **kwargs):
            t0 = time.perf_counter()
            try:
                return load(path, **kwargs)
            finally:
                obs.events.append({
                    "kind": "load_index", "t0": t0, "t1": time.perf_counter(), "name": Path(path).name,
                })
                obs.counts["load_index"] += 1

        def renamed(src, dst):
            t0 = time.perf_counter()
            try:
                return replace(src, dst)
            finally:
                obs.events.append({
                    "kind": "replace", "t0": t0, "t1": time.perf_counter(), "name": Path(dst).name,
                })
                obs.counts["replace"] += 1

        def marker(work):
            t0 = time.perf_counter()
            try:
                return completed(work)
            finally:
                obs.events.append({"kind": "load_completed", "t0": t0, "t1": time.perf_counter(), "name": "completion"})
                obs.counts["load_completed"] += 1

        fsync = ri_update._fsync_write

        def synced(path, data):
            t0 = time.perf_counter()
            try:
                return fsync(path, data)
            finally:
                obs.events.append({
                    "kind": "fsync", "t0": t0, "t1": time.perf_counter(), "name": Path(path).name,
                })
                obs.counts["fsync"] += 1

        self._bind(ri_format, "encode_index", enc)
        self._bind(ri_format, "load_index", loaded)
        self._bind(os, "replace", renamed)
        self._bind(ri_update, "load_completed", marker)
        if self.mode in ("count", "detailed"):
            self._bind(ri_update, "_fsync_write", synced)

    def _io(self) -> None:
        obs = self
        read, text, sha_file, sha_buf, decompress = (
            Path.read_bytes, Path.read_text, U.sha256, hashlib.sha256, gzip.decompress,
        )
        timed = obs.mode == "detailed"

        def reads(self):
            t0 = time.perf_counter() if timed else None
            data = read(self)
            t1 = time.perf_counter() if t0 is not None else None
            obs.reads.append({
                "name": Path(self).name, "bytes": len(data), "via": "read_bytes",
                "s": None if t0 is None else t1 - t0, "t0": t0, "t1": t1,
            })
            return data

        def texts(self, *args, **kwargs):
            data = text(self, *args, **kwargs)
            obs.reads.append({
                "name": Path(self).name, "bytes": Path(self).stat().st_size, "via": "read_text", "s": None,
            })
            return data

        def files(path):
            t0 = time.perf_counter() if timed else None
            obs._in_file_sha += 1
            try:
                return sha_file(path)
            finally:
                obs._in_file_sha -= 1
                obs.file_shas.append({
                    "name": Path(path).name, "s": None if t0 is None else time.perf_counter() - t0,
                })

        def bufs(data=b"", *, usedforsecurity=True):
            if obs._in_file_sha or obs._inside == "entry_hash":
                return sha_buf(data, usedforsecurity=usedforsecurity)
            t0 = time.perf_counter() if timed else None
            try:
                return sha_buf(data, usedforsecurity=usedforsecurity)
            finally:
                t1 = time.perf_counter() if t0 is not None else None
                obs.buf_sha_n += 1
                obs.buf_sha_bytes += len(data)
                if t0 is not None:
                    obs.buf_sha_s += t1 - t0
                    obs.buf_events.append({"t0": t0, "t1": t1, "bytes": len(data)})

        def gunzip(data):
            t0 = time.perf_counter() if timed else None
            try:
                return decompress(data)
            finally:
                obs.counts["gzip_decompress"] += 1
                if t0 is not None:
                    obs.trace_s["gzip_decompress"] += time.perf_counter() - t0

        self._bind(Path, "read_bytes", reads)
        self._bind(Path, "read_text", texts)
        self._bind(U, "sha256", files)
        self._bind(hashlib, "sha256", bufs)
        self._bind(gzip, "decompress", gunzip)

    def _trace(self) -> None:
        obs = self
        depth: dict[str, int] = {}
        started: dict[str, float] = {}
        self._old_profile = sys.getprofile()

        def profile(frame, event, arg):
            name = TRACE.get(frame.f_code)
            if name is None or event not in ("call", "return"):
                return
            if event == "call":
                depth[name] = depth.get(name, 0) + 1
                obs.counts[name] += 1
                if name == "entry_hash":
                    obs._inside = "entry_hash"
                if obs.mode == "detailed" and depth[name] == 1:
                    started[name] = time.perf_counter()
            elif depth.get(name, 0):
                depth[name] -= 1
                if name == "entry_hash" and depth[name] == 0:
                    obs._inside = None
                if obs.mode == "detailed" and depth[name] == 0:
                    obs.trace_s[name] += time.perf_counter() - started[name]

        sys.setprofile(profile)


def close_run(status: dict, obs: Observe, outer_s: float) -> dict:
    total = status.get("total_s")
    if obs.mode not in ("minimal", "detailed") or type(total) is not float:
        outside = None if type(total) is not float else outer_s - total
        return {
            "mode": obs.mode, "outer_s": outer_s, "T_complete_s": outer_s,
            "T_U_s": total, "outside_T_U_s": outside,
        }
    for row in obs.diamonds:
        row["diamond_reported_s"] = diamond_internal(row.pop("log", ""))
    part = partition(obs.intervals, obs.events, total)
    cats = part["categories_s"]
    category_sum = sum(cats.values())
    # Residual inside T_U. Not folded back into a category: adding it to the sum recovers T_U by subtraction.
    epsilon = total - category_sum
    by_role = {row["role"]: row for row in obs.diamonds}
    stages = status.get("stages_s") or {}
    sub_s = sub_b = None
    if {"s_d", "s_r"} <= by_role.keys():
        sub_s = by_role["s_d"]["subprocess_s"] + by_role["s_r"]["subprocess_s"]
    if {"b_d", "b_r"} <= by_role.keys():
        sub_b = by_role["b_d"]["subprocess_s"] + by_role["b_r"]["subprocess_s"]
    delta_s = None if sub_s is None else sub_s - stages.get("search", 0.0)
    delta_b = None if sub_b is None else sub_b - stages.get("build", 0.0)
    same_clock = {
        name: sum(end - start for stage, start, end in obs.intervals if stage == name)
        - status["stages_s"].get(name, 0.0)
        for name in status.get("stages_s", {})
    }
    ok = (
        abs(epsilon) <= EPS_TOL
        and delta_s is not None and abs(delta_s) <= SUB_TOL
        and delta_b is not None and abs(delta_b) <= SUB_TOL
        and part["publish"] is not None
        and part["builds"] == 2 and part["searches"] == 2
        and all(abs(v) < 1e-6 for v in same_clock.values())
        and len(obs.diamonds) == 4
        and all(row["role"] != "other" for row in obs.diamonds)
    )
    return {
        "mode": obs.mode,
        "outer_s": outer_s,
        "T_U_s": total,
        "T_complete_s": outer_s,
        "outside_T_U_s": outer_s - total,
        "categories_s": cats,
        "category_sum_s": category_sum,
        "epsilon_s": epsilon,
        "epsilon_note": "T_U minus the sum of directly timed spans. Adding epsilon back to that sum is an identity, not attribution.",
        "unassigned_s": part["unassigned_s"],
        "covered_window_s": part["covered_window_s"],
        "publish_split_s": part["publish"],
        "subprocess_s": {row["role"]: row["subprocess_s"] for row in obs.diamonds},
        "diamond_reported_s": {row["role"]: row["diamond_reported_s"] for row in obs.diamonds},
        "delta_s": delta_s,
        "delta_b": delta_b,
        "delta_basis": "subprocess sum minus stages_s, not minus the category that also holds the inter-stage gap",
        "category_minus_stage_s": {
            "build": cats["b_d"] + cats["b_r"] - stages.get("build", 0.0),
            "search": cats["s_d"] + cats["s_r"] - stages.get("search", 0.0),
        },
        "same_clock_stage_minus_bucket_s": same_clock,
        "closure_ok": ok,
        "stages_s": status["stages_s"],
        "scenarios": {
            "boundary": "T_complete is the outer wall of update(), including status.json. T* is scored on T_complete. P0 scored T* on the outer wall of halo.update, which also includes the status write. Indexed total_s stops before that write.",
            "current_T_U_s": total,
            "current_T_complete_s": outer_s,
            "selection_zero_unattainable_T_complete_s": outer_s - cats["selection"],
            "replay_required_if_rest_stays_T_complete_s": T_STAR - (outer_s - cats["s_r"]),
            "T_star_s": T_STAR,
            "note": "arithmetic on this repetition, not a predicted runtime",
        },
    }


def count_report(obs: Observe) -> dict:
    reads = Counter()
    read_bytes = Counter()
    via = Counter()
    for row in obs.reads:
        reads[row["name"]] += 1
        read_bytes[row["name"]] += row["bytes"]
        via[f"{row['via']}:{row['name']}"] += 1
    shas = Counter(row["name"] for row in obs.file_shas)
    return {
        "calls": dict(obs.counts),
        "full_reads": dict(reads),
        "bytes_read": dict(read_bytes),
        "reads_by_via": dict(via),
        "file_sha_calls": dict(shas),
        "buffer_sha_calls": obs.buf_sha_n,
        "buffer_sha_bytes": obs.buf_sha_bytes,
        "nested_s": {key: obs.trace_s[key] for key in obs.trace_s},
        "file_sha_s": [row for row in obs.file_shas if row["s"] is not None],
    }


def duplicate_s(obs: Observe) -> dict:
    names = {
        "update_output.provisional.m8": "reread_m8_provisional_s",
        "release_index.provisional": "reread_index_provisional_s",
        "completion.provisional": "reread_marker_provisional_s",
        "update_output.m8": "reread_completed_m8_s",
        "release_index.idx": "reread_completed_index_s",
    }
    parts = {key: 0.0 for key in names.values()}
    for row in obs.file_shas:
        key = names.get(row["name"])
        if key is not None and row["s"] is not None:
            parts[key] += row["s"]
    loads = [
        ev for ev in obs.events
        if ev["kind"] == "load_index" and ev["name"] == "release_index.provisional"
    ]
    inside = [
        buf for ev in loads for buf in obs.buf_events if ev["t0"] <= buf["t0"] <= ev["t1"]
    ]
    parts["buffer_hashes_during_provisional_load_s"] = sum(buf["t1"] - buf["t0"] for buf in inside)
    parts["reread_index_body_s"] = (
        max(inside, key=lambda buf: buf["bytes"])["t1"] - max(inside, key=lambda buf: buf["bytes"])["t0"]
        if inside else 0.0
    )
    parts["provisional_load_index_s"] = sum(ev["t1"] - ev["t0"] for ev in loads)
    subtracted = sum(parts[key] for key in names.values()) + parts["provisional_load_index_s"]
    return {
        "rereads_s": parts,
        "sum_s": subtracted,
        "body_hash_is_inside_provisional_load": True,
        "note": "diagnostic-pass durations; not a remeasurement of the minimal repetitions",
    }


def check_update(status: dict, work: Path, oracle: dict, ref: Path, problems: list) -> None:
    def bad(msg: str) -> None:
        problems.append(f"{work.name}: {msg}")

    if status.get("status") != "PUBLISHED":
        bad(f"status {status.get('status')} {status.get('reasons')}")
        return
    if status.get("tripwire") != 0:
        bad(f"tripwire {status.get('tripwire')}")
    if status.get("delta") != N_DELTA or set(status["delta_set"]) != set(oracle["delta"]):
        bad("delta set")
    if status.get("n_rec") != N_NREC or set(status["n_rec_set"]) != set(oracle["n_rec"]):
        bad("n_rec set")
    if status.get("removed") != N_REMOVED or status["removed_set"] != list(oracle["removed"]):
        bad("removed set")
    if status.get("sigma_calls") != N_SIGMA:
        bad(f"sigma_calls {status.get('sigma_calls')}")
    if status["operations"]["new_entry_hash"] != N_ENTRY or status["operations"]["query_entry_hash"] != 0:
        bad("entry hash counts")
    if file_sha(work / "update_output.m8") != M8_SHA:
        bad("m8 sha")
    if (work / "update_output.m8").read_bytes() != (ref / "update_output.m8").read_bytes():
        bad("m8 bytes")
    for name in FASTAS:
        if (work / name).read_bytes() != (ref / name).read_bytes():
            bad(f"{name} bytes")
    if (work / "release_index.idx").read_bytes() != (ref / "release_index.idx").read_bytes():
        bad("next index bytes")
    try:
        ri_update.load_completed(work)
    except C.ContractError as exc:
        bad(f"completion {exc}")


def check_counts(report: dict, problems: list, tag: str) -> None:
    calls = report["calls"]
    expect = {
        "sigma": N_SIGMA, "entry_hash": N_ENTRY, "read_fasta_fast": 2,
        "encode_index": 1, "load_index": 2, "load_completed": 1, "fsync": 3, "replace": 3,
        "gzip_decompress": 1,
    }
    for name, n in expect.items():
        if calls.get(name) != n:
            problems.append(f"{tag}: {name} calls {calls.get(name)} != {n}")
    needed = {
        "uniprot_sprot_2026_01.fasta.gz", "uniprot_sprot_2026_03.fasta.gz", "q1000.faa",
        "S0.m8", "diamond", "I0.idx",
    }
    if not needed <= set(report["full_reads"]):
        problems.append(f"{tag}: full reads missing {sorted(needed - set(report['full_reads']))}")
    text_needed = {"S0.m8", "P_disc.m8", "P_rep.m8", "completion.json"}
    seen_text = {key.split(":", 1)[1] for key in report["reads_by_via"] if key.startswith("read_text:")}
    if not text_needed <= seen_text:
        problems.append(f"{tag}: read_text missing {sorted(text_needed - seen_text)}")
    for name in DUP_SHA:
        if report["file_sha_calls"].get(name) != 1:
            problems.append(f"{tag}: file sha {name} x{report['file_sha_calls'].get(name)}")


def nested_by_stage(obs: Observe) -> dict:
    """Detailed-pass reads and buffer hashes, by the stage that was open. Not added to T_U."""
    out: dict = {}
    for name, start, end in obs.intervals:
        bucket = out.setdefault(name, {"read_bytes_s": 0.0, "read_bytes_n": 0, "buf_sha_s": 0.0, "buf_sha_bytes": 0})
        for row in obs.reads:
            if row.get("t0") is not None and start <= row["t0"] < end and row["via"] == "read_bytes":
                bucket["read_bytes_s"] += row["t1"] - row["t0"]
                bucket["read_bytes_n"] += 1
        for row in obs.buf_events:
            if start <= row["t0"] < end:
                bucket["buf_sha_s"] += row["t1"] - row["t0"]
                bucket["buf_sha_bytes"] += row["bytes"]
    return out


def meta_for(binary: Path, cache: Path, query: Path, log: Path, old_sha: str) -> dict:
    layout = C.check_log(log.read_text(errors="replace"), "stock")
    return {
        "binary_sha256": file_sha(binary),
        "theta": C.THETA_NR,
        "cache_sha256": file_sha(cache),
        "query_sha256": file_sha(query),
        "stock_layout": layout,
        "reference_sha256": old_sha,
        "reference_n": N_OLD,
    }


def one(mode: str, work: Path, common: dict, oracle: dict, ref: Path, problems: list, record: list) -> dict:
    work.mkdir(parents=True)
    obs = Observe(mode)
    obs.install()
    t0 = time.perf_counter()
    try:
        status = ri_update.update(work=work, **common)
    finally:
        outer = time.perf_counter() - t0
        obs.restore()
    check_update(status, work, oracle, ref, problems)
    closed = close_run(status, obs, outer)
    closed["candidate_sha256"] = digest_rows(status.get("candidates", []))
    closed["candidate_pairs"] = status.get("candidate_pairs")
    closed["delta_sha256"] = digest_ids(status.get("delta_set", []))
    closed["n_rec_sha256"] = digest_ids(status.get("n_rec_set", []))
    closed["removed_sha256"] = digest_ids(status.get("removed_set", []))
    if mode in ("count", "detailed"):
        closed["counts"] = count_report(obs)
        check_counts(closed["counts"], problems, work.name)
    if mode in ("minimal", "detailed"):
        roles = [row["role"] for row in obs.diamonds]
        if roles != ["b_d", "s_d", "b_r", "s_r"]:
            problems.append(f"{work.name}: diamond roles {roles}")
    if mode == "detailed":
        closed["duplicate_publication"] = duplicate_s(obs)
        closed["nested_by_stage"] = nested_by_stage(obs)
        closed["nested_not_in_T_U"] = True
    record.append(closed)
    if problems:
        raise RuntimeError("; ".join(problems))
    return closed


def share() -> str:
    try:
        import subprocess
        host = subprocess.run(["hostname", "-s"], check=False, capture_output=True, text=True)
        proc = subprocess.run(
            ["squeue", "-w", host.stdout.strip(), "-h", "-o", "%i %u %j %t %M"],
            check=False, capture_output=True, text=True,
        )
        return proc.stdout or proc.stderr
    except OSError as exc:
        return f"squeue failed: {exc}"


def main() -> None:
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    out.mkdir(parents=True)
    halo = Path(os.environ["HALO_ROOT"])
    qual = halo / "exploratory/ri-14322894/w1"
    old = halo / "inputs/uniprot_sprot_2026_01.fasta.gz"
    new = halo / "inputs/uniprot_sprot_2026_03.fasta.gz"
    query = halo / "transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
    index = qual / "I0.idx"
    cache = qual / "stock/S0.m8"
    log = qual / "stock/S0.log"
    ref = qual / "diff/indexed"
    payload = {
        "label": LABEL,
        "qualified_job": "14322894",
        "qualified_result": "carc/ri/results/qualify-14322894.json",
        "slurm_job": os.environ.get("SLURM_JOB_ID"),
        "shared_node": share(),
        "tolerances_s": {"epsilon": EPS_TOL, "subprocess_vs_stage": SUB_TOL, "overhead_abs": OVER_ABS, "overhead_rel": OVER_REL},
        "T_star_s": T_STAR,
        "historical_five_term_gap_s": 1.439243358560,
        "historical_note": "recorded buckets omitted from a five-term sum, plus the outside-stage gap; not a cause",
    }
    try:
        before = pin_now()
        if before != PINS:
            raise RuntimeError(f"source hash mismatch before: {before}")
        if file_sha(binary) != BIN_SHA:
            raise RuntimeError("diamond binary hash")
        header = index_header(index)
        old_sha = file_sha(old)
        if header.get("n") != N_OLD or header.get("source_sha256") != old_sha:
            raise RuntimeError("qualified index does not match the old release")
        for path in (cache, log, ref / "update_output.m8", ref / "release_index.idx", *(ref / name for name in FASTAS)):
            if not path.is_file():
                raise RuntimeError(f"missing qualified artifact {path}")
        meta = meta_for(binary, cache, query, log, old_sha)
        common = {
            "diamond": binary, "old_fasta": old, "index": index, "new_fasta": new,
            "query": query, "cache": cache, "cache_meta": meta, "theta": C.THETA_NR,
        }
        old_records = F.read_fasta_fast(old)
        new_records = F.read_fasta_fast(new)
        oracle = nrec.selection(old_records, new_records, 16, 32)
        del old_records, new_records
        if len(oracle["delta"]) != N_DELTA or len(oracle["n_rec"]) != N_NREC or len(oracle["removed"]) != N_REMOVED:
            raise RuntimeError("selection() cardinalities differ from the qualified run")
        problems: list = []
        done: list = []
        payload["completed_runs"] = done
        bare = one("bare", out / "bare", common, oracle, ref, problems, done)
        minimal = [one("minimal", out / f"min{k}", common, oracle, ref, problems, done) for k in (1, 2, 3)]
        counted = one("count", out / "count", common, oracle, ref, problems, done)
        detailed = one("detailed", out / "detailed", common, oracle, ref, problems, done)
        maintained = U.update(
            diamond=binary, old_fasta=old, new_fasta=new, query=query, cache=cache,
            cache_meta=meta, work=out / "maintained", theta=C.THETA_NR,
        )
        indexed = [bare, *minimal, counted, detailed]
        if any(row["candidate_sha256"] != bare["candidate_sha256"] for row in indexed):
            raise RuntimeError("candidate sets differ across indexed repetitions")
        if digest_rows(maintained.get("candidates", [])) != bare["candidate_sha256"]:
            raise RuntimeError("maintained candidates differ from the indexed update")
        for name in FASTAS:
            if (out / "maintained" / name).read_bytes() != (ref / name).read_bytes():
                raise RuntimeError(f"maintained {name} differs from the qualified file")
        if file_sha(out / "maintained" / "update_output.m8") != M8_SHA:
            raise RuntimeError("maintained m8 differs from the qualified m8")
        after = pin_now()
        if after != before:
            raise RuntimeError("source hash changed during the profile")
        totals = [row["T_U_s"] for row in minimal]
        completes = [row["T_complete_s"] for row in minimal]
        median = statistics.median(totals)
        median_complete = statistics.median(completes)
        overhead = median - bare["T_U_s"]
        detailed_shift = detailed["T_U_s"] - median
        dup = detailed["duplicate_publication"]["sum_s"]
        for row in minimal:
            row["scenarios"]["duplicate_publication_removed_s"] = dup
            row["scenarios"]["duplicate_publication_removed_on_T_complete_s"] = row["T_complete_s"] - dup
            row["scenarios"]["duplicate_source"] = "detailed pass; not a remeasurement and not a predicted runtime"
        payload.pop("completed_runs", None)
        payload.update({
            "driver_sha256": file_sha(Path(__file__)),
            "spec_sha256": file_sha(ROOT / "carc/perf/P3_SPEC.md"),
            "pins_before": before,
            "pins_after": after,
            "bare": bare,
            "minimal": minimal,
            "count": counted,
            "detailed_diagnostic": detailed,
            "minimal_T_U_s": totals,
            "minimal_T_complete_s": completes,
            "median_T_U_s": median,
            "median_T_complete_s": median_complete,
            "median_elapsed_s": median_complete,
            "median_is_middle_of_three_minimal": True,
            "component_medians_not_summed": True,
            "overhead_minimal_minus_bare_s": overhead,
            "overhead_material": abs(overhead) > OVER_ABS or abs(overhead) > OVER_REL * bare["T_U_s"],
            "detailed_minus_median_s": detailed_shift,
            "detailed_material": abs(detailed_shift) > OVER_ABS or abs(detailed_shift) > OVER_REL * median,
            "maintained_candidate_match": True,
            "all_minimal_closures_ok": all(row["closure_ok"] for row in minimal),
            "detailed_closure_ok": detailed.get("closure_ok"),
            "correct": True,
        })
    except Exception as exc:
        payload["correct"] = False
        payload["error"] = f"{type(exc).__name__}: {exc}"
        (out / "p3.json").write_text(json.dumps(payload, indent=1, sort_keys=True))
        raise
    (out / "p3.json").write_text(json.dumps(payload, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
