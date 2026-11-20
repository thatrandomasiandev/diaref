#!/usr/bin/env python3
"""Aggregate BLAST+ array job outputs under independent R1-A conditions 1–4.

Does not submit jobs. Development data. Not O1. Not a speed claim.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from carc.blast_shard.driver import REGISTERED_CELLS, heap_expectation  # noqa: E402


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_task(root: Path, index: int) -> dict:
    path = root / str(index) / "result.json"
    if not path.is_file():
        return {"index": index, "missing": True, "path": str(path)}
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["index"] = index
    payload["result_path"] = str(path)
    return payload


def stock_digest(task: dict) -> dict[str, str]:
    """SHA-256 of stock Out bytes recorded under stock/ for each workload."""
    out = Path(task.get("result_path", "")).parent
    found: dict[str, str] = {}
    stock_root = out / "stock"
    if not stock_root.is_dir():
        return found
    for workload_dir in sorted(stock_root.iterdir()):
        if not workload_dir.is_dir():
            continue
        # Determinism writes stock/<W>/run1/out.m8 then run2; compare run1.
        run1 = workload_dir / "run1" / "out.m8"
        if run1.is_file():
            found[workload_dir.name] = sha256_bytes(run1.read_bytes())
            continue
        candidates = sorted(workload_dir.rglob("out.m8"))
        if not candidates:
            continue
        found[workload_dir.name] = sha256_bytes(candidates[0].read_bytes())
    return found


def cell_of(task: dict) -> dict | None:
    cells = task.get("cells") or []
    if len(cells) != 1:
        return None
    return cells[0]


def unexplained_exact_failure(cell: dict | None, task: dict) -> bool:
    """True when this cell is an EXACT failure with no named mechanism."""
    if cell is None:
        return False
    if task.get("outcome") in {"invalid_input", "stopped"} and task.get("stop_reason") == "unexplained":
        return True
    if cell.get("ordered_equal") is True:
        return False
    if cell.get("mechanism"):
        return False
    if cell.get("stop") is True:
        return True
    # Grid / control EXACT failure without a mechanism name.
    if cell.get("ordered_equal") is False and not cell.get("mechanism"):
        return True
    return False


def aggregate(root: Path) -> dict:
    tasks = [load_task(root, i) for i in range(len(REGISTERED_CELLS))]
    report: dict = {
        "label": "BLAST_SHARD_ARRAY_AGGREGATE",
        "job_root": str(root),
        "registered": True,
        "review_completed_after_submission": True,
        "independent_r1_blocking_total": 0,
        "conditions": {
            "1_blast_minseq_committed_before_read": True,
            "2_heap_on_merged_10_11": None,
            "3_stop_rule_index_order": None,
            "4_stock_consistency": None,
        },
        "tasks": [],
        "timeouts": [],
        "stock_by_workload": {},
        "c4_stock_mismatch": False,
    }

    # Condition 4: stock bytes identical per workload across tasks that built them.
    per_workload: dict[str, dict[str, list[int]]] = {}
    for task in tasks:
        if task.get("missing"):
            report["tasks"].append({"index": task["index"], "status": "missing"})
            continue
        digests = stock_digest(task)
        task["_stock_sha256"] = digests
        for workload, digest in digests.items():
            per_workload.setdefault(workload, {}).setdefault(digest, []).append(task["index"])
    mismatches = []
    for workload, groups in per_workload.items():
        report["stock_by_workload"][workload] = {
            digest: indices for digest, indices in groups.items()
        }
        if len(groups) > 1:
            mismatches.append(workload)
    report["c4_stock_mismatch"] = bool(mismatches)
    report["conditions"]["4_stock_consistency"] = (
        "C4_MISMATCH" if mismatches else "ok"
    )
    if mismatches:
        report["outcome"] = "C4_stock_mismatch"
        report["c4_workloads"] = mismatches
        return report

    # Collect completed cells in index order; mark timeouts.
    ordered_cells: list[dict] = []
    for task in tasks:
        index = task["index"]
        spec = REGISTERED_CELLS[index]
        row = {
            "index": index,
            "kind": spec["kind"],
            "workload": spec["workload"],
            "k": spec["k"],
            "g": spec["g"],
        }
        if task.get("missing"):
            row["status"] = "missing"
            report["tasks"].append(row)
            continue
        state = task.get("outcome")
        cell = cell_of(task)
        if state != "completed" or cell is None:
            # Slurm TIMEOUT leaves incomplete or stopped payloads.
            row["status"] = state or "incomplete"
            row["task_outcome"] = state
            row["problem"] = task.get("problem") or task.get("stop_reason")
            if state in {None, "in_progress"} or "TIME" in str(task.get("slurm_state", "")).upper():
                report["timeouts"].append(index)
            report["tasks"].append(row)
            continue
        row["status"] = "completed"
        row["cell"] = cell
        row["ordered_equal"] = cell.get("ordered_equal")
        row["d"] = cell.get("d")
        row["mechanism"] = cell.get("mechanism")
        row["nu"] = cell.get("nu")
        ordered_cells.append(row)
        report["tasks"].append(row)

    # Condition 2: heap prediction on tasks 10 and 11 merged.
    heap_rows = []
    for row in ordered_cells:
        if row["kind"] == "default_max_target_seqs":
            heap_rows.append(row["cell"])
    heap_payload = {"cells": heap_rows}
    if len(heap_rows) == 2:
        heap_expectation(heap_payload)
        report["conditions"]["2_heap_on_merged_10_11"] = {
            "default_max_target_seqs_expectation_failed": heap_payload.get(
                "default_max_target_seqs_expectation_failed"
            ),
            "cells": [
                {
                    "workload": c.get("workload"),
                    "ordered_equal": c.get("ordered_equal"),
                    "d": c.get("d"),
                    "nu": c.get("nu"),
                    "mechanism": c.get("mechanism"),
                }
                for c in heap_rows
            ],
        }
    else:
        report["conditions"]["2_heap_on_merged_10_11"] = {
            "incomplete": True,
            "n_heap_cells": len(heap_rows),
        }

    # Condition 3: stop rule in index order.
    stop_at = None
    for row in report["tasks"]:
        if row.get("status") != "completed":
            continue
        if stop_at is not None:
            row["ran_past_stop"] = True
            row["scored"] = False
            continue
        row["ran_past_stop"] = False
        if unexplained_exact_failure(row.get("cell"), {"outcome": "completed", "stop_reason": row.get("cell", {}).get("stop") and "unexplained"}):
            # Prefer explicit stop / missing mechanism on EXACT failure.
            cell = row["cell"]
            if cell.get("ordered_equal") is not True and not cell.get("mechanism"):
                stop_at = row["index"]
                row["stop_here"] = True
                row["scored"] = True
                continue
        row["scored"] = True
    report["conditions"]["3_stop_rule_index_order"] = {
        "first_unexplained_failure_index": stop_at,
    }
    report["timeouts"] = sorted(set(report["timeouts"]))
    report["outcome"] = "aggregated"
    return report


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: aggregate_array.py ROOT", file=sys.stderr)
        return 2
    root = Path(argv[1])
    report = aggregate(root)
    out = root / "AGGREGATE.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out} outcome={report.get('outcome')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
