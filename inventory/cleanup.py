#!/usr/bin/env python3
"""Delete only inventoried, reproducible generated files (databases, generated FASTAs, manifests).

D = {class in (derived_database, derived_fasta_or_manifest)} minus protected files.
Each file: no symlink, resolved path inside an allowed working directory, current SHA-256 equal to the
committed inventory; otherwise skip and report. Deletes individual files only (no recursive deletion).
Writes inventory/cleanup_record.json; never edits working_files.json.
Usage: python3 -I inventory/cleanup.py [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INV = ROOT / "inventory" / "working_files.json"
DELETE_CLASSES = {"derived_database", "derived_fasta_or_manifest"}
ALLOWED_WORK_DIRS = [ROOT / "benchmark" / "work", *sorted((ROOT / "pilots").glob("*/work")),
                     *sorted((ROOT / "engineering").glob("work*"))]
PROTECTED = {  # read directly by registered runners (pilots 4c, 4d, 4e) and the benchmark
    "pilots/pilot4b_two_axis/work/q1000.faa",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def inside_allowed(p: Path) -> Path | None:
    for d in ALLOWED_WORK_DIRS:
        try:
            p.relative_to(d.resolve())
            return d
        except ValueError:
            continue
    return None


def main() -> int:
    dry = "--dry-run" in sys.argv
    inv = json.loads(INV.read_text())
    free_before = shutil.disk_usage(ROOT).free
    deleted, skipped, protected = [], [], []
    for rec in inv["files"]:
        if rec["class"] not in DELETE_CLASSES:
            continue
        rel = rec["path"]
        if rel in PROTECTED or "/inputs/" in rel:
            protected.append(rel); continue
        p = ROOT / rel
        if p.is_symlink():
            skipped.append({"path": rel, "reason": "symbolic link"}); continue
        if not p.exists():
            skipped.append({"path": rel, "reason": "missing"}); continue
        rp = p.resolve()
        if inside_allowed(rp) is None:
            skipped.append({"path": rel, "reason": f"resolved path outside allowed work dirs: {rp}"}); continue
        if not rp.is_file():
            skipped.append({"path": rel, "reason": "not a regular file"}); continue
        cur = sha256(rp)
        if cur != rec["sha256"]:
            skipped.append({"path": rel, "reason": "sha256 mismatch", "inventory": rec["sha256"], "current": cur}); continue
        if not dry:
            rp.unlink()
        deleted.append({"path": rel, "bytes": rec["bytes"], "sha256": rec["sha256"]})
    free_after = shutil.disk_usage(ROOT).free
    out = {"dry_run": dry, "at_utc": datetime.now(timezone.utc).isoformat(),
           "inventory_file": "inventory/working_files.json",
           "inventory_generated_at_commit": inv["generated_at_commit"],
           "classes_deleted": sorted(DELETE_CLASSES), "protected": protected,
           "deleted_files": len(deleted), "bytes_removed": sum(d["bytes"] for d in deleted),
           "skipped": skipped, "free_bytes_before": free_before, "free_bytes_after": free_after,
           "deleted": deleted}
    name = "cleanup_dry_run.json" if dry else "cleanup_record.json"
    (ROOT / "inventory" / name).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "deleted"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
