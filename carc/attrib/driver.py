#!/usr/bin/env python3
"""Seed attribution on the 16 flipping cells of boundary job 14387494.

Eleven registered pairs. One position mutated to X at a time. Not O1,
not S3, and not a speed claim. A stage covers a seed only when that
seed's own load includes the neighbor's first residue. This driver does
not invent distances and does not pass a seed-trace flag.

Usage:
  python3 -I carc/attrib/driver.py --self-check
  python3 -I carc/attrib/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
PROTOCOL_HERE = HERE / "PROTOCOL.md"
SBATCH_PATH = HERE / "attrib.sbatch"
MP_PROTOCOL = ROOT / "carc" / "mp" / "PROTOCOL.md"
WINDOW_DRIVER = ROOT / "carc" / "window" / "driver.py"
CONTEXT_PATH = ROOT / "research" / "phase2" / "CONTEXT_SOURCE.md"
REVIEW_PATH = ROOT / "research" / "phase2" / "REVIEW_CONTEXT.md"
COUNTED_HEADING = "Counted distance around one record"
REVIEW_LINE = "rho_blocking_total: 0"
CUTS_PATH = ROOT / "carc" / "shard" / "cuts.json"
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"
BOUNDARY_RESULT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json"
)

LABEL = "exploratory"
N_PAIRS = 11
PER_PAIR = 40
CAP = N_PAIRS * PER_PAIR
REPLICATES = 2
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
SEED = 20261123
R_LEN = 100
SHIFT_LEN = 32
AMINO_ACIDS = "ARNDCQEGHILKMFPSTWYV"
ALPHABET = set("ARNDCQEGHILKMFPSTWYVBJZX*_")
GROUPS = ("A", "KR", "EDNQ", "C", "G", "H", "ILVM", "FYW", "P", "ST")
SHAPES = ("111101110111", "111011010010111")
SLOTS = ("q_before", "q_after", "e_before", "e_after")
LAYOUTS = {
    "only": (True, True),
    "after": (True, False),
    "before": (False, True),
    "both": (False, False),
}
TRACE_FLAGS = (
    "--log", "--verbose", "-v", "--output-hits", "--log-extend",
    "--log-query", "--log-subject", "--trace-pt-fetch-size",
)
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FRESH_MARK = "workloads-20261120"
SELF_CHECK_ENV = "HALO_ATTRIB_SELF_CHECK"
PHASE_C_JOB = "14387477"
BOUNDARY_JOB = "14387494"

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"

# (name, q_layout, e_layout, draw 0 present, draw 1 present).
# Read from boundary-14387494/result.json. The loader must reproduce this.
EXPECTED = (
    ("CH10_WOLTR", "after", "after", True, False),
    ("CH10_WOLTR", "after", "both", True, False),
    ("CH10_WOLTR", "both", "after", True, False),
    ("CH10_WOLTR", "both", "both", True, False),
    ("VHUA_METVO", "only", "before", False, True),
    ("VHUA_METVO", "only", "both", False, True),
    ("VHUA_METVO", "after", "before", False, True),
    ("VHUA_METVO", "after", "both", False, True),
    ("VHUA_METVO", "before", "before", False, True),
    ("VHUA_METVO", "before", "both", False, True),
    ("VHUA_METVO", "both", "before", False, True),
    ("VHUA_METVO", "both", "both", False, True),
    ("ATP6_CERS5", "after", "after", False, True),
    ("ATP6_CERS5", "after", "both", False, True),
    ("ATP6_CERS5", "both", "after", False, True),
    ("ATP6_CERS5", "both", "both", False, True),
)

WORKLOADS = {
    "W1": {
        "path": Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"),
        "md5": "73885735a402007a416ddcc7ef8b694a",
        "stock": Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"),
        "stock_sha256": "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857",
    },
    "TE": {
        "path": Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa"),
        "md5": "a703200e3967517b57f8f7469bb1bd8c",
        "stock": Path("/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8"),
        "stock_sha256": "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a",
    },
}

THETA_NR = [
    "--min-score", "40",
    "-k", "0",
    "--motif-masking", "0",
    "-b", "2.0",
    "--comp-based-stats", "1",
    "--threads", "2",
    "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore",
    "--no-ranking",
]

REQUIRED_PREDICTION = (
    "No hypothesis is selected in this file.",
    "The phase-(c) minimal windows from job 14387477 are not a sufficiency result.",
    "No seed-trace flag is named.",
    "The driver does not pass a trace flag.",
    "A replicate difference stops the job.",
    "A pair is unexplained when no stage's load includes the first residue of the neighbor that changes the line.",
    "The four rho maxima are not a per-seed threshold.",
    "It does not invent distances.",
    "The driver does not fill in 20, 31, 36, 48, 51, or 67.",
    "The cap is 40 blastp runs per pair.",
    "The driver aborts before run 441.",
    "It is not O1, not S3, and not a speed claim.",
    "O1, O8, and the global-dependency part of O6 stay open.",
    "Mutate one candidate seed position to X at a time.",
)
REQUIRED_PROTOCOL = (
    "Counted distance around one record",
    "The four rho maxima are not a per-seed threshold.",
    "It does not invent distances.",
    "The driver does not fill in 20, 31, 36, 48, 51, or 67.",
    "A stage covers a carrying seed only when that seed's own load includes the neighbor residue the section names.",
    "rho_blocking_total: 0",
    "HALO_ATTRIB",
    "/scratch1/jjt_373/halo-carc/checkout",
    "exploratory/attrib-${SLURM_JOB_ID}/",
    "209017843",
    "--threads 2",
    "The driver creates `--tmpdir` before the blastp process.",
    "A replicate difference stops the job.",
    "40 blastp runs per pair",
    "aborts before run 441",
    "14387494",
    "14387477",
    "not a sufficiency result",
    "A KR EDNQ C G H ILVM FYW P ST",
    "REGISTERED",
    "The driver does not pass a trace flag.",
    "Mutate one candidate seed position to X at a time.",
)
REQUIRED_SBATCH = (
    "#SBATCH --account=biyik_1165",
    "#SBATCH --partition=main",
    "#SBATCH --constraint=epyc-7513",
    "HALO_ATTRIB",
    "/scratch1/jjt_373/halo-carc/checkout",
    "exploratory/attrib-${SLURM_JOB_ID}/",
    "python3 -I carc/attrib/driver.py",
)

_FAST = None
_REDUCTION = None


class Stop(Exception):
    def __init__(self, outcome: str, reason: str):
        super().__init__(reason)
        self.outcome = outcome
        self.reason = reason


class DiamondFailure(Exception):
    def __init__(self, code: int, tail: str):
        super().__init__(f"diamond exit {code}")
        self.code = code
        self.tail = tail


class Budget:
    def __init__(self, cap: int):
        self.cap = cap
        self.used = 0

    def room(self, count: int) -> bool:
        return self.used + count <= self.cap

    def take(self, count: int = 1) -> None:
        if self.used + count > self.cap:
            raise Stop("BUDGET", f"refusing blastp {self.used + 1}; cap is {self.cap}")
        self.used += count


def digest(path: Path, algo: str) -> str:
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def require_sentences(text: str, required: tuple[str, ...], outcome: str, label: str) -> None:
    missing = [sentence for sentence in required if sentence not in text]
    if missing:
        raise Stop(outcome, f"{label} is missing {missing[0]}")


def require_prediction_text(text: str) -> None:
    require_sentences(text, REQUIRED_PREDICTION, "PREDICTION", "PREDICTION.md")
    if "The predicted outcome is" in text:
        raise Stop("PREDICTION", "PREDICTION.md selects an outcome")


def require_prediction(path: Path = PREDICTION_PATH) -> None:
    if not path.is_file():
        raise Stop("PREDICTION", "PREDICTION.md is missing")
    require_prediction_text(path.read_text(encoding="utf-8"))


def require_protocol(path: Path = PROTOCOL_HERE) -> None:
    if not path.is_file():
        raise Stop("PROTOCOL", "attrib PROTOCOL.md is missing")
    require_sentences(path.read_text(encoding="utf-8"), REQUIRED_PROTOCOL, "PROTOCOL", "PROTOCOL.md")


def require_sbatch(path: Path = SBATCH_PATH) -> None:
    if not path.is_file():
        raise Stop("SBATCH", "attrib.sbatch is missing")
    text = path.read_text(encoding="utf-8")
    require_sentences(text, REQUIRED_SBATCH, "SBATCH", "attrib.sbatch")
    for line in text.splitlines():
        if line.startswith("#SBATCH") and "exclusive" in line:
            raise Stop("SBATCH", "a SLURM directive requests the node exclusively")


def load_theta(path: Path = MP_PROTOCOL) -> list[str]:
    text = path.read_text(encoding="utf-8")
    marker = text.find("```json")
    if marker < 0:
        raise Stop("THETA", "carc/mp/PROTOCOL.md has no JSON list")
    start = text.find("\n", marker) + 1
    end = text.find("```", start)
    loaded = json.loads(text[start:end])
    if loaded != THETA_NR:
        raise Stop("THETA", "THETA_NR differs from carc/mp/PROTOCOL.md")
    if loaded.count("--threads") != 1 or loaded[loaded.index("--threads") + 1] != "2":
        raise Stop("THETA", "THETA_NR does not carry one --threads 2")
    if loaded[loaded.index("-b") + 1] != "2.0" or "--dbsize" in loaded:
        raise Stop("THETA", "THETA_NR changed -b or already has --dbsize")
    return list(loaded)


def refuse_fresh(path: Path) -> None:
    text = str(path)
    name = Path(text).name
    if FRESH_MARK in text or (name.startswith("GCF_") and "protein.faa" in name):
        raise Stop("FRESH", f"fresh proteome workload is not called: {path}")


def refuse_checkout(path: Path) -> None:
    if os.path.realpath(path) == SHARED_CHECKOUT:
        raise Stop("CHECKOUT", "HALO_ATTRIB must not be the shared checkout")


def refuse_trace(argv: list[str]) -> None:
    for arg in argv:
        if arg in TRACE_FLAGS or (arg.startswith("--") and "trace" in arg):
            raise Stop("TRACE", f"blastp passes {arg}")


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for item in (database, query, out, tmp):
        refuse_fresh(Path(item))
    argv = [
        str(binary), "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        "--tmpdir", str(tmp),
        *THETA_NR,
        "--dbsize", str(DBSIZE),
    ]
    if argv.count("--dbsize") != 1 or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("THETA", "blastp is missing --dbsize 209017843")
    if argv.count("--threads") != 1 or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "blastp does not have one --threads 2")
    if argv[argv.index("-b") + 1] != "2.0" or argv[1] != "blastp":
        raise Stop("THETA", "blastp changed -b or the command")
    refuse_trace(argv)
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(fasta)
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "-b" in argv or "--dbsize" in argv or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "makedb carries -b or --dbsize or dropped --threads 2")
    refuse_trace(argv)
    return argv


def ensure_tmpdir(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    if not tmp.is_dir():
        raise Stop("TMP", f"tmpdir was not created: {tmp}")


def load_registered(path: Path = WINDOW_DRIVER) -> tuple[dict, ...]:
    if not path.is_file():
        raise Stop("PAIRS", "carc/window/driver.py is missing")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if "REGISTERED" not in names:
            continue
        value = ast.literal_eval(node.value)
        if len(value) != N_PAIRS:
            raise Stop("PAIRS", f"REGISTERED has {len(value)} pairs")
        rows = []
        for row in value:
            if not isinstance(row, dict):
                raise Stop("PAIRS", "REGISTERED row is not a dict")
            rows.append({
                "workload": row["workload"],
                "q": row["q"],
                "e": row["e"],
                "name": row["name"],
            })
        return tuple(rows)
    raise Stop("PAIRS", "REGISTERED is missing from carc/window/driver.py")


def load_shapes(text: str) -> tuple[str, ...]:
    found: list[str] = []
    for match in re.finditer(r"`([01]{8,})`", text):
        shape = match.group(1)
        if shape not in found:
            found.append(shape)
    if tuple(found) != SHAPES:
        raise Stop("SHAPE", "CONTEXT_SOURCE.md does not name the default shapes")
    return SHAPES


def counted_section(text: str) -> str:
    """The counted-distance section. A missing heading is not a set of distances."""
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        match = re.match(r"^#{1,6}\s+(.*?)\s*$", line)
        if match and match.group(1) == COUNTED_HEADING:
            start = index
            break
    if start is None:
        raise Stop("GEOMETRY", "Counted distance around one record is missing")
    body = []
    for line in lines[start + 1:]:
        if re.match(r"^#{1,6}\s+", line):
            break
        body.append(line)
    return "\n".join(body)


def _subsection(section: str, title: str) -> str:
    lines = section.splitlines()
    start = None
    for index, line in enumerate(lines):
        if title in line and line.strip().startswith("**"):
            start = index
            break
    if start is None:
        return ""
    body = [lines[start]]
    for line in lines[start + 1:]:
        if line.strip().startswith("**"):
            break
        body.append(line)
    return "\n".join(body)


def require_rho_review(text: str) -> None:
    """The last rho_blocking_total line must be exactly 0. Another section's total is not read."""
    rho_lines = [
        line.strip() for line in text.splitlines()
        if line.strip().startswith("rho_blocking_total:")
    ]
    if not rho_lines or rho_lines[-1] != REVIEW_LINE:
        raise Stop("REVIEW", "REVIEW_CONTEXT.md lacks the line rho_blocking_total: 0")


