#!/usr/bin/env python3
"""Registered differential qualification of selection="frontier".

selection="full" remains the default. This process passes selection="frontier"
only to the frontier indexed update. Times are one descriptive run. They are
not a speedup.

Exit 2, writing nothing into the output directory: bad arguments, missing or
unreadable REGISTERED.json, or an output directory that is missing, non-empty,
or not a fresh frontier directory. Any later failure writes result.json with
passed false and exits 1. Phase B runs only after phase_a.json has passed true.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HALO_ROOT = "/scratch1/jjt_373/halo-carc"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
PREPARED_COMMIT = "700d18b2a31fae5353c31195781c7a886f25150d"
BASE = "70824a8"
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
M8_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
N_OLD = 574627
N_NEW = 575748
TIMING_LABEL = "descriptive_single_run"
TIMING_BOUNDARY = (
    "T_complete is the outer wall of update() (mkdir through status.json) "
    "and total_s stops before status.json"
)
ASSUMPTIONS = {
    "O1": "open",
    "O8": "finite tests only",
    "O6": "global dependency undischarged",
    "run": "single run",
    "W1": "development",
    "claim": "not a 3x claim",
    "default_selection": "full; frontier is not the default",
}
FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
REGISTERED_FILES = (
    "halo/frontier.py",
    "halo/test_frontier.py",
    "halo/ri_update.py",
    "halo/ri_format.py",
    "halo/release_index.py",
    "carc/frontier/PROTOCOL.md",
    "carc/frontier/qualify.py",
)
# Protocol kill table. A mismatch is the result.
KILL = (
    ("delta", 10239),
    ("removed", 9118),
    ("n_rec", 16855),
    ("retained", 565509),
    ("runs", 8657),
    ("frontier", 16865),
    ("interior", 548644),
    ("frontier_sigma_calls", 33730),
    ("full_sigma_calls", 1131018),
    ("length_breaks", 0),
    ("identity_breaks", 0),
)
MD5_PREFIX = {
    "old": "5245b194",
    "new": "bc9d3985",
    "query": "73885735",
}
FASTA_NAMES = ("P_disc.faa", "P_q.faa", "P_rep.faa")
PREDICATES = ("I", "A", "K", "tau0", "completed")
ARM_ORDER = (
    "frontier indexed update",
    "full indexed update",
    "halo.update",
)


class Stop(Exception):
    """First failed equality. The output directory is kept."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def same_bytes(left: Path, right: Path) -> bool:
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open("rb") as a, right.open("rb") as b:
        while True:
            ca, cb = a.read(1 << 20), b.read(1 << 20)
            if ca != cb:
                return False
            if not ca:
                return True


def write_json(path: Path, payload: dict) -> None:
    text = json.dumps(payload, indent=1, sort_keys=True, ensure_ascii=True) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def repo_file(rel: str) -> Path:
    if type(rel) is not str or not rel or rel.startswith(("/", "\\")) or ".." in Path(rel).parts:
        raise Stop(f"registered path refused: {rel!r}")
    path = ROOT / rel
    if not path.is_file():
        raise Stop(f"registered path missing: {rel}")
    return path


def number(value: object, label: str) -> float:
    if type(value) is bool or type(value) not in (int, float):
        raise Stop(f"{label} is not a number")
    return float(value)


def integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise Stop(f"{label} is not an int")
    return value


def tail(data: bytes, limit: int = 4000) -> str:
    return data.decode("utf-8", errors="replace")[-limit:]


def shared_node() -> dict:
    host = subprocess.run(["hostname", "-s"], check=False, capture_output=True, text=True)
    name = (host.stdout or "").strip()
    listed = subprocess.run(["squeue", "-w", name], check=False, capture_output=True, text=True)
    return {
        "hostname": name,
        "hostname_returncode": host.returncode,
        "squeue": listed.stdout,
        "squeue_returncode": listed.returncode,
        "squeue_stderr": listed.stderr,
    }


def existing_artifacts(out: Path) -> list[str]:
    names = (
        "phase_a.json",
        "phase_a_counterexample.json",
        "phase_a/test_frontier.stdout",
        "phase_a/test_frontier.stderr",
        "phase_a/I0.idx",
        "phase_b/candidates.json",
        "phase_b/new_index.idx",
    )
    arms = ("frontier", "full", "maintained")
    files = ("status.json", "update_output.m8", "release_index.idx", "completion.json", *FASTA_NAMES)
    found = [rel for rel in names if (out / rel).is_file()]
    for arm in arms:
        for name in files:
            rel = f"phase_b/{arm}/{name}"
            if (out / rel).is_file():
                found.append(rel)
    return found


def forbidden_output(out: Path) -> bool:
    resolved = out.resolve()
    repo = ROOT.resolve()
    if resolved == repo or repo in resolved.parents:
        return True
    blocked = (
        Path(SHARED_CHECKOUT),
        Path(HALO_ROOT) / "experiments",
        Path(HALO_ROOT) / "exploratory" / "ri-14322894",
    )
    for root in blocked:
        if resolved == root or root in resolved.parents:
            return True
    return False


