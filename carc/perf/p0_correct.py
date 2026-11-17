#!/usr/bin/env python3
"""EXPLORATORY_PROFILE correction. Not evidence.

Reuses pass T and pass D from job 14320249. Reruns one counting update with
contract.entry_hash instrumented, recomputes the frontier, and samples child
memory only after /proc/<pid>/exe matches the production binary.

Does not edit halo, nrec, engineering, or the registered benchmark.
"""
from __future__ import annotations

import gc
import hashlib
import json
import os
import resource
import statistics
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(ROOT / "halo"))
import contract as C  # noqa: E402
import update as U  # noqa: E402

F = U.F
R = U.R
LABEL = "EXPLORATORY_PROFILE"
FROZEN = ("halo/contract.py", "halo/update.py", "nrec/nrec.py", "engineering/fast_update.py")
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
MD5 = {
    "E0": "5245b19456d9a063b13c46602269bc5f",
    "E1": "bc9d398533e6df582b563c6c03093bd0",
    "Q": "73885735a402007a416ddcc7ef8b694a",
}
COUNTS = {"n0": 574_627, "n1": 575_748, "m": 1000}
SEL = {"delta": 10_239, "removed": 9_118, "n_raw": 6_046, "n_rec": 16_855, "delta_plus": 27_094}
T_F = 21.924
T_STAR = 7.308
M_PRIME = 1.5
B_RADIUS, A_RADIUS = 16, 32
SAMPLE_S = 0.010
M_KEYS = ("parse", "identity_checks", "diff", "select", "halo", "write")
ROLES = ("build_d", "search_d", "build_r", "search_r")
REF_REL = Path("experiments/bench-14309142/W1_dev/pair_0/F/out.m8")
LONG_CONTROL_RECORDS = 50_000
MIN_CONTROL_SAMPLES = 10


class Stop(Exception):
    def __init__(self, kind: str, detail: str):
        super().__init__(f"{kind}: {detail}")
        self.kind = kind
        self.detail = detail


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def protocol_hashes() -> dict[str, str]:
    found: dict[str, str] = {}
    for line in (ROOT / "carc/bench/PROTOCOL.md").read_text().splitlines():
        parts = [p.strip().strip("`") for p in line.split("|")]
        if len(parts) >= 3 and parts[1] in FROZEN and len(parts[2]) == 64:
            found[parts[1]] = parts[2]
    if set(found) != set(FROZEN):
        raise Stop("HASH", f"PROTOCOL.md hash table parsed as {sorted(found)}")
    return found


def frozen_record(expected: dict[str, str]) -> dict:
    out = {}
    for name in FROZEN:
        digest = sha256_file(ROOT / name)
        out[name] = {"sha256": digest, "protocol": expected[name], "equal": digest == expected[name]}
    return out


def proc_status(pid: int | str) -> tuple[int | None, int | None] | None:
    try:
        text = Path(f"/proc/{pid}/status").read_text()
    except (FileNotFoundError, ProcessLookupError, OSError):
        return None
    hwm = rss = None
    for line in text.splitlines():
        if line.startswith("VmHWM:"):
            hwm = int(line.split()[1])
        elif line.startswith("VmRSS:"):
            rss = int(line.split()[1])
    return hwm, rss


def exe_of(pid: int) -> str | None:
    """Path the kernel has loaded. None if the process is already gone."""
    try:
        raw = os.readlink(f"/proc/{pid}/exe")
    except (FileNotFoundError, ProcessLookupError, OSError):
        return None
    raw = raw.removesuffix(" (deleted)")
    try:
        return os.path.realpath(raw)
    except OSError:
        return raw