def parse_geometry(section: str) -> dict:
    """Intervals stated in the section. An unstated stage does not cover."""
    stage1 = None
    match = re.search(r"\[p\s*-\s*(\d+),\s*p\s*\+\s*(\d+)\)", section)
    if match and "Stage-1 fingerprint" in section:
        stage1 = (int(match.group(1)), int(match.group(2)))
    ungapped_text = _subsection(section, "Ungapped window")
    ungapped = None
    match = re.search(r"\[seed\s*-\s*(\d+),\s*seed\s*\+\s*(\d+)\)", ungapped_text)
    subject_open = "is not clipped" in ungapped_text
    query_inside = "0 before it and 0 after it" in ungapped_text
    if match and subject_open and query_inside:
        ungapped = (int(match.group(1)), int(match.group(2)))
    verify = parse_verify(_subsection(section, "verify_hit"))
    return {
        "stage1": stage1,
        "ungapped": ungapped,
        "verify": verify,
    }


def parse_verify(text: str) -> dict | None:
    """Anchor window from interval_mod. The window is not the load."""
    if "is not the record offset" not in text:
        return None
    low = re.search(
        r"\[seed\s*-\s*\(seed\s*%\s*(\d+)\),\s*seed\s*\+\s*(\d+)\)",
        text,
    )
    narrow = re.search(r"seed\s*%\s*\d+\s*<\s*(\d+)", text)
    high = re.search(r"\[seed\s*-\s*(\d+),\s*seed\s*\+\s*(\d+)\)", text)
    load = re.search(r"\[anchor\s*-\s*(\d+),\s*anchor\s*\+\s*(\d+)\)", text)
    if low is None or narrow is None or high is None or load is None:
        return None
    modulus = int(low.group(1))
    reach = int(low.group(2))
    cut = int(narrow.group(1))
    if int(high.group(1)) != cut or int(high.group(2)) != reach:
        return None
    if int(low.group(2)) != reach:
        return None
    return {
        "modulus": modulus,
        "narrow": cut,
        "reach": reach,
        "load_left": int(load.group(1)),
        "load_right": int(load.group(2)),
    }


def interval_contains(start: int, end: int, index: int) -> bool:
    return start <= index < end


def neighbor_residue(length: int, neighbor_length: int, direction: str) -> int | None:
    """After: the next record's first residue. Before: the preceding record's last residue."""
    if neighbor_length < 1:
        return None
    if direction == "past_last":
        return length + 1
    if direction == "before_first":
        return -2
    raise Stop("NEIGHBOR", f"direction {direction}")


def clip_anchors(start: int, end: int, length: int) -> tuple[int, int]:
    """Stop both ends at the record boundary. The delimiter is not an anchor."""
    start = max(0, start)
    end = min(length, end)
    if end < start:
        return start, start
    return start, end


def query_anchors(seed: int, length: int, spec: dict) -> tuple[int, int]:
    """Anchors before the subject clip, then stopped at this record's boundary."""
    mod = seed % spec["modulus"]
    if mod < spec["narrow"]:
        start = seed - mod
    else:
        start = seed - spec["narrow"]
    return clip_anchors(start, seed + spec["reach"], length)