def independent_p0(pos: dict, digests: list, lengths: list) -> dict:
    """Positional certificate on the new-release arrays.

    s(0) = 0, s(i+1) = s(i) + L[i] + 1, t(i) = s(i) + L[i]. Retained means
    the digest is in the old position map. Runs are maximal consecutive new
    indices whose old positions increase by 1. Length and identity are
    ignored. Interior when s(k) - 16 >= s(first) and t(k) + 32 <= t(last).
    Frontier is retained minus interior.
    """
    n = len(digests)
    if len(lengths) != n:
        raise Stop(f"P0 length count {len(lengths)} differs from digest count {n}")
    s = [0] * n
    t = [0] * n
    for i in range(n):
        if i:
            s[i] = s[i - 1] + lengths[i - 1] + 1
        t[i] = s[i] + lengths[i]
    old_position: list = [None] * n
    retained: list[int] = []
    for i, digest in enumerate(digests):
        if digest in pos:
            old_position[i] = pos[digest]
            retained.append(i)
    run_of: dict[int, tuple] = {}
    run_bounds: list[tuple[int, int]] = []
    i = 0
    while i < n:
        if old_position[i] is None:
            i += 1
            continue
        first = i
        j = i
        while (
            j + 1 < n
            and old_position[j + 1] is not None
            and old_position[j + 1] == old_position[j] + 1
        ):
            j += 1
        last = j
        run_bounds.append((first, last))
        s_first = s[first]
        t_last = t[last]
        for k in range(first, last + 1):
            run_of[k] = (first, last, s_first, t_last)
        i = j + 1
    frontier: list[int] = []
    interior: list[int] = []
    for first, last in run_bounds:
        s_first = s[first]
        t_last = t[last]
        for k in range(first, last + 1):
            if s[k] - 16 >= s_first and t[k] + 32 <= t_last:
                interior.append(k)
            else:
                frontier.append(k)
    if set(frontier) & set(interior):
        raise Stop("P0 frontier and interior overlap")
    if set(frontier) | set(interior) != set(retained):
        raise Stop("P0 does not partition the retained entries")
    return {
        "frontier": frontier,
        "interior": interior,
        "runs": len(run_bounds),
        "run_of": run_of,
        "s": s,
        "t": t,
        "old_position": old_position,
        "lengths": lengths,
    }


def classify(index: int, frontier: set, interior: set) -> str:
    on_frontier = index in frontier
    on_interior = index in interior
    if on_frontier and on_interior:
        return "both"
    if on_frontier:
        return "frontier"
    if on_interior:
        return "interior"
    return "neither"


def write_counterexample(out: Path, pred: dict, fn_frontier: set, fn_interior: set, fn_runs: int, index: int | None) -> None:
    payload: dict = {
        "index": index,
        "runs_predicate": pred["runs"],
        "runs_function": fn_runs,
        "run_bounds": None,
        "s": None,
        "t": None,
        "length": None,
        "old_position": None,
    }
    if index is not None and 0 <= index < len(pred["s"]):
        info = pred["run_of"].get(index)
        if info is not None:
            first, last, s_first, t_last = info
            payload["run_bounds"] = [first, last]
            payload["s_first"] = s_first
            payload["t_last"] = t_last
        payload["s"] = pred["s"][index]
        payload["t"] = pred["t"][index]
        payload["length"] = pred["lengths"][index]
        payload["old_position"] = pred["old_position"][index]
        payload["predicate_class"] = classify(index, set(pred["frontier"]), set(pred["interior"]))
        payload["function_class"] = classify(index, fn_frontier, fn_interior)
    write_json(out / "phase_a_counterexample.json", payload)


def first_mismatch(left: list, right: list) -> int | None:
    for i, (a, b) in enumerate(zip(left, right)):
        if a != b:
            return i
    if len(left) != len(right):
        return min(len(left), len(right))
    return None


def list_reason(label: str, left: list, right: list) -> str:
    at = first_mismatch(left, right)
    if at is None:
        return f"{label} lists differ"
    if at >= len(left) or at >= len(right):
        return f"{label} length {len(left)} differs from {len(right)}"
    return f"{label} differ at {at}: {left[at]!r} vs {right[at]!r}"


def input_paths() -> dict[str, Path]:
    halo = Path(HALO_ROOT)
    qualified = halo / "exploratory" / "ri-14322894" / "w1"
    indexed = qualified / "diff" / "indexed"
    return {
        "old": halo / "inputs" / "uniprot_sprot_2026_01.fasta.gz",
        "new": halo / "inputs" / "uniprot_sprot_2026_03.fasta.gz",
        "query": halo / "transfer_20261116" / "files" / "pilots" / "pilot4b_two_axis" / "work" / "q1000.faa",
        "index": qualified / "I0.idx",
        "cache": qualified / "stock" / "S0.m8",
        "log": qualified / "stock" / "S0.log",
        "qualified_m8": indexed / "update_output.m8",
        "qualified_index": indexed / "release_index.idx",
        "qualified_dir": indexed,
    }


def check_registration(registered: dict, records: dict) -> None:
    commit = registered.get("registration_commit")
    if commit != "checkout":
        raise Stop("REGISTERED.json registration_commit must be the sentinel checkout")
    pin = registered.get("select_sets_source_sha256")
    if type(pin) is not str or not pin:
        raise Stop("REGISTERED.json missing select_sets_source_sha256")
    table = registered.get("sha256")
    if type(table) is not dict:
        raise Stop("REGISTERED.json missing sha256 object")
    missing = [rel for rel in REGISTERED_FILES if rel not in table]
    if missing:
        raise Stop("REGISTERED.json missing sha256 for " + ", ".join(missing))
    for rel, expected in FROZEN.items():
        if type(expected) is not str:
            raise Stop(f"frozen expectation for {rel} is not a string")
        got = sha256_file(repo_file(rel))
        records[rel] = {"sha256": got, "expected": expected, "equal": got == expected, "frozen": True}
        if got != expected:
            raise Stop(f"frozen hash mismatch: {rel}")
        if rel in table and table[rel] != expected:
            raise Stop(f"REGISTERED.json moved frozen hash {rel}")
    for rel, expected in table.items():
        if type(expected) is not str:
            raise Stop(f"REGISTERED sha256 for {rel} is not a string")
        if rel in FROZEN:
            continue
        got = sha256_file(repo_file(rel))
        records[rel] = {"sha256": got, "expected": expected, "equal": got == expected, "frozen": False}
        if got != expected:
            raise Stop(f"registered hash mismatch: {rel}")


