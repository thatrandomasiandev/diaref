#!/usr/bin/env python3
"""Record the full-selector source pin. No tests and no searches.

Run under Slurm with HALO_FRONTIER set to the isolated snapshot.
The process imports ri_format from that tree and writes one JSON file.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

SNAPSHOT = Path(os.environ["HALO_FRONTIER"]).resolve()
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout").resolve()
EXPECTED = "91c464247dda567a133dac93f6efc7b27df2b5b3"
FILES = (
    "halo/contract.py",
    "halo/update.py",
    "nrec/nrec.py",
    "engineering/fast_update.py",
    "halo/ri_format.py",
    "halo/frontier.py",
    "halo/ri_update.py",
    "halo/release_index.py",
    "halo/test_frontier.py",
    "carc/frontier/qualify.py",
    "carc/frontier/PROTOCOL.md",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_head(root: Path) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=False, capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(proc.stderr.strip() or "git rev-parse failed")
    return proc.stdout.strip()


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: pin_select_sets.py OUT", file=sys.stderr)
        return 2
    out = Path(sys.argv[1])
    if SNAPSHOT == SHARED or SHARED in SNAPSHOT.parents:
        print("refusing the shared checkout", file=sys.stderr)
        return 2
    if not out.is_dir() or any(out.iterdir()):
        print("output directory must exist and be empty", file=sys.stderr)
        return 2
    head = git_head(SNAPSHOT)
    for rel in ("halo", "nrec", "engineering"):
        sys.path.insert(0, str(SNAPSHOT / rel))
    import ri_format

    module = Path(ri_format.__file__).resolve()
    if module != (SNAPSHOT / "halo" / "ri_format.py").resolve():
        print(f"ri_format resolved to {module}", file=sys.stderr)
        return 2
    if SHARED in module.parents:
        print(f"ri_format resolved inside the shared checkout: {module}", file=sys.stderr)
        return 2
    source = inspect.getsource(ri_format.select_sets)
    payload = {
        "kind": "frontier_source_pin",
        "job_id": os.environ.get("SLURM_JOB_ID"),
        "snapshot": str(SNAPSHOT),
        "git_revision": head,
        "expected_registration": EXPECTED,
        "registration_matches_snapshot": head == EXPECTED,
        "python": sys.version,
        "python_implementation": platform.python_implementation(),
        "module_path": str(module),
        "module_is_isolated_snapshot": True,
        "select_sets_source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "select_sets_lines": source.count("\n"),
        "sha256": {rel: sha256_file(SNAPSHOT / rel) for rel in FILES},
        "tests_executed": False,
        "searches_executed": False,
    }
    text = json.dumps(payload, indent=1, sort_keys=True) + "\n"
    temporary = out / "pin.json.tmp"
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, out / "pin.json")
    print(payload["select_sets_source_sha256"])
    print(payload["module_path"])
    print(payload["git_revision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