def subject_anchors(q_seed: int, e_seed: int, q_length: int, e_length: int, spec: dict) -> tuple[int, int]:
    """Query anchors translated so the two seeds coincide, then clipped to the subject."""
    start, end = query_anchors(q_seed, q_length, spec)
    delta = e_seed - q_seed
    return clip_anchors(start + delta, end + delta, e_length)


def verify_load_includes(seed: dict, q_length: int, e_length: int, side: str,
                         target: int, spec: dict) -> bool:
    """Some anchor in the clipped window has target inside [anchor - load_left, anchor + load_right)."""
    if side == "q":
        start, end = query_anchors(seed["q_start"], q_length, spec)
    else:
        start, end = subject_anchors(seed["q_start"], seed["e_start"], q_length, e_length, spec)
    for anchor in range(start, end):
        if interval_contains(anchor - spec["load_left"], anchor + spec["load_right"], target):
            return True
    return False


def stage1_interval(origin: int, left: int, right: int) -> tuple[int, int]:
    return origin - left, origin + right


def ungapped_subject_interval(q_start: int, e_start: int, q_length: int,
                              left_radius: int, right_radius: int) -> tuple[int, int]:
    """Query clip of [seed - left, seed + right), scored on the unclipped subject."""
    left_bound = max(0, q_start - left_radius)
    right_bound = min(q_length, q_start + right_radius)
    window_left = q_start - left_bound
    right_extent = right_bound - q_start
    return e_start - window_left, e_start + right_extent


def reduction() -> dict[str, int]:
    global _REDUCTION
    if _REDUCTION is None:
        table = {}
        for index, group in enumerate(GROUPS):
            for letter in group:
                table[letter] = index
        for letter in ALPHABET:
            table.setdefault(letter, 0)
        _REDUCTION = table
    return _REDUCTION


def reduce_letter(letter: str) -> int:
    if letter not in ALPHABET:
        raise Stop("SEED", f"residue {letter!r} is outside the DIAMOND amino-acid alphabet")
    return reduction()[letter]


def layout_flags(name: str) -> tuple[bool, bool]:
    if name not in LAYOUTS:
        raise Stop("LAYOUT", f"layout {name} is not a boundary layout")
    return LAYOUTS[name]


def occupied(q_layout: str, e_layout: str) -> tuple[str, ...]:
    first_q, last_q = layout_flags(q_layout)
    first_e, last_e = layout_flags(e_layout)
    slots = []
    if not first_q:
        slots.append("q_before")
    if not last_q:
        slots.append("q_after")
    if not first_e:
        slots.append("e_before")
    if not last_e:
        slots.append("e_after")
    return tuple(slots)


def common_neighbors(cells: list[tuple[str, str]]) -> list[str]:
    if not cells:
        return []
    shared = set(SLOTS)
    for q_layout, e_layout in cells:
        shared &= set(occupied(q_layout, e_layout))
    return [slot for slot in SLOTS if slot in shared]


def slot_side(slot: str) -> str:
    if slot.startswith("q_"):
        return "q"
    if slot.startswith("e_"):
        return "e"
    raise Stop("NEIGHBOR", f"slot {slot}")


def slot_direction(slot: str) -> str:
    if slot.endswith("before"):
        return "before_first"
    if slot.endswith("after"):
        return "past_last"
    raise Stop("NEIGHBOR", f"slot {slot}")


def order_gap(start: int, span: int, first_index: int) -> int:
    """How far the neighbor's first residue sits from this seed. Ordering only."""
    last = start + span - 1
    if first_index > last:
        return first_index - last
    if first_index < start:
        return start - first_index
    return 0


def end_gaps(start: int, span: int, length: int) -> tuple[int, int]:
    return start, length - (start + span)


def load_includes(seed: dict, q_length: int, e_length: int, slot: str,
                  neighbor_length: int, geometry: dict) -> bool:
    """True when a stated load for this seed contains the neighbor's first residue."""
    direction = slot_direction(slot)
    side = slot_side(slot)
    length = q_length if side == "q" else e_length
    target = neighbor_residue(length, neighbor_length, direction)
    if target is None:
        return False
    origin = seed["q_start"] if side == "q" else seed["e_start"]
    if geometry.get("stage1") is not None:
        left, right = geometry["stage1"]
        start, end = stage1_interval(origin, left, right)
        if interval_contains(start, end, target):
            return True
    if side == "e" and geometry.get("ungapped") is not None:
        left_radius, right_radius = geometry["ungapped"]
        start, end = ungapped_subject_interval(
            seed["q_start"], seed["e_start"], q_length, left_radius, right_radius,
        )
        if interval_contains(start, end, target):
            return True
    if geometry.get("verify") is not None and verify_load_includes(
        seed, q_length, e_length, side, target, geometry["verify"],
    ):
        return True
    return False


def alignment_box(stock_line: str) -> tuple[int, int, int, int]:
    fields = stock_line.split("\t")
    if len(fields) != 12:
        raise Stop("STOCK", "the stock line is not twelve fields")
    try:
        qstart = int(fields[6])
        qend = int(fields[7])
        sstart = int(fields[8])
        send = int(fields[9])
    except ValueError as exc:
        raise Stop("STOCK", "alignment coordinates are not integers") from exc
    if qstart < 1 or qend < qstart:
        raise Stop("STOCK", "query alignment is not a forward interval")
    if min(sstart, send) < 1:
        raise Stop("STOCK", "subject alignment is empty")
    return qstart - 1, qend, min(sstart, send) - 1, max(sstart, send)


def overlaps(left: int, right: int, other_left: int, other_right: int) -> bool:
    return left < other_right and other_left < right


def candidate_seeds(q_seq: str, e_seq: str, shapes: tuple[str, ...], box: tuple[int, int, int, int]) -> list[dict]:
    q0, q1, e0, e1 = box
    q_reduced = [reduce_letter(letter) for letter in q_seq]
    e_reduced = [reduce_letter(letter) for letter in e_seq]
    found = []
    for shape in shapes:
        span = len(shape)
        ones = [index for index, bit in enumerate(shape) if bit == "1"]
        if not ones:
            raise Stop("SHAPE", "a shape has no 1")
        for q_start in range(0, len(q_seq) - span + 1):
            if not overlaps(q_start, q_start + span, q0, q1):
                continue
            for e_start in range(0, len(e_seq) - span + 1):
                if not overlaps(e_start, e_start + span, e0, e1):
                    continue
                if all(q_reduced[q_start + offset] == e_reduced[e_start + offset] for offset in ones):
                    found.append({
                        "shape": shape,
                        "q_start": q_start,
                        "e_start": e_start,
                        "span": span,
                    })
    return found


def seed_targets(q_length: int, e_length: int, neighbors: list[str],
                 lengths: dict[str, int]) -> dict[str, int]:
    return {
        slot: neighbor_residue(
            q_length if slot_side(slot) == "q" else e_length,
            lengths[slot],
            slot_direction(slot),
        )
        for slot in neighbors
    }


def seed_sort_key(seed: dict, q_length: int, e_length: int, neighbors: list[str],
                  lengths: dict[str, int]) -> tuple:
    targets = seed_targets(q_length, e_length, neighbors, lengths)
    nearest = 10**9
    for slot, target in targets.items():
        start = seed["q_start"] if slot_side(slot) == "q" else seed["e_start"]
        nearest = min(nearest, order_gap(start, seed["span"], target))
    return (nearest, seed["q_start"], seed["e_start"], seed["shape"])


def choose_position(seed: dict, q_seq: str, e_seq: str, neighbors: list[str],
                    lengths: dict[str, int]) -> dict | None:
    best = None
    x_bucket = reduce_letter("X")
    for slot in neighbors:
        side = slot_side(slot)
        direction = slot_direction(slot)
        sequence = q_seq if side == "q" else e_seq
        start = seed["q_start"] if side == "q" else seed["e_start"]
        usable = []
        for offset, bit in enumerate(seed["shape"]):
            if bit != "1":
                continue
            index = start + offset
            if reduce_letter(sequence[index]) == x_bucket:
                continue
            usable.append(offset)
        if not usable:
            continue
        offset = max(usable) if direction == "past_last" else min(usable)
        index = start + offset
        target = neighbor_residue(len(sequence), lengths[slot], direction)
        if target is None:
            continue
        rank = (order_gap(start, seed["span"], target), SLOTS.index(slot), index)
        if best is None or rank < best[0]:
            best = (rank, {
                "side": side,
                "index": index,
                "letter": sequence[index],
                "slot": slot,
            })
    if best is None:
        return None
    return best[1]