def check_identities(binary: Path, paths: dict[str, Path], records: dict) -> dict[str, str]:
    if not binary.is_file():
        raise Stop(f"diamond binary missing: {binary}")
    binary_sha = sha256_file(binary)
    records["diamond"] = {"sha256": binary_sha, "expected": BIN_SHA, "equal": binary_sha == BIN_SHA}
    if binary_sha != BIN_SHA:
        raise Stop(f"binary sha256 {binary_sha}")
    md5s: dict[str, str] = {}
    for label in ("old", "new", "query"):
        path = paths[label]
        if not path.is_file():
            raise Stop(f"missing input {path}")
        digest = md5_file(path)
        md5s[label] = digest
        prefix = MD5_PREFIX[label]
        if not digest.startswith(prefix):
            raise Stop(f"{label} md5 {digest} does not start with {prefix}")
    if paths["old"].suffix != ".gz" or paths["new"].suffix != ".gz":
        raise Stop("W1 releases are not gzip FASTA")
    needed = (
        paths["index"],
        paths["cache"],
        paths["log"],
        paths["qualified_m8"],
        paths["qualified_index"],
        *(paths["qualified_dir"] / name for name in FASTA_NAMES),
    )
    for path in needed:
        if not path.is_file():
            raise Stop(f"missing qualified artifact {path}")
    qualified_m8 = sha256_file(paths["qualified_m8"])
    records["qualified_m8"] = {"sha256": qualified_m8, "expected": M8_SHA, "equal": qualified_m8 == M8_SHA}
    if qualified_m8 != M8_SHA:
        raise Stop(f"infrastructure/provenance: qualified m8 sha256 {qualified_m8}")
    return {"binary": binary_sha, "old_sha256": sha256_file(paths["old"]), "md5": md5s}