def sample_after_exec(pid: int, stop: threading.Event, box: dict, expect_exe: str) -> None:
    """Keep VmRSS and VmHWM only after /proc/<pid>/exe matches the production binary.

    Samples at confirmation and then every 10 ms. A peak between samples can be missed.
    Exit before the exe match leaves VmHWM and VmRSS unset.
    """
    box.update({
        "identity_confirmed": False, "exe": None, "ended_before_identity": False,
        "post_identity_samples": 0, "VmHWM_kB": None, "VmRSS_max_kB": None,
        "joint_parent_plus_child_rss_max_kB": None,
    })
    expect = os.path.realpath(expect_exe)
    deadline = time.perf_counter() + 30.0
    while not stop.is_set() and time.perf_counter() < deadline:
        exe = exe_of(pid)
        if exe is None:
            box["ended_before_identity"] = True
            return
        box["exe"] = exe
        if exe == expect:
            box["identity_confirmed"] = True
            break
        stop.wait(0.001)
    if not box["identity_confirmed"]:
        return
    hwm: int | None = None
    rss_max: int | None = None
    joint_max: int | None = None
    while True:
        st = proc_status(pid)
        if st is None:
            break
        hwm_i, rss_i = st
        if hwm_i is not None:
            hwm = hwm_i
        if rss_i is not None:
            rss_max = rss_i if rss_max is None else max(rss_max, rss_i)
            parent = proc_status("self")
            if parent is not None and parent[1] is not None:
                joint = parent[1] + rss_i
                joint_max = joint if joint_max is None else max(joint_max, joint)
        box["post_identity_samples"] += 1
        if stop.is_set():
            break
        stop.wait(SAMPLE_S)
    box["VmHWM_kB"] = hwm
    box["VmRSS_max_kB"] = rss_max
    box["joint_parent_plus_child_rss_max_kB"] = joint_max


def run_child(binary: Path, argv: list, log_path: Path | None, sample: bool, pre_identity: bool = False) -> dict:
    cmd = [str(binary), *map(str, argv)]
    parent = proc_status("self")
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    pre = None
    if pre_identity:
        pre = proc_status(proc.pid)
    box: dict = {}
    stop = threading.Event()
    thread = None
    if sample:
        thread = threading.Thread(
            target=sample_after_exec, args=(proc.pid, stop, box, str(binary)), name="vm-sample", daemon=True)
        thread.start()
    err = proc.stderr.read() if proc.stderr is not None else b""
    stop.set()
    if thread is not None:
        thread.join()
    _pid, status, ru = os.wait4(proc.pid, 0)
    wall = time.perf_counter() - t0
    if log_path is not None:
        log_path.write_bytes(err)
    rc = os.waitstatus_to_exitcode(status)
    if rc != 0:
        raise RuntimeError(f"diamond failed ({rc}): {err.decode()[-400:]}")
    return {
        "wall_s": wall, "stderr": err.decode(), "ru_maxrss_kb": ru.ru_maxrss,
        "parent_vmrss_at_spawn_kB": None if parent is None else parent[1],
        "pre_identity_status": None if pre is None else {"VmHWM_kB": pre[0], "VmRSS_kB": pre[1]},
        "sample": box,
    }


def diamond_totals(log_path: Path) -> list[float]:
    if not log_path.exists():
        return []
    vals = []
    for line in log_path.read_text(errors="replace").splitlines():
        s = line.strip()
        if s.startswith("Total time = ") and s.endswith("s"):
            vals.append(float(s[len("Total time = "):-1]))
    return vals


def role_of(argv0: str, prior: list[dict]) -> str:
    n_make = sum(r["argv0"] == "makedb" for r in prior)
    n_blast = sum(r["argv0"] == "blastp" for r in prior)
    if argv0 == "makedb" and n_make == 0:
        return "build_d"
    if argv0 == "blastp" and n_blast == 0:
        return "search_d"
    if argv0 == "makedb" and n_make == 1:
        return "build_r"
    if argv0 == "blastp" and n_blast == 1:
        return "search_r"
    return f"unexpected:{argv0}"


class Bindings:
    def __init__(self):
        self._saved: list[tuple[object, str, object]] = []

    def set(self, obj: object, name: str, fn: object) -> None:
        self._saved.append((obj, name, getattr(obj, name)))
        setattr(obj, name, fn)

    def restore(self) -> None:
        while self._saved:
            obj, name, old = self._saved.pop()
            setattr(obj, name, old)


