#!/usr/bin/env python3
"""S0 halo ablation. Not a speedup. Not a timing result.

Run only as ``python3 -I carc/ablation/qualify.py OUT DIAMOND`` under the sbatch
in this directory. Exit 2 writes no result.json. A later stop writes result.json
and keeps the directory. Scientific outcomes stay inside a finished exit 0.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HALO_ROOT = Path("/scratch1/jjt_373/halo-carc")
CHECKOUT = Path("/scratch1/jjt_373/halo-carc/checkout")
BIN_PATH = HALO_ROOT / "build/diamond-14307442/diamond/build/diamond"
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
OLD_FA = HALO_ROOT / "inputs/uniprot_sprot_2026_01.fasta.gz"
NEW_FA = HALO_ROOT / "inputs/uniprot_sprot_2026_03.fasta.gz"
W1_QUERY = HALO_ROOT / "transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
CACHE_M8 = HALO_ROOT / "exploratory/ri-14322894/w1/stock/S0.m8"
CACHE_LOG = HALO_ROOT / "exploratory/ri-14322894/w1/stock/S0.log"
OLD_MD5 = "5245b19456d9a063b13c46602269bc5f"
NEW_MD5 = "bc9d398533e6df582b563c6c03093bd0"
W1_MD5_PREFIX = "73885735"
TE_MD5_PREFIX = "a703200e"
REFERENCE_N = 574627
FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
PROTOCOL_FILES = (
    "carc/ablation/PROTOCOL.md",
    "carc/ablation/qualify.py",
    "carc/ablation/ablation.sbatch",
)
ARM_OFF = (
    ("U", frozenset()),
    ("U-E", frozenset({3})),
    ("U-Q", frozenset({2})),
    ("U-EQ", frozenset({2, 3})),
    ("U-D", frozenset({1})),
)
STATUS_FIELDS = (
    "status", "reasons", "refusal_kind", "tripwire", "predicates",
    "dropped_halo_or_nonA_rows", "delta", "n_rec", "n_raw", "candidate_pairs",
    "sizes", "output", "output_sha256",
)
TEXT_SUFFIXES = {".json", ".md", ".txt", ".log"}
MAX_TEXT = 2_000_000
MAX_RECORDED_FASTA = 20_000_000
OPEN = {"O1": "open", "O8": "open", "O6": "global dependency undischarged"}


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


def file_digest(path: Path, algo: str) -> str:
    digest = hashlib.new(algo)
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path: Path) -> str:
    return file_digest(path, "sha256")


def md5_file(path: Path) -> str:
    return file_digest(path, "md5")


def jsonable(value):
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (set, frozenset)):
        return sorted(jsonable(item) for item in value)
    return value


def write_json(path: Path, payload: dict) -> None:
    text = json.dumps(jsonable(payload), indent=1, sort_keys=True, ensure_ascii=True) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def frozen_now() -> dict:
    return {rel: sha256_file(ROOT / rel) for rel in FROZEN}


def require_frozen(doc: dict, stage: str) -> None:
    got = frozen_now()
    doc.setdefault("frozen_observed", {})[stage] = got
    if "frozen_at_start" not in doc:
        doc["frozen_at_start"] = got
    if got != FROZEN or got != doc["frozen_at_start"]:
        outcome = "FROZEN_HASH_MISMATCH" if stage == "start" else "PROTECTED_FILE_CHANGED"
        raise Stop(outcome, f"protected sha256 mismatch at {stage}")


def protocol_hashes() -> dict:
    return {rel: sha256_file(ROOT / rel) for rel in PROTOCOL_FILES}


def require_protocol_stable(doc: dict) -> None:
    got = protocol_hashes()
    if got != doc["protocol_sha256"]:
        raise Stop("PROTOCOL_CHANGED", "protocol, driver, or sbatch changed during the run")


def tripwire_of(status: dict):
    value = status.get("tripwire")
    if type(value) is int:
        return value
    for reason in status.get("reasons") or []:
        match = re.search(r"tripwire (\d+)", str(reason))
        if match:
            return int(match.group(1))
    return None


def public_status(status: dict) -> dict:
    return {key: status.get(key) for key in STATUS_FIELDS if key in status}


def lines_of(data: bytes):
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return None
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [part for part in parts if part != ""]


def coordinate_key(line: str):
    columns = line.split("\t")
    if len(columns) < 10:
        return None
    return (columns[0], columns[1], columns[6], columns[7], columns[8], columns[9])


def qseqid_of(line: str) -> str:
    tab = line.find("\t")
    return line if tab < 0 else line[:tab]


def row_difference(stock: bytes, arm: bytes) -> dict:
    """Protocol row difference. d is the multiset symmetric difference."""
    left = lines_of(stock)
    right = lines_of(arm)
    if left is None or right is None:
        raise Stop("ROW_DIFFERENCE", "m8 body is not utf-8")
    stock_counts = Counter(left)
    arm_counts = Counter(right)
    only_stock = []
    only_arm = []
    for line, count in stock_counts.items():
        extra = count - arm_counts.get(line, 0)
        if extra > 0:
            only_stock.extend([line] * extra)
    for line, count in arm_counts.items():
        extra = count - stock_counts.get(line, 0)
        if extra > 0:
            only_arm.extend([line] * extra)
    d = len(only_stock) + len(only_arm)

    def sort_key(line: str):
        key = coordinate_key(line)
        if key is None:
            return (1, line, line)
        return (0, key, line)

    only_stock.sort(key=sort_key)
    only_arm.sort(key=sort_key)
    used = [False] * len(only_arm)
    buckets = defaultdict(list)
    for index, line in enumerate(only_arm):
        key = coordinate_key(line)
        if key is not None:
            buckets[key].append(index)
    missing = []
    pairs = []
    for line in only_stock:
        key = coordinate_key(line)
        match = None
        if key is not None:
            for index in buckets[key]:
                if not used[index]:
                    match = index
                    break
        if match is None:
            missing.append(line)
        else:
            used[match] = True
            pairs.append((line, only_arm[match]))
    extra = [only_arm[index] for index in range(len(only_arm)) if not used[index]]
    if d != len(missing) + len(extra) + 2 * len(pairs):
        raise Stop("ROW_DIFFERENCE", "split does not add up to d")
    if d == 0 and left == right:
        reorder_only = False
        nu = 0
    elif d == 0:
        reorder_only = True
        nu = reordered_queries(left, right)
    else:
        reorder_only = False
        ids = {qseqid_of(line) for line in missing}
        ids.update(qseqid_of(line) for line in extra)
        for stock_line, arm_line in pairs:
            ids.add(qseqid_of(stock_line))
            ids.add(qseqid_of(arm_line))
        nu = len(ids)
    return {
        "d": d,
        "missing": len(missing),
        "extra": len(extra),
        "value_changed": len(pairs),
        "reorder_only": reorder_only,
        "nu": nu,
        "examples": {
            "missing": missing[:5],
            "extra": extra[:5],
            "value_changed": [{"stock": a, "arm": b} for a, b in pairs[:5]],
        },
    }


def reordered_queries(left: list, right: list) -> int:
    queries = []
    seen = set()
    for line in left + right:
        query = qseqid_of(line)
        if query not in seen:
            seen.add(query)
            queries.append(query)

    def subsequence(lines, query):
        return [line for line in lines if qseqid_of(line) == query]

    def positions(lines, query):
        return [index for index, line in enumerate(lines) if qseqid_of(line) == query]

    count = 0
    for query in queries:
        if subsequence(left, query) != subsequence(right, query) or positions(left, query) != positions(right, query):
            count += 1
    return count


class HaloCalls:
    """Rebound update.F.halo. Ablated calls return the empty set."""

    def __init__(self, off: frozenset, original, update_code):
        self.off = off
        self.original = original
        self.update_code = update_code
        self.calls = []
        self.problems = []
        self.first_entries = None

    def __call__(self, entries, keep, before, after):
        n = len(self.calls) + 1
        if n == 1:
            self.first_entries = entries
        frame = sys._getframe(1)
        problem = self.shape(n, entries, keep, before, after, frame)
        ablated = n in self.off
        self.calls.append({
            "n": n,
            "n_entries": sized(entries),
            "n_keep": sized(keep),
            "before": before,
            "after": after,
            "ablated": ablated,
            "original_called": False,
        })
        if problem:
            self.problems.append(problem)
            raise Stop("REBINDING_FAILURE", problem)
        if ablated:
            return set()
        self.calls[-1]["original_called"] = True
        return self.original(entries, keep, before, after)

    def shape(self, n, entries, keep, before, after, frame) -> str | None:
        if frame.f_code is not self.update_code:
            return "halo caller is not halo.update.update"
        if before != 16 or after != 32:
            return f"halo radii were {before}, {after}"
        local = frame.f_locals
        if n == 1:
            if entries is not local.get("new") or keep is not local.get("sel"):
                return "call 1 is not the discovery reference halo"
            return None
        if n == 2:
            if entries is not local.get("qrecs") or keep is not local.get("keep_q"):
                return "call 2 is not the query halo"
            return None
        if n == 3:
            if entries is not local.get("new") or keep is not local.get("U"):
                return "call 3 is not the replay reference halo"
            if entries is not self.first_entries:
                return "call 3 entries object is not the call 1 release"
            return None
        return f"halo call {n} exceeds the three qualified calls"


def sized(value):
    try:
        return len(value)
    except TypeError:
        return None


def load_modules():
    sys.path.insert(0, str(ROOT / "halo"))
    import contract
    import update
    halo_file = Path(update.F.halo.__code__.co_filename).resolve()
    update_file = Path(update.update.__code__.co_filename).resolve()
    if halo_file != (ROOT / "engineering/fast_update.py").resolve():
        raise Stop("REBINDING_FAILURE", "update.F.halo is not engineering/fast_update.py")
    if update_file != (ROOT / "halo/update.py").resolve():
        raise Stop("REBINDING_FAILURE", "update.update is not halo/update.py")
    if contract.THETA_NR != [*contract.THETA, "--no-ranking"]:
        raise Stop("FROZEN_HASH_MISMATCH", "THETA_NR is not THETA plus --no-ranking")
    if "--no-ranking" in contract.THETA:
        raise Stop("FROZEN_HASH_MISMATCH", "THETA already contains --no-ranking")
    return contract, update, update.F.halo


def meta_for(contract, binary: Path, cache: Path, query: Path, layout: dict, old_sha: str) -> dict:
    meta = {
        "binary_sha256": sha256_file(binary),
        "theta": contract.THETA_NR,
        "cache_sha256": sha256_file(cache),
        "query_sha256": sha256_file(query),
        "stock_layout": layout,
        "reference_sha256": old_sha,
        "reference_n": REFERENCE_N,
    }
    if meta["theta"] is not contract.THETA_NR:
        raise Stop("CACHE_LAYOUT", "theta is not contract.THETA_NR")
    if meta["binary_sha256"] != BIN_SHA or meta["reference_n"] != REFERENCE_N:
        raise Stop("CACHE_LAYOUT", "cache meta is not this binary and reference_n 574627")
    if type(meta["reference_n"]) is not int:
        raise Stop("CACHE_LAYOUT", "reference_n is not an int")
    contract.verify_facts(layout, "cache stock run")
    return meta


def capture_body(work: Path) -> tuple[dict, bytes | None]:
    empty = {"source": None, "sha256": None, "copy": None}
    try:
        provisional = work / "update_output.provisional.m8"
        published = work / "update_output.m8"
        if provisional.is_file():
            data = provisional.read_bytes()
            source = "update_output.provisional.m8"
        elif published.is_file():
            data = published.read_bytes()
            source = "update_output.m8"
        else:
            return empty, None
        copy = work / "copied_provisional.m8"
        copy.write_bytes(data)
    except OSError as exc:
        return {**empty, "error": str(exc)}, None
    return {
        "source": source,
        "sha256": hashlib.sha256(data).hexdigest(),
        "copy": str(copy),
    }, data


def run_arm(update, original, contract, off: frozenset, work: Path, binary, old_fa, new_fa,
            query, cache, meta, arm: dict) -> bytes | None:
    if update.F.halo is not original:
        raise Stop("REBINDING_FAILURE", "update.F.halo was not the qualified halo")
    log = HaloCalls(off, original, update.update.__code__)
    update.F.halo = log
    status = None
    body = None
    try:
        status = update.update(
            diamond=binary,
            old_fasta=old_fa,
            new_fasta=new_fa,
            query=query,
            cache=cache,
            cache_meta=meta,
            work=work,
            theta=contract.THETA_NR,
        )
    finally:
        update.F.halo = original
        arm["calls"] = list(log.calls)
        arm["problems"] = list(log.problems)
        arm["halo_restored"] = update.F.halo is original
        meta_body, body = capture_body(work)
        arm["body"] = meta_body
        if status is not None:
            arm["status_name"] = status.get("status")
            arm["tripwire"] = tripwire_of(status)
            arm["reasons"] = list(status.get("reasons") or [])
            arm["status"] = public_status(status)
    if update.F.halo is not original:
        raise Stop("REBINDING_FAILURE", "failed to restore update.F.halo")
    if log.problems or len(log.calls) != 3:
        detail = log.problems[0] if log.problems else f"{len(log.calls)} halo calls"
        raise Stop("REBINDING_FAILURE", detail)
    ablated = {call["n"] for call in log.calls if call["ablated"]}
    if ablated != set(off):
        raise Stop("REBINDING_FAILURE", f"ablated calls {sorted(ablated)}")
    for call in log.calls:
        if call["ablated"] == call["original_called"]:
            raise Stop("REBINDING_FAILURE", f"call {call['n']} original flag disagrees with the arm")
    return body


def run_stock(update, contract, binary, database, query, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / "out.m8"
    info = update.stock(binary, database, query, out, dest / "work", theta=contract.THETA_NR)
    return out.read_bytes(), info


def under(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return False
    return True


def find_te(skip: Path, w1_sha: str) -> dict:
    """Existing pilot-1 file only. No download and no new draw."""
    named = []
    q300 = []
    extracted = []
    records_with_prefix = 0
    skip_resolved = skip.resolve()
    for dirpath, dirnames, filenames in os.walk(HALO_ROOT, followlinks=False):
        current = Path(dirpath)
        if not under(HALO_ROOT, current):
            dirnames.clear()
            continue
        if current.resolve() == skip_resolved or skip_resolved in current.resolve().parents:
            dirnames.clear()
            continue
        dirnames[:] = sorted(name for name in dirnames if name != ".git" and not _skipped(current / name, skip_resolved))
        for name in sorted(filenames):
            path = current / name
            if name == "e1_q.faa":
                named.append(path)
            elif name == "q300.faa":
                q300.append(path)
            elif path.suffix.lower() in TEXT_SUFFIXES:
                matched, paths = paths_in_record(path)
                if matched:
                    records_with_prefix += 1
                    extracted.extend(paths)
    candidates = []
    seen = set()
    for path in named + q300 + extracted:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_file() or not under(HALO_ROOT, resolved):
            continue
        if resolved == skip_resolved or skip_resolved in resolved.parents:
            continue
        seen.add(resolved)
        size = resolved.stat().st_size
        by_name = resolved.name in ("e1_q.faa", "q300.faa")
        if not by_name and size > MAX_RECORDED_FASTA:
            continue
        if resolved.name != "e1_q.faa" and not by_name and resolved.suffix.lower() not in (".faa", ".gz"):
            continue
        digest = md5_file(resolved)
        candidates.append({
            "path": str(resolved),
            "name": resolved.name,
            "md5": digest,
            "sha256": sha256_file(resolved),
            "prefix_match": digest.startswith(TE_MD5_PREFIX),
        })
    rejected = [item for item in candidates if item["sha256"] == w1_sha]
    kept = [item for item in candidates if item["sha256"] != w1_sha]
    prefix_hits = [item for item in kept if item["prefix_match"]]
    chosen, state, via = choose_te(prefix_hits, [item for item in kept if item["name"] == "e1_q.faa"])
    found = {
        "state": state,
        "via": via,
        "rejected_same_as_W1": [item["path"] for item in rejected],
        "record_files_with_prefix": records_with_prefix,
    }
    if chosen is None:
        pool = prefix_hits if prefix_hits else [item for item in kept if item["name"] == "e1_q.faa"]
        found["alternates"] = [item["path"] for item in pool[:20]]
        return found
    found.update({
        "path": chosen["path"],
        "md5": chosen["md5"],
        "sha256": chosen["sha256"],
        "md5_prefix_match": chosen["prefix_match"],
    })
    return found


def _skipped(path: Path, skip_resolved: Path) -> bool:
    try:
        resolved = path.resolve()
    except OSError:
        return True
    return resolved == skip_resolved or skip_resolved in resolved.parents


def paths_in_record(path: Path) -> tuple[bool, list]:
    try:
        if path.stat().st_size > MAX_TEXT:
            return False, []
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False, []
    if TE_MD5_PREFIX not in text:
        return False, []
    found = [
        path.parent / "q300.faa",
        path.parent / "e1_q.faa",
        path.parent.parent / "work" / "q300.faa",
        path.parent.parent / "work" / "e1_q.faa",
    ]
    for match in re.finditer(r"/scratch1/jjt_373/halo-carc/[^\s\"']+", text):
        found.append(Path(match.group(0).rstrip(".,)")))
    return True, found


def choose_te(prefix_hits: list, named: list):
    prefix_shas = {item["sha256"] for item in prefix_hits}
    if len(prefix_shas) > 1:
        return None, "AMBIGUOUS", "recorded_md5"
    if len(prefix_shas) == 1:
        chosen = sorted(prefix_hits, key=lambda item: item["path"])[0]
        return chosen, "FOUND", "recorded_md5"
    named_kept = [item for item in named if item["name"] == "e1_q.faa"]
    named_shas = {item["sha256"] for item in named_kept}
    if len(named_shas) > 1:
        return None, "AMBIGUOUS", "e1_q.faa"
    if len(named_shas) == 1:
        chosen = sorted(named_kept, key=lambda item: item["path"])[0]
        return chosen, "FOUND", "e1_q.faa"
    return None, "INPUT_ABSENT", None


def blank_workload(name: str, query: Path | None, label: str) -> dict:
    return {
        "name": name,
        "label": label,
        "query": str(query) if query else None,
        "started": False,
        "stock": "NOT_RUN",
        "arms_interpreted": False,
        "arms": {},
    }


def fill_axes(doc: dict) -> None:
    workloads = doc.setdefault("workloads", {})
    doc["axes"] = {
        "E": axis_outcome(workloads.get("TE"), "U-E", "TE"),
        "Q": axis_outcome(workloads.get("TQ"), "U-Q", "TQ"),
        "KILL": kill_outcome(workloads.get("TE"), workloads.get("TQ")),
        "D": discovery_report(workloads),
        "natural": natural_report(workloads.get("W1")),
    }
    doc["invalid_workloads"] = [
        name for name, workload in workloads.items() if workload.get("stock") == "INVALID"
    ]


def axis_outcome(workload, arm: str, workload_name: str) -> dict:
    base = {"arm": arm, "workload": workload_name}
    if workload is None:
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{workload_name} was not opened"}
    state = workload.get("input")
    if state == "INPUT_ABSENT":
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{workload_name} INPUT_ABSENT"}
    if state == "AMBIGUOUS":
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{workload_name} AMBIGUOUS"}
    if workload.get("stock") == "INVALID":
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{workload_name} stock INVALID"}
    if not workload.get("started"):
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{workload_name} did not start"}
    record = workload.get("arms", {}).get(arm)
    if not record or not record.get("interpreted"):
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{arm} did not run"}
    difference = record.get("difference")
    if not difference:
        return {**base, "evaluable": False, "outcome": "NOT_EVALUABLE", "reason": f"{arm} has no comparable body"}
    outcome = "LOAD_BEARING" if difference["d"] > 0 else "UNEXERCISED"
    return {**base, "evaluable": True, "outcome": outcome, "d": difference["d"], "nu": difference["nu"]}


def kill_outcome(te, tq) -> dict:
    if te is not None and te.get("input") == "INPUT_ABSENT":
        return {"evaluable": False, "reason": "TE INPUT_ABSENT"}
    if te is not None and te.get("input") == "AMBIGUOUS":
        return {"evaluable": False, "reason": "TE AMBIGUOUS"}
    if te is None or tq is None:
        return {"evaluable": False, "reason": "TE or TQ was not opened"}
    if te.get("stock") == "INVALID" or tq.get("stock") == "INVALID":
        return {"evaluable": False, "reason": "TE or TQ stock INVALID"}
    if not te.get("started") or not tq.get("started"):
        return {"evaluable": False, "reason": "TE or TQ did not start"}
    d_te = arm_d(te, "U-EQ")
    d_tq = arm_d(tq, "U-EQ")
    if d_te is None or d_tq is None:
        return {"evaluable": False, "reason": "U-EQ did not produce a comparable body on TE and TQ"}
    return {"evaluable": True, "kill": d_te == 0 and d_tq == 0, "d_TE": d_te, "d_TQ": d_tq}


def arm_d(workload, arm: str):
    record = workload.get("arms", {}).get(arm) or {}
    if not record.get("interpreted"):
        return None
    difference = record.get("difference")
    if not difference:
        return None
    return difference["d"]


def discovery_report(workloads: dict) -> dict:
    report = {}
    for name, workload in workloads.items():
        record = (workload.get("arms") or {}).get("U-D")
        if not record or not record.get("interpreted"):
            report[name] = {"reported": False}
            continue
        difference = record.get("difference")
        entry = {"reported": True, "d": None if not difference else difference["d"]}
        if name == "W1" and difference and difference["d"] == 0:
            entry["note"] = "not exercised naturally"
        report[name] = entry
    return report


def natural_report(workload) -> dict:
    if workload is None:
        return {"workload": "W1", "label": "development", "interpreted": False}
    off = {}
    for arm, _off in ARM_OFF:
        if arm == "U":
            continue
        record = workload.get("arms", {}).get(arm)
        if not record or not record.get("interpreted") or not record.get("difference"):
            off[arm] = {"interpreted": False}
            continue
        d = record["difference"]["d"]
        off[arm] = {"interpreted": True, "d": d, "nu": record["difference"]["nu"]}
        if d == 0:
            off[arm]["note"] = "not exercised naturally"
    return {
        "workload": "W1",
        "label": "development",
        "stock": workload.get("stock"),
        "arms_interpreted": workload.get("arms_interpreted"),
        "off_arms": off,
    }


def require_cache_stable(doc: dict) -> None:
    try:
        cache_sha = sha256_file(CACHE_M8)
        log_sha = sha256_file(CACHE_LOG)
    except OSError as exc:
        raise Stop("CACHE_CHANGED", f"qualified W1 cache or stock log is unreadable: {exc}") from exc
    if cache_sha != doc["w1_cache_sha256"] or log_sha != doc["w1_log_sha256"]:
        raise Stop("CACHE_CHANGED", "qualified W1 cache or stock log changed")


def prelude(argv: list):
    if len(argv) != 3:
        print("usage: qualify.py OUT DIAMOND", file=sys.stderr)
        return 2
    registered = ROOT / "carc/ablation/REGISTERED.json"
    if not registered.is_file():
        print("carc/ablation/REGISTERED.json is missing", file=sys.stderr)
        return 2
    try:
        payload = json.loads(registered.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"REGISTERED.json is unreadable: {exc}", file=sys.stderr)
        return 2
    if type(payload) is not dict:
        print("REGISTERED.json is not an object", file=sys.stderr)
        return 2
    asked = os.environ.get("HALO_ABLATION")
    if not asked:
        print("HALO_ABLATION is unset", file=sys.stderr)
        return 2
    clone = Path(asked).resolve()
    checkout = CHECKOUT.resolve() if CHECKOUT.exists() else CHECKOUT
    if clone != ROOT.resolve() or clone == checkout or str(clone) == "/scratch1/jjt_373/halo-carc/checkout":
        print("HALO_ABLATION is not this clone", file=sys.stderr)
        return 2
    if os.environ.get("HALO_ROOT") != str(HALO_ROOT):
        print("HALO_ROOT must be /scratch1/jjt_373/halo-carc", file=sys.stderr)
        return 2
    job = os.environ.get("SLURM_JOB_ID")
    if not job or not re.fullmatch(r"\d+", job):
        print("SLURM_JOB_ID is unset", file=sys.stderr)
        return 2
    out = Path(argv[1])
    expected = HALO_ROOT / "exploratory" / f"ablation-{job}"
    if not out.is_dir() or any(out.iterdir()) or out.resolve() != expected.resolve():
        print("output directory must be an empty exploratory/ablation-$SLURM_JOB_ID", file=sys.stderr)
        return 2
    if ROOT.resolve() == out.resolve() or ROOT.resolve() in out.resolve().parents:
        print("output directory is inside the clone", file=sys.stderr)
        return 2
    binary = Path(argv[2])
    if binary.resolve() != BIN_PATH.resolve():
        print("binary path is not the production diamond", file=sys.stderr)
        return 2
    return out, binary, payload


def prepare_w1_cache(contract, binary: Path, old_sha: str) -> dict:
    if not CACHE_M8.is_file() or not CACHE_LOG.is_file():
        raise Stop("CACHE_ABSENT", "qualified W1 S0.m8 or S0.log is missing")
    try:
        layout = contract.check_log(CACHE_LOG.read_text(encoding="utf-8", errors="replace"), "stock")
    except contract.ContractError as exc:
        raise Stop("CACHE_LAYOUT", str(exc)) from exc
    try:
        return meta_for(contract, binary, CACHE_M8, W1_QUERY, layout, old_sha)
    except contract.ContractError as exc:
        raise Stop("CACHE_LAYOUT", str(exc)) from exc


def run_workload(doc, name, query, label, cache, meta, binary, contract, update, original, old_sha) -> None:
    workload = doc["workloads"][name]
    workload["started"] = True
    workload["label"] = label
    workload["query"] = str(query)
    workload["query_md5"] = md5_file(query)
    workload["query_sha256"] = sha256_file(query)
    try:
        f1, info1 = run_stock(update, contract, binary, NEW_FA, query, doc_out(doc) / name / "stock_F1")
        f2, _info2 = run_stock(update, contract, binary, NEW_FA, query, doc_out(doc) / name / "stock_F2")
    except Stop:
        raise
    except Exception as exc:
        raise Stop("EXECUTION_FAILURE", f"{name} stock: {type(exc).__name__}: {exc}") from exc
    workload["f1_sha256"] = hashlib.sha256(f1).hexdigest()
    workload["f2_sha256"] = hashlib.sha256(f2).hexdigest()
    workload["n_ref"] = info1.get("n_ref")
    workload["n_query"] = info1.get("n_query")
    require_frozen(doc, f"{name}-stock")
    if f1 != f2:
        workload["stock"] = "INVALID"
        workload["arms_interpreted"] = False
        require_cache_stable(doc)
        return
    workload["stock"] = "DETERMINISTIC"
    if name == "TE":
        cache, meta = te_cache(doc, binary, contract, update, query, old_sha)
    run_arms(doc, workload, name, query, cache, meta, binary, contract, update, original, f1)
    workload["arms_interpreted"] = True


def doc_out(doc) -> Path:
    return Path(doc["output"])


def te_cache(doc, binary, contract, update, query, old_sha):
    dest = doc_out(doc) / "TE" / "cache_fill"
    try:
        _body, info = run_stock(update, contract, binary, OLD_FA, query, dest)
    except Stop:
        raise
    except Exception as exc:
        raise Stop("EXECUTION_FAILURE", f"TE cache fill: {type(exc).__name__}: {exc}") from exc
    # run_stock writes out.m8; the qualified meta names the cache S0.m8 bytes.
    produced = dest / "out.m8"
    cache = dest / "S0.m8"
    cache.write_bytes(produced.read_bytes())
    try:
        meta = meta_for(contract, binary, cache, query, info["layout"], old_sha)
    except Stop:
        raise
    except contract.ContractError as exc:
        raise Stop("CACHE_LAYOUT", str(exc)) from exc
    doc["workloads"]["TE"]["cache"] = {
        "path": str(cache),
        "sha256": meta["cache_sha256"],
        "reference_n": REFERENCE_N,
        "theta_is_THETA_NR": meta["theta"] is contract.THETA_NR,
        "fields": sorted(meta),
    }
    return cache, meta


def run_arms(doc, workload, name, query, cache, meta, binary, contract, update, original, stock_bytes) -> None:
    for arm_name, off in ARM_OFF:
        work = doc_out(doc) / name / "arms" / arm_name
        work.mkdir(parents=True, exist_ok=True)
        arm = {"name": arm_name, "off_calls": sorted(off), "interpreted": False}
        workload["arms"][arm_name] = arm
        body = run_arm(
            update, original, contract, off, work, binary, OLD_FA, NEW_FA, query, cache, meta, arm,
        )
        require_frozen(doc, f"{name}-{arm_name}")
        require_cache_stable(doc)
        published = work / "update_output.m8"
        bytes_equal = published.is_file() and published.read_bytes() == stock_bytes
        if body is None:
            arm["difference"] = None
        else:
            difference = row_difference(stock_bytes, body)
            arm["difference"] = difference
            if bytes_equal and (difference["d"] != 0 or difference["reorder_only"]):
                raise Stop("ROW_DIFFERENCE", "equal bytes did not produce d = 0")
        if bytes_equal and body is None:
            raise Stop("EXECUTION_FAILURE", f"{name} {arm_name} matched stock but the body was not captured")
        arm["interpreted"] = True
        if arm_name == "U":
            arm["bytes_equal_stock"] = bytes_equal
        if arm_name != "U" and name == "W1" and arm.get("difference") and arm["difference"]["d"] == 0:
            arm["note"] = "not exercised naturally"
        if arm_name == "U" and not (
            arm.get("status_name") == "PUBLISHED" and arm.get("tripwire") == 0 and bytes_equal
        ):
            raise Stop(
                "CORRECTNESS_FAILURE",
                f"{name} U status {arm.get('status_name')} tripwire {arm.get('tripwire')} "
                f"bytes_equal {bytes_equal}",
            )


def require_identities() -> str:
    for path, digest, label in (
        (OLD_FA, OLD_MD5, "old release"),
        (NEW_FA, NEW_MD5, "new release"),
    ):
        if not path.is_file():
            raise Stop("INPUT_IDENTITY", f"{label} missing: {path}")
        got = md5_file(path)
        if got != digest:
            raise Stop("INPUT_IDENTITY", f"{label} md5 {got}")
    if not W1_QUERY.is_file():
        raise Stop("INPUT_IDENTITY", f"W1 query missing: {W1_QUERY}")
    query_md5 = md5_file(W1_QUERY)
    if not query_md5.startswith(W1_MD5_PREFIX):
        raise Stop("INPUT_IDENTITY", f"W1 query md5 {query_md5}")
    return sha256_file(OLD_FA)


def main() -> int:
    ready = prelude(sys.argv)
    if type(ready) is int:
        return ready
    out, binary, registered = ready
    doc = {
        "label": "S0_HALO_ABLATION",
        "protocol": "carc/ablation/PROTOCOL.md",
        "not_a_speedup": True,
        "timing_claim": False,
        "open": OPEN,
        "outcome": "RUNNING",
        "reason": None,
        "job_id": os.environ.get("SLURM_JOB_ID"),
        "output": str(out),
        "registered_keys": sorted(registered),
        "workloads_order": ["W1", "TE", "TQ"],
        "arm_order": [name for name, _off in ARM_OFF],
        "theta_source": "contract.THETA_NR",
        "workloads": {},
    }

    def save() -> None:
        fill_axes(doc)
        try:
            write_json(out / "result.json", doc)
        except (OSError, TypeError, ValueError) as exc:
            print(f"could not write result.json: {exc}", file=sys.stderr)

    try:
        doc["protocol_sha256"] = protocol_hashes()
        require_frozen(doc, "start")
        head = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=False, capture_output=True, text=True,
        )
        doc["checkout_commit"] = (head.stdout or "").strip()
        contract, update, original = load_modules()
        doc["theta"] = list(contract.THETA_NR)
        require_frozen(doc, "after-import")
        if not binary.is_file():
            raise Stop("BINARY_MISSING", str(binary))
        binary_sha = sha256_file(binary)
        doc["binary_sha256"] = binary_sha
        if binary_sha != BIN_SHA:
            raise Stop("BINARY_HASH_MISMATCH", binary_sha)
        old_sha = require_identities()
        doc["old_sha256"] = old_sha
        doc["input_md5"] = {"old": OLD_MD5, "new": NEW_MD5, "W1_query": md5_file(W1_QUERY)}
        doc["te_input"] = find_te(out, sha256_file(W1_QUERY))
        te_state = doc["te_input"]["state"]
        te = blank_workload("TE", Path(doc["te_input"]["path"]) if te_state == "FOUND" else None, "targeted")
        te["input"] = te_state
        te["same_file_as_W1"] = False
        doc["workloads"]["TE"] = te
        tq = blank_workload("TQ", W1_QUERY, "targeted")
        tq["input"] = "PRESENT"
        tq["same_file_as"] = "W1"
        tq["independent_draw"] = False
        tq["same_bytes_as_W1"] = True
        doc["workloads"]["TQ"] = tq
        doc["w1_cache_sha256"] = sha256_file(CACHE_M8) if CACHE_M8.is_file() else None
        doc["w1_log_sha256"] = sha256_file(CACHE_LOG) if CACHE_LOG.is_file() else None
        w1_meta = prepare_w1_cache(contract, binary, old_sha)
        doc["w1_cache"] = {
            "path": str(CACHE_M8),
            "log": str(CACHE_LOG),
            "sha256": w1_meta["cache_sha256"],
            "reference_n": REFERENCE_N,
            "reference_sha256": old_sha,
            "theta_is_THETA_NR": w1_meta["theta"] is contract.THETA_NR,
            "fields": sorted(w1_meta),
        }
        save()

        w1 = blank_workload("W1", W1_QUERY, "development")
        doc["workloads"]["W1"] = w1
        run_workload(doc, "W1", W1_QUERY, "development", CACHE_M8, w1_meta, binary, contract, update, original, old_sha)
        save()

        if te_state == "FOUND":
            run_workload(
                doc, "TE", Path(doc["te_input"]["path"]), "targeted",
                None, None, binary, contract, update, original, old_sha,
            )
        save()

        run_workload(doc, "TQ", W1_QUERY, "targeted", CACHE_M8, w1_meta, binary, contract, update, original, old_sha)
        require_frozen(doc, "end")
        require_protocol_stable(doc)
        require_cache_stable(doc)
        if update.F.halo is not original:
            raise Stop("REBINDING_FAILURE", "update.F.halo was left rebound")
        doc["outcome"] = "COMPLETED"
        doc["reason"] = None
        save()
        print("COMPLETED", file=sys.stderr)
        return 0
    except Stop as exc:
        doc["outcome"] = exc.outcome
        doc["reason"] = exc.reason
        save()
        print(f"{exc.outcome}: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:
        doc["outcome"] = "EXECUTION_FAILURE"
        doc["reason"] = f"{type(exc).__name__}: {exc}"
        doc["traceback"] = traceback.format_exc()
        save()
        print(doc["reason"], file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
