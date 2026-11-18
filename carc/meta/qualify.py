#!/usr/bin/env python3
"""Draft qualification for one schema-2 full-selection update.

Not a speedup. Exit 2, writing nothing into the output directory, when
REGISTERED.json is missing or unreadable, the clone is the shared checkout,
or the output directory is not a fresh exploratory/meta-v2-* directory.
A later failure writes result.json with passed false and exits 1.
Phase B runs only after Phase A has passed.

This driver has not been executed.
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
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
M8_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
N_OLD = 574627
N_NEW = 575748
W1_DELTA = 10239
W1_REMOVED = 9118
W1_NREC = 16855
W1_SIGMA = 1131018
TIMING_LABEL = "exploratory_single_run"
FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
REGISTERED_FILES = (
    "halo/meta_v2.py",
    "halo/meta_update.py",
    "halo/test_meta_v2.py",
    "halo/ri_format.py",
    "halo/ri_update.py",
    "halo/contract.py",
    "halo/update.py",
    "nrec/nrec.py",
    "engineering/fast_update.py",
    "carc/meta/PROTOCOL.md",
    "carc/meta/qualify.py",
    "carc/jobs/meta_v2.sbatch",
    "research/perf/META_V2.md",
)
MD5 = {
    "old": "5245b19456d9a063b13c46602269bc5f",
    "new": "bc9d398533e6df582b563c6c03093bd0",
    "query": "73885735a402007a416ddcc7ef8b694a",
}
FASTA_NAMES = ("P_disc.faa", "P_q.faa", "P_rep.faa")
METADATA_STAGES = ("load", "scan", "selection", "publish")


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
            chunk_a = a.read(1 << 20)
            chunk_b = b.read(1 << 20)
            if chunk_a != chunk_b:
                return False
            if not chunk_a:
                return True


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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


def integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise Stop(f"{label} is not an int")
    return value


def number(value: object, label: str) -> float:
    if type(value) is bool or type(value) not in (int, float):
        raise Stop(f"{label} is not a number")
    return float(value)


def tail(data: bytes, limit: int = 4000) -> str:
    return data.decode("utf-8", errors="replace")[-limit:]


def first_mismatch(left, right):
    if isinstance(left, set) or isinstance(right, set):
        both = set(left).symmetric_difference(set(right))
        return None if not both else min(both)
    for i, (a, b) in enumerate(zip(left, right)):
        if a != b:
            return i
    if len(left) != len(right):
        return min(len(left), len(right))
    return None


def require_equal_list(label: str, got, expect) -> None:
    at = first_mismatch(got, expect)
    if at is not None:
        raise Stop(f"{label} differ at {at}: length {len(got)} vs {len(expect)}")


def input_paths() -> dict[str, Path]:
    halo = Path(HALO_ROOT)
    qualified = halo / "exploratory" / "ri-14322894" / "w1"
    indexed = qualified / "diff" / "indexed"
    return {
        "old": halo / "inputs" / "uniprot_sprot_2026_01.fasta.gz",
        "new": halo / "inputs" / "uniprot_sprot_2026_03.fasta.gz",
        "query": halo / "transfer_20261116" / "files" / "pilots" / "pilot4b_two_axis" / "work" / "q1000.faa",
        "cache": qualified / "stock" / "S0.m8",
        "log": qualified / "stock" / "S0.log",
        "qualified_m8": indexed / "update_output.m8",
        "qualified_index": indexed / "release_index.idx",
        "qualified_dir": indexed,
    }


def refuse_checkout() -> str | None:
    code = os.environ.get("HALO_META")
    if not code:
        return "HALO_META is unset"
    try:
        resolved = Path(code).resolve()
    except OSError as exc:
        return f"HALO_META: {exc}"
    if not resolved.is_dir():
        return "HALO_META is not a directory"
    shared = Path(SHARED_CHECKOUT)
    shared_resolved = shared.resolve() if shared.exists() else shared
    if resolved == shared or resolved == shared_resolved:
        return "HALO_META is the shared checkout"
    root = ROOT.resolve()
    if root == shared or root == shared_resolved:
        return "qualify.py is running from the shared checkout"
    if root != resolved:
        return "HALO_META is not the tree that contains qualify.py"
    return None


def refuse_output(out: Path) -> str | None:
    if not out.is_dir():
        return "output directory does not exist"
    if any(out.iterdir()):
        return "output directory is not empty"
    try:
        resolved = out.resolve()
    except OSError as exc:
        return str(exc)
    exploratory = Path(HALO_ROOT) / "exploratory"
    if exploratory.exists():
        exploratory = exploratory.resolve()
    if resolved.parent != exploratory:
        return "output directory is not under exploratory"
    if not resolved.name.startswith("meta-v2-"):
        return "output directory name must start with meta-v2-"
    blocked = (
        Path(SHARED_CHECKOUT),
        Path(HALO_ROOT) / "experiments",
    )
    for root in blocked:
        if resolved == root or root in resolved.parents:
            return "refusing the shared checkout or experiments"
    if ROOT.resolve() in resolved.parents or resolved == ROOT.resolve():
        return "refusing to write inside the clone"
    return None


def check_registration(registered: dict, records: dict) -> None:
    table = registered.get("sha256")
    if type(table) is not dict:
        raise Stop("REGISTERED.json missing sha256 object")
    missing = [rel for rel in REGISTERED_FILES if rel not in table]
    if missing:
        raise Stop("REGISTERED.json missing sha256 for " + ", ".join(missing))
    pin = registered.get("select_sets_source_sha256")
    if type(pin) is not str or len(pin) != 64:
        raise Stop("REGISTERED.json missing select_sets_source_sha256")
    for rel, expected in FROZEN.items():
        got = sha256_file(repo_file(rel))
        records[rel] = {"sha256": got, "expected": expected, "equal": got == expected, "frozen": True}
        if got != expected:
            raise Stop(f"frozen hash mismatch: {rel}")
        if table.get(rel) != expected:
            raise Stop(f"REGISTERED.json moved frozen hash {rel}")
    for rel in REGISTERED_FILES:
        if rel in FROZEN:
            continue
        expected = table[rel]
        if type(expected) is not str:
            raise Stop(f"REGISTERED sha256 for {rel} is not a string")
        got = sha256_file(repo_file(rel))
        records[rel] = {"sha256": got, "expected": expected, "equal": got == expected, "frozen": False}
        if got != expected:
            raise Stop(f"registered hash mismatch: {rel}")
    records["select_sets_source_sha256"] = pin


def check_inputs(binary: Path, paths: dict[str, Path], records: dict) -> dict[str, str]:
    if not binary.is_file():
        raise Stop(f"diamond binary missing: {binary}")
    binary_sha = sha256_file(binary)
    records["diamond"] = {"sha256": binary_sha, "expected": BIN_SHA, "equal": binary_sha == BIN_SHA}
    if binary_sha != BIN_SHA:
        raise Stop(f"binary sha256 {binary_sha}")
    md5s: dict[str, str] = {}
    for label, expected in MD5.items():
        path = paths[label]
        if not path.is_file():
            raise Stop(f"missing input {path}")
        digest = md5_file(path)
        md5s[label] = digest
        if digest != expected:
            raise Stop(f"{label} md5 {digest}")
    if paths["old"].suffix != ".gz" or paths["new"].suffix != ".gz":
        raise Stop("W1 releases are not gzip FASTA")
    needed = (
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
        raise Stop(f"qualified m8 sha256 {qualified_m8}")
    return {"binary": binary_sha, "md5": md5s}


def run_unit_test(out: Path) -> dict:
    phase = out / "phase_a"
    phase.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(
        ["python3", "-I", "halo/test_meta_v2.py"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
    )
    (phase / "test_meta_v2.stdout").write_bytes(proc.stdout)
    (phase / "test_meta_v2.stderr").write_bytes(proc.stderr)
    return {
        "returncode": proc.returncode,
        "stdout": "phase_a/test_meta_v2.stdout",
        "stderr": "phase_a/test_meta_v2.stderr",
        "stdout_tail": tail(proc.stdout),
        "stderr_tail": tail(proc.stderr),
    }


def load_modules():
    sys.path.insert(0, str(ROOT / "engineering"))
    sys.path.insert(0, str(ROOT / "nrec"))
    sys.path.insert(0, str(ROOT / "halo"))
    import contract
    import fast_update
    import meta_update
    import meta_v2
    import ri_format

    return contract, fast_update, meta_v2, meta_update, ri_format


def logical_arrays(records, digest_of) -> tuple[list[str], list[bytes], list[int]]:
    identifiers = []
    digests = []
    lengths = []
    for ident, header, seq in records:
        identifiers.append(ident)
        digests.append(digest_of(header, seq))
        lengths.append(len(seq))
    return identifiers, digests, lengths


def require_records(label: str, got, qualified) -> None:
    if len(got) != len(qualified):
        raise Stop(f"{label} record count {len(got)} != {len(qualified)}")
    for i, (left, right) in enumerate(zip(got, qualified)):
        if left != right:
            raise Stop(f"{label} record {i} differs")


def meta_for(contract, binary: Path, cache: Path, query: Path, log: Path, old_sha: str) -> dict:
    layout = contract.check_log(log.read_text(encoding="utf-8", errors="replace"), "stock")
    return {
        "binary_sha256": sha256_file(binary),
        "theta": contract.THETA_NR,
        "cache_sha256": sha256_file(cache),
        "query_sha256": sha256_file(query),
        "stock_layout": layout,
        "reference_sha256": old_sha,
        "reference_n": N_OLD,
    }


def phase_a(out: Path, paths: dict[str, Path], mods, doc: dict) -> dict:
    contract, fast_update, meta_v2, meta_update, ri_format = mods
    phase = out / "phase_a"
    phase.mkdir(parents=True, exist_ok=True)
    update_src = inspect.getsource(meta_update.update)
    if "ri_format.select_sets(" not in update_src:
        raise Stop("meta_update does not call select_sets")
    if "select_sets_frontier" in update_src or "replay_strategy" in update_src:
        raise Stop("meta_update is not full selection only")
    pin = hashlib.sha256(inspect.getsource(ri_format.select_sets).encode("utf-8")).hexdigest()
    if pin != doc["registered_pin"]:
        raise Stop("select_sets source pin mismatch")

    print("phase A: unit tests", flush=True)
    unit = run_unit_test(out)
    doc["phase_a_unit"] = {"returncode": unit["returncode"]}
    if unit["returncode"] != 0:
        raise Stop(f"unit tests failed: {unit['stderr_tail'][-500:]}")

    print("phase A: schema-2 setup", flush=True)
    started = time.perf_counter()
    raw_old = paths["old"].read_bytes()
    built = meta_v2.build_schema2(
        raw_old,
        gzip_suffix=True,
        out=phase / "E0.idx",
        scratch=phase / "E0_scratch",
    )
    setup_s = time.perf_counter() - started
    doc["setup_s"] = setup_s
    old_sha = hashlib.sha256(raw_old).hexdigest()
    if built["source_sha256"] != old_sha:
        raise Stop("setup source hash is not the buffer that was parsed")
    if integer(built["n"], "setup n") != N_OLD:
        raise Stop(f"setup n {built['n']}")

    print("phase A: logical compare", flush=True)
    compared = time.perf_counter()
    qualified_old = fast_update.read_fasta_fast(paths["old"])
    parsed_old = meta_v2.parse_captured(raw_old, gzip_suffix=True)
    require_records("old release", parsed_old, qualified_old)
    if len(qualified_old) != N_OLD:
        raise Stop(f"old release length {len(qualified_old)}")
    old_ids, old_digests, old_lengths = logical_arrays(qualified_old, contract.entry_hash)
    parsed_ids, parsed_digests, parsed_lengths = logical_arrays(parsed_old, meta_v2.entry_digest)
    require_equal_list("old identifiers", parsed_ids, old_ids)
    require_equal_list("old identities", parsed_digests, old_digests)
    require_equal_list("old lengths", parsed_lengths, old_lengths)
    loaded = meta_v2.load_schema2(
        built["path"], live_sha256=old_sha, live_suffix_gz=True, reference_n=N_OLD,
    )
    require_equal_list("loaded old identifiers", loaded.ids, old_ids)
    require_equal_list("loaded old identities", loaded.identities, old_digests)
    require_equal_list("loaded old lengths", loaded.lengths, old_lengths)

    raw_new = paths["new"].read_bytes()
    new_sha = hashlib.sha256(raw_new).hexdigest()
    qualified_new = fast_update.read_fasta_fast(paths["new"])
    parsed_new = meta_v2.parse_captured(raw_new, gzip_suffix=True)
    require_records("new release", parsed_new, qualified_new)
    if len(qualified_new) != N_NEW:
        raise Stop(f"new release length {len(qualified_new)}")
    new_ids, new_digests, new_lengths = logical_arrays(qualified_new, contract.entry_hash)
    scan_ids, scan_digests, scan_lengths = logical_arrays(parsed_new, meta_v2.entry_digest)
    require_equal_list("new identifiers", scan_ids, new_ids)
    require_equal_list("new identities", scan_digests, new_digests)
    require_equal_list("new lengths", scan_lengths, new_lengths)
    logical_compare_s = time.perf_counter() - compared

    pos = {}
    for i, digest in enumerate(old_digests):
        if digest in pos:
            raise Stop(f"qualified old digest repeated at {pos[digest]} and {i}")
        pos[digest] = i
    schema1 = ri_format.ReleaseIndex(old_digests, old_lengths, pos, old_sha, True, N_OLD)
    from_schema2 = ri_format.select_sets(loaded, new_digests, new_lengths)
    from_schema1 = ri_format.select_sets(schema1, new_digests, new_lengths)
    if set(from_schema2["delta"]) != set(from_schema1["delta"]):
        raise Stop("delta sets differ")
    if list(from_schema2["removed"]) != list(from_schema1["removed"]):
        raise Stop("removed lists differ")
    if set(from_schema2["n_rec"]) != set(from_schema1["n_rec"]):
        raise Stop("n_rec sets differ")
    if len(from_schema1["delta"]) != W1_DELTA:
        raise Stop(f"delta count {len(from_schema1['delta'])}")
    if len(from_schema1["removed"]) != W1_REMOVED:
        raise Stop(f"removed count {len(from_schema1['removed'])}")
    if len(from_schema1["n_rec"]) != W1_NREC:
        raise Stop(f"n_rec count {len(from_schema1['n_rec'])}")
    if integer(from_schema1["sigma_calls"], "sigma_calls") != W1_SIGMA:
        raise Stop(f"sigma_calls {from_schema1['sigma_calls']}")
    if integer(from_schema2["sigma_calls"], "schema-2 sigma_calls") != W1_SIGMA:
        raise Stop(f"schema-2 sigma_calls {from_schema2['sigma_calls']}")

    summary = {
        "passed": True,
        "reason": None,
        "unit_test_returncode": 0,
        "setup_s": setup_s,
        "logical_compare_s": logical_compare_s,
        "timing_label": TIMING_LABEL,
        "n_old": N_OLD,
        "n_new": N_NEW,
        "delta": W1_DELTA,
        "removed": W1_REMOVED,
        "n_rec": W1_NREC,
        "sigma_calls": W1_SIGMA,
        "old_sha256": old_sha,
        "new_sha256": new_sha,
        "index": "phase_a/E0.idx",
    }
    write_json(phase / "phase_a.json", summary)
    doc["logical_compare_s"] = logical_compare_s
    doc["old_sha256"] = old_sha
    doc["new_sha256"] = new_sha
    doc["phase_a"] = summary
    return {
        "index": phase / "E0.idx",
        "old_sha256": old_sha,
        "new_sha256": new_sha,
        "new_ids": new_ids,
        "new_digests": new_digests,
        "new_lengths": new_lengths,
        "delta": sorted(from_schema1["delta"]),
        "removed": list(from_schema1["removed"]),
        "n_rec": sorted(from_schema1["n_rec"]),
        "setup_s": setup_s,
    }


def metadata_seconds(status: dict) -> tuple[float, dict]:
    stages = status.get("stages_s")
    if type(stages) is not dict:
        raise Stop("status has no stages_s")
    parts = {}
    for name in METADATA_STAGES:
        if name not in stages:
            raise Stop(f"status has no {name} stage")
        parts[name] = number(stages[name], name)
    return sum(parts.values()), parts


def phase_b(out: Path, paths: dict[str, Path], binary: Path, mods, prepared: dict, doc: dict) -> None:
    contract, _fast_update, meta_v2, meta_update, ri_format = mods
    print("phase B: meta_update", flush=True)
    work = out / "phase_b" / "meta"
    if work.exists():
        raise Stop("phase B work directory already exists")
    meta = meta_for(
        contract, binary, paths["cache"], paths["query"], paths["log"], prepared["old_sha256"],
    )
    if meta["theta"] != contract.THETA_NR:
        raise Stop("driver theta is not contract.THETA_NR")
    started = time.perf_counter()
    try:
        status = meta_update.update(
            diamond=binary,
            old_fasta=paths["old"],
            index=prepared["index"],
            new_fasta=paths["new"],
            query=paths["query"],
            cache=paths["cache"],
            cache_meta=meta,
            work=work,
            theta=contract.THETA_NR,
        )
    except Exception as exc:
        doc["T_complete_s"] = time.perf_counter() - started
        raise Stop(f"meta_update raised: {type(exc).__name__}: {exc}") from exc
    t_complete = time.perf_counter() - started
    doc["T_complete_s"] = t_complete
    doc["timing_label"] = TIMING_LABEL
    doc["speedup_claimed"] = False
    doc["entry_digest_saving"] = "unmeasured"
    if type(status) is not dict:
        raise Stop("meta_update did not return a dict")
    doc["total_s"] = status.get("total_s")
    stages = status.get("stages_s")
    if type(stages) is dict and all(name in stages for name in METADATA_STAGES):
        t_metadata, parts = metadata_seconds(status)
        doc["T_metadata_s"] = t_metadata
        doc["T_metadata_parts_s"] = parts
    if status.get("status") != "PUBLISHED":
        raise Stop(f"status {status.get('status')}: {status.get('reasons')}")
    if integer(status.get("tripwire"), "tripwire") != 0:
        raise Stop(f"tripwire {status.get('tripwire')}")
    if status.get("index_schema") != 2:
        raise Stop("status index_schema is not 2")
    absent = (
        "selection",
        "frontier",
        "frontier_entries",
        "interior",
        "interior_entries",
        "runs",
        "length_breaks",
        "identity_breaks",
        "grouping",
        "groups",
    )
    carried = [key for key in absent if key in status]
    if carried:
        raise Stop("status carries " + ", ".join(carried))
    predicates = status.get("predicates")
    if type(predicates) is not dict or not all(predicates.get(name) is True for name in ("I", "A", "K", "tau0", "completed")):
        raise Stop(f"predicates {predicates}")
    operations = status.get("operations")
    if type(operations) is not dict:
        raise Stop("status has no operations")
    if operations.get("old_release_parsed") is not False:
        raise Stop("old release was parsed")
    if integer(operations.get("query_entry_hash"), "query_entry_hash") != 0:
        raise Stop("query was entry-hashed")
    if integer(operations.get("new_entry_hash"), "new_entry_hash") != N_NEW:
        raise Stop(f"new_entry_hash {operations.get('new_entry_hash')}")
    if integer(status.get("sigma_calls"), "sigma_calls") != W1_SIGMA:
        raise Stop(f"sigma_calls {status.get('sigma_calls')}")
    if list(status.get("delta_set")) != prepared["delta"]:
        raise Stop("delta_set differs from phase A")
    if list(status.get("n_rec_set")) != prepared["n_rec"]:
        raise Stop("n_rec_set differs from phase A")
    if list(status.get("removed_set")) != prepared["removed"]:
        raise Stop("removed_set differs from phase A")
    if status.get("theta") != contract.THETA_NR:
        raise Stop("published theta is not contract.THETA_NR")

    m8 = work / "update_output.m8"
    if sha256_file(m8) != M8_SHA:
        raise Stop(f"m8 sha256 {sha256_file(m8)}")
    if not same_bytes(m8, paths["qualified_m8"]):
        raise Stop("m8 bytes differ from the qualified m8")
    for name in FASTA_NAMES:
        if not same_bytes(work / name, paths["qualified_dir"] / name):
            raise Stop(f"{name} bytes differ from the qualified update")
    try:
        marker = meta_update.load_completed(work)
    except contract.ContractError as exc:
        raise Stop(f"load_completed refused the marker: {exc}") from exc
    if marker.get("schema") != 2:
        raise Stop("completion marker schema is not 2")
    if marker.get("output_sha256") != M8_SHA:
        raise Stop("marker m8 hash differs")

    published = meta_v2.load_schema2(
        work / "release_index.idx",
        live_sha256=prepared["new_sha256"],
        live_suffix_gz=True,
        reference_n=N_NEW,
    )
    qualified = ri_format.load_index(
        paths["qualified_index"],
        live_sha256=prepared["new_sha256"],
        live_suffix_gz=True,
        reference_n=N_NEW,
    )
    if published.n != qualified.n or published.n != N_NEW:
        raise Stop(f"next index n {published.n} vs {qualified.n}")
    require_equal_list("next-index identities", published.identities, qualified.identities)
    require_equal_list("next-index lengths", published.lengths, qualified.lengths)
    require_equal_list("next-index identifiers", published.ids, prepared["new_ids"])
    # The schema-2 file image is not required to equal the schema-1 file.
    schema2_bytes = (work / "release_index.idx").stat().st_size
    schema1_bytes = paths["qualified_index"].stat().st_size

    if "T_metadata_s" not in doc:
        raise Stop("published update is missing a metadata stage")
    doc["entry_digest_count"] = N_NEW
    doc["next_index_bytes_compared"] = False
    doc["next_index_bytes"] = {"schema2": schema2_bytes, "schema1": schema1_bytes}
    doc["m8_sha256"] = M8_SHA
    doc["tripwire"] = 0
    doc["load_completed"] = True


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: qualify.py OUT DIAMOND", file=sys.stderr)
        return 2
    registered_path = ROOT / "carc" / "meta" / "REGISTERED.json"
    if not registered_path.is_file():
        print("carc/meta/REGISTERED.json is missing", file=sys.stderr)
        return 2
    try:
        registered = json.loads(registered_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"REGISTERED.json is unreadable: {exc}", file=sys.stderr)
        return 2
    if type(registered) is not dict or registered.get("label") != "REGISTERED_QUALIFICATION":
        print("REGISTERED.json label is not REGISTERED_QUALIFICATION", file=sys.stderr)
        return 2
    checkout = refuse_checkout()
    if checkout:
        print(checkout, file=sys.stderr)
        return 2
    if os.environ.get("HALO_ROOT") != HALO_ROOT:
        print(f"HALO_ROOT must be {HALO_ROOT}", file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    output_problem = refuse_output(out)
    if output_problem:
        print(output_problem, file=sys.stderr)
        return 2

    doc: dict = {
        "label": "exploratory_single_run",
        "passed": False,
        "reason": None,
        "speedup_claimed": False,
        "entry_digest_saving": "unmeasured",
        "timing_label": TIMING_LABEL,
        "next_index_bytes_compared": False,
        "registered_pin": registered.get("select_sets_source_sha256"),
    }
    records: dict = {}
    try:
        check_registration(registered, records)
        doc["files"] = records
        paths = input_paths()
        identities = check_inputs(binary, paths, records)
        doc["inputs"] = identities
        mods = load_modules()
        prepared = phase_a(out, paths, mods, doc)
        recorded_path = out / "phase_a" / "phase_a.json"
        recorded = json.loads(recorded_path.read_text(encoding="utf-8"))
        if recorded.get("passed") is not True:
            raise Stop("phase_a.json did not record passed=true")
        phase_b(out, paths, binary, mods, prepared, doc)
        doc["passed"] = True
        doc["reason"] = None
        write_json(out / "result.json", doc)
        print(
            f"setup_s={doc['setup_s']} T_complete_s={doc['T_complete_s']} "
            f"T_metadata_s={doc['T_metadata_s']} label={TIMING_LABEL}",
            flush=True,
        )
        print("passed=true", flush=True)
        return 0
    except Stop as exc:
        doc["passed"] = False
        doc["reason"] = str(exc)
        doc["files"] = records
        write_json(out / "result.json", doc)
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        doc["passed"] = False
        doc["reason"] = f"{type(exc).__name__}: {exc}"
        doc["traceback"] = traceback.format_exc()
        doc["files"] = records
        write_json(out / "result.json", doc)
        print(doc["reason"], file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