def require_published(st: dict, ref_sha: str, where: str) -> str:
    if st.get("status") != "PUBLISHED":
        raise Stop("CORRECTNESS", f"{where}: status {st.get('status')} {st.get('reasons')}")
    if st.get("tripwire") != 0:
        raise Stop("CORRECTNESS", f"{where}: tripwire {st.get('tripwire')}")
    if not all((st.get("predicates") or {}).values()):
        raise Stop("CORRECTNESS", f"{where}: predicates {st.get('predicates')}")
    digest = sha256_file(Path(st["output"]))
    if digest != ref_sha:
        raise Stop("CORRECTNESS", f"{where}: output sha256 {digest} != reference {ref_sha}")
    if st.get("delta") != SEL["delta"] or st.get("n_rec") != SEL["n_rec"]:
        raise Stop("CORRECTNESS", f"{where}: delta {st.get('delta')} n_rec {st.get('n_rec')}")
    if st.get("n_raw") != SEL["n_raw"] or st.get("delta", 0) + st.get("n_rec", 0) != SEL["delta_plus"]:
        raise Stop("CORRECTNESS", f"{where}: n_raw {st.get('n_raw')} delta+ {st.get('delta')}+{st.get('n_rec')}")
    if st.get("_calls") is not None and [c["role"] for c in st["_calls"]] != list(ROLES):
        raise Stop("HARNESS", f"{where}: diamond roles {[c['role'] for c in st['_calls']]}")
    return digest


def frontier(old, new, n_rec: set[int], delta_sel: set[int]) -> dict:
    oh, nh = F.hashes(old), F.hashes(new)
    old_pos = {h: j for j, h in enumerate(oh)}
    new_hashes = set(nh)
    p: list[int | None] = []
    delta: set[int] = set()
    for i, h in enumerate(nh):
        j = old_pos.get(h)
        if j is None:
            p.append(None)
            delta.add(i)
        else:
            p.append(j)
    removed = [j for j, h in enumerate(oh) if h not in new_hashes]
    seqs = [e[2] for e in new]
    starts: list[int] = []
    off = 0
    for seq in seqs:
        starts.append(off)
        off += len(seq) + 1
    ends = [s + len(seq) for s, seq in zip(starts, seqs)]
    runs: list[tuple[int, int]] = []
    i = 0
    n = len(p)
    while i < n:
        if p[i] is None:
            i += 1
            continue
        j = i + 1
        while j < n and p[j] is not None and p[j] == p[j - 1] + 1:
            j += 1
        runs.append((i, j - 1))
        i = j
    interior: set[int] = set()
    for i0, i1 in runs:
        a, b = starts[i0], ends[i1]
        for k in range(i0, i1 + 1):
            if starts[k] - B_RADIUS >= a and ends[k] + A_RADIUS <= b:
                interior.add(k)
    retained = {k for k, pk in enumerate(p) if pk is not None}
    front = retained - interior
    missing = sorted(n_rec - front)
    example = None
    if missing:
        k = missing[0]
        example = {"index": k, "id": new[k][0], "old_position": p[k], "violations": len(missing)}
    return {
        "F": len(front), "runs": len(runs), "n_retained": len(retained), "n_interior": len(interior),
        "F_over_retained": (len(front) / len(retained)) if retained else None,
        "identity_F_plus_interior_equals_retained": len(front) + len(interior) == len(retained),
        "delta": len(delta), "removed": len(removed),
        "delta_equals_selection": delta == delta_sel,
        "removed_equals_expected": len(removed) == SEL["removed"],
        "inclusion_N_rec_subset_F": not missing and delta == delta_sel,
        "counterexample": example,
    }


