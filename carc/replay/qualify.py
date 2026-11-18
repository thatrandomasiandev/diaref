#!/usr/bin/env python3
"""Draft qualification of replay k=1. Run as python3 -I.

Exit 2, writing no result.json: bad arguments, missing or unreadable
REGISTERED.json, HALO_REPLAY naming the shared checkout or another tree,
or an output directory that is not a fresh exploratory/replay-k1-<job>/.
Registration is a later commit. This process does not start a second k.
A later mismatch writes result.json, records the differing paths, and exits 1.
The output directory is kept.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import struct
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "halo"))

import contract as C  # noqa: E402
import ri_update  # noqa: E402
import update as HU  # noqa: E402

HALO_ROOT = "/scratch1/jjt_373/halo-carc"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
QUAL = Path(HALO_ROOT) / "exploratory" / "ri-14322894" / "w1"
REF = QUAL / "diff" / "indexed"
OLD = Path(HALO_ROOT) / "inputs" / "uniprot_sprot_2026_01.fasta.gz"
NEW = Path(HALO_ROOT) / "inputs" / "uniprot_sprot_2026_03.fasta.gz"
QUERY = Path(HALO_ROOT) / "transfer_20261116" / "files" / "pilots" / "pilot4b_two_axis" / "work" / "q1000.faa"
BIN_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
M8_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
N_OLD = 574627
K = 1
FASTA_AND_INDEX = ("P_disc.faa", "P_q.faa", "P_rep.faa", "release_index.idx")
LOGS = ("P_disc.log", "P_rep.log")
PLAN = (
    ("makedb", "P_disc", "8"),
    ("blastp", "P_disc", "2"),
    ("makedb", "P_rep", "8"),
    ("blastp", "P_rep", "2"),
)
FROZEN = {
    "halo/contract.py": "9573f2239873796c68d15b1fc2d0d31372af8c058508cb55c5b66788d234a8ab",
    "halo/update.py": "b5629e2115b3e5f9b2f7afd283c4ad642299447d27db7488f713ec29be1f109d",
    "nrec/nrec.py": "ccb376c626399e20d2de24a30b6f7d8420d45aa35ac1751b06865200494e70a2",
    "engineering/fast_update.py": "1f67af0ec408da0660ff3a914dcf6734928291f1abbf359a292958c0ed573627",
}
PINNED = (
    *FROZEN,
    "halo/replay_strategy.py",
    "halo/test_replay_k1.py",
    "halo/ri_update.py",
    "halo/ri_format.py",
    "halo/frontier.py",
    "carc/replay/PROTOCOL.md",
    "carc/replay/qualify.py",
    "carc/jobs/replay_k1.sbatch",
)


class Stop(Exception):
    def __init__(self, reason: str, differing: list[str]):
        super().__init__(reason)
        self.reason = reason
        self.differing = differing


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def same_bytes(left: Path, right: Path) -> bool:
    if not left.is_file() or not right.is_file():
        return False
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


def flag_value(argv: list[str], flag: str) -> str | None:
    for index, part in enumerate(argv):
        if part == flag and index + 1 < len(argv):
            return argv[index + 1]
    return None


def names_token(argv: list[str], token: str) -> bool:
    for part in argv:
        name = Path(part).name
        if name == token or name.startswith(token + "."):
            return True
    return False


def invocation_problem(calls: list[list[str]]) -> str | None:
    """Reject a 5th DIAMOND argv, or a k=1 argv that is not the current one.

    Called before exec. A reported problem means that argv is not run.
    """
    if len(calls) > 4:
        return "refusing a diamond invocation past the one k=1 update"
    if not calls:
        return "no diamond invocation"
    argv = calls[-1]
    command, token, threads = PLAN[len(calls) - 1]
    if not argv or argv[0] != command:
        return f"invocation {len(calls)} starts with {argv[:1]!r}, expected {command}"
    if not names_token(argv, token):
        return f"invocation {len(calls)} does not name {token}"
    got = flag_value(argv, "--threads")
    if got != threads:
        return f"{command} --threads is {got!r}, expected {threads}"
    if command == "makedb":
        if "--dbsize" in argv:
            return "makedb argv contains --dbsize"
        return None
    if "--no-ranking" not in argv:
        return "blastp argv is missing --no-ranking"
    dbsize = flag_value(argv, "--dbsize")
    if dbsize is None or not dbsize.isdecimal() or int(dbsize) <= 0:
        return "blastp argv is missing --dbsize"
    if len(calls) == 4:
        earlier = flag_value(calls[1], "--dbsize")
        if dbsize != earlier:
            return "replay --dbsize differs from discovery --dbsize"
    return None


def review_invocations(calls: list[list[str]]) -> str | None:
    if len(calls) != 4:
        return f"diamond invocations {len(calls)} != 4"
    for end in range(1, 5):
        problem = invocation_problem(calls[:end])
        if problem:
            return problem
    return None


def cpu_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return [line.strip() for line in text.splitlines() if line.startswith("#CPU threads:")]


def index_header(path: Path) -> dict:
    with path.open("rb") as handle:
        magic = handle.read(8)
        raw = handle.read(4)
        if len(magic) != 8 or len(raw) != 4:
            raise Stop("qualified index header is truncated", [str(path)])
        (nlen,) = struct.unpack("<I", raw)
        if type(nlen) is not int or nlen > 1_000_000:
            raise Stop("qualified index header length is not usable", [str(path)])
        blob = handle.read(nlen)
    if magic != b"HRIDX001":
        raise Stop("qualified index magic is not HRIDX001", [str(path)])
    if len(blob) != nlen:
        raise Stop("qualified index header is short", [str(path)])
    try:
        header = json.loads(blob)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise Stop(f"qualified index header is not json: {exc}", [str(path)]) from exc
    if type(header) is not dict:
        raise Stop("qualified index header is not an object", [str(path)])
    return header


def repo_file(rel: str) -> Path:
    path = ROOT / rel
    if not path.is_file():
        raise Stop(f"missing {rel}", [str(path)])
    return path


def check_registration(registered: dict) -> None:
    table = registered.get("sha256")
    reg_path = str(ROOT / "carc" / "replay" / "REGISTERED.json")
    if type(table) is not dict:
        raise Stop("REGISTERED.json is missing a sha256 object", [reg_path])
    if set(table) != set(PINNED):
        missing = sorted(set(PINNED) - set(table))
        extra = sorted(set(table) - set(PINNED))
        raise Stop(
            "REGISTERED.json sha256 keys differ: missing "
            + ", ".join(missing)
            + "; extra "
            + ", ".join(extra),
            [reg_path],
        )
    commit = registered.get("registration_commit")
    if type(commit) is not str or not commit:
        raise Stop("REGISTERED.json is missing registration_commit", [reg_path])
    for rel, frozen in FROZEN.items():
        path = repo_file(rel)
        got = sha256_file(path)
        if got != frozen:
            raise Stop(f"frozen hash moved: {rel}", [str(path)])
        if table.get(rel) != frozen:
            raise Stop(f"REGISTERED.json moved frozen hash {rel}", [reg_path, str(path)])
    for rel in PINNED:
        path = repo_file(rel)
        if table.get(rel) != sha256_file(path):
            raise Stop(f"REGISTERED sha256 differs for {rel}", [reg_path, str(path)])


def fresh_output(out: Path) -> str | None:
    if not out.is_dir():
        return "output directory does not exist"
    try:
        if any(out.iterdir()):
            return "output directory is not empty"
        resolved = out.resolve()
        exploratory = (Path(HALO_ROOT) / "exploratory").resolve()
        shared = Path(SHARED_CHECKOUT).resolve()
        clone = ROOT.resolve()
    except OSError as exc:
        return f"output directory: {exc}"
    job = os.environ.get("SLURM_JOB_ID")
    if resolved.parent != exploratory or not job or resolved.name != f"replay-k1-{job}":
        return "output directory is not exploratory/replay-k1-$SLURM_JOB_ID"
    blocked = (
        shared,
        Path(HALO_ROOT) / "experiments",
        (Path(HALO_ROOT) / "exploratory" / "ri-14322894").resolve(),
        clone,
    )
    for root in blocked:
        if resolved == root or root in resolved.parents:
            return f"output directory overlaps {root}"
    if clone == shared or str(clone) == SHARED_CHECKOUT:
        return "qualify.py is running from the shared checkout"
    return None


def replay_root() -> str | None:
    raw = os.environ.get("HALO_REPLAY")
    if not raw:
        return "HALO_REPLAY is unset"
    try:
        got = Path(raw).resolve()
        shared = Path(SHARED_CHECKOUT).resolve()
        clone = ROOT.resolve()
    except OSError as exc:
        return f"HALO_REPLAY: {exc}"
    if got == shared or str(got) == SHARED_CHECKOUT:
        return "HALO_REPLAY is the shared checkout"
    if got != clone:
        return "HALO_REPLAY is not the clone that contains qualify.py"
    return None


def require_file(path: Path) -> None:
    if not path.is_file():
        raise Stop(f"missing {path}", [str(path)])


def meta_for(binary: Path, cache: Path, query: Path, log_text: str, old_sha: str, n_ref: int) -> dict:
    return {
        "binary_sha256": sha256_file(binary),
        "theta": C.THETA_NR,
        "cache_sha256": sha256_file(cache),
        "query_sha256": sha256_file(query),
        "stock_layout": C.check_log(log_text, "stock"),
        "reference_sha256": old_sha,
        "reference_n": n_ref,
    }


def phase0(out: Path, doc: dict) -> None:
    phase = out / "phase0"
    phase.mkdir()
    proc = subprocess.run(
        ["python3", "-I", "halo/test_replay_k1.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    stdout = phase / "test_replay_k1.stdout"
    stderr = phase / "test_replay_k1.stderr"
    stdout.write_text(proc.stdout, encoding="utf-8")
    stderr.write_text(proc.stderr, encoding="utf-8")
    doc["phase0"] = {
        "started": True,
        "returncode": proc.returncode,
        "stdout": "phase0/test_replay_k1.stdout",
        "stderr": "phase0/test_replay_k1.stderr",
    }
    if proc.returncode != 0:
        raise Stop(
            f"halo/test_replay_k1.py exited {proc.returncode}",
            [str(stdout), str(stderr)],
        )


def preflight(binary: Path) -> dict:
    if sha256_file(binary) != BIN_SHA:
        raise Stop("diamond binary sha mismatch", [str(binary)])
    required = [
        QUAL / "I0.idx",
        QUAL / "stock" / "S0.m8",
        QUAL / "stock" / "S0.log",
        REF / "update_output.m8",
        *(REF / name for name in FASTA_AND_INDEX),
        *(REF / name for name in LOGS),
        OLD,
        NEW,
        QUERY,
    ]
    for path in required:
        require_file(path)
    if sha256_file(REF / "update_output.m8") != M8_SHA:
        raise Stop(
            "qualified m8 sha is not the frozen W1 output",
            [str(REF / "update_output.m8")],
        )
    header = index_header(QUAL / "I0.idx")
    n_header = header.get("n")
    if type(n_header) is not int or n_header != N_OLD:
        raise Stop(f"qualified index n is {n_header!r}", [str(QUAL / "I0.idx")])
    old_sha = sha256_file(OLD)
    if header.get("source_sha256") != old_sha or header.get("source_suffix_gz") is not True:
        raise Stop(
            "qualified index does not match the old release",
            [str(QUAL / "I0.idx"), str(OLD)],
        )
    try:
        stock_log = (QUAL / "stock" / "S0.log").read_text(encoding="utf-8", errors="replace")
        return meta_for(binary, QUAL / "stock" / "S0.m8", QUERY, stock_log, old_sha, n_header)
    except C.ContractError as exc:
        raise Stop(f"qualified stock log: {exc}", [str(QUAL / "stock" / "S0.log")]) from exc


def compare(work: Path, status: dict, calls: list[list[str]]) -> None:
    status_path = work / "status.json"
    if status.get("status") != "PUBLISHED":
        raise Stop(
            "indexed update status "
            + str(status.get("status"))
            + " "
            + " ".join(status.get("reasons") or []),
            [str(status_path)],
        )
    if type(status.get("tripwire")) is not int or status["tripwire"] != 0:
        raise Stop(f"tripwire {status.get('tripwire')!r}", [str(status_path)])
    if "selection" in status:
        raise Stop("full update status contains selection", [str(status_path)])
    try:
        marker = ri_update.load_completed(work)
    except C.ContractError as exc:
        raise Stop(str(exc), [str(work / "completion.json")]) from exc
    got_m8 = sha256_file(work / "update_output.m8")
    if got_m8 != M8_SHA or marker.get("output_sha256") != M8_SHA:
        raise Stop(
            "m8 sha mismatch",
            [str(work / "update_output.m8"), str(REF / "update_output.m8")],
        )
    for name in FASTA_AND_INDEX:
        left, right = work / name, REF / name
        if not same_bytes(left, right):
            raise Stop(f"{name} differs from the qualified file", [str(left), str(right)])
    if sha256_file(work / "release_index.idx") != marker.get("next_index_sha256"):
        raise Stop(
            "completion marker index sha differs from release_index.idx",
            [str(work / "release_index.idx"), str(work / "completion.json")],
        )
    problem = review_invocations(calls)
    if problem:
        raise Stop(problem, [str(work / "P_disc.log"), str(work / "P_rep.log")])
    for name in LOGS:
        new_log, old_log = work / name, REF / name
        new_lines, old_lines = cpu_lines(new_log), cpu_lines(old_log)
        if new_lines != ["#CPU threads: 2"] or old_lines != ["#CPU threads: 2"]:
            raise Stop(
                f"{name} #CPU threads {new_lines} vs {old_lines}",
                [str(new_log), str(old_log)],
            )


def one_update(binary: Path, meta: dict, work: Path, doc: dict) -> None:
    if inspect.signature(ri_update.update).parameters["selection"].default != "full":
        raise Stop("selection default is not full", ["halo/ri_update.py"])
    if K != 1:
        raise Stop("refusing to start k other than 1", [])
    recorded: list[list[str]] = []
    original = HU.run_diamond

    def watch(binary_path, argv, log_path=None):
        recorded.append([str(part) for part in argv])
        problem = invocation_problem(recorded)
        if problem:
            raise RuntimeError(problem)
        return original(binary_path, argv, log_path)

    doc["phase1"] = {"started": True, "k": K, "selection": "full"}
    HU.run_diamond = watch
    try:
        status = ri_update.update(
            diamond=binary,
            old_fasta=OLD,
            index=QUAL / "I0.idx",
            new_fasta=NEW,
            query=QUERY,
            cache=QUAL / "stock" / "S0.m8",
            cache_meta=meta,
            work=work,
            theta=C.THETA_NR,
        )
    finally:
        HU.run_diamond = original
    doc["invocations"] = recorded
    doc["phase1"]["status"] = status.get("status")
    doc["phase1"]["tripwire"] = status.get("tripwire")
    compare(work, status, recorded)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: qualify.py OUT DIAMOND", file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    binary = Path(sys.argv[2])
    registered_path = ROOT / "carc" / "replay" / "REGISTERED.json"
    if not registered_path.is_file():
        print("carc/replay/REGISTERED.json is missing", file=sys.stderr)
        return 2
    try:
        registered = json.loads(registered_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"REGISTERED.json is unreadable: {exc}", file=sys.stderr)
        return 2
    if type(registered) is not dict:
        print("REGISTERED.json is not an object", file=sys.stderr)
        return 2
    replay_error = replay_root()
    if replay_error:
        print(replay_error, file=sys.stderr)
        return 2
    output_error = fresh_output(out)
    if output_error:
        print(output_error, file=sys.stderr)
        return 2
    if os.environ.get("HALO_ROOT") != HALO_ROOT:
        print(f"HALO_ROOT must be {HALO_ROOT}", file=sys.stderr)
        return 2

    doc: dict = {
        "passed": False,
        "reason": None,
        "differing": [],
        "k": K,
        "selection": "full",
        "theta_source": "contract.THETA_NR",
        "theta": list(C.THETA_NR),
        "binary_sha256": None,
        "m8_sha256": M8_SHA,
        "registration_commit": registered.get("registration_commit"),
        "job_id": os.environ.get("SLURM_JOB_ID"),
        "phase0": {"started": False},
        "phase1": {"started": False, "k": K},
        "qualified": str(QUAL),
    }

    def save() -> None:
        try:
            write_json(out / "result.json", doc)
        except (OSError, TypeError, ValueError) as exc:
            print(f"could not write result.json: {exc}", file=sys.stderr)

    try:
        check_registration(registered)
        doc["phase0"]["started"] = True
        phase0(out, doc)
        require_file(binary)
        doc["binary_sha256"] = sha256_file(binary)
        meta = preflight(binary)
        one_update(binary, meta, out / "w1", doc)
    except Stop as exc:
        doc["passed"] = False
        doc["reason"] = exc.reason
        doc["differing"] = exc.differing
        save()
        print(exc.reason, file=sys.stderr)
        for path in exc.differing:
            print(path, file=sys.stderr)
        return 1
    except Exception:
        doc["passed"] = False
        doc["reason"] = traceback.format_exc()
        save()
        traceback.print_exc()
        return 1
    doc["passed"] = True
    doc["reason"] = None
    save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
