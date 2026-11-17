#!/usr/bin/env python3
"""EXPLORATORY_PROFILE: one maintained W1 update, decomposed. Not evidence.

Monkeypatches call sites. Does not edit halo, nrec, engineering, or the registered
benchmark. All identities are checked against carc/bench/PROTOCOL.md and the
registered benchmark constants. Counterfactuals written into the JSON are
arithmetic on these measurements, not predictions.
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
    "Q": "73885735a402007a416ddcc7ef8b694a",  # full value registered in carc/bench/run_bench.py
}
COUNTS = {"n0": 574_627, "n1": 575_748, "m": 1000}
SEL = {"delta": 10_239, "removed": 9_118, "n_raw": 6_046, "n_rec": 16_855, "delta_plus": 27_094}
S_TILDE_D = 1.680
S_TILDE_R = 4.698
T_F_MEDIAN = 21.924
T_STAR = 7.308  # T_F_MEDIAN / 3, as specified
M_PRIME = 1.5
B_RADIUS, A_RADIUS = 16, 32
SAMPLE_S = 0.010
HWM_LIMIT_KB = 50 * 1024
M_KEYS = ("parse", "identity_checks", "diff", "select", "halo", "write")
ROLES = ("build_d", "search_d", "build_r", "search_r")
REF_REL = Path("experiments/bench-14309142/W1_dev/pair_0/F/out.m8")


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


def proc_comm(pid: int) -> str | None:
    try:
        return Path(f"/proc/{pid}/comm").read_text().strip()
    except (FileNotFoundError, ProcessLookupError, OSError):
        return None


def sample_child(pid: int, stop: threading.Event, box: dict) -> None:
    """Last VmHWM and max VmRSS after exec. Samples at 0, 10, 20, ... ms once comm is diamond.

    Pre-exec samples are ignored: fork still carries the parent's address space, and VmHWM
    on the new mm starts at exec. ru_maxrss does not, which is the separation under test.
    """
    box["post_exec_samples"] = 0
    box["VmHWM_kB"] = None
    box["VmRSS_max_kB"] = None
    box["joint_parent_plus_child_rss_max_kB"] = None
    deadline = time.perf_counter() + 60.0
    while not stop.is_set():
        comm = proc_comm(pid)
        if comm is None:
            box["ended_before_exec"] = True
            return
        if comm == "diamond":
            break
        if time.perf_counter() > deadline:
            box["exec_wait_exceeded"] = True
            return
        stop.wait(0.001)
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
        box["post_exec_samples"] += 1
        if stop.is_set():
            break
        stop.wait(SAMPLE_S)
    box["VmHWM_kB"] = hwm
    box["VmRSS_max_kB"] = rss_max
    box["joint_parent_plus_child_rss_max_kB"] = joint_max


def run_child(binary: Path, argv: list, log_path: Path | None, sample: bool) -> dict:
    """Popen equivalent of update.run_diamond, used for the memory sampler and the control."""
    cmd = [str(binary), *map(str, argv)]
    parent = proc_status("self")
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    box: dict = {}
    stop = threading.Event()
    thread = None
    if sample:
        thread = threading.Thread(target=sample_child, args=(proc.pid, stop, box), name="vm-sample", daemon=True)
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
        "wall_s": wall,
        "stderr": err.decode(),
        "ru_maxrss_kb": ru.ru_maxrss,
        "parent_vmrss_at_spawn_kB": None if parent is None else parent[1],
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


def call_update(work: Path, binary: Path, old: Path, new: Path, query: Path, cache: Path, meta: dict) -> tuple[float, dict]:
    work.mkdir(parents=True)
    t0 = time.perf_counter()
    st = U.update(diamond=binary, old_fasta=old, new_fasta=new, query=query, cache=cache, cache_meta=meta,
                  work=work, theta=C.THETA_NR)
    elapsed = time.perf_counter() - t0
    st.pop("candidates", None)
    return elapsed, st


def require_published(st: dict, ref_sha: str, work: Path, where: str) -> dict:
    if st.get("status") != "PUBLISHED":
        raise Stop("CORRECTNESS", f"{where}: status {st.get('status')} {st.get('reasons')}")
    if st.get("tripwire") != 0:
        raise Stop("CORRECTNESS", f"{where}: tripwire {st.get('tripwire')}")
    if not all((st.get("predicates") or {}).values()):
        raise Stop("CORRECTNESS", f"{where}: predicates {st.get('predicates')}")
    out = Path(st["output"])
    digest = sha256_file(out)
    if digest != ref_sha:
        raise Stop("CORRECTNESS", f"{where}: output sha256 {digest} != reference {ref_sha}")
    if st.get("delta") != SEL["delta"] or st.get("n_rec") != SEL["n_rec"]:
        raise Stop("CORRECTNESS", f"{where}: delta {st.get('delta')} n_rec {st.get('n_rec')}")
    if st.get("n_raw") != SEL["n_raw"]:
        raise Stop("CORRECTNESS", f"{where}: n_raw {st.get('n_raw')}")
    if st.get("delta", 0) + st.get("n_rec", 0) != SEL["delta_plus"]:
        raise Stop("CORRECTNESS", f"{where}: delta+n_rec {st.get('delta')}+{st.get('n_rec')}")
    if st.get("_calls") is not None:
        roles = [c["role"] for c in st["_calls"]]
        if roles != list(ROLES):
            raise Stop("HARNESS", f"{where}: diamond roles {roles}")
    return {"output_sha256": digest, "output_equals_reference": True, "work": str(work)}


def stage_terms(tu: float, st: dict, calls: list[dict]) -> dict:
    stages = st["stages_s"]
    by = {c["role"]: c["wall_s"] for c in calls}
    M = sum(stages[k] for k in M_KEYS)
    phi = stages["filter"]
    eps = tu - sum(stages.values())
    return {
        "T_U_s": tu,
        "total_s": st.get("total_s"),
        "stages_s": stages,
        "M_s": M,
        "phi_s": phi,
        "epsilon_s": eps,
        "b_d_s": by["build_d"],
        "b_r_s": by["build_r"],
        "s_d_s": by["search_d"],
        "s_r_s": by["search_r"],
        "t1_abs_s": abs((by["search_d"] + by["search_r"]) - stages["search"]),
        "t2_abs_s": abs((by["build_d"] + by["build_r"]) - stages["build"]),
    }


def frontier(old, new, n_rec: set[int], delta_sel: set[int]) -> dict:
    """Read-only matching-run frontier. Does not compare signatures except via the saved N_rec set."""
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
        "F": len(front),
        "runs": len(runs),
        "n_retained": len(retained),
        "n_interior": len(interior),
        "F_over_retained": (len(front) / len(retained)) if retained else None,
        "identity_F_plus_interior_equals_retained": len(front) + len(interior) == len(retained),
        "delta": len(delta),
        "removed": len(removed),
        "delta_equals_selection": delta == delta_sel,
        "removed_equals_expected": len(removed) == SEL["removed"],
        "inclusion_N_rec_subset_F": not missing and delta == delta_sel,
        "counterexample": example,
    }


def median(xs: list[float]) -> float:
    return statistics.median(xs)


def build_budget(pass_t: list[dict], rho: dict) -> dict:
    def col(key: str) -> list[float]:
        return [r[key] for r in pass_t]

    med = {
        "T_U_s": median(col("T_U_s")),
        "M_s": median(col("M_s")),
        "phi_s": median(col("phi_s")),
        "epsilon_s": median(col("epsilon_s")),
        "b_d_s": median(col("b_d_s")),
        "b_r_s": median(col("b_r_s")),
        "s_d_s": median(col("s_d_s")),
        "s_r_s": median(col("s_r_s")),
        "parse_s": median([r["stages_s"]["parse"] for r in pass_t]),
        "identity_checks_s": median([r["stages_s"]["identity_checks"] for r in pass_t]),
        "diff_s": median([r["stages_s"]["diff"] for r in pass_t]),
        "select_s": median([r["stages_s"]["select"] for r in pass_t]),
        "halo_s": median([r["stages_s"]["halo"] for r in pass_t]),
        "write_s": median([r["stages_s"]["write"] for r in pass_t]),
        "filter_s": median([r["stages_s"]["filter"] for r in pass_t]),
    }
    # Median of a sum is not the sum of medians. The residual is that gap, reported rather than hidden.
    equation = med["M_s"] + med["b_d_s"] + med["b_r_s"] + med["s_d_s"] + med["s_r_s"] + med["phi_s"] + med["epsilon_s"]
    k1_den = med["T_U_s"] - med["M_s"] + M_PRIME
    k1_ratio = T_F_MEDIAN / k1_den
    s_r_star = T_STAR - (M_PRIME + med["b_d_s"] + med["b_r_s"] + med["s_d_s"] + med["phi_s"] + med["epsilon_s"])
    t_floor = M_PRIME + med["b_d_s"] + med["s_d_s"] + med["phi_s"] + med["epsilon_s"] + med["b_r_s"]
    k3_ratio = T_F_MEDIAN / t_floor
    return {
        "label": "arithmetic_not_a_prediction",
        "T_F_median_s": T_F_MEDIAN,
        "T_star_s": T_STAR,
        "M_prime_s": M_PRIME,
        "medians": med,
        "equation_at_medians_s": equation,
        "equation_residual_at_medians_s": med["T_U_s"] - equation,
        "per_rep_equation_residual_s": [
            r["T_U_s"] - (r["M_s"] + r["b_d_s"] + r["b_r_s"] + r["s_d_s"] + r["s_r_s"] + r["phi_s"] + r["epsilon_s"])
            for r in pass_t
        ],
        "rho": rho,
        "K1": {
            "name": "metadata-only floor",
            "expression": "T_F / (T_U - M + 1.5)",
            "value_s": k1_den,
            "ratio": k1_ratio,
            "ratio_at_least_3": k1_ratio >= 3,
        },
        "K2": {
            "name": "replay search time in the arithmetic remainder",
            "s_r_star_s": s_r_star,
            "benchmark_s_r_tilde_s": S_TILDE_R,
            "reduction_factor_s_tilde_r_over_s_r_star": (S_TILDE_R / s_r_star) if s_r_star > 0 else None,
        },
        "K3": {
            "name": "discovery floor with replay search set to 0",
            "T_floor_s": t_floor,
            "ratio": k3_ratio,
            "below_3": k3_ratio < 3,
        },
    }


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: p0_profile.py OUT BIN", file=sys.stderr)
        return 2
    out = Path(sys.argv[1]).resolve()
    binary = Path(sys.argv[2]).resolve()
    if "experiments" in out.parts or "exploratory" not in out.parts:
        print("refusing to write outside exploratory/", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        print("output directory must be empty", file=sys.stderr)
        return 2

    doc: dict = {
        "label": LABEL,
        "job": os.environ.get("SLURM_JOB_ID"),
        "node": os.uname().nodename,
        "slurm": {k: os.environ.get(k) for k in (
            "SLURM_JOB_ID", "SLURM_CPUS_PER_TASK", "SLURM_MEM_PER_NODE", "SLURM_JOB_CONSTRAINTS",
            "SLURM_JOB_PARTITION", "SLURM_JOB_ACCOUNT", "SLURM_JOB_NODELIST")},
        "hashes_pre": {},
        "hashes_post": {},
        "passT": [],
        "passC": {},
        "memory": {},
        "identities": {},
        "residuals": {},
        "budget": {},
        "frontier": None,
        "outcome": "STARTED",
    }

    def save() -> None:
        tmp = out / "p0.json.tmp"
        tmp.write_text(json.dumps(doc, indent=1))
        tmp.replace(out / "p0.json")

    try:
        if F is not R.F or U.R is not R:
            raise Stop("HARNESS", "fast_update / nrec module identity does not match update's imports")
        expected = protocol_hashes()
        doc["hashes_pre"] = frozen_record(expected)
        save()
        if not all(v["equal"] for v in doc["hashes_pre"].values()):
            raise Stop("HASH", "pre-run SHA-256 does not match PROTOCOL.md")

        halo = Path(os.environ["HALO_ROOT"])
        rel0 = halo / "inputs/uniprot_sprot_2026_01.fasta.gz"
        rel1 = halo / "inputs/uniprot_sprot_2026_03.fasta.gz"
        query = halo / "transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
        ref = halo / REF_REL
        got_md5 = {"E0": md5_file(rel0), "E1": md5_file(rel1), "Q": md5_file(query)}
        bin_sha = sha256_file(binary)
        doc["identities"] = {
            "md5": got_md5, "md5_expected": MD5, "md5_equal": got_md5 == MD5,
            "binary_sha256": bin_sha, "binary_expected": BIN_SHA, "binary_equal": bin_sha == BIN_SHA,
            "reference_output": str(ref),
        }
        save()
        if got_md5 != MD5 or bin_sha != BIN_SHA:
            doc["outcome"] = "INVALID"
            save()
            raise Stop("INVALID", f"md5 or binary mismatch md5={got_md5} binary={bin_sha}")
        if not ref.is_file():
            raise Stop("INVALID", f"missing reference output {ref}")
        ref_sha = sha256_file(ref)
        doc["identities"]["reference_output_sha256"] = ref_sha

        # Untimed identity counts. This parse warms the page cache; no cold-cache claim.
        old_recs = F.read_fasta_fast(rel0)
        new_recs = F.read_fasta_fast(rel1)
        q_recs = F.read_fasta_fast(query)
        measured_counts = {"n0": len(old_recs), "n1": len(new_recs), "m": len(q_recs)}
        doc["identities"]["counts"] = measured_counts
        doc["identities"]["counts_expected"] = COUNTS
        doc["identities"]["setup_parse"] = "untimed; page cache not purged"
        save()
        if measured_counts != COUNTS:
            doc["outcome"] = "INVALID"
            save()
            raise Stop("INVALID", f"record counts {measured_counts}")
        del old_recs, new_recs, q_recs
        gc.collect()

        cf = out / "cache_fill"
        cf.mkdir()
        print(f"{LABEL} cache fill", flush=True)
        s0 = U.stock(binary, rel0, query, cf / "S0.m8", cf / "work", C.THETA_NR)
        meta = {
            "binary_sha256": bin_sha,
            "theta": C.THETA_NR,
            "cache_sha256": sha256_file(cf / "S0.m8"),
            "query_sha256": sha256_file(query),
            "stock_layout": s0["layout"],
        }
        (cf / "cache_meta.json").write_text(json.dumps(meta))
        meta = json.loads((cf / "cache_meta.json").read_text())
        doc["identities"]["cache_fill"] = {
            "untimed": True, "search_s": s0["search_s"], "rows": len((cf / "S0.m8").read_bytes().splitlines()),
            "S0_sha256": meta["cache_sha256"],
        }
        save()

        def timed_pass(name: str, reps: int, sample: bool, dest: list) -> None:
            for i in range(reps):
                calls: list[dict] = []
                bind = Bindings()
                orig_diamond = U.run_diamond

                def wrap_diamond(binary_arg, argv, log_path=None, _calls=calls, _orig=orig_diamond, _sample=sample):
                    argv0 = str(argv[0])
                    role = role_of(argv0, _calls)
                    if _sample:
                        rec = run_child(binary_arg, list(argv), Path(log_path) if log_path else None, True)
                        text = rec.pop("stderr")
                        _calls.append({"argv0": argv0, "role": role, "wall_s": rec["wall_s"],
                                       "ru_maxrss_kb": rec["ru_maxrss_kb"], "sample": rec["sample"],
                                       "parent_vmrss_at_spawn_kB": rec["parent_vmrss_at_spawn_kB"]})
                        return text
                    t0 = time.perf_counter()
                    try:
                        return _orig(binary_arg, argv, log_path)
                    finally:
                        _calls.append({"argv0": argv0, "role": role, "wall_s": time.perf_counter() - t0})

                bind.set(U, "run_diamond", wrap_diamond)
                work = out / name / str(i)
                print(f"{LABEL} {name} rep {i}", flush=True)
                try:
                    tu, st = call_update(work, binary, rel0, rel1, query, cf / "S0.m8", meta)
                finally:
                    bind.restore()
                st["_calls"] = calls
                require_published(st, ref_sha, work, f"{name}[{i}]")
                disc = diamond_totals(work / "P_disc.log")
                rep = diamond_totals(work / "P_rep.log")
                terms = stage_terms(tu, st, calls)
                row = {
                    "rep": i,
                    **terms,
                    "calls": [{k: v for k, v in c.items() if k != "sample"} | (
                        {"VmHWM_kB": (c.get("sample") or {}).get("VmHWM_kB"),
                         "VmRSS_max_kB": (c.get("sample") or {}).get("VmRSS_max_kB"),
                         "joint_parent_plus_child_rss_max_kB": (c.get("sample") or {}).get("joint_parent_plus_child_rss_max_kB"),
                         "post_exec_samples": (c.get("sample") or {}).get("post_exec_samples")}
                        if sample else {}) for c in calls],
                    "diamond_total_s": {"search_d": disc[-1] if disc else None, "search_r": rep[-1] if rep else None},
                    "diamond_total_n": {"P_disc.log": len(disc), "P_rep.log": len(rep)},
                    "output_sha256": sha256_file(Path(st["output"])),
                    "tripwire": st["tripwire"],
                    "status": st["status"],
                    "predicates": st["predicates"],
                    "delta": st["delta"],
                    "n_raw": st["n_raw"],
                    "n_rec": st["n_rec"],
                    "sizes": st.get("sizes"),
                    "layouts": st.get("layouts"),
                    "series": name,
                }
                dest.append(row)
                save()
                print(f"{LABEL} {name}[{i}] T_U={tu:.3f} search={terms['s_d_s']:.3f}+{terms['s_r_s']:.3f} "
                      f"build={terms['b_d_s']:.3f}+{terms['b_r_s']:.3f} eps={terms['epsilon_s']:.3f}", flush=True)

        timed_pass("passT", 3, False, doc["passT"])

        doc["memory"]["control"] = run_control(binary, query)
        doc["memory"]["validated"] = bool(doc["memory"]["control"].get("separated"))
        doc["memory"]["sampler_runs"] = []
        save()
        if doc["memory"]["validated"]:
            timed_pass("passM", 3, True, doc["memory"]["sampler_runs"])
        else:
            doc["memory"]["reported"] = "unmeasured"
        save()

        pass_d: list[dict] = []
        doc["residuals"]["passD"] = pass_d
        for i in range(3):
            one: list[float] = []
            bind = Bindings()
            orig_diff = F.diff_fast

            def wrap_diff(*a, _orig=orig_diff, _times=one, **k):
                t0 = time.perf_counter()
                try:
                    return _orig(*a, **k)
                finally:
                    _times.append(time.perf_counter() - t0)

            bind.set(F, "diff_fast", wrap_diff)
            work = out / "passD" / str(i)
            print(f"{LABEL} passD rep {i}", flush=True)
            try:
                tu, st = call_update(work, binary, rel0, rel1, query, cf / "S0.m8", meta)
            finally:
                bind.restore()
            require_published(st, ref_sha, work, f"passD[{i}]")
            if not one:
                raise Stop("HARNESS", "diff_fast rebinding was not observed")
            pass_d.append({
                "rep": i,
                "diff_fast_s": sum(one),
                "diff_fast_calls": len(one),
                "stages_diff_s": st["stages_s"]["diff"],
                "ratio": sum(one) / st["stages_s"]["diff"],
                "T_U_s_not_passT": tu,
                "timings": "not pass T",
            })
            save()

        counts: dict = {}
        saved: dict = {}
        doc["passC"] = run_pass_c(binary, rel0, rel1, query, cf / "S0.m8", meta, ref_sha, counts, saved)
        save()
        harness_zeros(counts)
        doc["residuals"]["C"] = count_residuals(counts, measured_counts)
        save()

        # Frontier uses the records parsed inside pass C's maintained read, re-read here after unpatch.
        print(f"{LABEL} frontier", flush=True)
        old_recs = F.read_fasta_fast(rel0)
        new_recs = F.read_fasta_fast(rel1)
        doc["frontier"] = frontier(old_recs, new_recs, saved["n_rec"], saved["delta"])
        del old_recs, new_recs
        gc.collect()
        if doc["frontier"]["delta"] != SEL["delta"] or not doc["frontier"]["removed_equals_expected"]:
            raise Stop("CORRECTNESS", f"frontier map delta/removed {doc['frontier']['delta']} {doc['frontier']['removed']}")
        save()

        doc["hashes_post"] = frozen_record(expected)
        if not all(v["equal"] for v in doc["hashes_post"].values()):
            raise Stop("HASH", "post-run SHA-256 does not match PROTOCOL.md")

        doc["residuals"].update(timing_residuals(doc["passT"]))
        doc["residuals"]["rho"] = rhos(doc["passT"], counts, doc["residuals"]["passD"], doc["frontier"])
        doc["memory"].update(memory_table(doc))
        doc["budget"] = build_budget(doc["passT"], doc["residuals"]["rho"])
        doc["memory"]["python_ru_maxrss_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        doc["outcome"] = "COMPLETE"
        save()
        print(f"{LABEL} COMPLETE", flush=True)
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


def install_counters(bind: Bindings, count: dict) -> None:
    count.setdefault("read_fasta_fast", 0)
    count.setdefault("read_paths", [])
    count.setdefault("read_lengths", [])
    count.setdefault("entry_hash_entries", 0)
    count.setdefault("check_records_calls", 0)
    count.setdefault("hashes_entries", 0)
    count.setdefault("hashes_calls", 0)
    count.setdefault("sigma", 0)
    count.setdefault("contexts_fast", 0)
    count.setdefault("diff_fast", 0)
    count.setdefault("halo", 0)
    count.setdefault("selection", 0)
    count.setdefault("run_diamond", 0)
    orig_read, orig_check, orig_hashes = F.read_fasta_fast, U.check_records, F.hashes
    orig_sigma, orig_ctx, orig_diff = R.sigma, F.contexts_fast, F.diff_fast
    orig_halo, orig_sel = F.halo, R.selection

    def wrap_read(path, _o=orig_read):
        rec = _o(path)
        count["read_fasta_fast"] += 1
        count["read_paths"].append(str(path))
        count["read_lengths"].append(len(rec))
        return rec

    def wrap_check(records, kind, hashes=False, _o=orig_check):
        count["check_records_calls"] += 1
        if hashes:
            count["entry_hash_entries"] += len(records)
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
        count["selection_delta"] = len(result["delta"])
        count["selection_removed"] = len(result["removed"])
        count["selection_n_raw"] = len(result["n_raw"])
        count["selection_n_rec"] = len(result["n_rec"])
        count["_delta_set"] = set(result["delta"])
        count["_n_rec_set"] = set(result["n_rec"])
        return result

    # run_diamond is already rebound by the caller. Count through a further wrap of the current binding.
    current_diamond = U.run_diamond

    def wrap_diamond(*a, _o=current_diamond, **k):
        count["run_diamond"] += 1
        return _o(*a, **k)

    bind.set(F, "read_fasta_fast", wrap_read)
    bind.set(U, "check_records", wrap_check)
    bind.set(F, "hashes", wrap_hashes)
    bind.set(R, "sigma", wrap_sigma)
    bind.set(F, "contexts_fast", wrap_ctx)
    bind.set(F, "diff_fast", wrap_diff)
    bind.set(F, "halo", wrap_halo)
    bind.set(R, "selection", wrap_sel)
    bind.set(U, "run_diamond", wrap_diamond)


def run_pass_c(binary, rel0, rel1, query, cache, meta, ref_sha, counts, saved) -> dict:
    """One counting repetition. Its walls are discarded."""
    calls: list[dict] = []
    bind = Bindings()
    orig = U.run_diamond

    def wrap_diamond(binary_arg, argv, log_path=None, _calls=calls, _orig=orig):
        argv0 = str(argv[0])
        role = role_of(argv0, _calls)
        t0 = time.perf_counter()
        try:
            return _orig(binary_arg, argv, log_path)
        finally:
            _calls.append({"argv0": argv0, "role": role, "wall_s": time.perf_counter() - t0})

    bind.set(U, "run_diamond", wrap_diamond)
    install_counters(bind, counts)
    # install_counters wraps the timer just installed, so the counter observes the same calls.
    work = cache.parent.parent / "passC" / "0"
    print(f"{LABEL} passC", flush=True)
    try:
        tu, st = call_update(work, binary, rel0, rel1, query, cache, meta)
    finally:
        bind.restore()
    st["_calls"] = calls
    require_published(st, ref_sha, work, "passC")
    if "_n_rec_set" not in counts or "_delta_set" not in counts:
        raise Stop("HARNESS", "selection rebinding was not observed")
    saved["n_rec"] = counts.pop("_n_rec_set")
    saved["delta"] = counts.pop("_delta_set")
    if counts.get("selection_removed") != SEL["removed"]:
        raise Stop("CORRECTNESS", f"passC removed {counts.get('selection_removed')}")
    return {
        "timings": "discarded",
        "T_U_s_discarded": tu,
        "counts": {k: v for k, v in counts.items() if not k.startswith("_")},
        "output_sha256": sha256_file(Path(st["output"])),
        "status": st["status"],
        "tripwire": st["tripwire"],
        "delta": st["delta"],
        "n_raw": st["n_raw"],
        "n_rec": st["n_rec"],
        "removed": counts.get("selection_removed"),
    }


def harness_zeros(counts: dict) -> None:
    required = {
        "read_fasta_fast": counts.get("read_fasta_fast", 0),
        "entry_hash_entries": counts.get("entry_hash_entries", 0),
        "hashes_entries": counts.get("hashes_entries", 0),
        "sigma": counts.get("sigma", 0),
        "contexts_fast": counts.get("contexts_fast", 0),
        "diff_fast": counts.get("diff_fast", 0),
        "halo": counts.get("halo", 0),
        "selection": counts.get("selection", 0),
        "run_diamond": counts.get("run_diamond", 0),
    }
    dead = [k for k, v in required.items() if v == 0]
    if dead:
        raise Stop("HARNESS", f"rebinding not observed for {dead}")


def count_residuals(counts: dict, measured_counts: dict) -> list[dict]:
    n0, n1 = measured_counts["n0"], measured_counts["n1"]
    c2 = counts["entry_hash_entries"]
    c3 = counts["hashes_entries"]
    predicted = {
        "C1": (counts["read_fasta_fast"], 3),
        "C2": (c2, n0 + n1),
        "C3": (c3, n0 + n1),
        "C4": (c2 + c3, 2 * (n0 + n1)),
        "C5": (counts["contexts_fast"], 2),
        "C6": (counts["diff_fast"], 1),
        "C7": (counts["sigma"], 2 * (n1 - SEL["delta"])),
        "C8": (counts["halo"], 3),
    }
    rows = []
    for key, (got, pred) in predicted.items():
        rows.append({"id": key, "measured": got, "predicted": pred, "residual": got - pred})
    return rows


def timing_residuals(pass_t: list[dict]) -> dict:
    t1, t2, t3, t4 = [], [], [], []
    for r in pass_t:
        t1.append({"rep": r["rep"], "abs_s": r["t1_abs_s"], "ok": r["t1_abs_s"] <= 0.02})
        t2.append({"rep": r["rep"], "abs_s": r["t2_abs_s"], "ok": r["t2_abs_s"] <= 0.02})
        sd, sr = r["diamond_total_s"]["search_d"], r["diamond_total_s"]["search_r"]
        pd = None if sd is None else (sd - S_TILDE_D) / S_TILDE_D
        pr = None if sr is None else (sr - S_TILDE_R) / S_TILDE_R
        t3.append({
            "rep": r["rep"], "search_d_s": sd, "search_r_s": sr,
            "pct_d": pd, "pct_r": pr,
            "ok_d": pd is not None and abs(pd) <= 0.05,
            "ok_r": pr is not None and abs(pr) <= 0.05,
        })
        t4.append({"rep": r["rep"], "epsilon_s": r["epsilon_s"], "above_0_5": r["epsilon_s"] > 0.5})
    return {"T1": t1, "T2": t2, "T3": t3, "T4": t4}


def rhos(pass_t: list[dict], counts: dict, pass_d: list[dict], front: dict | None) -> dict:
    c4 = counts["entry_hash_entries"] + counts["hashes_entries"]
    denom = [r["T_U_s"] - r["s_d_s"] - r["s_r_s"] - r["b_d_s"] - r["b_r_s"] for r in pass_t]
    parses = [r["stages_s"]["parse"] for r in pass_t]
    out = {
        "rho_hash": c4 / COUNTS["n1"],
        "rho_hash_predicted": 2 * (COUNTS["n0"] + COUNTS["n1"]) / COUNTS["n1"],
        "rho_parse_per_rep": [p / d for p, d in zip(parses, denom)],
        "rho_parse_ratio_of_medians": median(parses) / median(denom),
        "rho_diag_per_rep": [r["ratio"] for r in pass_d],
        "rho_diag_ratio_of_medians": median([r["diff_fast_s"] for r in pass_d]) / median([r["stages_diff_s"] for r in pass_d]),
    }
    if front and front.get("inclusion_N_rec_subset_F") and front.get("F"):
        out["rho_sigma"] = counts["sigma"] / front["F"]
    else:
        out["rho_sigma"] = None
    return out


def run_control(binary: Path, query: Path) -> dict:
    out = Path(sys.argv[1]).resolve()
    d = out / "control"
    d.mkdir()
    recs = F.read_fasta_fast(query)
    F.write_fasta(recs[:10], d / "ten.faa")
    parent = proc_status("self")
    try:
        rec = run_child(binary, ["makedb", "--in", d / "ten.faa", "--db", d / "ten", "--threads", "1"], d / "makedb.log", True)
    except (RuntimeError, OSError) as e:
        return {"separated": False, "error": str(e)}
    hwm = rec["sample"].get("VmHWM_kB")
    ru = rec["ru_maxrss_kb"]
    separated = hwm is not None and hwm < HWM_LIMIT_KB and ru > HWM_LIMIT_KB and ru > hwm
    return {
        "separated": separated,
        "VmHWM_kB": hwm,
        "VmRSS_max_kB": rec["sample"].get("VmRSS_max_kB"),
        "ru_maxrss_kb": ru,
        "parent_vmrss_kB": None if parent is None else parent[1],
        "post_exec_samples": rec["sample"].get("post_exec_samples"),
        "hwm_limit_kB": HWM_LIMIT_KB,
        "wall_s": rec["wall_s"],
    }


def memory_table(doc: dict) -> dict:
    runs = doc["memory"].get("sampler_runs") or []
    tu_m = [r["T_U_s"] for r in runs]
    tu_t = [r["T_U_s"] for r in doc["passT"]]
    overhead = None
    within = False
    if tu_m and tu_t:
        overhead = (median(tu_m) - median(tu_t)) / median(tu_t)
        within = abs(overhead) < 0.01
    roles = {}
    if doc["memory"].get("validated"):
        for role in ROLES:
            hwms, rss, joint = [], [], []
            for r in runs:
                for c in r["calls"]:
                    if c["role"] == role and c.get("VmHWM_kB") is not None:
                        hwms.append(c["VmHWM_kB"])
                        if c.get("VmRSS_max_kB") is not None:
                            rss.append(c["VmRSS_max_kB"])
                        if c.get("joint_parent_plus_child_rss_max_kB") is not None:
                            joint.append(c["joint_parent_plus_child_rss_max_kB"])
            roles[role] = {
                "median_VmHWM_kB": median(hwms) if hwms else None,
                "VmHWM_kB": hwms,
                "median_VmRSS_max_kB": median(rss) if rss else None,
                "median_joint_parent_plus_child_rss_kB": median(joint) if joint else None,
            }
        if within:
            reported = ("median VmHWM over the three sampler runs. Overhead against the pass T median is under "
                        "1 percent, so those runs were eligible to be shared with pass T. They were kept separate; "
                        "pass T timings stay timer-only.")
        else:
            reported = ("control passed, but sampler overhead was at least 1 percent of the pass T median. "
                        "Role VmHWM figures are from the sampler runs and are not pass T timings.")
    else:
        reported = "unmeasured"
        roles = {}
    return {
        "method": "post-exec /proc/<pid>/status, immediate sample then every 10 ms; last VmHWM; max VmRSS",
        "shared_with_passT": False,
        "overhead_fraction_vs_passT_median": overhead,
        "overhead_within_1pct": within,
        "reported": reported,
        "roles": roles,
        "python_ru_maxrss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "note": "Role VmHWM values are not summed into a job peak. joint_parent_plus_child_rss is a simultaneous sample during that child only.",
    }


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as e:
        print(f"{LABEL} STOP {e.kind}: {e.detail}", flush=True)
        sys.exit(2)