def run_unit_test(out: Path) -> dict:
    phase = out / "phase_a"
    phase.mkdir()
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(
        ["python3", "-I", "halo/test_frontier.py"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
    )
    stdout = phase / "test_frontier.stdout"
    stderr = phase / "test_frontier.stderr"
    stdout.write_bytes(proc.stdout)
    stderr.write_bytes(proc.stderr)
    return {
        "returncode": proc.returncode,
        "stdout": "phase_a/test_frontier.stdout",
        "stderr": "phase_a/test_frontier.stderr",
        "stdout_tail": tail(proc.stdout),
        "stderr_tail": tail(proc.stderr),
    }


def load_modules():
    sys.path.insert(0, str(ROOT / "engineering"))
    sys.path.insert(0, str(ROOT / "nrec"))
    sys.path.insert(0, str(ROOT / "halo"))
    import contract
    import fast_update
    import frontier
    import nrec
    import ri_format
    import ri_update
    import update as maintained_update

    return contract, fast_update, frontier, nrec, ri_format, ri_update, maintained_update


def meta_for(contract, binary: Path, cache: Path, query: Path, log: Path, old_sha: str) -> dict:
    layout = contract.check_log(log.read_text(errors="replace"), "stock")
    return {
        "binary_sha256": sha256_file(binary),
        "theta": contract.THETA_NR,
        "cache_sha256": sha256_file(cache),
        "query_sha256": sha256_file(query),
        "stock_layout": layout,
        "reference_sha256": old_sha,
        "reference_n": N_OLD,
    }


def observed_counts(full_sel: dict, front_sel: dict) -> dict[str, int]:
    return {
        "delta": len(full_sel["delta"]),
        "removed": len(full_sel["removed"]),
        "n_rec": len(full_sel["n_rec"]),
        "retained": integer(front_sel["n_retained"], "n_retained"),
        "runs": integer(front_sel["runs"], "runs"),
        "frontier": len(front_sel["frontier"]),
        "interior": len(front_sel["interior"]),
        "frontier_sigma_calls": integer(front_sel["sigma_calls"], "frontier sigma_calls"),
        "full_sigma_calls": integer(full_sel["sigma_calls"], "full sigma_calls"),
        "length_breaks": integer(front_sel["length_breaks"], "length_breaks"),
        "identity_breaks": integer(front_sel["identity_breaks"], "identity_breaks"),
    }


def compare_selectors(out: Path, loaded, digests: list, lengths: list, ri_format, frontier) -> dict:
    full_sel = ri_format.select_sets(loaded, digests, lengths)
    front_sel = frontier.select_sets_frontier(loaded, digests, lengths, before=16, after=32)
    if set(full_sel["delta"]) != set(front_sel["delta"]):
        both = set(full_sel["delta"]).symmetric_difference(set(front_sel["delta"]))
        raise Stop(f"delta sets differ; first index {min(both)}")
    removed_full = list(full_sel["removed"])
    removed_front = list(front_sel["removed"])
    if removed_full != removed_front:
        raise Stop(list_reason("removed lists", removed_full, removed_front))
    if set(full_sel["n_rec"]) != set(front_sel["n_rec"]):
        both = set(full_sel["n_rec"]).symmetric_difference(set(front_sel["n_rec"]))
        raise Stop(f"n_rec sets differ; first index {min(both)}")
    frontier_set = set(front_sel["frontier"])
    if not set(front_sel["n_rec"]) <= frontier_set:
        extra = set(front_sel["n_rec"]) - frontier_set
        raise Stop(f"n_rec is not a subset of frontier; first index {min(extra)}")
    breaks_length = integer(front_sel["length_breaks"], "length_breaks")
    breaks_identity = integer(front_sel["identity_breaks"], "identity_breaks")
    if breaks_length != 0 or breaks_identity != 0:
        raise Stop(
            "index-invariant failure: "
            f"length_breaks={breaks_length} identity_breaks={breaks_identity}; P0 not run"
        )
    pred = independent_p0(loaded.pos, digests, lengths)
    fn_frontier = frontier_set
    fn_interior = set(front_sel["interior"])
    frontier_equal = set(pred["frontier"]) == fn_frontier
    interior_equal = set(pred["interior"]) == fn_interior
    runs_equal = pred["runs"] == front_sel["runs"]
    if not (frontier_equal and interior_equal and runs_equal):
        diff = sorted((fn_frontier ^ set(pred["frontier"])) | (fn_interior ^ set(pred["interior"])))
        index = diff[0] if diff else None
        write_counterexample(out, pred, fn_frontier, fn_interior, front_sel["runs"], index)
        raise Stop(f"P0 disagreement; counterexample index {index}")
    counts = observed_counts(full_sel, front_sel)
    for name, expected in KILL:
        got = counts[name]
        if type(got) is not int or got != expected:
            raise Stop(f"kill count {name}={got}, required {expected}")
    return {
        "delta": set(full_sel["delta"]),
        "n_rec": set(full_sel["n_rec"]),
        "removed": removed_full,
        "counts": counts,
        "p0_runs": pred["runs"],
        "frontier_sha256": hashlib.sha256(",".join(map(str, sorted(fn_frontier))).encode()).hexdigest(),
        "interior_sha256": hashlib.sha256(",".join(map(str, sorted(fn_interior))).encode()).hexdigest(),
    }


def phase_a_partition(out: Path, paths: dict[str, Path], old_sha: str, mods, phase: dict) -> dict:
    phase_dir = out / "phase_a"
    print("phase A: build I0", flush=True)
    try:
        built = mods.ri_format.build_index(paths["old"], phase_dir / "I0.idx", phase_dir / "I0_scratch")
    except mods.contract.ContractError as exc:
        raise Stop(f"build_index refused: {exc}") from exc
    phase["built_index_n"] = built["n"]
    if built["n"] != N_OLD:
        raise Stop(f"infrastructure/provenance: built I0 n={built['n']}, required {N_OLD}")
    if not same_bytes(phase_dir / "I0.idx", paths["index"]):
        raise Stop("infrastructure/provenance: built I0.idx bytes differ from the qualified index")
    phase["index_bytes_equal"] = True
    try:
        loaded = mods.ri_format.load_index(
            phase_dir / "I0.idx",
            live_sha256=old_sha,
            live_suffix_gz=True,
            reference_n=N_OLD,
        )
    except mods.contract.ContractError as exc:
        raise Stop(f"infrastructure/provenance: load_index refused built I0: {exc}") from exc
    print("phase A: identity and sigma agreement", flush=True)
    started = time.perf_counter()
    records = mods.fast_update.read_fasta_fast(paths["old"])
    digests = []
    lengths = []
    for _ident, header, seq in records:
        digests.append(mods.contract.entry_hash(header, seq))
        lengths.append(len(seq))
    del records
    if len(digests) != N_OLD or loaded.n != N_OLD:
        raise Stop(f"parsed old release n={len(digests)} index n={loaded.n}, required {N_OLD}")
    if digests != list(loaded.identities) or lengths != list(loaded.lengths):
        at = first_mismatch(digests, list(loaded.identities))
        if at is None:
            at = first_mismatch(lengths, list(loaded.lengths))
        raise Stop(f"parsed old release differs from the loaded index at {at}")
    phase["identity_lengths_equal"] = True
    for j in range(N_OLD):
        parsed = mods.nrec.sigma(digests, lengths, j, 16, 32)
        indexed = mods.nrec.sigma(loaded.identities, loaded.lengths, j, 16, 32)
        if parsed != indexed:
            raise Stop(f"sigma mismatch between parsed old release and index at {j}")
    phase["sigma_agreement"] = True
    phase["sigma_positions"] = N_OLD
    phase["identity_sigma_seconds"] = time.perf_counter() - started
    phase["outside_update_timer"] = True
    phase["identity_sigma_timing_label"] = TIMING_LABEL
    del digests, lengths
    print("phase A: select_sets and frontier", flush=True)
    try:
        _raw, _new_sha, new_records = mods.ri_format.capture(paths["new"], phase_dir / "new_scratch", "new")
        _ids, new_digests, new_lengths = mods.ri_format.bind_records(new_records, "new release")
    except mods.contract.ContractError as exc:
        raise Stop(f"new release capture refused: {exc}") from exc
    del _raw, new_records, _ids
    try:
        compared = compare_selectors(out, loaded, new_digests, new_lengths, mods.ri_format, mods.frontier)
    except mods.contract.ContractError as exc:
        raise Stop(f"selector refused: {exc}") from exc
    del new_digests, new_lengths, loaded
    phase["set_equality"] = True
    phase["n_rec_subset_of_frontier"] = True
    phase["breaks_zero"] = True
    phase["p0_frontier_equal"] = True
    phase["p0_interior_equal"] = True
    phase["p0_runs_equal"] = True
    phase["p0_runs"] = compared["p0_runs"]
    phase["kill_counts"] = True
    phase["counts"] = compared["counts"]
    phase["frontier_sha256"] = compared["frontier_sha256"]
    phase["interior_sha256"] = compared["interior_sha256"]
    phase["sets"] = {
        "delta": sorted(compared["delta"]),
        "n_rec": sorted(compared["n_rec"]),
        "removed": compared["removed"],
    }
    return compared


def publication_reason(status: dict) -> str:
    reasons = status.get("reasons") or []
    return "; ".join(str(item) for item in reasons)


def require_predicates(status: dict, arm: str) -> None:
    preds = status.get("predicates")
    if type(preds) is not dict:
        raise Stop(f"{arm}: predicates missing")
    if any(preds.get(key) is not True for key in PREDICATES) or any(value is not True for value in preds.values()):
        raise Stop(f"{arm}: predicates are not all true")


def require_operations(status: dict, arm: str, sigma_calls: int) -> None:
    ops = status.get("operations")
    if type(ops) is not dict:
        raise Stop(f"{arm}: operations missing")
    if integer(ops.get("new_entry_hash"), f"{arm} new_entry_hash") != N_NEW:
        raise Stop(f"{arm}: new_entry_hash {ops.get('new_entry_hash')}, required {N_NEW}")
    if integer(ops.get("query_entry_hash"), f"{arm} query_entry_hash") != 0:
        raise Stop(f"{arm}: query_entry_hash {ops.get('query_entry_hash')}, required 0")
    if integer(ops.get("sigma_calls"), f"{arm} operations.sigma_calls") != sigma_calls:
        raise Stop(f"{arm}: operations.sigma_calls {ops.get('sigma_calls')}, required {sigma_calls}")


def require_indexed_publication(status: dict, work: Path, arm: str, mods) -> None:
    if status.get("status") != "PUBLISHED":
        raise Stop(f"{arm} status {status.get('status')}: {publication_reason(status)}")
    if integer(status.get("tripwire"), f"{arm} tripwire") != 0:
        raise Stop(f"{arm} tripwire {status.get('tripwire')}")
    require_predicates(status, arm)
    try:
        marker = mods.ri_update.load_completed(work)
    except mods.contract.ContractError as exc:
        raise Stop(f"{arm}: load_completed refused the marker: {exc}") from exc
    if type(marker) is not dict:
        raise Stop(f"{arm}: load_completed did not return the marker")


def require_status_sets(status: dict, arm: str, phase_sets: dict) -> None:
    for key in ("delta_set", "n_rec_set", "removed_set"):
        if key not in status:
            raise Stop(f"{arm} status missing {key}")
    if list(status["delta_set"]) != phase_sets["delta"]:
        raise Stop(list_reason(f"{arm} delta_set", list(status["delta_set"]), phase_sets["delta"]))
    if list(status["n_rec_set"]) != phase_sets["n_rec"]:
        raise Stop(list_reason(f"{arm} n_rec_set", list(status["n_rec_set"]), phase_sets["n_rec"]))
    if list(status["removed_set"]) != phase_sets["removed"]:
        raise Stop(list_reason(f"{arm} removed_set", list(status["removed_set"]), phase_sets["removed"]))


def selector_split(status: dict) -> dict:
    stages = status.get("stages_s")
    if type(stages) is not dict or "selection" not in stages:
        raise Stop("frontier status has no selection stage")
    stage = number(stages["selection"], "frontier selection stage")
    construction = number(status.get("frontier_build_s"), "frontier_build_s")
    signature = number(status.get("signature_s"), "signature_s")
    other = stage - construction - signature
    return {
        "construction": construction,
        "signature_comparisons": signature,
        "other": other,
        "sum": other + construction + signature,
        "frontier_selection_stage": stage,
        "sum_minus_frontier_stage": (other + construction + signature) - stage,
        "timing_label": TIMING_LABEL,
    }


def selection_stage(status: dict, arm: str) -> float:
    stages = status.get("stages_s")
    if type(stages) is not dict or "selection" not in stages:
        raise Stop(f"{arm} status has no selection stage")
    return number(stages["selection"], f"{arm} selection stage")


def run_arm(name: str, fn, doc: dict) -> dict:
    started = time.perf_counter()
    try:
        status = fn()
    except Stop:
        raise
    except Exception as exc:
        wall = time.perf_counter() - started
        doc["arms"][name] = {
            "ran": True,
            "T_complete_s": wall,
            "timing_label": TIMING_LABEL,
            "raised": f"{type(exc).__name__}: {exc}",
        }
        raise Stop(f"{name}: update() raised: {type(exc).__name__}: {exc}") from exc
    wall = time.perf_counter() - started
    if type(status) is not dict:
        doc["arms"][name] = {"ran": True, "T_complete_s": wall, "timing_label": TIMING_LABEL}
        raise Stop(f"{name}: update() did not return a dict")
    record = {
        "ran": True,
        "T_complete_s": wall,
        "total_s": status.get("total_s"),
        "status": status.get("status"),
        "timing_label": TIMING_LABEL,
    }
    stages = status.get("stages_s")
    if type(stages) is dict and "selection" in stages:
        record["selection_stage_s"] = stages["selection"]
    doc["arms"][name] = record
    number(status.get("total_s"), f"{name} total_s")
    return status


def require_fastas(paths: dict[str, Path], works: dict[str, Path]) -> dict:
    compared = {}
    for name in FASTA_NAMES:
        qualified = paths["qualified_dir"] / name
        for arm, work in works.items():
            if not same_bytes(work / name, qualified):
                raise Stop(f"{name} bytes differ for {arm}")
        compared[name] = True
    return compared


def require_m8(works: dict[str, Path], paths: dict[str, Path]) -> dict[str, str]:
    shas = {}
    first = None
    for arm, work in works.items():
        path = work / "update_output.m8"
        if first is None:
            first = path
        elif not same_bytes(path, first):
            raise Stop(f"m8 bytes differ for {arm}")
        if not same_bytes(path, paths["qualified_m8"]):
            raise Stop(f"m8 bytes differ from the qualified m8 for {arm}")
        shas[arm] = sha256_file(path)
        if shas[arm] != M8_SHA:
            raise Stop(f"{arm} m8 sha256 {shas[arm]}")
    return shas


def require_next_indexes(out: Path, paths: dict[str, Path], works: dict[str, Path], ri_format) -> dict:
    frontier_idx = works["frontier"] / "release_index.idx"
    full_idx = works["full"] / "release_index.idx"
    if not same_bytes(frontier_idx, full_idx):
        raise Stop("next indexes differ")
    fresh = out / "phase_b" / "new_index.idx"
    built = ri_format.build_index(paths["new"], fresh, out / "phase_b" / "new_index_scratch")
    if not same_bytes(frontier_idx, fresh) or not same_bytes(full_idx, fresh):
        raise Stop("next index differs from build_index of the new release")
    return {"n": built["n"], "bytes": built["bytes"], "byte_equal": True}


def candidates_sha(rows: list) -> str:
    blob = json.dumps(rows, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(blob).hexdigest()


def require_candidates(out: Path, statuses: dict[str, dict]) -> dict:
    rows = {}
    for arm, status in statuses.items():
        if "candidates" not in status:
            raise Stop(f"{arm} status missing candidates")
        rows[arm] = list(status["candidates"])
    if rows["frontier"] != rows["full"]:
        raise Stop(list_reason("candidate lists frontier/full", rows["frontier"], rows["full"]))
    if rows["frontier"] != rows["maintained"]:
        raise Stop(list_reason("candidate lists frontier/maintained", rows["frontier"], rows["maintained"]))
    write_json(out / "phase_b" / "candidates.json", {"candidates": rows["frontier"]})
    return {
        "equal": True,
        "n": len(rows["frontier"]),
        "sha256": candidates_sha(rows["frontier"]),
    }


def phase_summary(phase: dict) -> dict:
    keys = (
        "passed",
        "reason",
        "unit_test_returncode",
        "stdout",
        "stderr",
        "source_pin_equal",
        "index_bytes_equal",
        "identity_lengths_equal",
        "sigma_agreement",
        "sigma_positions",
        "identity_sigma_seconds",
        "outside_update_timer",
        "identity_sigma_timing_label",
        "set_equality",
        "n_rec_subset_of_frontier",
        "breaks_zero",
        "p0_frontier_equal",
        "p0_interior_equal",
        "p0_runs_equal",
        "p0_runs",
        "kill_counts",
        "counts",
        "frontier_sha256",
        "interior_sha256",
        "built_index_n",
    )
    return {key: phase[key] for key in keys if key in phase}


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: qualify.py OUT DIAMOND", file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    registered_path = ROOT / "carc" / "frontier" / "REGISTERED.json"
    if not registered_path.is_file():
        print("carc/frontier/REGISTERED.json is missing", file=sys.stderr)
        return 2
    try:
        registered = json.loads(registered_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"REGISTERED.json is unreadable: {exc}", file=sys.stderr)
        return 2
    if type(registered) is not dict:
        print("REGISTERED.json is not an object", file=sys.stderr)
        return 2
    if not out.is_dir() or any(out.iterdir()) or forbidden_output(out):
        print("output directory must exist, be empty, and be a fresh frontier directory", file=sys.stderr)
        return 2
    if os.environ.get("HALO_ROOT") != HALO_ROOT:
        print(f"HALO_ROOT must be {HALO_ROOT}", file=sys.stderr)
        return 2

    doc: dict = {
        "passed": False,
        "reason": None,
        "job_id": os.environ.get("SLURM_JOB_ID"),
        "registration_commit": registered.get("registration_commit"),
        "prepared_commit": PREPARED_COMMIT,
        "base": BASE,
        "binary_sha256": None,
        "theta_source": "contract.THETA_NR",
        "theta": None,
        "arm_order": list(ARM_ORDER),
        "selection_argument": {
            "frontier": "frontier",
            "full": "default",
            "maintained": "halo.update has no selection argument",
        },
        "phase_a": {"started": False},
        "set_comparisons": {},
        "file_sha256": {},
        "call_counts": {},
        "selector_components": None,
        "selection_stages": None,
        "arms": {
            "frontier": {"ran": False},
            "full": {"ran": False},
            "maintained": {"ran": False},
        },
        "timing_label": TIMING_LABEL,
        "timing_boundary": TIMING_BOUNDARY,
        "shared_node": None,
        "assumptions": ASSUMPTIONS,
        "maintained_set_fields": (
            "halo.update has no delta_set, n_rec_set, or removed_set; delta and n_rec are counts"
        ),
    }

    def save() -> None:
        doc["artifacts"] = existing_artifacts(out)
        try:
            write_json(out / "result.json", doc)
        except (OSError, TypeError, ValueError) as exc:
            print(f"could not write result.json: {exc}", file=sys.stderr)

    phase: dict = {"passed": False}
    try:
        doc["shared_node"] = shared_node()
        head = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=False, capture_output=True, text=True,
        )
        doc["checkout_commit"] = (head.stdout or "").strip()
        if head.returncode != 0 or not doc["checkout_commit"]:
            raise Stop(f"checkout commit unavailable: {head.stderr.strip()}")
        check_registration(registered, doc["file_sha256"])
        doc["registration_commit"] = doc["checkout_commit"]
        paths = input_paths()
        identities = check_identities(binary, paths, doc["file_sha256"])
        doc["binary_sha256"] = identities["binary"]
        doc["input_md5"] = identities["md5"]
        doc["old_sha256"] = identities["old_sha256"]
        save()

        print("phase A: unit test", flush=True)
        tested = run_unit_test(out)
        phase.update({
            "unit_test_returncode": tested["returncode"],
            "stdout": tested["stdout"],
            "stderr": tested["stderr"],
        })
        doc["phase_a"] = phase_summary(phase)
        if tested["returncode"] != 0:
            phase["stdout_tail"] = tested["stdout_tail"]
            phase["stderr_tail"] = tested["stderr_tail"]
            phase["reason"] = f"halo/test_frontier.py exited {tested['returncode']}"
            write_json(out / "phase_a.json", phase)
            doc["phase_a"] = phase_summary(phase)
            raise Stop(phase["reason"])

        contract, fast_update, frontier, nrec, ri_format, ri_update, maintained_update = load_modules()

        class Mods:
            pass

        mods = Mods()
        mods.contract = contract
        mods.fast_update = fast_update
        mods.frontier = frontier
        mods.nrec = nrec
        mods.ri_format = ri_format
        mods.ri_update = ri_update
        mods.maintained = maintained_update
        doc["theta"] = list(contract.THETA_NR)
        source_sha = hashlib.sha256(inspect.getsource(ri_format.select_sets).encode()).hexdigest()
        expected_pin = registered["select_sets_source_sha256"]
        doc["select_sets_source_sha256"] = {
            "sha256": source_sha,
            "expected": expected_pin,
            "equal": source_sha == expected_pin,
        }
        if source_sha != expected_pin:
            phase["source_pin_equal"] = False
            phase["reason"] = "select_sets source sha256 differs from REGISTERED"
            write_json(out / "phase_a.json", phase)
            doc["phase_a"] = phase_summary(phase)
            raise Stop(phase["reason"])
        phase["source_pin_equal"] = True

        compared = phase_a_partition(out, paths, identities["old_sha256"], mods, phase)
        phase["passed"] = True
        phase["reason"] = None
        write_json(out / "phase_a.json", phase)
        recorded = json.loads((out / "phase_a.json").read_text(encoding="utf-8"))
        if recorded.get("passed") is not True:
            raise Stop("phase_a.json did not record passed=true")
        doc["phase_a"] = phase_summary(phase)
        doc["set_comparisons"].update({
            "phase_a_delta": True,
            "phase_a_removed_list": True,
            "phase_a_n_rec": True,
            "phase_a_n_rec_subset_of_frontier": True,
            "phase_a_p0_frontier": True,
            "phase_a_p0_interior": True,
            "phase_a_p0_runs": True,
        })
        doc["call_counts"].update({
            "phase_a_frontier_sigma_calls": compared["counts"]["frontier_sigma_calls"],
            "phase_a_full_sigma_calls": compared["counts"]["full_sigma_calls"],
        })
        save()

        print("phase B: cache metadata", flush=True)
        try:
            meta = meta_for(contract, binary, paths["cache"], paths["query"], paths["log"], identities["old_sha256"])
        except contract.ContractError as exc:
            raise Stop(f"cache metadata: {exc}") from exc
        if meta["binary_sha256"] != BIN_SHA or meta["theta"] is not contract.THETA_NR:
            raise Stop("cache metadata was not built from this binary and contract.THETA_NR")
        if meta["reference_n"] != N_OLD or meta["reference_sha256"] != identities["old_sha256"]:
            raise Stop("cache metadata reference does not match the old release")
        common = {
            "diamond": binary,
            "old_fasta": paths["old"],
            "new_fasta": paths["new"],
            "query": paths["query"],
            "cache": paths["cache"],
            "cache_meta": meta,
            "theta": contract.THETA_NR,
        }
        phase_sets = {
            "delta": sorted(compared["delta"]),
            "n_rec": sorted(compared["n_rec"]),
            "removed": compared["removed"],
        }
        works = {
            "frontier": out / "phase_b" / "frontier",
            "full": out / "phase_b" / "full",
            "maintained": out / "phase_b" / "maintained",
        }

        print("phase B: frontier indexed update", flush=True)
        frontier_status = run_arm(
            "frontier",
            lambda: ri_update.update(
                index=paths["index"],
                work=works["frontier"],
                selection="frontier",
                **common,
            ),
            doc,
        )
        require_indexed_publication(frontier_status, works["frontier"], "frontier", mods)
        doc["selector_components"] = selector_split(frontier_status)
        if frontier_status.get("selection") != "frontier":
            raise Stop(f"frontier status selection is {frontier_status.get('selection')!r}")
        if integer(frontier_status.get("sigma_calls"), "frontier sigma_calls") != 33730:
            raise Stop(f"frontier sigma_calls {frontier_status.get('sigma_calls')}")
        if integer(frontier_status.get("frontier_entries"), "frontier_entries") != 16865:
            raise Stop(f"frontier_entries {frontier_status.get('frontier_entries')}")
        if integer(frontier_status.get("length_breaks"), "frontier length_breaks") != 0:
            raise Stop(f"frontier length_breaks {frontier_status.get('length_breaks')}")
        if integer(frontier_status.get("identity_breaks"), "frontier identity_breaks") != 0:
            raise Stop(f"frontier identity_breaks {frontier_status.get('identity_breaks')}")
        require_operations(frontier_status, "frontier", 33730)
        require_status_sets(frontier_status, "frontier", phase_sets)
        doc["call_counts"].update({
            "frontier_sigma_calls": 33730,
            "frontier_new_entry_hash": N_NEW,
            "frontier_query_entry_hash": 0,
        })
        save()

        print("phase B: full indexed update", flush=True)
        full_status = run_arm(
            "full",
            lambda: ri_update.update(index=paths["index"], work=works["full"], **common),
            doc,
        )
        require_indexed_publication(full_status, works["full"], "full", mods)
        full_stage = selection_stage(full_status, "full")
        doc["selector_components"]["full_selection_stage"] = full_stage
        doc["selection_stages"] = {
            "frontier": doc["selector_components"]["frontier_selection_stage"],
            "full": full_stage,
            "timing_label": TIMING_LABEL,
        }
        if "selection" in full_status:
            raise Stop("full status contains selection")
        if integer(full_status.get("sigma_calls"), "full sigma_calls") != 1131018:
            raise Stop(f"full sigma_calls {full_status.get('sigma_calls')}")
        require_operations(full_status, "full", 1131018)
        require_status_sets(full_status, "full", phase_sets)
        if list(frontier_status["delta_set"]) != list(full_status["delta_set"]):
            raise Stop("indexed delta sets differ")
        if list(frontier_status["n_rec_set"]) != list(full_status["n_rec_set"]):
            raise Stop("indexed n_rec sets differ")
        if list(frontier_status["removed_set"]) != list(full_status["removed_set"]):
            raise Stop("indexed removed lists differ")
        doc["call_counts"].update({
            "full_sigma_calls": 1131018,
            "full_new_entry_hash": N_NEW,
            "full_query_entry_hash": 0,
        })
        doc["set_comparisons"].update({
            "indexed_delta": True,
            "indexed_n_rec": True,
            "indexed_removed_list": True,
            "indexed_match_phase_a_select_sets": True,
        })
        save()

        print("phase B: maintained update", flush=True)
        maintained_status = run_arm(
            "maintained",
            lambda: maintained_update.update(work=works["maintained"], **common),
            doc,
        )
        if maintained_status.get("status") != "PUBLISHED":
            raise Stop(f"maintained status {maintained_status.get('status')}: {publication_reason(maintained_status)}")
        if integer(maintained_status.get("tripwire"), "maintained tripwire") != 0:
            raise Stop(f"maintained tripwire {maintained_status.get('tripwire')}")
        require_predicates(maintained_status, "maintained")
        if integer(maintained_status.get("delta"), "maintained delta") != 10239:
            raise Stop(f"maintained delta {maintained_status.get('delta')}")
        if integer(maintained_status.get("n_rec"), "maintained n_rec") != 16855:
            raise Stop(f"maintained n_rec {maintained_status.get('n_rec')}")
        for key in ("delta_set", "n_rec_set", "removed_set"):
            if key in maintained_status:
                raise Stop(f"maintained status has {key}")
        doc["set_comparisons"]["maintained_delta_count"] = 10239
        doc["set_comparisons"]["maintained_n_rec_count"] = 16855
        doc["set_comparisons"]["maintained_has_set_fields"] = False
        save()

        statuses = {
            "frontier": frontier_status,
            "full": full_status,
            "maintained": maintained_status,
        }
        doc["set_comparisons"]["candidates"] = require_candidates(out, statuses)
        doc["byte_comparisons"] = {"fasta": require_fastas(paths, works)}
        doc["m8_sha256"] = require_m8(works, paths)
        doc["next_index"] = require_next_indexes(out, paths, works, ri_format)
        doc["passed"] = True
        doc["reason"] = None
        save()
        print("passed=true", flush=True)
        return 0
    except Stop as exc:
        doc["passed"] = False
        doc["reason"] = str(exc)
        if phase.get("passed") is not True and "unit_test_returncode" in phase:
            phase["passed"] = False
            phase["reason"] = str(exc)
            if not (out / "phase_a.json").is_file():
                write_json(out / "phase_a.json", phase)
            doc["phase_a"] = phase_summary(phase)
        save()
        print(str(exc), file=sys.stderr)
        return 1
    except Exception:
        doc["passed"] = False
        doc["reason"] = traceback.format_exc()
        if phase.get("passed") is not True and "unit_test_returncode" in phase and not (out / "phase_a.json").is_file():
            phase["passed"] = False
            phase["reason"] = doc["reason"]
            try:
                write_json(out / "phase_a.json", phase)
            except (OSError, TypeError, ValueError) as exc:
                print(f"could not write phase_a.json: {exc}", file=sys.stderr)
        if "unit_test_returncode" in phase:
            doc["phase_a"] = phase_summary(phase)
        save()
        print(doc["reason"], file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