def position_users(seeds: list[dict], side: str, index: int) -> int:
    count = 0
    for seed in seeds:
        start = seed["q_start"] if side == "q" else seed["e_start"]
        offset = index - start
        shape = seed["shape"]
        if 0 <= offset < len(shape) and shape[offset] == "1":
            count += 1
    return count


def mutate_sequence(sequence: str, index: int) -> str:
    if not 0 <= index < len(sequence):
        raise Stop("SEED", "mutation index is outside the record")
    if reduce_letter(sequence[index]) == reduce_letter("X"):
        raise Stop("SEED", "the mutated residue is already in the X bucket")
    letters = list(sequence)
    letters[index] = "X"
    mutated = "".join(letters)
    if len(mutated) != len(sequence) or mutated.count("X") != sequence.count("X") + 1:
        raise Stop("SEED", "the mutation did not change one residue to X")
    return mutated


def seed_covered(seed: dict, q_length: int, e_length: int, neighbors: list[str],
                 lengths: dict[str, int], geometry: dict) -> str | None:
    for slot in neighbors:
        if load_includes(seed, q_length, e_length, slot, lengths[slot], geometry):
            return slot
    return None


def seed_public(seed: dict, q_seq: str, e_seq: str, neighbors: list[str], chosen: dict | None,
                users: int, carrying: bool | None, covered: bool | None, skipped: str | None,
                neighbor_first: dict | None = None) -> dict:
    q_before, q_after = end_gaps(seed["q_start"], seed["span"], len(q_seq))
    e_before, e_after = end_gaps(seed["e_start"], seed["span"], len(e_seq))
    report = {
        "shape": seed["shape"],
        "q_start": seed["q_start"],
        "e_start": seed["e_start"],
        "span": seed["span"],
        "q_letters_before": q_before,
        "q_letters_after": q_after,
        "e_letters_before": e_before,
        "e_letters_after": e_after,
        "neighbor_first": neighbor_first,
        "carrying": carrying,
        "covered": covered,
        "skipped": skipped,
    }
    if chosen is not None:
        report["mutated_side"] = chosen["side"]
        report["mutated_index"] = chosen["index"]
        report["original"] = chosen["letter"]
        report["joint"] = users > 1
    return report


def classify_pair(carriers: list[dict], incomplete: bool, n_candidates: int) -> tuple[str, bool]:
    if any(carrier["covered"] is False for carrier in carriers):
        return "unexplained", True
    if incomplete:
        return "incomplete", False
    if n_candidates == 0:
        return "no_candidate", False
    if not carriers:
        return "no_carrier", False
    return "explained", False


def draw_protein(rng: random.Random, length: int) -> str:
    if length < 1:
        raise Stop("LAYOUT", "a random protein has length below 1")
    return "".join(rng.choice(AMINO_ACIDS) for _ in range(length))


def draw_four(rng: random.Random) -> dict[str, str]:
    return {
        "q_before": draw_protein(rng, R_LEN),
        "q_after": draw_protein(rng, R_LEN),
        "e_before": draw_protein(rng, R_LEN),
        "e_after": draw_protein(rng, R_LEN),
    }


def replay_proteins(pairs: list[dict]) -> tuple[dict, str]:
    if len(pairs) != N_PAIRS:
        raise Stop("PAIRS", f"{len(pairs)} pairs")
    rng = random.Random(SEED)
    proteins = {}
    for pair in pairs:
        for draw in (0, 1):
            proteins[(pair["id"], draw)] = draw_four(rng)
    shift = draw_protein(rng, SHIFT_LEN)
    return proteins, shift


def assemble(focal: tuple[str, str, str], before: str | None, after: str | None,
             first: bool, last: bool) -> list[tuple[str, str, str]]:
    ident = focal[0]
    if ident in {"r_before", "r_after"}:
        raise Stop("LAYOUT", f"{ident} collides with a layout id")
    if not first and (before is None or len(before) != R_LEN):
        raise Stop("LAYOUT", "r_before is missing")
    if not last and (after is None or len(after) != R_LEN):
        raise Stop("LAYOUT", "r_after is missing")
    records: list[tuple[str, str, str]] = []
    if not first:
        records.append(("r_before", "r_before", before))
    records.append(focal)
    if not last:
        records.append(("r_after", "r_after", after))
    ids = [record[0] for record in records]
    if len(ids) != len(set(ids)):
        raise Stop("LAYOUT", "a layout repeats an id")
    at = ids.index(ident)
    if (at == 0) != first or (at == len(records) - 1) != last:
        raise Stop("LAYOUT", "first/last flags do not match the records")
    return records


def write_fasta(records: list[tuple[str, str, str]], path: Path) -> None:
    text = "".join(f">{header}\n{sequence}\n" for _ident, header, sequence in records)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def stock_present(body: bytes, stock_line: str) -> bool:
    if len(stock_line.split("\t")) != 12:
        raise Stop("STOCK", "the stock line is not twelve fields")
    try:
        text = body.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("M8", "m8 is not utf-8") from exc
    found = False
    for line in text.splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("M8", "m8 line is not twelve fields")
        if line == stock_line:
            found = True
    return found


def flipping_from_factorial(cells: list[dict]) -> list[tuple]:
    grouped: dict[tuple, dict] = {}
    order: list[tuple] = []
    for cell in cells:
        key = (cell["name"], cell["q_layout"], cell["e_layout"])
        if type(cell["draw"]) is not int or cell["draw"] not in (0, 1):
            raise Stop("FLIPS", "a factorial draw is not 0 or 1")
        if type(cell["present"]) is not bool:
            raise Stop("FLIPS", "a factorial present bit is not a bool")
        bucket = grouped.get(key)
        if bucket is None:
            bucket = {}
            grouped[key] = bucket
            order.append(key)
        if cell["draw"] in bucket:
            raise Stop("FLIPS", f"{key[0]} {key[1]}/{key[2]} repeats draw {cell['draw']}")
        bucket[cell["draw"]] = cell["present"]
    flips = []
    for key in order:
        draws = grouped[key]
        if set(draws) != {0, 1}:
            raise Stop("FLIPS", f"{key[0]} {key[1]}/{key[2]} is missing a draw")
        if draws[0] != draws[1]:
            flips.append((key[0], key[1], key[2], draws[0], draws[1]))
    return flips


def work_items(per_cell: list[list[dict]]) -> list[tuple[int, dict]]:
    items = []
    rank = 0
    while True:
        added = False
        for index, seeds in enumerate(per_cell):
            if rank < len(seeds):
                items.append((index, seeds[rank]))
                added = True
        if not added:
            return items
        rank += 1


def axis_records(cell: dict, which: str, focal: tuple[str, str, str], four: dict[str, str]) -> list[tuple[str, str, str]]:
    if which == "q":
        first, last = layout_flags(cell["q_layout"])
        return assemble(focal, four["q_before"], four["q_after"], first, last)
    first, last = layout_flags(cell["e_layout"])
    return assemble(focal, four["e_before"], four["e_after"], first, last)


def run_proc(argv: list[str], log_path: Path) -> None:
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("DIAMOND", "self-check does not run DIAMOND")
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def search_layout(binary: Path, slot: Path, query_records, reference_records,
                  replicate: int, global_budget: Budget, pair_budget: Budget, runner) -> bytes:
    if not pair_budget.room(1):
        raise Stop("BUDGET", f"refusing blastp {pair_budget.used + 1} for this pair; cap is 40")
    if not global_budget.room(1):
        raise Stop("BUDGET", "aborts before run 441")
    pair_budget.take(1)
    global_budget.take(1)
    slot.mkdir(parents=True, exist_ok=True)
    query_path = slot / "query.faa"
    reference_path = slot / "reference.faa"
    write_fasta(query_records, query_path)
    write_fasta(reference_records, reference_path)
    database = slot / "db"
    out_path = slot / f"rep{replicate}.m8"
    tmp = slot / f"tmp{replicate}"
    ensure_tmpdir(tmp)
    argv = blast_argv(binary, database, query_path, out_path, tmp)
    if runner is not None:
        body = runner(argv, tmp)
        if not isinstance(body, (bytes, bytearray)):
            raise Stop("M8", "the search stub did not return bytes")
        return bytes(body)
    if replicate == 1:
        run_proc(makedb_argv(binary, reference_path, database), slot / "makedb.err")
        if not Path(str(database) + ".dmnd").is_file():
            raise Stop("DIAMOND", "makedb did not write a database")
    elif not Path(str(database) + ".dmnd").is_file():
        raise Stop("TMP", "replicate 2 started without makedb")
    run_proc(argv, slot / f"rep{replicate}.err")
    return out_path.read_bytes()


