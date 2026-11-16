#!/usr/bin/env python3
"""Inventory all git-ignored working files before any cleanup. Read-only: deletes nothing.

Writes inventory/working_files.json (path, bytes, sha256, class, how to reproduce) and
inventory/INVENTORY.md (summary). Usage: python3 -I inventory/build_inventory.py
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRATION = {  # folder -> registration commit (from run_commit.txt where present)
    "pilots/pilot1_halo": "pilots/pilot1_halo/run_commit.txt",
    "pilots/pilot4_cross_release": "pilots/pilot4_cross_release/run_commit.txt",
    "pilots/pilot4b_two_axis": "pilots/pilot4b_two_axis/run_commit.txt",
    "pilots/pilot4c_query_axis": "pilots/pilot4c_query_axis/run_commit.txt",
    "pilots/pilot4e_query_halo_sufficiency": "pilots/pilot4e_query_halo_sufficiency/run_commit.txt",
    "pilots/pilot4d_delta_plus": "pilots/pilot4d_delta_plus/run_commit.txt",
    "benchmark": "benchmark/run_commit.txt",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def classify(rel: str) -> tuple[str, str]:
    name = rel.rsplit("/", 1)[-1]
    if "/inputs/" in rel:
        if name.endswith(".fasta.gz") or name.endswith(".faa.gz"):
            return "downloaded_input", "pilots/pilot1_halo/fetch_inputs.sh or pilot4_cross_release/fetch_old.sh (md5-checked)"
        if name == "diamond":
            return "built_binary", "fetch_inputs.sh: build DIAMOND tag v2.2.5 (source commit 6dc5717)"
        return "build_tree", "fetch_inputs.sh"
    if name.endswith(".dmnd"):
        return "derived_database", "rerun the folder's registered runner (database md5s recorded in results)"
    if name.endswith(".faa") or name.endswith(".manifest"):
        return "derived_fasta_or_manifest", "rerun the folder's registered runner (deterministic construction)"
    if name.endswith(".m8"):
        return "search_output_evidence", "rerun registered runner; searches were shown deterministic (S = S')"
    if name.endswith(".json") or name.endswith(".log") or name.endswith(".txt"):
        return "evidence_metadata", "keep"
    return "other", "inspect before deleting"


def main() -> None:
    ignored = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--others", "--ignored", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout.split()
    recs, by_class, by_dir = [], defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for rel in sorted(ignored):
        p = ROOT / rel
        if not p.is_file() or "__pycache__" in rel or rel.endswith(".DS_Store") or rel.startswith("tare/"):
            continue
        cls, how = classify(rel)
        size = p.stat().st_size
        recs.append({"path": rel, "bytes": size, "sha256": sha256(p), "class": cls, "reproduce": how})
        by_class[cls][0] += 1; by_class[cls][1] += size
        top = "/".join(rel.split("/")[:2])
        by_dir[top][0] += 1; by_dir[top][1] += size
    regs = {}
    for folder, f in REGISTRATION.items():
        fp = ROOT / f
        regs[folder] = fp.read_text().strip() if fp.is_file() else None
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = {"generated_at_commit": head, "registrations": regs, "files": recs,
           "by_class": {k: {"files": v[0], "bytes": v[1]} for k, v in by_class.items()},
           "by_folder": {k: {"files": v[0], "bytes": v[1]} for k, v in by_dir.items()}}
    (ROOT / "inventory" / "working_files.json").write_text(json.dumps(out, indent=1))
    lines = ["# Working-file inventory (read-only; nothing deleted)", "",
             f"Generated at commit `{head[:7]}`. Full per-file list with SHA-256: `working_files.json`.", "",
             "## Registrations", "", "| Folder | Registration commit |", "|---|---|"]
    lines += [f"| `{k}` | `{(v or 'n/a')[:7]}` |" for k, v in regs.items()]
    lines += ["", "## By folder", "", "| Folder | Files | GB |", "|---|---|---|"]
    lines += [f"| `{k}` | {v[0]} | {v[1] / 1e9:.2f} |" for k, v in sorted(by_dir.items())]
    lines += ["", "## By class", "", "| Class | Files | GB | How to reproduce |", "|---|---|---|---|"]
    how = {c: next(r["reproduce"] for r in recs if r["class"] == c) for c in by_class}
    lines += [f"| {k} | {v[0]} | {v[1] / 1e9:.2f} | {how[k]} |" for k, v in sorted(by_class.items())]
    total = sum(v[1] for v in by_class.values())
    lines += ["", f"**Total ignored working data: {total / 1e9:.2f} GB.**", ""]
    (ROOT / "inventory" / "INVENTORY.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
