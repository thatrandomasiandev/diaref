#!/usr/bin/env python3
"""Cut-Invariant CARC qualification driver.

Development data. Not S3. Not O1. Not a speed claim.

Usage:
  python3 -I carc/cutinv_qualify/driver.py --self-check
  python3 -I carc/cutinv_qualify/driver.py OUT
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]

REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_N = 575748
REFERENCE_L = 209017843
DIAMOND_BINARY = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
DIAMOND_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"

S2_GRID_DIR = Path("/scratch1/jjt_373/halo-carc/exploratory/shard-grid-14373825")
QUERY_DIR = Path("/scratch1/jjt_373/halo-carc/exploratory/s2b-query-14396463")
LOCAL_QUERY_RESULT = ROOT / "research/phase2/results/s2b-query-14396463.result.json"

OPEN_ITEMS = ("O1", "O6_global_dependency", "O8", "O9")

SHARDS: dict[tuple[int, str], tuple[int, ...]] = {
    (2, "natural"): (266811,),
    (2, "targeted"): (259539,),
    (4, "natural"): (130897, 266811, 431110),
    (4, "targeted"): (135318, 259539, 444666),
    (8, "natural"): (65382, 130897, 201251, 266811, 330723, 431110, 493577),
    (8, "targeted"): (65759, 135318, 204378, 259539, 326776, 444666, 491904),
}

EXPECTED_SHA256 = {
    "W1": "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857",
    "T_E": "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a",
    "T_Q": "1b07f06533c8f4c9bd1147ce17061913a1bce0625c79e42913358b9322626547",
}


@dataclass(frozen=True, slots=True)
class Workload:
    public_name: str
    stored_name: str
    query: Path


WORKLOADS = (
    Workload(
        "W1",
        "W1",
        Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
    ),
    Workload(
        "T_E",
        "TE",
        Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
    ),
    Workload(
        "T_Q",
        "TQ",
        Path("/scratch1/jjt_373/halo-carc/inputs/s0_qt_20261119.faa"),
    ),
)


@dataclass(frozen=True, slots=True)
class S2Cell:
    k: int
    cut: str
    groups: int
    workload: Workload


@dataclass(frozen=True, slots=True)
class QueryCell:
    kind: str
    content: str
    cell: str
    expected_d: int


QUERY_CELLS = (
    QueryCell("modify", "match", "full", 0),
    QueryCell("modify", "match", "without_mod", 1),
    QueryCell("delete", "none", "full", 0),
    QueryCell("delete", "none", "without_N", 1),
)

QUERY_FULL_SHARDS = SHARDS[(4, "targeted")]


class QualificationError(Exception):
    """The qualification failed."""


class Unmeasured(QualificationError):
    """A required stored comparison file was absent."""


def install_import_path() -> None:
    root = str(ROOT)
    while root in sys.path:
        sys.path.remove(root)
    sys.path.insert(0, root)


def sha256_bytes(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise QualificationError(f"diamond binary unavailable: {path}") from exc
    return digest.hexdigest()


def verify_diamond_binary() -> None:
    observed = sha256_file(DIAMOND_BINARY)
    if observed != DIAMOND_SHA256:
        raise QualificationError(
            f"diamond binary hash mismatch: {DIAMOND_BINARY} sha256={observed}, expected {DIAMOND_SHA256}"
        )


def read_required(path: Path, label: str) -> bytes:
    if not path.is_file():
        raise Unmeasured(f"{label}: missing {path}")
    return path.read_bytes()


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def shard_ranges(boundaries: Sequence[int], n: int = REFERENCE_N) -> list[tuple[int, int]]:
    points = [0, *boundaries, n]
    ranges: list[tuple[int, int]] = []
    for start, stop in zip(points, points[1:]):
        if not (0 <= start < stop <= n):
            raise QualificationError(f"invalid shard range {start}:{stop}")
        ranges.append((start, stop))
    return ranges


def shard_arg(boundaries: Sequence[int]) -> str:
    return ",".join(f"{start}:{stop}" for start, stop in shard_ranges(boundaries))


def s2_plan() -> list[S2Cell]:
    cells: list[S2Cell] = []
    for k in (2, 4, 8):
        for cut in ("natural", "targeted"):
            for groups in (1, 4):
                for workload in WORKLOADS:
                    cells.append(S2Cell(k, cut, groups, workload))
    return cells


def stored_s2_paths(cell: S2Cell) -> tuple[Path, Path]:
    name = cell.workload.stored_name
    stock = S2_GRID_DIR / "stock" / name / "run1" / "out.m8"
    fhat = S2_GRID_DIR / "fhat" / name / f"k{cell.k}" / cell.cut / f"req{cell.groups}" / "fhat.m8"
    return stock, fhat


def run_cutinv(args: Sequence[str]) -> None:
    install_import_path()
    from cutinv.cli import main as cutinv_main

    code = cutinv_main(list(args))
    if code != 0:
        raise QualificationError(f"cutinv exited {code}: {' '.join(args)}")


def run_check(run_dir: Path) -> None:
    run_cutinv(["check", "--run", str(run_dir)])


def compare_equal(label: str, observed: bytes, expected: bytes, detail: dict[str, object]) -> None:
    if observed != expected:
        detail.update(
            {
                "status": "FAIL",
                "failure": label,
                "observed_sha256": sha256_bytes(observed),
                "expected_sha256": sha256_bytes(expected),
                "observed_bytes": len(observed),
                "expected_bytes": len(expected),
            }
        )
        raise QualificationError(f"{label}: byte mismatch")


def multiset_d(left: bytes, right: bytes) -> int:
    left_counts = Counter(left.splitlines())
    right_counts = Counter(right.splitlines())
    keys = set(left_counts) | set(right_counts)
    return sum(abs(left_counts[key] - right_counts[key]) for key in keys)


def run_s2_cell(out: Path, cell: S2Cell) -> dict[str, object]:
    stock_path, fhat_path = stored_s2_paths(cell)
    detail: dict[str, object] = {
        "section": "s2_grid",
        "k": cell.k,
        "cut": cell.cut,
        "groups": cell.groups,
        "workload": cell.workload.public_name,
        "status": "RUNNING",
        "stored_stock": str(stock_path),
        "stored_fhat": str(fhat_path),
    }

    stock = read_required(stock_path, "s2 stored stock")
    fhat = read_required(fhat_path, "s2 stored Fhat")
    expected_hash = EXPECTED_SHA256[cell.workload.public_name]

    run_dir = out / "s2_grid" / f"k{cell.k}" / cell.cut / f"g{cell.groups}" / cell.workload.public_name
    run_cutinv(
        [
            "search",
            "--engine",
            "diamond",
            "--query",
            str(cell.workload.query),
            "--reference",
            str(REFERENCE),
            "--out",
            str(run_dir),
            "--groups",
            str(cell.groups),
            "--shards",
            shard_arg(SHARDS[(cell.k, cell.cut)]),
        ]
    )
    run_check(run_dir)

    published_path = run_dir / "published.m8"
    published = read_required(published_path, "cutinv published body")
    observed_hash = sha256_bytes(published)
    detail.update(
        {
            "run_dir": str(run_dir),
            "published_sha256": observed_hash,
            "expected_sha256": expected_hash,
            "stored_stock_sha256": sha256_bytes(stock),
            "stored_fhat_sha256": sha256_bytes(fhat),
        }
    )
    if observed_hash != expected_hash:
        detail["status"] = "FAIL"
        if cell.workload.public_name == "T_Q":
            detail["stop_reason"] = "T_Q prediction mismatch; no alternate command was run"
        raise QualificationError(f"s2 {cell.workload.public_name}: hash mismatch")
    compare_equal("published_vs_stored_stock", published, stock, detail)
    compare_equal("published_vs_stored_fhat", published, fhat, detail)
    detail["status"] = "PASS"
    return detail


def query_cell_dir(cell: QueryCell) -> Path:
    return QUERY_DIR / f"cell_{cell.kind}_{cell.content}"


def query_result_path() -> Path:
    return QUERY_DIR / "result.json"


def load_query_result(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise Unmeasured(f"query result missing: {path}") from exc
    if not isinstance(payload, dict):
        raise QualificationError(f"query result is not an object: {path}")
    return payload


def query_result_cells(payload: dict) -> dict[tuple[str, str, str], dict]:
    raw = payload.get("cells")
    if not isinstance(raw, list):
        raise QualificationError("query result has no cells array")
    cells: dict[tuple[str, str, str], dict] = {}
    for row in raw:
        if not isinstance(row, dict):
            continue
        key = (str(row.get("kind")), str(row.get("content")), str(row.get("cell")))
        cells[key] = row
    return cells


def validate_query_controls(payload: dict) -> list[dict[str, object]]:
    rows = query_result_cells(payload)
    details: list[dict[str, object]] = []
    for cell in QUERY_CELLS:
        key = (cell.kind, cell.content, cell.cell)
        row = rows.get(key)
        if row is None:
            raise QualificationError(f"query result missing cell {key}")
        d = row.get("d")
        detail = {
            "section": "query_registered_cell",
            "kind": cell.kind,
            "content": cell.content,
            "cell": cell.cell,
            "expected_d": cell.expected_d,
            "observed_d": d,
        }
        if d != cell.expected_d:
            detail["status"] = "FAIL"
            details.append(detail)
            raise QualificationError(f"query cell {key}: d={d}, expected {cell.expected_d}")
        if cell.cell != "full" and d == 0:
            detail["status"] = "UNEXERCISED"
            details.append(detail)
            raise QualificationError(f"query control {key}: d=0 is UNEXERCISED")
        detail["status"] = "PASS"
        details.append(detail)
    return details


def run_query_full_cell(out: Path, cell: QueryCell) -> dict[str, object]:
    source = query_cell_dir(cell)
    q0 = source / "q0.faa"
    q1 = source / "q1.faa"
    old_out = source / "out_q0.m8"
    stock = source / "stock_q1.m8"
    detail: dict[str, object] = {
        "section": "query_full",
        "kind": cell.kind,
        "content": cell.content,
        "cell": cell.cell,
        "status": "RUNNING",
        "source_dir": str(source),
    }
    stock_body = read_required(stock, "query stored stock_q1")
    for path, label in ((q0, "q0"), (q1, "q1"), (old_out, "old_out")):
        if not path.is_file():
            raise Unmeasured(f"query {label}: missing {path}")

    run_dir = out / "query_main" / f"{cell.kind}_{cell.content}" / "full"
    run_cutinv(
        [
            "update",
            "--engine",
            "diamond",
            "--old-query",
            str(q0),
            "--new-query",
            str(q1),
            "--old-reference",
            str(REFERENCE),
            "--new-reference",
            str(REFERENCE),
            "--old-out",
            str(old_out),
            "--out",
            str(run_dir),
            "--groups",
            "4",
            "--shards",
            shard_arg(QUERY_FULL_SHARDS),
        ]
    )
    run_check(run_dir)

    published = read_required(run_dir / "published.m8", "query cutinv published body")
    d = multiset_d(published, stock_body)
    detail.update(
        {
            "run_dir": str(run_dir),
            "d": d,
            "published_sha256": sha256_bytes(published),
            "stock_sha256": sha256_bytes(stock_body),
        }
    )
    if d != 0:
        detail["status"] = "FAIL"
        raise QualificationError(f"query {cell.kind}:{cell.content}: d={d}, expected 0")
    compare_equal("query_published_vs_stock_q1", published, stock_body, detail)
    detail["status"] = "PASS"
    return detail


def blank_result() -> dict[str, object]:
    return {
        "label": "CUTINV_QUALIFY",
        "development_data": True,
        "s3": False,
        "speed_claim": False,
        "development_exact_is_not_O1": True,
        "open": {item: "open" for item in OPEN_ITEMS},
        "reference_n": REFERENCE_N,
        "reference_L": REFERENCE_L,
        "cells": [],
        "status": "RUNNING",
    }


def run(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    result = blank_result()
    result_path = out / "result.json"
    write_json(result_path, result)

    try:
        verify_diamond_binary()

        for cell in s2_plan():
            detail = run_s2_cell(out, cell)
            result["cells"].append(detail)  # type: ignore[index]
            write_json(result_path, result)

        query_payload = load_query_result(query_result_path())
        control_details = validate_query_controls(query_payload)
        for detail in control_details:
            result["cells"].append(detail)  # type: ignore[index]
        write_json(result_path, result)

        for cell in QUERY_CELLS:
            if cell.cell == "full":
                detail = run_query_full_cell(out, cell)
                result["cells"].append(detail)  # type: ignore[index]
                write_json(result_path, result)

    except Unmeasured as exc:
        result["status"] = "UNMEASURED"
        result["stop_reason"] = str(exc)
        write_json(result_path, result)
        print(f"cutinv-qualify: UNMEASURED: {exc}", file=sys.stderr)
        return 3
    except QualificationError as exc:
        result["status"] = "FAIL"
        result["stop_reason"] = str(exc)
        write_json(result_path, result)
        print(f"cutinv-qualify: FAIL: {exc}", file=sys.stderr)
        return 1

    result["status"] = "PASS"
    write_json(result_path, result)
    print("cutinv-qualify: PASS")
    return 0


def assert_hex_sha(value: str) -> None:
    if len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
        raise AssertionError(f"not a lowercase SHA-256 hex digest: {value!r}")


def self_check() -> None:
    planned_s2 = s2_plan()
    if len(planned_s2) != 36:
        raise AssertionError(f"planned {len(planned_s2)} S2 cells, not 36")
    if len({(c.k, c.cut, c.groups, c.workload.public_name) for c in planned_s2}) != 36:
        raise AssertionError("S2 plan has duplicate cells")
    if tuple((c.kind, c.content, c.cell, c.expected_d) for c in QUERY_CELLS) != (
        ("modify", "match", "full", 0),
        ("modify", "match", "without_mod", 1),
        ("delete", "none", "full", 0),
        ("delete", "none", "without_N", 1),
    ):
        raise AssertionError("query cell plan drifted")

    for digest in EXPECTED_SHA256.values():
        assert_hex_sha(digest)
    for key, boundaries in SHARDS.items():
        ranges = shard_ranges(boundaries)
        if ranges[0][0] != 0 or ranges[-1][1] != REFERENCE_N:
            raise AssertionError(f"shards do not cover reference: {key}")
        if len(ranges) != key[0]:
            raise AssertionError(f"k mismatch for shards: {key}")

    query_payload = load_query_result(LOCAL_QUERY_RESULT)
    validate_query_controls(query_payload)

    real_run = subprocess.run

    def no_subprocess(*_args, **_kwargs):
        raise AssertionError("self-check attempted to start a subprocess")

    subprocess.run = no_subprocess
    try:
        install_import_path()
        import cutinv.cli  # noqa: F401
        import cutinv.discovery  # noqa: F401
        import cutinv.replay  # noqa: F401
        import cutinv.update  # noqa: F401
    finally:
        subprocess.run = real_run

    print("cutinv-qualify self-check ok")


def main(argv: Sequence[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    return run(Path(argv[0]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