def two_reps(binary, slot, query_records, reference_records, global_budget, pair_budget, runner) -> bytes:
    if not pair_budget.room(REPLICATES):
        raise Stop("BUDGET", f"refusing blastp {pair_budget.used + 1} for this pair; cap is 40")
    if not global_budget.room(REPLICATES):
        raise Stop("BUDGET", "aborts before run 441")
    first = search_layout(
        binary, slot, query_records, reference_records, 1, global_budget, pair_budget, runner,
    )
    second = search_layout(
        binary, slot, query_records, reference_records, 2, global_budget, pair_budget, runner,
    )
    if first != second:
        raise Stop(
            "REPLICATE",
            "a replicate difference stops the job before any later run and before the unexplained call",
        )
    return first


def attribute_pair(pair: dict, shapes: tuple[str, ...], geometry: dict, out: Path,
                   binary: Path, global_budget: Budget, runner) -> dict:
    cells = pair["cells"]
    neighbors = common_neighbors([(cell["q_layout"], cell["e_layout"]) for cell in cells])
    if not neighbors:
        raise Stop("NEIGHBOR", f"{pair['name']} has no neighbor occupied in every flipping cell")
    lengths = {slot: len(cells[0]["four"][slot]) for slot in neighbors}
    pair_budget = Budget(PER_PAIR)
    q_seq = pair["q_sequence"]
    e_seq = pair["e_sequence"]
    box = alignment_box(pair["stock_line"])
    per_cell = []
    for _cell in cells:
        seeds = candidate_seeds(q_seq, e_seq, shapes, box)
        seeds.sort(key=lambda seed: seed_sort_key(seed, len(q_seq), len(e_seq), neighbors, lengths))
        per_cell.append(seeds)
    n_candidates = sum(len(seeds) for seeds in per_cell)
    q_focal = (pair["q"], pair["q_header"], q_seq)
    e_focal = (pair["e"], pair["e_header"], e_seq)
    reports = []
    incomplete = False
    confirmed = True
    for index, cell in enumerate(cells):
        if not pair_budget.room(REPLICATES):
            incomplete = True
            confirmed = False
            break
        if not global_budget.room(REPLICATES):
            raise Stop("BUDGET", "aborts before run 441")
        four = cell["four"]
        slot = out / safe_id(pair["name"]) / f"{cell['q_layout']}__{cell['e_layout']}" / "base"
        body = two_reps(
            binary, slot,
            axis_records(cell, "q", q_focal, four),
            axis_records(cell, "e", e_focal, four),
            global_budget, pair_budget, runner,
        )
        if not stock_present(body, pair["stock_line"]):
            raise Stop(
                "DISAGREEMENT",
                f"{pair['name']} {cell['q_layout']}/{cell['e_layout']} keeping draw did not reproduce the stock line",
            )
        reports.append({
            "q_layout": cell["q_layout"],
            "e_layout": cell["e_layout"],
            "keeping_draw": cell["keeping_draw"],
            "base_present": True,
            "seeds": [],
        })
    tested_ids = set()
    outcomes: dict[tuple, bool] = {}
    if confirmed:
        for cell_index, seed in work_items(per_cell):
            identity = (cell_index, seed["shape"], seed["q_start"], seed["e_start"])
            chosen = choose_position(seed, q_seq, e_seq, neighbors, lengths)
            firsts = seed_targets(len(q_seq), len(e_seq), neighbors, lengths)
            if chosen is None:
                reports[cell_index]["seeds"].append(seed_public(
                    seed, q_seq, e_seq, neighbors, None, 0, None, None, "reduction_inert", firsts,
                ))
                tested_ids.add(identity)
                continue
            key = (cell_index, chosen["side"], chosen["index"])
            if key not in outcomes:
                if not pair_budget.room(REPLICATES):
                    incomplete = True
                    break
                if not global_budget.room(REPLICATES):
                    raise Stop("BUDGET", "aborts before run 441")
                cell = cells[cell_index]
                four = cell["four"]
                q_mut = q_seq
                e_mut = e_seq
                if chosen["side"] == "q":
                    q_mut = mutate_sequence(q_seq, chosen["index"])
                else:
                    e_mut = mutate_sequence(e_seq, chosen["index"])
                slot = (
                    out / safe_id(pair["name"]) / f"{cell['q_layout']}__{cell['e_layout']}"
                    / f"mut_{chosen['side']}{chosen['index']}"
                )
                body = two_reps(
                    binary, slot,
                    axis_records(cell, "q", (pair["q"], pair["q_header"], q_mut), four),
                    axis_records(cell, "e", (pair["e"], pair["e_header"], e_mut), four),
                    global_budget, pair_budget, runner,
                )
                outcomes[key] = stock_present(body, pair["stock_line"])
            carrying = not outcomes[key]
            users = position_users(per_cell[cell_index], chosen["side"], chosen["index"])
            hit = seed_covered(
                seed, len(q_seq), len(e_seq), neighbors, lengths, geometry,
            ) if carrying else None
            covered = (hit is not None) if carrying else None
            reports[cell_index]["seeds"].append(seed_public(
                seed, q_seq, e_seq, neighbors, chosen, users, carrying, covered, None, firsts,
            ))
            tested_ids.add(identity)
    carriers = [
        seed for cell in reports for seed in cell["seeds"] if seed.get("carrying") is True
    ]
    resolved = len(tested_ids) if confirmed else 0
    if confirmed and resolved < n_candidates:
        incomplete = True
    status, unexplained = classify_pair(carriers, incomplete, n_candidates if confirmed else 0)
    if not confirmed:
        status, unexplained = "incomplete", False
    return {
        "name": pair["name"],
        "id": pair["id"],
        "status": status,
        "unexplained": unexplained,
        "incomplete": status == "incomplete" or (incomplete and status == "unexplained"),
        "neighbors": neighbors,
        "n_candidates": n_candidates,
        "n_tested": resolved if confirmed else 0,
        "blastp": pair_budget.used,
        "cells": reports,
    }


def safe_id(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)


def attribute_all(pairs: list[dict], shapes, geometry, out: Path, binary: Path, runner,
                  budget: Budget | None = None) -> dict:
    global_budget = Budget(CAP) if budget is None else budget
    if CAP != 440 or PER_PAIR != 40:
        raise Stop("BUDGET", "the cap is not 440")
    global_budget_check = Budget(CAP)
    if not global_budget_check.room(CAP) or global_budget_check.room(CAP + 1):
        raise Stop("BUDGET", "the cap arithmetic admits run 441")
    results = []
    for pair in pairs:
        if not pair["cells"]:
            results.append({
                "name": pair["name"],
                "id": pair["id"],
                "status": "no_flip",
                "unexplained": False,
                "incomplete": False,
                "neighbors": [],
                "n_candidates": 0,
                "n_tested": 0,
                "blastp": 0,
                "cells": [],
            })
            continue
        results.append(attribute_pair(pair, shapes, geometry, out, binary, global_budget, runner))
    unexplained = [row["name"] for row in results if row["unexplained"]]
    return {
        "outcome": "recorded",
        "pairs": results,
        "unexplained_pairs": unexplained,
        "diamond_runs": global_budget.used,
        "geometry": {
            "stage1": geometry.get("stage1"),
            "ungapped": geometry.get("ungapped"),
            "verify": geometry.get("verify"),
        },
        "trace_flag": None,
        "phase_c_job": PHASE_C_JOB,
        "phase_c_sufficiency": False,
        "boundary_job": BOUNDARY_JOB,
    }