def budget_from_archive(archive: dict) -> dict:
    """Per-repetition arithmetic on job 14320249 pass T. Summary is the median of those values."""
    rows = []
    for r in archive["passT"]:
        meta = r["T_U_s"] - r["M_s"] + M_PRIME
        floor = M_PRIME + r["b_d_s"] + r["b_r_s"] + r["s_d_s"] + r["phi_s"] + r["epsilon_s"]
        star = T_STAR - floor
        rows.append({
            "rep": r["rep"],
            "source_job": archive.get("job"),
            "T_U_s": r["T_U_s"], "M_s": r["M_s"], "b_d_s": r["b_d_s"], "b_r_s": r["b_r_s"],
            "s_d_s": r["s_d_s"], "s_r_s": r["s_r_s"], "phi_s": r["phi_s"], "epsilon_s": r["epsilon_s"],
            "T_metadata_only_s": meta,
            "T_floor_s": floor,
            "s_r_star_s": star,
            "s_r_over_s_r_star": (r["s_r_s"] / star) if star > 0 else None,
            "replay_alone_cannot_reach_T_star": star <= 0,
            "T_F_over_metadata_only": T_F / meta,
            "T_F_over_floor": T_F / floor,
            "equation_residual_s": r["T_U_s"] - (
                r["M_s"] + r["b_d_s"] + r["b_r_s"] + r["s_d_s"] + r["s_r_s"] + r["phi_s"] + r["epsilon_s"]),
        })

    def med(key: str):
        vals = [row[key] for row in rows]
        if any(v is None for v in vals):
            return None
        return statistics.median(vals)

    return {
        "label": "arithmetic_not_a_prediction",
        "source": "job 14320249 passT, per repetition, then median of those three values",
        "T_F_median_s": T_F, "T_star_s": T_STAR, "M_prime_s": M_PRIME,
        "per_repetition": rows,
        "median_of_per_repetition": {
            "T_U_s": med("T_U_s"),
            "T_metadata_only_s": med("T_metadata_only_s"),
            "T_floor_s": med("T_floor_s"),
            "s_r_star_s": med("s_r_star_s"),
            "s_r_over_s_r_star": med("s_r_over_s_r_star"),
            "T_F_over_metadata_only": med("T_F_over_metadata_only"),
            "T_F_over_floor": med("T_F_over_floor"),
        },
    }


def install_counters(bind: Bindings, count: dict) -> None:
    if U.check_records.__globals__.get("entry_hash") is not C.entry_hash:
        raise Stop("HARNESS", "update.check_records does not resolve contract.entry_hash")
    orig_hash = C.entry_hash
    orig_read, orig_check, orig_hashes = F.read_fasta_fast, U.check_records, F.hashes
    orig_sigma, orig_ctx, orig_diff = R.sigma, F.contexts_fast, F.diff_fast
    orig_halo, orig_sel = F.halo, R.selection

    def wrap_entry(header, seq, _o=orig_hash):
        count["entry_hash_calls"] += 1
        return _o(header, seq)

    def wrap_read(path, _o=orig_read):
        rec = _o(path)
        count["read_fasta_fast"] += 1
        count["read_paths"].append(str(path))
        count["read_lengths"].append(len(rec))
        return rec

    def wrap_check(records, kind, hashes=False, _o=orig_check):
        count["check_records_calls"] += 1
        if hashes:
            count["inferred_hash_slots"] += len(records)
        return _o(records, kind, hashes=hashes)

    def wrap_hashes(entries, _o=orig_hashes):
        count["hashes_calls"] += 1
        count["hashes_entries"] += len(entries)
        return _o(entries)

    def wrap_sigma(*a, _o=orig_sigma, **k):
        count["sigma"] += 1
        return _o(*a, **k)

    def wrap_ctx(*a, _o=orig_ctx, **k):
        count["contexts_fast"] += 1
        return _o(*a, **k)

    def wrap_diff(*a, _o=orig_diff, **k):
        count["diff_fast"] += 1
        return _o(*a, **k)

    def wrap_halo(*a, _o=orig_halo, **k):
        count["halo"] += 1
        return _o(*a, **k)

    def wrap_sel(*a, _o=orig_sel, **k):
        count["selection"] += 1
        result = _o(*a, **k)
        count["selection_removed"] = len(result["removed"])
        count["_delta_set"] = set(result["delta"])
        count["_n_rec_set"] = set(result["n_rec"])
        return result

    bind.set(C, "entry_hash", wrap_entry)
    if U.check_records.__globals__.get("entry_hash") is not wrap_entry:
        raise Stop("HARNESS", "patch of contract.entry_hash is not visible to update.check_records")
    bind.set(F, "read_fasta_fast", wrap_read)
    bind.set(U, "check_records", wrap_check)
    bind.set(F, "hashes", wrap_hashes)
    bind.set(R, "sigma", wrap_sigma)
    bind.set(F, "contexts_fast", wrap_ctx)
    bind.set(F, "diff_fast", wrap_diff)
    bind.set(F, "halo", wrap_halo)
    bind.set(R, "selection", wrap_sel)


