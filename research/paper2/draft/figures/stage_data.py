#!/usr/bin/env python3
"""Copy cited sources into data/ and write PROVENANCE.md.

Reads only. Does not contact a cluster. SHA-256 is of the copied bytes.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

DRAFT = Path(__file__).resolve().parents[1]
DATA = DRAFT / "data"
REPO = DRAFT.parents[2]
EXECUTOR = Path("/Users/joshuaterranova/Desktop/halo-executor")

# dest name, source, job id or "", note
SOURCES: list[tuple[str, Path, str, str]] = [
    ("MODEL.md", REPO / "research/paper2/MODEL.md", "multiple", "evidence table"),
    ("INTRO.md", REPO / "research/paper2/INTRO.md", "", "introduction source"),
    ("RELATED.md", REPO / "research/paper2/RELATED.md", "", "related-work source"),
    ("PATH_FORWARD.md", REPO / "research/PATH_FORWARD.md", "", "may be untracked"),
    ("RESULT_GRID.md", REPO / "carc/shard/RESULT_GRID.md", "14373825", "shard grid"),
    ("RESULT_CONTROLS.md", REPO / "carc/shard/RESULT_CONTROLS.md", "14375515", "controls and multi-block"),
    ("ablation_RESULT.md", REPO / "carc/ablation/RESULT.md", "14370248", "halo ablation"),
    ("distance_RESULT.md", REPO / "carc/distance/RESULT.md", "14370249", "command distance"),
    ("blast_RESULT.md", REPO / "carc/blast_shard/RESULT.md", "14396279", "BLAST+ aggregate; W1 is 14432682"),
    ("mp_chunked_REVIEW.md", REPO / "carc/mp_chunked/REVIEW.md", "14384991", "review that read result.json"),
    ("RDEL_DIAGNOSIS.md", REPO / "research/phase2/RDEL_DIAGNOSIS.md", "14455793", "registered failure"),
    ("MMSEQS_CONTRACT.md", REPO / "research/phase2/MMSEQS_CONTRACT.md", "", "source refusal; no binary run"),
    ("S3_DESIGN.md", REPO / "research/phase2/S3_DESIGN.md", "14432989", "UniRef sizing; S3 not run"),
    ("GAP_COUNTS.md", REPO / "research/phase2/GAP_COUNTS.md", "14393023", "gap census; UniRef |G_E|"),
    ("CONTEXT_SOURCE.md", REPO / "research/phase2/CONTEXT_SOURCE.md", "", "source radii"),
    ("SWISSPROT_FALLBACK.md", REPO / "research/phase2/SWISSPROT_FALLBACK.md", "", "2026_04 counts and churn"),
    ("real_release_REVIEW.md", REPO / "carc/real_release/REVIEW.md", "14458824", "review; self-check counts, not result.json"),
    ("real_release_PROTOCOL.md", REPO / "carc/real_release/PROTOCOL.md", "14458824", "registration"),
    ("window2_PROTOCOL.md", REPO / "carc/window2/PROTOCOL.md", "14387477", "plan, not the job result"),
    ("window2_PREDICTION.md", REPO / "carc/window2/PREDICTION.md", "14387477", "prediction"),
    ("boundary_PROTOCOL.md", REPO / "carc/boundary/PROTOCOL.md", "14387494", "factorial plan"),
    ("s2b_flip_REVIEW.md", REPO / "carc/s2b_flip/REVIEW.md", "14387494", "review that opened boundary result.json"),
    ("contract.py", REPO / "halo/contract.py", "", "theta_nr source; frozen, copied only"),
    ("REVIEW_INDEPENDENT.md", REPO / "research/phase2/REVIEW_INDEPENDENT.md", "", "ruling 1"),
    ("REVIEW_MODEL.md", REPO / "research/paper2/REVIEW_MODEL.md", "", "model review"),
    ("REVIEW_DESIGN.md", REPO / "research/phase2/REVIEW_DESIGN.md", "", "design review"),
    ("REVIEW_WINDOW2.md", REPO / "research/phase2/REVIEW_WINDOW2.md", "14387477", "plan review"),
    ("q0_REVIEW.md", REPO / "carc/q0/REVIEW.md", "14433386", "registration review; outcome is in MODEL"),
    ("SPEC.md", EXECUTOR / "cutinv/SPEC.md", "", "executor branch, not p2-pilots"),
    ("REVIEW_DBSIZE.md", EXECUTOR / "cutinv/REVIEW_DBSIZE.md", "14434127", "untracked on executor worktree"),
    ("cutinv_update.py", EXECUTOR / "cutinv/update.py", "", "executor branch; deletion_neighborhood"),
]


def git_rev(path: Path) -> str:
    repo = REPO if str(path).startswith(str(REPO)) else EXECUTOR
    try:
        rel = path.resolve().relative_to(repo.resolve())
    except ValueError:
        return "outside-repo"
    tracked = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "--error-unmatch", str(rel)],
        capture_output=True,
        text=True,
    )
    if tracked.returncode != 0:
        return "untracked"
    rev = subprocess.run(
        ["git", "-C", str(repo), "log", "-1", "--format=%H", "--", str(rel)],
        capture_output=True,
        text=True,
        check=True,
    )
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return f"{head.stdout.strip()}@{rev.stdout.strip()}"


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    rows = [
        "| File | Job id | Source path | Git | SHA-256 |",
        "|---|---|---|---|---|",
    ]
    for dest, src, job, note in SOURCES:
        if not src.is_file():
            raise SystemExit(f"missing source: {src}")
        target = DATA / dest
        shutil.copyfile(src, target)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        rev = git_rev(src)
        rows.append(
            f"| `{dest}` | {job or '—'} | `{src}` | `{rev}` | `{digest}` |"
        )
        rows.append(f"|  |  | {note} |  |  |")
    text = (
        "# Provenance\n\n"
        "Copies used by `figures/extract.py`. SHA-256 is of the copy in this directory. "
        "A job id names the run the file reports. Files without a result body are registrations, "
        "reviews, or source. Nothing here was fetched from a cluster for this draft.\n\n"
        + "\n".join(rows)
        + "\n\n"
        "Not in this checkout, so not copied: job result bodies for 14458824 "
        "(cause split of W, letter total, executor-versus-driver bytes), "
        "14455567 (cell count behind PASS), and 14387477 (which phases finished). "
        "See `UNTRACED.md` after extraction.\n"
    )
    (DATA / "PROVENANCE.md").write_text(text)
    print(f"staged {len(SOURCES)} files")


if __name__ == "__main__":
    main()