def load_fast():
    global _FAST
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("FASTA", "self-check does not read FASTA")
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("halo_attrib_fast_update", FAST_UPDATE_PATH)
        if spec is None or spec.loader is None:
            raise Stop("FASTA", "engineering/fast_update.py is missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FAST = module
    return _FAST


def read_fasta(path: Path):
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("FASTA", "self-check does not read FASTA")
    refuse_fresh(path)
    return load_fast().read_fasta_fast(path)


def pin_file(path: Path, algo: str, expected: str, label: str) -> None:
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    got = digest(path, algo)
    if got != expected:
        raise Stop("PIN", f"{label} {algo} {got}")


def m8_lines(path: Path) -> list[str]:
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("M8", f"{path} has a line that is not twelve fields")
        lines.append(line)
    return lines


def stock_lines_for(lines: list[str], query: str, subject: str) -> list[str]:
    matched = [line for line in lines if line.split("\t")[0] == query and line.split("\t")[1] == subject]
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched


def one_record(records, ident: str, label: str) -> tuple[str, str, str]:
    matched = [record for record in records if record[0] == ident]
    if len(matched) != 1:
        raise Stop("QUERY", f"{label} {ident} occurred {len(matched)} times")
    return matched[0]


def load_pairs(path: Path = CUTS_PATH) -> list[dict]:
    registered = load_registered()
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the pinned reference")
    dependency = payload["dependency"]
    sides = dependency["sides"]
    if dependency["M"] != N_PAIRS or len(sides) != N_PAIRS:
        raise Stop("PAIRS", f"dependency M is {dependency['M']} with {len(sides)} sides")
    by_key = {(row["workload"], row["q"], row["e"]): row for row in sides}
    registered_keys = {(row["workload"], row["q"], row["e"]) for row in registered}
    if set(by_key) != registered_keys:
        raise Stop("PAIRS", "dependency.sides and REGISTERED name different pairs")
    pairs = []
    for spec in registered:
        side = by_key[(spec["workload"], spec["q"], spec["e"])]
        index = side["i"]
        if type(index) is not int or not 0 <= index < payload["n"]:
            raise Stop("PAIRS", f"{spec['name']} index is not an int inside E")
        pairs.append({
            **spec,
            "i": index,
            "id": f"{spec['q']} {spec['e']}",
        })
    if [pair["name"] for pair in pairs] != [row["name"] for row in registered]:
        raise Stop("PAIRS", "REGISTERED order changed")
    return pairs


def read_boundary(path: Path = BOUNDARY_RESULT) -> dict:
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("BOUNDARY", "self-check does not read the boundary result")
    if not path.is_file():
        raise Stop("FLIPS", f"boundary result missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def bind_flips(pairs: list[dict], payload: dict, proteins: dict) -> list[tuple]:
    factorial = payload.get("factorial")
    if not isinstance(factorial, list):
        raise Stop("FLIPS", "boundary factorial is missing")
    flips = flipping_from_factorial(factorial)
    if flips != list(EXPECTED):
        raise Stop("FLIPS", "boundary 14387494 flips differ from the registered 16")
    by_name = {}
    for cell in factorial:
        by_name.setdefault(cell["name"], cell)
    for pair in pairs:
        sample = by_name.get(pair["name"])
        if sample is None:
            raise Stop("FLIPS", f"{pair['name']} is absent from the factorial")
        if sample["q"] != pair["q"] or sample["e"] != pair["e"] or sample["workload"] != pair["workload"]:
            raise Stop("PAIRS", f"{pair['name']} accessions disagree with the factorial")
        if type(sample["i"]) is not int or sample["i"] != pair["i"]:
            raise Stop("PAIRS", f"{pair['name']} index {sample['i']} disagrees with cuts.json {pair['i']}")
    stored = payload.get("proteins")
    if not isinstance(stored, dict):
        raise Stop("LAYOUT", "boundary proteins are missing")
    for pair in pairs:
        for draw in (0, 1):
            key = f"{pair['id']} draw {draw}"
            got = stored.get(key)
            expected = proteins[(pair["id"], draw)]
            if got != expected:
                raise Stop("LAYOUT", f"{pair['name']} draw {draw} disagrees with Random(20261123)")
    shift = payload.get("shift")
    return flips


def prepare_jobs(pairs: list[dict], library: dict, stocks: dict, proteins: dict, flips: list[tuple]) -> list[dict]:
    by_pair: dict[str, list] = {pair["name"]: [] for pair in pairs}
    for name, q_layout, e_layout, present0, present1 in flips:
        by_pair[name].append((q_layout, e_layout, present0, present1))
    jobs = []
    for pair in pairs:
        query = one_record(library[pair["workload"]], pair["q"], pair["name"])
        subject = library["reference"][pair["i"]]
        if subject[0] != pair["e"]:
            raise Stop("PAIRS", f"{pair['name']} index {pair['i']} is {subject[0]}")
        stock_line = stock_lines_for(stocks[pair["workload"]], pair["q"], pair["e"])[0]
        cells = []
        for q_layout, e_layout, present0, present1 in by_pair[pair["name"]]:
            keeping = 0 if present0 else 1
            cells.append({
                "q_layout": q_layout,
                "e_layout": e_layout,
                "keeping_draw": keeping,
                "four": proteins[(pair["id"], keeping)],
            })
        jobs.append({
            **pair,
            "q_header": query[1],
            "e_header": subject[1],
            "q_sequence": query[2],
            "e_sequence": subject[2],
            "stock_line": stock_line,
            "cells": cells,
        })
    return jobs


def load_inputs() -> tuple[dict, dict]:
    pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
    reference = read_fasta(REFERENCE)
    if len(reference) != REFERENCE_N:
        raise Stop("PIN", f"reference records {len(reference)}")
    letters = sum(len(record[2]) for record in reference)
    if letters != REFERENCE_L:
        raise Stop("PIN", f"reference letters {letters}")
    library: dict = {"reference": reference}
    stocks = {}
    for workload, spec in WORKLOADS.items():
        refuse_fresh(spec["path"])
        pin_file(spec["path"], "md5", spec["md5"], f"{workload} query")
        pin_file(spec["stock"], "sha256", spec["stock_sha256"], f"{workload} stock")
        library[workload] = read_fasta(spec["path"])
        stocks[workload] = m8_lines(spec["stock"])
    return library, stocks


def base_document(theta: list[str] | None, rho_missing: bool) -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "mechanism_claimed": False,
        "hypothesis_selected_in_prediction": False,
        "not_S3": True,
        "phase_c_job": PHASE_C_JOB,
        "phase_c_sufficiency": False,
        "boundary_job": BOUNDARY_JOB,
        "trace_flag": None,
        "theta_nr": theta,
        "dbsize": DBSIZE,
        "threads": 2,
        "b": "2.0",
        "cap": CAP,
        "per_pair": PER_PAIR,
        "rho_missing": rho_missing,
    }


def execute(out: Path, binary: Path) -> int:
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("FASTA", "self-check does not run the search")
    out.mkdir(parents=True, exist_ok=True)
    document = base_document(None, False)
    budget = Budget(CAP)
    try:
        require_prediction()
        require_protocol()
        require_sbatch()
        refuse_checkout(ROOT)
        checkout = os.environ.get("HALO_CHECKOUT")
        if checkout:
            refuse_checkout(Path(checkout))
        attrib = os.environ.get("HALO_ATTRIB")
        if attrib:
            refuse_checkout(Path(attrib))
        require_rho_review(REVIEW_PATH.read_text(encoding="utf-8"))
        context = CONTEXT_PATH.read_text(encoding="utf-8")
        geometry = parse_geometry(counted_section(context))
        shapes = load_shapes(context)
        theta = load_theta()
        document = base_document(theta, False)
        document["geometry"] = {
            "stage1": geometry.get("stage1"),
            "ungapped": geometry.get("ungapped"),
            "verify": geometry.get("verify"),
        }
        if PER_PAIR * N_PAIRS != CAP:
            raise Stop("BUDGET", "the cap is not 440")
        pin_file(binary, "sha256", BINARY_SHA256, "binary")
        pairs = load_pairs()
        proteins, shift = replay_proteins(pairs)
        payload = read_boundary()
        if payload.get("shift") != shift:
            raise Stop("LAYOUT", "the 32-letter shift disagrees with Random(20261123)")
        flips = bind_flips(pairs, payload, proteins)
        library, stocks = load_inputs()
        jobs = prepare_jobs(pairs, library, stocks, proteins, flips)
        result = attribute_all(jobs, shapes, geometry, out, binary, None, budget)
        document["diamond_runs"] = budget.used
    except DiamondFailure as exc:
        document["outcome"] = "execution_failure"
        document["diamond_exit"] = exc.code
        document["tail"] = exc.tail
        document["retried"] = False
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
        print(f"execution_failure diamond exit {exc.code}", file=sys.stderr)
        return 1
    except Stop as exc:
        document["outcome"] = exc.outcome
        document["reason"] = exc.reason
        document["rho_review"] = exc.reason if exc.outcome == "REVIEW" else None
        document["diamond_runs"] = budget.used
        document["retried"] = False
        write_json(out / "result.json", document)
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    document.update(result)
    write_json(out / "result.json", document)
    print(
        f"outcome={result['outcome']} runs={result['diamond_runs']} "
        f"unexplained={len(result['unexplained_pairs'])}"
    )
    return 0


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise Stop("CHECK", message)


def self_check() -> int:
    """Local checks. No DIAMOND process and no FASTA read."""
    os.environ[SELF_CHECK_ENV] = "1"
    real_run = subprocess.run

    def wrapped(*_args, **_kwargs):
        raise AssertionError("subprocess during self-check")

    subprocess.run = wrapped
    try:
        require_prediction()
        require_protocol()
        require_sbatch()
        prediction = PREDICTION_PATH.read_text(encoding="utf-8")
        protocol = PROTOCOL_HERE.read_text(encoding="utf-8")
        for sentence in REQUIRED_PREDICTION:
            kept = prediction.replace(sentence, "", 1)
            try:
                require_prediction_text(kept)
            except Stop as exc:
                _expect(exc.outcome == "PREDICTION" and sentence in exc.reason, sentence)
            else:
                raise Stop("CHECK", f"prediction accepted a text missing {sentence}")
        _expect(PHASE_C_JOB in prediction and "not a sufficiency result" in protocol, "phase (c)")
        _expect("is not treated as sufficient" in protocol, "phase (c) wording")
        theta = load_theta()
        _expect(theta == THETA_NR and theta.count("--threads") == 1, "theta")
        registered = load_registered()
        _expect(len(registered) == 11, "11 pairs")
        _expect(registered[0]["name"] == "CH10_PROM4", "REGISTERED order")
        _expect({row[0] for row in EXPECTED} <= {row["name"] for row in registered}, "flip names")
        _expect(len(EXPECTED) == 16, "16 flips")
        names = [row[0] for row in EXPECTED]
        _expect(names.count("CH10_WOLTR") == 4 and names.count("VHUA_METVO") == 8, "flip counts")
        _expect(names.count("ATP6_CERS5") == 4 and "NUOI2_GEOMG" not in names, "flip counts")
        context = CONTEXT_PATH.read_text(encoding="utf-8")
        _expect(load_shapes(context) == SHAPES, "shapes")
        geometry = parse_geometry(counted_section(context))
        _expect(geometry["stage1"] == (16, 32), "stage-1 load is the stated interval")
        _expect(geometry["ungapped"] == (48, 48), "ungapped clip is the stated interval")
        _expect(
            geometry["verify"] == {
                "modulus": 32, "narrow": 16, "reach": 33, "load_left": 16, "load_right": 32,
            },
            "verify_hit states the modulo window and the anchor load",
        )
        _expect(query_anchors(40, 100, geometry["verify"]) == (32, 73), "seed 40 has anchors [32, 73)")
        _expect(query_anchors(40, 100, geometry["verify"]) != (24, 73), "the blocked interval is not used")
        _expect(query_anchors(0, 100, geometry["verify"]) == (0, 33), "query seed 0 has anchors [0, 33)")
        _expect(
            subject_anchors(0, 20, 100, 100, geometry["verify"]) == (20, 53),
            "subject anchors are the translated query anchors",
        )
        review = REVIEW_PATH.read_text(encoding="utf-8")
        try:
            require_rho_review(review)
        except Stop as exc:
            _expect(exc.outcome == "REVIEW" and REVIEW_LINE in exc.reason, "real review")
        else:
            _expect(any(line.strip() == REVIEW_LINE for line in review.splitlines()), "real review open")
        try:
            require_rho_review("record_boundary_blocking_total: 0\nblocking_total: 0\n")
        except Stop as exc:
            _expect(REVIEW_LINE in exc.reason, "other total")
        else:
            raise Stop("CHECK", "another blocking_total opened the review")
        try:
            require_rho_review("rho_blocking_total: 2\n")
        except Stop as exc:
            _expect(REVIEW_LINE in exc.reason, "nonzero rho")
        else:
            raise Stop("CHECK", "a nonzero rho total was accepted")
        require_rho_review("rho_blocking_total: 1\nrho_blocking_total: 0\n")
        try:
            require_rho_review("rho_blocking_total: 0\nrho_blocking_total: 1\n")
        except Stop as exc:
            _expect(REVIEW_LINE in exc.reason, "a later nonzero total")
        else:
            raise Stop("CHECK", "a later nonzero rho total was accepted")
        _expect(reduce_letter("X") == reduce_letter("A") == 0, "X bucket")
        _expect(reduce_letter("K") == reduce_letter("R") and reduce_letter("C") != reduce_letter("X"), "groups")

        def placed(q_start: int, e_start: int) -> dict:
            return {"shape": SHAPES[0], "q_start": q_start, "e_start": e_start, "span": 12}

        _expect(
            seed_covered(placed(28, 28), 40, 40, ["q_after"], {"q_after": 100}, geometry) == "q_after",
            "stage 1 includes the following residue",
        )
        _expect(
            seed_covered(placed(0, 0), 80, 80, ["e_after"], {"e_after": 100}, geometry) is None,
            "a far seed is not covered by a rho maximum",
        )
        _expect(
            seed_covered(placed(40, 40), 80, 80, ["e_before"], {"e_before": 100}, geometry) is None,
            "48 is not a per-seed threshold",
        )
        _expect(
            seed_covered(placed(0, 0), 80, 80, ["e_before"], {"e_before": 100}, geometry) == "e_before",
            "a seed at the origin reads the preceding record's last residue",
        )
        _expect(
            neighbor_residue(80, 100, "before_first") == -2, "the preceding residue is not the far end",
        )
        _expect(
            seed_covered(placed(0, 0), 80, 80, ["q_after"], {"q_after": 100}, geometry) is None,
            "a seed at the origin does not reach a far following residue",
        )
        verify_only = {"stage1": None, "ungapped": None, "verify": geometry["verify"]}
        _expect(101 not in range(32, 73), "the window itself stops inside the record")
        _expect(
            seed_covered(placed(40, 40), 100, 100, ["e_after"], {"e_after": 100}, verify_only) == "e_after",
            "an anchor load reaches the following residue",
        )
        _expect(
            seed_covered(placed(0, 0), 100, 100, ["e_after"], {"e_after": 100}, verify_only) is None,
            "verify_hit does not use 31 as a record-end threshold",
        )
        _expect(
            seed_covered(placed(0, 20), 100, 100, ["e_before"], {"e_before": 100}, verify_only) is None,
            "translated subject anchors at 20 do not cover -2",
        )
        _expect(
            seed_covered(placed(0, 20), 100, 100, ["e_before"], {"e_before": 100}, geometry) is None,
            "the pair does not cover the preceding residue",
        )
        _expect(
            seed_covered(placed(0, 20), 100, 100, ["q_before"], {"q_before": 100}, verify_only) == "q_before",
            "the query seed at 0 still uses anchors [0, 33)",
        )
        _expect(common_neighbors([("after", "after"), ("both", "both")]) == ["q_after", "e_after"], "CH10 neighbors")
        vhua = [(row[1], row[2]) for row in EXPECTED if row[0] == "VHUA_METVO"]
        _expect(common_neighbors(vhua) == ["e_before"], "VHUA neighbor")
        try:
            common_check = common_neighbors([("only", "only"), ("after", "after")])
            _expect(common_check == [], "empty intersection")
        except Stop:
            raise Stop("CHECK", "empty intersection raised")
        factorial = []
        for name, q_layout, e_layout, present0, present1 in EXPECTED:
            factorial.append({
                "name": name, "q_layout": q_layout, "e_layout": e_layout,
                "draw": 0, "present": present0,
            })
            factorial.append({
                "name": name, "q_layout": q_layout, "e_layout": e_layout,
                "draw": 1, "present": present1,
            })
        factorial.append({
            "name": "NUOI2_GEOMG", "q_layout": "only", "e_layout": "only",
            "draw": 0, "present": False,
        })
        factorial.append({
            "name": "NUOI2_GEOMG", "q_layout": "only", "e_layout": "only",
            "draw": 1, "present": False,
        })
        _expect(flipping_from_factorial(factorial) == list(EXPECTED), "classifier")
        proteins, shift = replay_proteins([
            {"id": f"q{i} e{i}", "name": f"N{i}"} for i in range(N_PAIRS)
        ])
        _expect(len(proteins) == 22 and len(shift) == 32, "replay size")
        _expect(all(len(item) == 100 and set(item) <= set(AMINO_ACIDS) for four in proteins.values() for item in four.values()), "replay alphabet")
        _expect(proteins[("q0 e0", 0)] != proteins[("q0 e0", 1)], "draws differ")
        mutated = mutate_sequence("C" * 12, 11)
        _expect(mutated == "C" * 11 + "X" and len(mutated) == 12, "one X")
        try:
            read_fasta(REFERENCE)
        except Stop as exc:
            _expect(exc.outcome == "FASTA", "fasta guard")
        else:
            raise Stop("CHECK", "self-check read a FASTA")
        try:
            read_boundary()
        except Stop as exc:
            _expect(exc.outcome == "BOUNDARY", "boundary guard")
        else:
            raise Stop("CHECK", "self-check read the boundary result")
        argv = blast_argv(Path("diamond"), Path("db"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        _expect(argv.count("--threads") == 1 and argv.count("--dbsize") == 1, "argv flags")
        _expect("--tmpdir" in argv and "--log" not in argv and "--verbose" not in argv, "no trace flag")
        import tempfile
        stock_long = "qLONG\teLONG\t100.0\t40\t0\t0\t1\t40\t1\t40\t1e-5\t40.0"
        stock_end = "qEND\teEND\t100.0\t40\t0\t0\t1\t40\t1\t40\t1e-5\t40.0"
        stock_beg = "qBEG\teBEG\t100.0\t80\t0\t0\t1\t80\t1\t80\t1e-5\t40.0"
        stocks = {"qLONG": stock_long, "qEND": stock_end, "qBEG": stock_beg}

        def runner(argv_in, tmp):
            _expect(tmp.is_dir(), "tmpdir exists before the process")
            out_path = Path(argv_in[argv_in.index("--out") + 1])
            slot = out_path.parent
            query = (slot / "query.faa").read_text(encoding="utf-8")
            reference = (slot / "reference.faa").read_text(encoding="utf-8")
            headers = [line[1:] for line in query.splitlines() if line.startswith(">")]
            if "qLONG" in headers:
                return (stock_long + "\n").encode()
            if "X" in query or "X" in reference:
                return b""
            for header, line in stocks.items():
                if header in headers:
                    return (line + "\n").encode()
            raise Stop("CHECK", "the stub saw an unknown query")

        def job(name, q_seq, e_seq, layout_q, layout_e):
            four = {slot: "A" * R_LEN for slot in SLOTS}
            return {
                "name": name,
                "id": f"{name} e",
                "q": name,
                "e": "e" + name[1:],
                "q_header": name,
                "e_header": "e" + name[1:],
                "q_sequence": q_seq,
                "e_sequence": e_seq,
                "stock_line": stocks[name],
                "cells": [{
                    "q_layout": layout_q,
                    "e_layout": layout_e,
                    "keeping_draw": 0,
                    "four": four,
                }],
            }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            calls = {"n": 0}

            def counting(argv_in, tmp):
                calls["n"] += 1
                return runner(argv_in, tmp)

            recorded = attribute_all(
                [job("qLONG", "C" * 40, "C" * 40, "after", "after")],
                SHAPES, geometry, root, Path("diamond"), counting,
            )
            _expect(calls["n"] == 40, f"runs {calls['n']}")
            long_row = recorded["pairs"][0]
            _expect(long_row["blastp"] == 40 and long_row["status"] == "incomplete", "pair cap")
            _expect(long_row["unexplained"] is False, "incomplete is not unexplained")
            ended = job("qEND", "A" * 28 + "C" * 12, "D" * 28 + "C" * 12, "after", "after")
            explained = attribute_pair(
                ended, SHAPES, geometry, root / "explained", Path("diamond"), Budget(CAP), runner,
            )
            _expect(explained["status"] == "explained" and explained["unexplained"] is False, "covered carrier")
            _expect(explained["blastp"] == 4, "one seed is two replicates")
            began = job(
                "qBEG",
                "A" * 40 + "C" * 12 + "A" * 28,
                "D" * 40 + "C" * 12 + "D" * 28,
                "before", "before",
            )
            unexplained = attribute_pair(
                began, SHAPES, geometry, root / "unexplained", Path("diamond"), Budget(CAP), runner,
            )
            _expect(unexplained["status"] == "unexplained" and unexplained["unexplained"] is True, "uncovered carrier")
            carrier = [
                seed for cell in unexplained["cells"] for seed in cell["seeds"] if seed["carrying"]
            ]
            _expect(len(carrier) == 1 and carrier[0]["q_start"] == 40, "the interior seed carries")
            _expect(carrier[0]["neighbor_first"]["q_before"] == -2, "preceding residue")
            calls["n"] = 0

            def differ(argv_in, tmp):
                calls["n"] += 1
                _expect(tmp.is_dir(), "tmpdir before a differing replicate")
                return b"one\n" if calls["n"] == 1 else b"two\n"

            try:
                attribute_pair(
                    ended, SHAPES, geometry,
                    root / "replicate", Path("diamond"), Budget(CAP), differ,
                )
            except Stop as exc:
                _expect(exc.outcome == "REPLICATE" and calls["n"] == 2, "replicate stop")
            else:
                raise Stop("CHECK", "a replicate difference continued")
            calls["n"] = 0

            def absent(_argv, tmp):
                calls["n"] += 1
                _expect(tmp.is_dir(), "tmpdir before a missing line")
                return b""

            try:
                attribute_pair(
                    ended, SHAPES, geometry,
                    root / "miss", Path("diamond"), Budget(CAP), absent,
                )
            except Stop as exc:
                _expect(exc.outcome == "DISAGREEMENT" and calls["n"] == 2, "reproduction stop")
            else:
                raise Stop("CHECK", "a missing stock line was mutated")
            calls["n"] = 0

            def boom(_argv, _tmp):
                calls["n"] += 1
                return b""

            empty_neighbors = job("qEND", "A" * 28 + "C" * 12, "D" * 28 + "C" * 12, "only", "only")
            empty_neighbors["cells"].append({
                "q_layout": "after",
                "e_layout": "after",
                "keeping_draw": 0,
                "four": {slot: "A" * R_LEN for slot in SLOTS},
            })
            try:
                attribute_pair(
                    empty_neighbors, SHAPES, geometry, root / "neighbor",
                    Path("diamond"), Budget(CAP), boom,
                )
            except Stop as exc:
                _expect(exc.outcome == "NEIGHBOR" and calls["n"] == 0, "neighbor stop")
            else:
                raise Stop("CHECK", "a pair with no common neighbor searched")
        blocked = Budget(CAP)
        blocked.used = 440
        try:
            blocked_pair = Budget(PER_PAIR)
            if not blocked.room(1):
                raise Stop("BUDGET", "aborts before run 441")
            blocked_pair.take(1)
        except Stop as exc:
            _expect("441" in exc.reason, "run 441")
        else:
            raise Stop("CHECK", "run 441 was accepted")
        pair_cap = Budget(PER_PAIR)
        pair_cap.used = 40
        try:
            pair_cap.take(1)
        except Stop as exc:
            _expect("41" in exc.reason and "40" in exc.reason, "pair 41")
        else:
            raise Stop("CHECK", "blastp 41 was accepted")
        _expect(pair_cap.used == 40 and blocked.used == 440, "budgets were not incremented")
        document = base_document(THETA_NR, True)
        _expect(document["O1"] == "open" and document["O8"] == "open", "labels")
        _expect(document["O6_global_dependency"] == "open" and document["speed_claim"] is False, "labels")
        _expect(document["phase_c_sufficiency"] is False and document["trace_flag"] is None, "open claims")
        _expect("wall_s" not in document and "elapsed" not in document, "no speed field")
        print(f"self-check ok plan={CAP} per_pair={PER_PAIR} flips={len(EXPECTED)}")
        return 0
    except Exception as exc:
        print(f"self-check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        subprocess.run = real_run
        os.environ.pop(SELF_CHECK_ENV, None)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    try:
        require_prediction()
        require_protocol()
        require_sbatch()
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    if len(argv) == 3:
        return execute(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/attrib/driver.py --self-check | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