def fresh_count() -> dict:
    return {
        "read_fasta_fast": 0, "read_paths": [], "read_lengths": [],
        "entry_hash_calls": 0, "inferred_hash_slots": 0, "check_records_calls": 0,
        "hashes_entries": 0, "hashes_calls": 0, "sigma": 0, "contexts_fast": 0,
        "diff_fast": 0, "halo": 0, "selection": 0, "run_diamond": 0,
    }


def one_update(work: Path, binary: Path, rel0: Path, rel1: Path, query: Path, cache: Path, meta: dict,
               ref_sha: str, where: str, sample: bool, count: dict | None) -> dict:
    work.mkdir(parents=True)
    calls: list[dict] = []
    bind = Bindings()
    orig = U.run_diamond

    def wrap_diamond(binary_arg, argv, log_path=None, _calls=calls, _orig=orig, _sample=sample):
        argv0 = str(argv[0])
        role = role_of(argv0, _calls)
        if count is not None:
            count["run_diamond"] += 1
        if _sample:
            rec = run_child(binary_arg, list(argv), Path(log_path) if log_path else None, True)
            text = rec.pop("stderr")
            sample_box = rec["sample"]
            _calls.append({
                "argv0": argv0, "role": role, "wall_s": rec["wall_s"], "ru_maxrss_kb": rec["ru_maxrss_kb"],
                "parent_vmrss_at_spawn_kB": rec["parent_vmrss_at_spawn_kB"],
                "identity_confirmed": sample_box.get("identity_confirmed"),
                "exe": sample_box.get("exe"),
                "ended_before_identity": sample_box.get("ended_before_identity"),
                "post_identity_samples": sample_box.get("post_identity_samples"),
                "VmHWM_kB": sample_box.get("VmHWM_kB") if sample_box.get("identity_confirmed") else None,
                "VmRSS_max_kB": sample_box.get("VmRSS_max_kB") if sample_box.get("identity_confirmed") else None,
                "joint_parent_plus_child_rss_max_kB": sample_box.get("joint_parent_plus_child_rss_max_kB")
                if sample_box.get("identity_confirmed") else None,
            })
            return text
        t0 = time.perf_counter()
        try:
            return _orig(binary_arg, argv, log_path)
        finally:
            _calls.append({"argv0": argv0, "role": role, "wall_s": time.perf_counter() - t0})

    bind.set(U, "run_diamond", wrap_diamond)
    if count is not None:
        install_counters(bind, count)
    print(f"{LABEL} {where}", flush=True)
    try:
        t0 = time.perf_counter()
        st = U.update(diamond=binary, old_fasta=rel0, new_fasta=rel1, query=query, cache=cache,
                      cache_meta=meta, work=work, theta=C.THETA_NR)
        elapsed = time.perf_counter() - t0
    finally:
        bind.restore()
    st.pop("candidates", None)
    st["_calls"] = calls
    digest = require_published(st, ref_sha, where)
    return {"T_U_s_discarded": elapsed, "output_sha256": digest, "status": st["status"], "tripwire": st["tripwire"],
            "delta": st["delta"], "n_raw": st["n_raw"], "n_rec": st["n_rec"], "sizes": st.get("sizes"),
            "calls": calls, "stages_s": st.get("stages_s")}


def count_table(count: dict, n0: int, n1: int) -> list[dict]:
    c2 = count["entry_hash_calls"]
    c3 = count["hashes_entries"]
    predicted = {
        "C1": (count["read_fasta_fast"], 3),
        "C2": (c2, n0 + n1),
        "C3": (c3, n0 + n1),
        "C4": (c2 + c3, 2 * (n0 + n1)),
        "C5": (count["contexts_fast"], 2),
        "C6": (count["diff_fast"], 1),
        "C7": (count["sigma"], 2 * (n1 - SEL["delta"])),
        "C8": (count["halo"], 3),
    }
    return [{"id": k, "measured": g, "predicted": p, "residual": g - p, "observed_calls": k != "C4"} for k, (g, p) in predicted.items()]


def control_record(rec: dict) -> dict:
    box = rec["sample"]
    confirmed = bool(box.get("identity_confirmed"))
    return {
        "wall_s": rec["wall_s"],
        "identity_confirmed": confirmed,
        "exe": box.get("exe"),
        "ended_before_identity": box.get("ended_before_identity"),
        "post_identity_samples": box.get("post_identity_samples"),
        "VmHWM_kB": box.get("VmHWM_kB") if confirmed else None,
        "VmRSS_max_kB": box.get("VmRSS_max_kB") if confirmed else None,
        "ru_maxrss_kb": rec["ru_maxrss_kb"],
        "parent_vmrss_at_spawn_kB": rec["parent_vmrss_at_spawn_kB"],
        "status_immediately_after_popen": rec.get("pre_identity_status"),
    }


def validate_long(ctrl: dict) -> dict:
    parent = ctrl.get("parent_vmrss_at_spawn_kB") or 0
    child = ctrl.get("VmRSS_max_kB")
    samples = ctrl.get("post_identity_samples") or 0
    reasons = []
    if not ctrl.get("identity_confirmed"):
        reasons.append("exe did not match the production binary before sampling")
    if samples < MIN_CONTROL_SAMPLES:
        reasons.append(f"{samples} post-identity samples, fewer than {MIN_CONTROL_SAMPLES}")
    if child is None or parent <= 0 or not child < 0.5 * parent:
        reasons.append(f"child VmRSS {child} is not below half of parent VmRSS at spawn {parent}")
    return {
        "validated": not reasons,
        "reasons": reasons,
        "rule": "identity matched, at least 10 post-identity samples, child VmRSS max < half parent VmRSS at spawn; no 50 MB cutoff; ru_maxrss not required to be inflated",
    }


def main() -> int:
    if len(sys.argv) != 4:
        print("usage: p0_correct.py OUT BIN ARCHIVE_JSON", file=sys.stderr)
        return 2
    out = Path(sys.argv[1]).resolve()
    binary = Path(sys.argv[2]).resolve()
    archive_path = Path(sys.argv[3]).resolve()
    if "experiments" in out.parts or "exploratory" not in out.parts:
        print("refusing to write outside exploratory/", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        print("output directory must be empty", file=sys.stderr)
        return 2
    doc: dict = {
        "label": LABEL, "correction_of": "14320249", "job": os.environ.get("SLURM_JOB_ID"),
        "node": os.uname().nodename,
        "slurm": {k: os.environ.get(k) for k in (
            "SLURM_JOB_ID", "SLURM_CPUS_PER_TASK", "SLURM_MEM_PER_NODE", "SLURM_JOB_CONSTRAINTS",
            "SLURM_JOB_PARTITION", "SLURM_JOB_ACCOUNT", "SLURM_JOB_NODELIST")},
        "hashes_pre": {}, "hashes_post": {}, "passT_source": "job 14320249 results/p0.json, not rerun",
        "passD_source": "job 14320249 residuals.passD, not rerun",
        "passC": {}, "memory": {}, "frontier": None, "budget": {}, "identities": {}, "residuals": {},
        "outcome": "STARTED",
    }

    def save() -> None:
        tmp = out / "p0_corrected.json.tmp"
        tmp.write_text(json.dumps(doc, indent=1))
        tmp.replace(out / "p0_corrected.json")

    try:
        if F is not R.F:
            raise Stop("HARNESS", "fast_update module identity")
        expected = protocol_hashes()
        doc["hashes_pre"] = frozen_record(expected)
        save()
        if not all(v["equal"] for v in doc["hashes_pre"].values()):
            raise Stop("HASH", "pre-run SHA-256 does not match PROTOCOL.md")
        archive = json.loads(archive_path.read_text())
        if archive.get("label") != LABEL or archive.get("job") != "14320249" or archive.get("outcome") != "COMPLETE":
            raise Stop("INVALID", f"archive is not the completed job 14320249 record ({archive_path})")
        if len(archive.get("passT") or []) != 3 or len((archive.get("residuals") or {}).get("passD") or []) != 3:
            raise Stop("INVALID", "archive is missing pass T or pass D")
        doc["budget"] = budget_from_archive(archive)
        doc["passD_reused"] = archive["residuals"]["passD"]
        save()

        halo = Path(os.environ["HALO_ROOT"])
        rel0 = halo / "inputs/uniprot_sprot_2026_01.fasta.gz"
        rel1 = halo / "inputs/uniprot_sprot_2026_03.fasta.gz"
        query = halo / "transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
        ref = halo / REF_REL
        got = {"E0": md5_file(rel0), "E1": md5_file(rel1), "Q": md5_file(query)}
        bin_sha = sha256_file(binary)
        doc["identities"] = {"md5": got, "md5_equal": got == MD5, "binary_sha256": bin_sha, "binary_equal": bin_sha == BIN_SHA}
        save()
        if got != MD5 or bin_sha != BIN_SHA or not ref.is_file():
            doc["outcome"] = "INVALID"
            save()
            raise Stop("INVALID", "md5, binary, or reference output mismatch")
        ref_sha = sha256_file(ref)
        doc["identities"]["reference_output_sha256"] = ref_sha
        doc["identities"]["archive_sha256"] = sha256_file(archive_path)

        print(f"{LABEL} cache fill", flush=True)
        cf = out / "cache_fill"
        cf.mkdir()
        s0 = U.stock(binary, rel0, query, cf / "S0.m8", cf / "work", C.THETA_NR)
        meta = {"binary_sha256": bin_sha, "theta": C.THETA_NR, "cache_sha256": sha256_file(cf / "S0.m8"),
                "query_sha256": sha256_file(query), "stock_layout": s0["layout"]}
        (cf / "cache_meta.json").write_text(json.dumps(meta))
        meta = json.loads((cf / "cache_meta.json").read_text())
        cache = cf / "S0.m8"

        count = fresh_count()
        counted = one_update(out / "passC" / "0", binary, rel0, rel1, query, cache, meta, ref_sha, "passC", False, count)
        if count["entry_hash_calls"] == 0 or count["sigma"] == 0 or count["read_fasta_fast"] == 0 or count["selection"] != 1:
            raise Stop("HARNESS", f"rebinding failed: { {k: count[k] for k in ('entry_hash_calls', 'sigma', 'read_fasta_fast', 'selection', 'run_diamond')} }")
        if "_n_rec_set" not in count:
            raise Stop("HARNESS", "selection rebinding was not observed")
        n_rec = count.pop("_n_rec_set")
        delta_set = count.pop("_delta_set")
        if count.get("selection_removed") != SEL["removed"]:
            raise Stop("CORRECTNESS", f"removed {count.get('selection_removed')}")
        if count["read_lengths"] != [COUNTS["n0"], COUNTS["n1"], COUNTS["m"]]:
            raise Stop("CORRECTNESS", f"parse lengths {count['read_lengths']}")
        doc["passC"] = {
            "timings": "discarded",
            "T_U_s_discarded": counted["T_U_s_discarded"],
            "counts": count,
            "output_sha256": counted["output_sha256"],
            "status": counted["status"],
            "tripwire": counted["tripwire"],
            "delta": counted["delta"], "n_raw": counted["n_raw"], "n_rec": counted["n_rec"],
            "removed": count.get("selection_removed"),
            "inferred_versus_observed": {
                "entry_hash_calls": count["entry_hash_calls"],
                "inferred_hash_slots": count["inferred_hash_slots"],
            },
        }
        doc["residuals"]["C"] = count_table(count, COUNTS["n0"], COUNTS["n1"])
        save()

        print(f"{LABEL} frontier", flush=True)
        old_recs = F.read_fasta_fast(rel0)
        new_recs = F.read_fasta_fast(rel1)
        doc["frontier"] = frontier(old_recs, new_recs, n_rec, delta_set)
        c7 = count["sigma"]
        fhat = doc["frontier"]["F"]
        doc["signature_work_reduction_factor"] = {
            "definition": "C7 / (2 * |F|)",
            "C7": c7, "F": fhat,
            "value": (c7 / (2 * fhat)) if fhat else None,
            "runtime_prediction": False,
            "optimization_conclusions": doc["frontier"]["inclusion_N_rec_subset_F"],
        }
        if doc["frontier"]["delta"] != SEL["delta"] or not doc["frontier"]["removed_equals_expected"]:
            raise Stop("CORRECTNESS", f"frontier map {doc['frontier']['delta']} {doc['frontier']['removed']}")
        save()

        # Controls. The short run is recorded and does not decide validation.
        qrecs = F.read_fasta_fast(query)
        d = out / "control"
        d.mkdir()
        F.write_fasta(qrecs[:10], d / "ten.faa")
        F.write_fasta(new_recs[:LONG_CONTROL_RECORDS], d / "long.faa")
        del old_recs, qrecs
        gc.collect()
        short = control_record(run_child(binary, ["makedb", "--in", d / "ten.faa", "--db", d / "ten", "--threads", "1"],
                                         d / "ten.log", True))
        long = control_record(run_child(
            binary, ["makedb", "--in", d / "long.faa", "--db", d / "long", "--threads", "1"],
            d / "long.log", True, pre_identity=True))
        gate = validate_long(long)
        doc["memory"]["control_short"] = short
        doc["memory"]["control_long"] = long
        doc["memory"]["validated"] = gate["validated"]
        doc["memory"]["validation"] = gate
        doc["memory"]["method"] = (
            "sample /proc/<pid>/status only after realpath(/proc/<pid>/exe) equals the production binary; "
            "immediate sample then every 10 ms; last VmHWM; max sampled VmRSS; peaks between samples can be missed"
        )
        save()

        mem_runs = []
        for i in range(3):
            mem_runs.append(one_update(out / "passM" / str(i), binary, rel0, rel1, query, cache, meta, ref_sha,
                                       f"passM[{i}]", True, None))
            save()
        doc["memory"]["sampler_runs_timings_discarded"] = mem_runs
        roles = {}
        if gate["validated"]:
            for role in ROLES:
                hwms, rss, joint = [], [], []
                for run in mem_runs:
                    for c in run["calls"]:
                        if c["role"] == role and c.get("identity_confirmed") and c.get("VmHWM_kB") is not None:
                            hwms.append(c["VmHWM_kB"])
                            if c.get("VmRSS_max_kB") is not None:
                                rss.append(c["VmRSS_max_kB"])
                            if c.get("joint_parent_plus_child_rss_max_kB") is not None:
                                joint.append(c["joint_parent_plus_child_rss_max_kB"])
                roles[role] = {
                    "median_VmHWM_kB": statistics.median(hwms) if hwms else None,
                    "VmHWM_kB": hwms,
                    "median_VmRSS_max_kB": statistics.median(rss) if rss else None,
                    "median_joint_parent_plus_child_rss_kB": statistics.median(joint) if joint else None,
                }
            doc["memory"]["reported"] = "median VmHWM over three sampler runs after exe-path confirmation"
        else:
            doc["memory"]["reported"] = "unmeasured"
        doc["memory"]["roles"] = roles
        doc["memory"]["python_ru_maxrss_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        doc["memory"]["note"] = "Role values are not summed into a job peak. Sampler-run walls are not pass T."
        del new_recs
        gc.collect()

        doc["hashes_post"] = frozen_record(expected)
        if not all(v["equal"] for v in doc["hashes_post"].values()):
            raise Stop("HASH", "post-run SHA-256 does not match PROTOCOL.md")
        doc["outcome"] = "COMPLETE"
        save()
        print(f"{LABEL} COMPLETE validated={gate['validated']} entry_hash={count['entry_hash_calls']} "
              f"F={fhat} factor={doc['signature_work_reduction_factor']['value']}", flush=True)
        return 0
    except Stop as e:
        doc["outcome"] = e.kind
        doc["stop"] = {"kind": e.kind, "detail": e.detail}
        try:
            doc["hashes_post"] = frozen_record(protocol_hashes())
        except Stop as inner:
            doc["hashes_post_error"] = inner.detail
        doc["memory"]["python_ru_maxrss_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        save()
        print(f"{LABEL} STOP {e.kind}: {e.detail}", flush=True)
        return 2
    except Exception:
        doc["outcome"] = "EXECUTION_FAILURE"
        doc["stop"] = {"kind": "EXECUTION_FAILURE", "detail": traceback.format_exc()}
        try:
            doc["hashes_post"] = frozen_record(protocol_hashes())
        except Exception as inner:
            doc["hashes_post_error"] = str(inner)
        save()
        print(f"{LABEL} EXECUTION_FAILURE\n{doc['stop']['detail']}", flush=True)
        return 2


if __name__ == "__main__":
    sys.exit(main())
