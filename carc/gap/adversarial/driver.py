#!/usr/bin/env python3
"""Adversarial gap test. Match and mismatch on the stock diagonal.

Rho is read from the Radii sentence in research/phase2/CONTEXT_SOURCE.md.
The review gate is the last line of research/phase2/REVIEW_CONTEXT.md that
starts with rho_blocking_total:. That line must be rho_blocking_total: 0.

The pair list is the draw file of the random-content job, in that file's
order. That job is not a pass. The pairs are not redrawn.

The BLOSUM62 table below is the 20 by 20 block of
pilots/pilot1_halo/inputs/diamond-src/src/stats/matrices/blosum62.h
at 6dc57174369ba131d35a21db9735a48ac01e6610, alphabet
ARNDCQEGHILKMFPSTWYV.

O1 stays open. O8 stays open. The global-dependency part of O6 stays open.
Development equality is not O1. The result has no speed field.
Phase (c) of job 14387477 is not a sufficiency result.
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"
HERE = Path(__file__).resolve().parent

# Call arguments of engineering/fast_update.py halo. Not the rho source.
HALO_BEFORE = 16
HALO_AFTER = 32

INSIDE_PAIRS = 30
GAP_PAIRS = 30
BEYOND_PAIRS = 60
CONTENTS = 2
REPLICATES = 2
PLAN = (INSIDE_PAIRS + GAP_PAIRS + BEYOND_PAIRS) * CONTENTS * REPLICATES
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
CONTENT_KINDS = ("match", "mismatch")
DBSIZE = 209017843
LABEL = "exploratory"
PHASE_C_JOB = "14387477"
PHASE_C_SUFFICIENCY = False
RANDOM_CONTENT_JOB = "14394751"
RANDOM_CONTENT_PASS = False
BEYOND_CHANGE = "a beyond-arm line changed"
REPLICATE = "replicate difference"
NEITHER = "the alignment reaches neither side"

BLOSUM62_SOURCE = (
    "pilots/pilot1_halo/inputs/diamond-src/src/stats/matrices/blosum62.h"
    " at 6dc57174369ba131d35a21db9735a48ac01e6610,"
    " 20 by 20 block, rows and columns ARNDCQEGHILKMFPSTWYV"
)

# Rows follow ALPHABET. Source named by BLOSUM62_SOURCE.
BLOSUM62 = (
    (4, -1, -2, -2, 0, -1, -1, 0, -2, -1, -1, -1, -1, -2, -1, 1, 0, -3, -2, 0),
    (-1, 5, 0, -2, -3, 1, 0, -2, 0, -3, -2, 2, -1, -3, -2, -1, -1, -3, -2, -3),
    (-2, 0, 6, 1, -3, 0, 0, 0, 1, -3, -3, 0, -2, -3, -2, 1, 0, -4, -2, -3),
    (-2, -2, 1, 6, -3, 0, 2, -1, -1, -3, -4, -1, -3, -3, -1, 0, -1, -4, -3, -3),
    (0, -3, -3, -3, 9, -3, -4, -3, -3, -1, -1, -3, -1, -2, -3, -1, -1, -2, -2, -1),
    (-1, 1, 0, 0, -3, 5, 2, -2, 0, -3, -2, 1, 0, -3, -1, 0, -1, -2, -1, -2),
    (-1, 0, 0, 2, -4, 2, 5, -2, 0, -3, -3, 1, -2, -3, -1, 0, -1, -3, -2, -2),
    (0, -2, 0, -1, -3, -2, -2, 6, -2, -4, -4, -2, -3, -3, -2, 0, -2, -2, -3, -3),
    (-2, 0, 1, -1, -3, 0, 0, -2, 8, -3, -3, -1, -2, -1, -2, -1, -2, -2, 2, -3),
    (-1, -3, -3, -3, -1, -3, -3, -4, -3, 4, 2, -3, 1, 0, -3, -2, -1, -3, -1, 3),
    (-1, -2, -3, -4, -1, -2, -3, -4, -3, 2, 4, -2, 2, 0, -3, -2, -1, -2, -1, 1),
    (-1, 2, 0, -1, -3, 1, 1, -2, -1, -3, -2, 5, -1, -3, -1, 0, -1, -3, -2, -2),
    (-1, -1, -2, -3, -1, 0, -2, -3, -2, 1, 2, -1, 5, 0, -2, -1, -1, -1, -1, 1),
    (-2, -3, -3, -3, -2, -3, -3, -3, -1, 0, 0, -3, 0, 6, -4, -2, -2, 1, 3, -1),
    (-1, -2, -2, -1, -3, -1, -1, -2, -2, -3, -3, -1, -2, -4, 7, -1, -1, -4, -3, -2),
    (1, -1, 1, 0, -1, 0, 0, 0, -1, -2, -2, 0, -1, -2, -1, 4, 1, -3, -2, -2),
    (0, -1, 0, -1, -1, -1, -1, -2, -2, -1, -1, -1, -1, -2, -1, 1, 5, -2, -2, 0),
    (-3, -3, -4, -4, -2, -2, -3, -2, -2, -3, -2, -3, -1, 1, -4, -3, -2, 11, 2, -3),
    (-2, -2, -2, -3, -2, -1, -2, -3, 2, -1, -1, -2, -1, 3, -3, -2, -2, 2, 7, -1),
    (0, -3, -3, -3, -1, -2, -2, -3, -3, 3, 1, -2, 1, -1, -2, -2, 0, -3, -1, 4),
)

SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FRESH_MARK = "workloads-20261120"
CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")
PREDICTION_PATH = HERE / "PREDICTION.md"
DRAWS_LOCAL = HERE / "draws.json"
DRAWS_REMOTE = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/gap-test-14394751/draws.json"
)
MP_PROTOCOL_PATH = ROOT / "carc" / "mp" / "PROTOCOL.md"

E_FASTA = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
E_MD5 = "bc9d398533e6df582b563c6c03093bd0"
E_N = 575748

W1_FASTA = Path(
    "/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
)
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
TE_FASTA = Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa")
TE_MD5 = "a703200e3967517b57f8f7469bb1bd8c"

W1_STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"
)
W1_STOCK_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
TE_STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8"
)
TE_STOCK_SHA = "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a"

DIAMOND_SHA = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
WORKLOADS = ("W1", "TE")

THETA_NR = [
    "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking",
]

REQUIRED_SENTENCES = (
    "(i) the inside arm changes at least one line. If it does not, the gap arm is uninformative.",
    "(ii) the gap arm changes at least one line.",
    "(iii) P_rho^adv: the beyond arm changes no line.",
    "A beyond-arm change stops the job.",
    "A replicate difference stops the job.",
    "An inside-arm failure is a result, not a pass, and the other arms still run.",
    "The inside arm runs first.",
    "Phase (c) of job 14387477 is not a sufficiency result.",
    "Job 14394751 is not a pass.",
    "Development equality is not O1.",
    "The result has no speed field.",
)

_RHO_NAMES = (
    ("before_q", r"(?:rho_before_Q|\\rho_\{\\mathrm\{before\},Q\})"),
    ("after_q", r"(?:rho_after_Q|\\rho_\{\\mathrm\{after\},Q\})"),
    ("before_e", r"(?:rho_before_E|\\rho_\{\\mathrm\{before\},E\})"),
    ("after_e", r"(?:rho_after_E|\\rho_\{\\mathrm\{after\},E\})"),
)
_RHO_BLOCK_LINE = "rho_blocking_total: 0"

_SELF_CHECK = False
_FASTA_OPENS = 0
_OPENED: list[str] = []
_FAST = None

Record = tuple[str, str, str]


class Stop(Exception):
    def __init__(self, reason: str, partial: "ArmResult | None" = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.partial = partial


@dataclass(frozen=True)
class RhoTable:
    before_q: int
    after_q: int
    before_e: int
    after_e: int
    sentence_sha256: str


@dataclass
class Budget:
    """Content blastp counter. Comparators pass cap None and do not increment it."""

    cap: int | None
    used: int = 0

    def reserve(self, n: int = REPLICATES) -> None:
        if n != REPLICATES:
            raise Stop("a cell does not reserve both replicates")
        if self.cap is not None and self.used + n > self.cap:
            raise Stop(f"run {self.used + 1} aborts before that process starts")
        self.used += n


@dataclass
class ArmResult:
    arm: str
    changed_lines: int = 0
    pairs: list = field(default_factory=list)


def fast():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("gap_adv_fast_update", FAST_UPDATE_PATH)
        if spec is None or spec.loader is None:
            raise Stop("engineering/fast_update.py is missing")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _FAST = module
    return _FAST


def context_path() -> Path:
    return ROOT / CONTEXT_RELATIVE


def review_path() -> Path:
    return ROOT / REVIEW_RELATIVE


def real(path: Path | str) -> str:
    return os.path.realpath(path)


def is_shared(path: Path | str) -> bool:
    got = real(path) if os.path.exists(path) else str(path)
    shared = real(SHARED_CHECKOUT) if os.path.isdir(SHARED_CHECKOUT) else SHARED_CHECKOUT
    if got == SHARED_CHECKOUT or got == shared:
        return True
    prefix = shared.rstrip("/") + "/"
    literal = SHARED_CHECKOUT.rstrip("/") + "/"
    return got.startswith(prefix) or got.startswith(literal)


def refuse_shared(path: Path | str) -> None:
    if is_shared(path):
        raise Stop("refusing to run from the shared checkout")


def refuse_job(path: Path | str) -> None:
    raw = str(path)
    if PHASE_C_JOB in raw:
        raise Stop("job 14387477 is not opened")
    if _SELF_CHECK:
        return
    if os.path.exists(path) and PHASE_C_JOB in real(path):
        raise Stop("job 14387477 is not opened")


def refuse_fresh(path: Path) -> None:
    text = str(path)
    name = Path(text).name
    if FRESH_MARK in text or (name.startswith("GCF_") and "protein.faa" in name):
        raise Stop(f"fresh proteome workload is not called: {path}")


def refuse_invocation() -> None:
    refuse_shared(Path(__file__).resolve())
    refuse_job(Path(__file__).resolve())
    clone = os.environ.get("HALO_GAP_ADV", "")
    if clone:
        refuse_shared(clone)
        refuse_job(clone)


def require_prediction(path: Path = PREDICTION_PATH) -> None:
    if not path.is_file():
        raise Stop("PREDICTION.md is missing")
    text = path.read_text(encoding="utf-8")
    missing = [sentence for sentence in REQUIRED_SENTENCES if sentence not in text]
    if missing:
        raise Stop("PREDICTION.md is missing a committed sentence: " + missing[0])
    if RANDOM_CONTENT_PASS:
        raise Stop("job 14394751 was treated as a pass")


def load_theta(path: Path = MP_PROTOCOL_PATH) -> list[str]:
    text = path.read_text(encoding="utf-8")
    marker = text.find("```json")
    if marker < 0:
        raise Stop("carc/mp/PROTOCOL.md has no JSON list")
    start = text.find("\n", marker) + 1
    end = text.find("```", start)
    loaded = json.loads(text[start:end])
    if loaded != THETA_NR:
        raise Stop("THETA_NR differs from carc/mp/PROTOCOL.md")
    if loaded[-1] != "--no-ranking" or "--dbsize" in loaded:
        raise Stop("THETA_NR list is not the protocol list")
    if loaded[loaded.index("--threads") + 1] != "2" or loaded[loaded.index("-b") + 1] != "2.0":
        raise Stop("THETA_NR dropped --threads 2 or -b 2.0")
    if loaded[loaded.index("-k") + 1] != "0":
        raise Stop("THETA_NR dropped -k 0")
    return list(loaded)


def _named_radius(sentence: str, name: str) -> int | None:
    found = re.findall(name + r"(?![A-Za-z0-9_])\s*=\s*([1-9][0-9]*)", sentence)
    if len(found) != 1:
        return None
    return int(found[0])


def radii_from_text(text: str) -> RhoTable | None:
    matches: list[dict[str, int]] = []
    sentences: list[str] = []
    for sentence in re.split(r"(?<=\.)\s+", text.strip()):
        values: dict[str, int] = {}
        for key, pattern in _RHO_NAMES:
            value = _named_radius(sentence, pattern)
            if value is None:
                break
            values[key] = value
        if len(values) == len(_RHO_NAMES):
            matches.append(values)
            sentences.append(sentence)
    if len(matches) != 1:
        return None
    values = matches[0]
    return RhoTable(
        before_q=values["before_q"],
        after_q=values["after_q"],
        before_e=values["before_e"],
        after_e=values["after_e"],
        sentence_sha256=hashlib.sha256(sentences[0].encode("utf-8")).hexdigest(),
    )


def review_lines(text: str) -> list[str]:
    return [
        line.strip()
        for line in text.splitlines()
        if line.strip().startswith("rho_blocking_total:")
    ]


def review_accepts(text: str) -> bool:
    lines = review_lines(text)
    return bool(lines) and lines[-1] == _RHO_BLOCK_LINE


def read_gate_text(path: Path) -> str:
    name = path.name.lower()
    if name.endswith((".fasta", ".faa", ".fa", ".gz", ".m8")):
        raise Stop("gate does not open a fasta")
    refuse_job(path)
    refuse_fresh(path)
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def require_rho(context: Path, review: Path) -> RhoTable:
    table = radii_from_text(read_gate_text(context))
    if table is None:
        raise Stop(
            "research/phase2/CONTEXT_SOURCE.md does not contain the Radii sentence "
            "naming rho_before_Q, rho_after_Q, rho_before_E, and rho_after_E"
        )
    if not review_accepts(read_gate_text(review)):
        raise Stop(
            "research/phase2/REVIEW_CONTEXT.md last rho_blocking_total line is not "
            "rho_blocking_total: 0"
        )
    return table


def file_digest(path: Path, algorithm: str) -> str:
    refuse_job(path)
    refuse_fresh(path)
    if _SELF_CHECK and str(path).startswith("/scratch1/"):
        raise Stop("self-check does not open a CARC path")
    _OPENED.append(str(path))
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_records(path: Path) -> list[Record]:
    refuse_job(path)
    refuse_fresh(path)
    if _SELF_CHECK:
        raise Stop("self-check does not open a fasta")
    global _FASTA_OPENS
    _OPENED.append(str(path))
    _FASTA_OPENS += 1
    return fast().read_fasta_fast(path)


def load_bound_draws(path: Path = DRAWS_LOCAL) -> tuple[list[str], list[str]]:
    if not path.is_file():
        raise Stop("the bound draw file is missing")
    # Bound draws live in the clone next to this driver. Refuse only the job-14394751
    # scratch file, which is the remote source compared later by load_remote_draws.
    if path.resolve() == DRAWS_REMOTE.resolve():
        raise Stop("the bound draw file is the scratch path")
    payload = json.loads(path.read_text(encoding="utf-8"))
    gap = payload.get("gap")
    control = payload.get("control")
    if not isinstance(gap, list) or not isinstance(control, list):
        raise Stop("the bound draw file has no gap and control arrays")
    if len(gap) != INSIDE_PAIRS or len(control) != GAP_PAIRS:
        raise Stop("the bound draw file is not 30 and 30")
    if len(set(gap)) != len(gap) or len(set(control)) != len(control):
        raise Stop("the bound draw file repeats an id")
    if set(gap) & set(control):
        raise Stop("a gap id is also a control id")
    return list(gap), list(control)


def load_remote_draws(bound_gap: list[str], bound_control: list[str]) -> None:
    """The scratch file is the source of the ids. A mismatch is a stop."""
    if _SELF_CHECK:
        raise Stop("self-check does not open a CARC path")
    refuse_job(DRAWS_REMOTE)
    if not DRAWS_REMOTE.is_file():
        raise Stop("the random-content draw file is missing")
    payload = json.loads(DRAWS_REMOTE.read_text(encoding="utf-8"))
    if payload.get("gap") != bound_gap or payload.get("control") != bound_control:
        raise Stop("the scratch draw file differs from the bound ids")


def parse_id(pair_id: str, role: str) -> dict:
    parts = pair_id.split(" ")
    if len(parts) != 3 or parts[0] not in WORKLOADS or not parts[1] or not parts[2]:
        raise Stop(f"pair id is not workload query subject: {pair_id}")
    return {
        "id": pair_id,
        "workload": parts[0],
        "q": parts[1],
        "e": parts[2],
        "role": role,
    }


def coverage(entries: list[Record], index: int) -> tuple[int, int]:
    """Sum of len(sequence)+1 on each side of the indices halo returns."""
    neighbors = fast().halo(entries, {index}, HALO_BEFORE, HALO_AFTER)
    before = 0
    after = 0
    for neighbor in neighbors:
        weight = len(entries[neighbor][2]) + 1
        if neighbor < index:
            before += weight
        elif neighbor > index:
            after += weight
    return before, after


def in_gap(cov_before: int, cov_after: int, rho_before: int, rho_after: int) -> bool:
    return cov_before < rho_before or cov_after < rho_after


def require_unique(entries: list[Record], label: str) -> dict[str, int]:
    found: dict[str, int] = {}
    for index, (ident, _header, _sequence) in enumerate(entries):
        if ident in found:
            raise Stop(f"duplicate record id in {label}: {ident}")
        found[ident] = index
    return found


def letter_window(entries: list[Record], index: int, before: int, after: int) -> tuple[int, ...]:
    if type(index) is not int or type(before) is not int or type(after) is not int:
        raise Stop("letter radii are not ints")
    n = len(entries)
    if n <= 0 or not 0 <= index < n:
        raise Stop(f"index {index} is outside the file")
    outside = fast().halo(entries, {index}, before, after)
    if not isinstance(outside, set) or index in outside:
        raise Stop("halo returned the seed")
    ordered = tuple(sorted(outside | {index}))
    if ordered != tuple(range(ordered[0], ordered[-1] + 1)):
        raise Stop("the letter window left stream order")
    return ordered


def annulus(entries: list[Record], index: int, before: int, after: int) -> tuple[int, ...]:
    halo_set = fast().halo(entries, {index}, HALO_BEFORE, HALO_AFTER)
    rho_set = fast().halo(entries, {index}, before, after)
    if index in halo_set or index in rho_set:
        raise Stop("halo returned the seed")
    replaced = tuple(sorted(rho_set - halo_set))
    if index in replaced:
        raise Stop("the seed is a replaced record")
    return replaced


def first_beyond(entries: list[Record], index: int, before: int, after: int) -> int:
    window = letter_window(entries, index, before, after)
    if window[0] > 0:
        return window[0] - 1
    nxt = window[-1] + 1
    if nxt < len(entries):
        return nxt
    raise Stop("no record lies beyond reference rho")


def read_intervals(e_length: int, rho: RhoTable) -> tuple[range, range]:
    """Letters inside reference rho, excluding the delimiter on each side."""
    if e_length < 1 or rho.before_e < 1 or rho.after_e < 1:
        raise Stop("a read interval is not positive")
    before = range(-(rho.before_e - 1), 0)
    after = range(e_length + 2, e_length + rho.after_e + 1)
    return before, after


def letter_positions(entries: list[Record], e_index: int, record: int) -> list[int]:
    """Stream coordinate p of each letter of one record, around e."""
    if not 0 <= record < len(entries) or not 0 <= e_index < len(entries):
        raise Stop("a coordinate record is outside the file")
    if record == e_index:
        return list(range(1, len(entries[record][2]) + 1))
    if record < e_index:
        p_last = -1
        for cursor in range(e_index - 1, record - 1, -1):
            length = len(entries[cursor][2])
            if length < 1:
                raise Stop("a record on the coordinate walk has length below 1")
            if cursor == record:
                return list(range(p_last - length + 1, p_last + 1))
            p_last = p_last - length - 1
    p_first = len(entries[e_index][2]) + 2
    for cursor in range(e_index + 1, record + 1):
        length = len(entries[cursor][2])
        if length < 1:
            raise Stop("a record on the coordinate walk has length below 1")
        if cursor == record:
            return list(range(p_first, p_first + length))
        p_first = p_first + length + 1
    raise Stop(f"record {record} has no coordinate")


def reaching(sstart: int, send: int, e_length: int, rho: RhoTable) -> tuple[str, ...]:
    sides: list[str] = []
    if sstart <= rho.before_e:
        sides.append("before")
    if send >= e_length - rho.after_e:
        sides.append("after")
    if not sides:
        raise Stop(NEITHER)
    return tuple(sides)


def mismatch_letter(query_letter: str) -> str:
    if query_letter not in ALPHABET:
        raise Stop(f"mismatch has no BLOSUM62 row for {query_letter}")
    row = BLOSUM62[ALPHABET.index(query_letter)]
    best_score: int | None = None
    best_letter = ""
    for letter, score in zip(ALPHABET, row):
        if best_score is None or score < best_score:
            best_score = score
            best_letter = letter
    if not best_letter:
        raise Stop("mismatch did not choose a letter")
    return best_letter


def content_at(
    query: str,
    qstart: int,
    sstart: int,
    qend: int,
    send: int,
    e_length: int,
    rho: RhoTable,
    kind: str,
) -> dict[int, str]:
    if kind not in CONTENT_KINDS:
        raise Stop(f"unknown content {kind}")
    if not (1 <= qstart <= qend <= len(query) and 1 <= sstart <= send <= e_length):
        raise Stop("the stock endpoints are not a forward segment")
    sides = reaching(sstart, send, e_length, rho)
    before, after = read_intervals(e_length, rho)
    allowed = set(before) | set(after)
    written: dict[int, str] = {}
    spans = []
    if "before" in sides:
        spans.append((before, qstart - sstart))
    if "after" in sides:
        spans.append((after, qend - send))
    for positions, delta in spans:
        for p in positions:
            partner = p + delta
            if not 1 <= partner <= len(query):
                continue
            letter = query[partner - 1]
            if kind == "mismatch":
                letter = mismatch_letter(letter)
            if len(letter) != 1:
                raise Stop("a content letter is not one character")
            written[p] = letter
    if any(p not in allowed for p in written):
        raise Stop("a content position is outside the read interval")
    return written


def adjacent_targets(entries: list[Record], e_index: int, sides: tuple[str, ...]) -> tuple[int, ...]:
    found: list[int] = []
    n = len(entries)
    for side in sides:
        neighbor = e_index - 1 if side == "before" else e_index + 1
        if side not in ("before", "after") or not 0 <= neighbor < n:
            raise Stop(f"no adjacent record on the {side} side")
        found.append(neighbor)
    if len(found) != len(set(found)):
        raise Stop("the adjacent records are not distinct")
    return tuple(found)


def apply_natural(
    entries: list[Record],
    e_index: int,
    targets: tuple[int, ...],
    content: dict[int, str],
) -> dict[int, str]:
    if e_index in targets:
        raise Stop("the seed is a replaced record")
    replaced: dict[int, str] = {}
    for record in targets:
        positions = letter_positions(entries, e_index, record)
        original = entries[record][2]
        if len(positions) != len(original):
            raise Stop("coordinate length differs from the record")
        chars = list(original)
        for offset, p in enumerate(positions):
            if p in content:
                chars[offset] = content[p]
        updated = "".join(chars)
        if len(updated) != len(original):
            raise Stop("a replacement length differs from the record")
        replaced[record] = updated
    return replaced


def beyond_content_at(
    query: str,
    qstart: int,
    sstart: int,
    qend: int,
    send: int,
    e_length: int,
    rho: RhoTable,
    kind: str,
    entries: list[Record],
    e_index: int,
    beyond: int,
) -> dict[int, str]:
    """Match/mismatch on the beyond record's own stream positions.

    Those positions lie outside the ρ_E read interval by design (p < -(ρ_before_E-1)
    or p > |e|+ρ_after_E). That is what P_ρ^adv tests. The mapping is still i(p)=p+δ.
    """
    if kind not in CONTENT_KINDS:
        raise Stop(f"unknown content {kind}")
    if beyond == e_index:
        raise Stop("the beyond record is the seed")
    sides = reaching(sstart, send, e_length, rho)
    positions = letter_positions(entries, e_index, beyond)
    if beyond < e_index:
        if "before" not in sides:
            return {}
        delta = qstart - sstart
        if any(p >= -(rho.before_e - 1) for p in positions):
            raise Stop("a before-beyond letter lies inside the ρ_E read interval")
    elif beyond > e_index:
        if "after" not in sides:
            return {}
        delta = qend - send
        if any(p <= e_length + rho.after_e for p in positions):
            raise Stop("an after-beyond letter lies inside the ρ_E read interval")
    else:
        raise Stop("the beyond record is the seed")
    written: dict[int, str] = {}
    for p in positions:
        partner = p + delta
        if not 1 <= partner <= len(query):
            continue
        letter = query[partner - 1]
        if kind == "mismatch":
            letter = mismatch_letter(letter)
        if len(letter) != 1:
            raise Stop("a content letter is not one character")
        written[p] = letter
    return written


def replacements_for(
    arm: str,
    entries: list[Record],
    e_index: int,
    content: dict[int, str],
    rho: RhoTable,
    sides: tuple[str, ...],
) -> tuple[dict[int, str], tuple[int, ...]]:
    if arm == "gap":
        targets = annulus(entries, e_index, rho.before_e, rho.after_e)
        return apply_natural(entries, e_index, targets, content), targets
    if arm == "inside":
        targets = adjacent_targets(entries, e_index, sides)
        return apply_natural(entries, e_index, targets, content), targets
    if arm == "beyond":
        target = first_beyond(entries, e_index, rho.before_e, rho.after_e)
        return apply_natural(entries, e_index, (target,), content), (target,)
    raise Stop(f"unknown arm {arm}")


def window_rows(
    entries: list[Record],
    indices: tuple[int, ...],
    replacements: dict[int, str],
) -> list[Record]:
    if not indices or indices != tuple(sorted(set(indices))):
        raise Stop("the embedding left stream order")
    if indices != tuple(range(indices[0], indices[-1] + 1)):
        raise Stop("the embedding left stream order")
    if any(key not in indices for key in replacements):
        raise Stop("a replacement is outside the embedding")
    rows: list[Record] = []
    for index in indices:
        ident, header, sequence = entries[index]
        if index in replacements:
            sequence = replacements[index]
            if len(sequence) != len(entries[index][2]):
                raise Stop("a replacement length differs from the record")
        rows.append((ident, header, sequence))
    return rows


def stream_rows(entries: list[Record], replacements: dict[int, str]) -> list[Record]:
    n = len(entries)
    if any(index < 0 or index >= n for index in replacements):
        raise Stop("a replacement is outside the stream")
    rows: list[Record] = []
    for index, (ident, header, sequence) in enumerate(entries):
        if index in replacements:
            sequence = replacements[index]
            if len(sequence) != len(entries[index][2]):
                raise Stop("a replacement length differs from the record")
        rows.append((ident, header, sequence))
    return rows


def letters_changed(entries: list[Record], replacements: dict[int, str]) -> int:
    total = 0
    for index, sequence in replacements.items():
        original = entries[index][2]
        if len(sequence) != len(original):
            raise Stop("a replacement length differs from the record")
        total += sum(left != right for left, right in zip(sequence, original))
    return total


def arm_databases(
    arm: str,
    reference: list[Record],
    e_index: int,
    query: list[Record],
    q_index: int,
    rho: RhoTable,
    sides: tuple[str, ...],
    content: dict[int, str],
) -> tuple[list[Record], list[Record], dict[int, str], tuple[int, ...]]:
    replacements, targets = replacements_for(arm, reference, e_index, content, rho, sides)
    if any(entries_changed(reference, index, sequence) and index not in targets
           for index, sequence in replacements.items()):
        raise Stop("a record outside the target changed")
    if e_index in replacements and replacements[e_index] != reference[e_index][2]:
        raise Stop("the seed changed")
    query_window = letter_window(query, q_index, rho.before_q, rho.after_q)
    if arm == "inside":
        query_rows = [query[q_index]]
        reference_rows = stream_rows(reference, replacements)
    elif arm == "gap":
        query_rows = window_rows(query, query_window, {})
        reference_index = letter_window(reference, e_index, rho.before_e, rho.after_e)
        beyond = first_beyond(reference, e_index, rho.before_e, rho.after_e)
        if beyond in reference_index:
            raise Stop("the gap embedding included the beyond record")
        reference_rows = window_rows(reference, reference_index, replacements)
    elif arm == "beyond":
        query_rows = window_rows(query, query_window, {})
        reference_index = letter_window(reference, e_index, rho.before_e, rho.after_e)
        beyond = targets[0]
        if beyond in reference_index:
            raise Stop("the beyond record is inside reference rho")
        reference_index = tuple(sorted(reference_index + (beyond,)))
        reference_rows = window_rows(reference, reference_index, replacements)
    else:
        raise Stop(f"unknown arm {arm}")
    if query_rows[query_window.index(q_index) if arm != "inside" else 0][2] != query[q_index][2]:
        raise Stop("the query bytes changed")
    if arm == "inside" and (len(query_rows) != 1 or query_rows[0][0] != query[q_index][0]):
        raise Stop("the inside query is not the one record q")
    return query_rows, reference_rows, replacements, targets


def entries_changed(entries: list[Record], index: int, sequence: str) -> bool:
    return sequence != entries[index][2]


def parse_coordinate(field: str, name: str) -> int:
    if not re.fullmatch(r"[0-9]+", field):
        raise Stop(f"{name} is not an integer field")
    return int(field)


def group_stock(text: str) -> dict[tuple[str, str], list[str]]:
    grouped: dict[tuple[str, str], list[str]] = {}
    for raw in text.splitlines():
        if raw == "":
            continue
        fields = raw.split("\t")
        if len(fields) != 12:
            raise Stop(f"a stock row has {len(fields)} fields")
        grouped.setdefault((fields[0], fields[1]), []).append(raw)
    return grouped


def bind_pair(
    pair: dict,
    query_ids: dict[str, int],
    reference_ids: dict[str, int],
    reference: list[Record],
    queries: dict[str, list[Record]],
    grouped: dict[tuple[str, str], list[str]],
    rho: RhoTable,
) -> dict:
    workload = pair["workload"]
    query = pair["q"]
    subject = pair["e"]
    lines = grouped.get((query, subject))
    if lines is None or len(lines) != 1:
        raise Stop(f"{pair['id']} does not have one stock row")
    if query not in query_ids:
        raise Stop(f"{query} is not in {workload}")
    if subject not in reference_ids:
        raise Stop(f"{subject} is not in the reference")
    fields = lines[0].split("\t")
    qstart = parse_coordinate(fields[6], "qstart")
    qend = parse_coordinate(fields[7], "qend")
    sstart = parse_coordinate(fields[8], "sstart")
    send = parse_coordinate(fields[9], "send")
    e_index = reference_ids[subject]
    q_index = query_ids[query]
    if reference[e_index][0] != subject or queries[workload][q_index][0] != query:
        raise Stop("the index does not name the pair")
    e_length = len(reference[e_index][2])
    q_length = len(queries[workload][q_index][2])
    if not (1 <= qstart <= qend <= q_length and 1 <= sstart <= send <= e_length):
        raise Stop("the stock endpoints are not a forward segment")
    sides = reaching(sstart, send, e_length, rho)
    member = in_gap(*coverage(reference, e_index), rho.before_e, rho.after_e)
    if pair["role"] == "gap" and not member:
        raise Stop(f"{pair['id']} is not in G_E")
    if pair["role"] == "control" and member:
        raise Stop(f"{pair['id']} is in G_E")
    if pair["role"] not in ("gap", "control"):
        raise Stop(f"unknown role {pair['role']}")
    return {
        **pair,
        "q_index": q_index,
        "e_index": e_index,
        "e_length": e_length,
        "qstart": qstart,
        "qend": qend,
        "sstart": sstart,
        "send": send,
        "sides": list(sides),
        "stock_line": lines[0],
    }


def lines_of(payload: bytes, query: str, subject: str) -> tuple[str, ...]:
    found: list[str] = []
    for raw in payload.decode("utf-8").splitlines():
        if raw == "":
            continue
        fields = raw.split("\t")
        if len(fields) != 12:
            raise Stop(f"a result line has {len(fields)} fields")
        if fields[0] == query and fields[1] == subject:
            found.append(raw)
    return tuple(found)


def create_tmpdir(path: Path) -> None:
    """Job 14384614 passed --tmpdir of a directory that did not exist."""
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise Stop(f"tmpdir was not created: {path}")


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> None:
    if _SELF_CHECK:
        raise Stop("self-check reached DIAMOND")
    if argv[0] not in ("blastp", "makedb"):
        raise Stop("command is not blastp or makedb")
    if argv.count("--tmpdir") != 1:
        raise Stop("DIAMOND argv does not carry one --tmpdir")
    tmp = Path(argv[argv.index("--tmpdir") + 1])
    create_tmpdir(tmp)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(binary), *argv],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    log_path.write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr[-400:].decode("utf-8", errors="replace")
        raise Stop(f"{argv[0]} exited {proc.returncode}: {tail}")


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for path in (database, query, out, tmp):
        refuse_fresh(Path(path))
        refuse_job(Path(path))
    argv = [
        "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        "--tmpdir", str(tmp),
        *THETA_NR,
        "--dbsize", str(DBSIZE),
    ]
    if argv.count("--dbsize") != 1 or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("blastp is missing --dbsize 209017843")
    if argv.count("--threads") != 1 or argv[argv.index("--threads") + 1] != "2":
        raise Stop("blastp dropped --threads 2")
    if argv[argv.index("-b") + 1] != "2.0" or argv[argv.index("-k") + 1] != "0":
        raise Stop("blastp dropped -k 0 or -b 2.0")
    if "--no-ranking" not in argv or argv.count("--tmpdir") != 1:
        raise Stop("blastp dropped --no-ranking or --tmpdir")
    if argv[0] != "blastp":
        raise Stop("command is not blastp")
    del binary
    return argv


def makedb_argv(fasta: Path, database: Path, tmp: Path) -> list[str]:
    refuse_fresh(fasta)
    refuse_job(fasta)
    argv = [
        "makedb",
        "--in", str(fasta),
        "--db", str(database),
        "--threads", "2",
        "--tmpdir", str(tmp),
    ]
    if "-b" in argv or "--dbsize" in argv or argv.count("--tmpdir") != 1:
        raise Stop("makedb carries -b or --dbsize or dropped --tmpdir")
    if argv[argv.index("--threads") + 1] != "2":
        raise Stop("makedb dropped --threads 2")
    return argv


def two_reps(
    slot: Path,
    binary: Path,
    query_rows: list[Record],
    reference_rows: list[Record] | None,
    budget: Budget,
    counted: bool,
    database: Path | None = None,
) -> bytes:
    """Reserve the blastp pair before any directory or DIAMOND process."""
    if counted and budget.cap is None:
        raise Stop("a replacement cell was not counted")
    if not counted and budget.cap is not None:
        raise Stop("a comparator cell was counted in the plan")
    budget.reserve(REPLICATES)
    if slot.exists():
        raise Stop(f"output slot already exists: {slot}")
    slot.mkdir(parents=True)
    query_path = slot / "query.faa"
    fast().write_fasta(query_rows, query_path)
    if database is None:
        if reference_rows is None:
            raise Stop("a cell has no reference")
        reference_path = slot / "reference.faa"
        fast().write_fasta(reference_rows, reference_path)
        database = slot / "db"
        run_diamond(
            binary,
            makedb_argv(reference_path, database, slot / "makedb-tmp"),
            slot / "makedb.err",
        )
    payloads: list[bytes] = []
    for replicate in (1, 2):
        tmp = slot / f"tmp{replicate}"
        out = slot / f"rep{replicate}.m8"
        run_diamond(
            binary,
            blast_argv(binary, database, query_path, out, tmp),
            slot / f"rep{replicate}.err",
        )
        payloads.append(out.read_bytes())
    if payloads[0] != payloads[1]:
        (slot / "REPLICATE").write_text("replicate difference\n", encoding="utf-8")
        raise Stop(REPLICATE)
    return payloads[0]


def prepare_inside_database(out: Path, binary: Path, reference: list[Record]) -> Path:
    slot = out / "inside" / "unedited"
    if slot.exists():
        raise Stop(f"output slot already exists: {slot}")
    slot.mkdir(parents=True)
    reference_path = slot / "reference.faa"
    fast().write_fasta(reference, reference_path)
    database = slot / "db"
    run_diamond(
        binary,
        makedb_argv(reference_path, database, slot / "makedb-tmp"),
        slot / "makedb.err",
    )
    return database


def run_arm(
    out: Path,
    binary: Path,
    arm: str,
    pairs: list[dict],
    reference: list[Record],
    queries: dict[str, list[Record]],
    rho: RhoTable,
    content_budget: Budget,
    comparator_budget: Budget,
) -> ArmResult:
    result = ArmResult(arm)
    try:
        shared = None
        if arm == "inside":
            shared = prepare_inside_database(out, binary, reference)
        for rank, pair in enumerate(pairs):
            query_entries = queries[pair["workload"]]
            sides = tuple(pair["sides"])
            empty: dict[int, str] = {}
            base_query, _base_reference, _base_map, targets = arm_databases(
                arm, reference, pair["e_index"], query_entries, pair["q_index"], rho, sides, empty
            )
            print(
                f"arm={arm} pair={rank + 1}/{len(pairs)} role={pair['role']} content=base",
                file=sys.stderr,
                flush=True,
            )
            base_slot = out / arm / f"{rank:02d}-{pair['role']}" / "base"
            if arm == "inside":
                base_bytes = two_reps(
                    base_slot, binary, base_query, None, comparator_budget, False, shared
                )
            else:
                base_bytes = two_reps(
                    base_slot, binary, base_query, _base_reference, comparator_budget, False, None
                )
            base_lines = lines_of(base_bytes, pair["q"], pair["e"])
            changed: list[str] = []
            counts: dict[str, int] = {}
            for kind in CONTENT_KINDS:
                if arm == "beyond":
                    content = beyond_content_at(
                        query_entries[pair["q_index"]][2],
                        pair["qstart"], pair["sstart"], pair["qend"], pair["send"],
                        pair["e_length"], rho, kind,
                        reference, pair["e_index"], targets[0],
                    )
                else:
                    content = content_at(
                        query_entries[pair["q_index"]][2],
                        pair["qstart"], pair["sstart"], pair["qend"], pair["send"],
                        pair["e_length"], rho, kind,
                    )
                query_rows, reference_rows, replacements, kind_targets = arm_databases(
                    arm, reference, pair["e_index"], query_entries, pair["q_index"],
                    rho, sides, content,
                )
                if kind_targets != targets:
                    raise Stop("the content changed the target records")
                if query_rows != base_query:
                    raise Stop("the query bytes changed")
                counts[kind] = letters_changed(reference, replacements)
                print(
                    f"arm={arm} pair={rank + 1}/{len(pairs)} role={pair['role']} content={kind}",
                    file=sys.stderr,
                    flush=True,
                )
                payload = two_reps(
                    out / arm / f"{rank:02d}-{pair['role']}" / kind,
                    binary,
                    query_rows,
                    reference_rows,
                    content_budget,
                    True,
                    None,
                )
                got = lines_of(payload, pair["q"], pair["e"])
                if got != base_lines:
                    changed.append(kind)
                    result.changed_lines += 1
                    if arm == "beyond":
                        result.pairs.append({
                            "id": pair["id"],
                            "role": pair["role"],
                            "sides": pair["sides"],
                            "targets": list(targets),
                            "letters_changed": counts,
                            "changed_contents": changed,
                            "stopped": True,
                        })
                        raise Stop(BEYOND_CHANGE)
            result.pairs.append({
                "id": pair["id"],
                "role": pair["role"],
                "sides": pair["sides"],
                "targets": list(targets),
                "letters_changed": counts,
                "changed_contents": changed,
                "baseline_lines": list(base_lines),
            })
        return result
    except Stop as exc:
        exc.partial = result
        raise


def finish(inside_changed: int, gap_changed: int, beyond_changed: int) -> dict:
    if beyond_changed:
        raise Stop("finish called after a beyond-arm change")
    informative = inside_changed > 0
    if inside_changed == 0:
        outcome = "inside_failed"
        passed = False
    elif gap_changed == 0:
        outcome = "gap_unchanged"
        passed = False
    else:
        outcome = "predictions_hold"
        passed = True
    return {
        "outcome": outcome,
        "passed": passed,
        "gap_informative": informative,
        "p_rho_adv": "holds",
    }


def forbid_speed(obj: object, where: str = "") -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if "speed" in str(key).lower():
                raise Stop(f"a speed field was written at {where}{key}")
            forbid_speed(value, where + str(key) + ".")
    elif isinstance(obj, list):
        for item in obj:
            forbid_speed(item, where)


def write_json(path: Path, payload: dict) -> None:
    forbid_speed(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def result_lines(document: dict) -> list[str]:
    order = (
        "label",
        "O1",
        "O8",
        "O6_global_dependency",
        "development_equality_is_not_O1",
        "phase_c_job",
        "phase_c_sufficiency",
        "random_content_job",
        "random_content_passed",
        "outcome",
        "passed",
        "gap_informative",
        "p_rho_adv",
        "inside_changed_lines",
        "gap_changed_lines",
        "beyond_changed_lines",
        "plan",
        "content_blastp",
        "comparator_blastp",
        "rho_before_Q",
        "rho_after_Q",
        "rho_before_E",
        "rho_after_E",
        "rho_blocking_total_last",
        "fresh_proteome_search",
        "registered",
    )
    lines = [f"{key}: {document[key]}" for key in order]
    if any("speed" in line.split(":", 1)[0].lower() for line in lines):
        raise Stop("a speed field was written")
    return lines


def write_result(out: Path, document: dict) -> Path:
    forbid_speed(document)
    lines = result_lines(document)
    path = out / "result.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_json(out / "result.json", document)
    return path


def base_document(rho: RhoTable) -> dict:
    return {
        "label": LABEL,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "development_equality_is_not_O1": True,
        "phase_c_job": PHASE_C_JOB,
        "phase_c_sufficiency": PHASE_C_SUFFICIENCY,
        "random_content_job": RANDOM_CONTENT_JOB,
        "random_content_passed": RANDOM_CONTENT_PASS,
        "outcome": "partial",
        "passed": False,
        "gap_informative": False,
        "p_rho_adv": "not_run",
        "inside_changed_lines": 0,
        "gap_changed_lines": 0,
        "beyond_changed_lines": None,
        "plan": PLAN,
        "content_blastp": 0,
        "comparator_blastp": 0,
        "rho_before_Q": rho.before_q,
        "rho_after_Q": rho.after_q,
        "rho_before_E": rho.before_e,
        "rho_after_E": rho.after_e,
        "rho_blocking_total_last": 0,
        "fresh_proteome_search": False,
        "registered": False,
        "development_data": True,
        "exact_is_not_O1": True,
        "mechanism_claimed": False,
        "blosum62_source": BLOSUM62_SOURCE,
    }


def load_pinned_records(path: Path, algorithm: str, expected: str, label: str) -> list[Record]:
    got = file_digest(path, algorithm)
    if got != expected:
        raise Stop(f"{label} {algorithm} {got}")
    return read_records(path)


def check_reference(entries: list[Record]) -> None:
    letters = sum(len(sequence) for _ident, _header, sequence in entries)
    if len(entries) != E_N or letters != DBSIZE:
        raise Stop(f"reference parsed n={len(entries)} L={letters}")


def note_stop(
    document: dict,
    exc: Stop,
    arm: str,
    content_budget: Budget,
    comparator_budget: Budget,
) -> None:
    document["passed"] = False
    document["content_blastp"] = content_budget.used
    document["comparator_blastp"] = comparator_budget.used
    partial = exc.partial
    if partial is not None:
        document[f"{arm}_changed_lines"] = partial.changed_lines
        document[f"{arm}_results"] = partial.pairs
    if exc.reason == REPLICATE:
        document["outcome"] = "replicate_difference"
        document["p_rho_adv"] = "not_run"
        return
    if exc.reason == BEYOND_CHANGE:
        document["outcome"] = "beyond_changed"
        document["p_rho_adv"] = "fails"
        return
    if exc.reason == NEITHER:
        document["outcome"] = "reaches_neither"
        document["p_rho_adv"] = "not_run"
        return
    document["outcome"] = "stopped"
    document["p_rho_adv"] = "not_run"


def run_test(out: Path, diamond: Path, rho: RhoTable) -> None:
    if RANDOM_CONTENT_PASS or PHASE_C_SUFFICIENCY:
        raise Stop("a closed job was treated as a pass")
    theta = load_theta()
    bound_gap, bound_control = load_bound_draws()
    load_remote_draws(bound_gap, bound_control)
    if file_digest(diamond, "sha256") != DIAMOND_SHA:
        raise Stop("diamond sha256 mismatch")
    reference = load_pinned_records(E_FASTA, "md5", E_MD5, "reference")
    check_reference(reference)
    queries = {
        "W1": load_pinned_records(W1_FASTA, "md5", W1_MD5, "W1"),
        "TE": load_pinned_records(TE_FASTA, "md5", TE_MD5, "TE"),
    }
    if file_digest(W1_STOCK, "sha256") != W1_STOCK_SHA:
        raise Stop("W1 stock sha256 mismatch")
    if file_digest(TE_STOCK, "sha256") != TE_STOCK_SHA:
        raise Stop("TE stock sha256 mismatch")
    stocks = {
        "W1": group_stock(W1_STOCK.read_text(encoding="utf-8")),
        "TE": group_stock(TE_STOCK.read_text(encoding="utf-8")),
    }
    reference_ids = require_unique(reference, "E")
    query_ids = {name: require_unique(rows, name) for name, rows in queries.items()}
    gap_pairs = [
        bind_pair(
            parse_id(pair_id, "gap"), query_ids[parse_id(pair_id, "gap")["workload"]],
            reference_ids, reference, queries, stocks[parse_id(pair_id, "gap")["workload"]], rho,
        )
        for pair_id in bound_gap
    ]
    control_pairs = [
        bind_pair(
            parse_id(pair_id, "control"), query_ids[parse_id(pair_id, "control")["workload"]],
            reference_ids, reference, queries,
            stocks[parse_id(pair_id, "control")["workload"]], rho,
        )
        for pair_id in bound_control
    ]
    if [row["id"] for row in gap_pairs] != bound_gap:
        raise Stop("the gap arm left the draw-file order")
    if [row["id"] for row in control_pairs] != bound_control:
        raise Stop("the control list left the draw-file order")
    beyond_pairs = gap_pairs + control_pairs
    if len(beyond_pairs) != BEYOND_PAIRS:
        raise Stop("the beyond arm is not 60 pairs")
    content_budget = Budget(PLAN)
    comparator_budget = Budget(None)
    document = base_document(rho)
    document["theta_nr"] = theta
    write_json(out / "draws.json", {
        "source": str(DRAWS_REMOTE),
        "order": "draw file array order",
        "redrawn": False,
        "gap": bound_gap,
        "control": bound_control,
        "plan": PLAN,
        "blosum62_source": BLOSUM62_SOURCE,
    })

    def one_arm(arm: str, pairs: list[dict]) -> ArmResult:
        try:
            return run_arm(
                out, diamond, arm, pairs, reference, queries, rho,
                content_budget, comparator_budget,
            )
        except Stop as exc:
            note_stop(document, exc, arm, content_budget, comparator_budget)
            write_result(out, document)
            raise

    inside_result = one_arm(arm="inside", pairs=gap_pairs)
    document["inside_changed_lines"] = inside_result.changed_lines
    document["inside_results"] = inside_result.pairs
    document["gap_informative"] = inside_result.changed_lines > 0
    document["content_blastp"] = content_budget.used
    document["comparator_blastp"] = comparator_budget.used
    write_result(out, document)
    gap_result = one_arm(arm="gap", pairs=gap_pairs)
    document["gap_changed_lines"] = gap_result.changed_lines
    document["gap_results"] = gap_result.pairs
    document["content_blastp"] = content_budget.used
    document["comparator_blastp"] = comparator_budget.used
    write_result(out, document)
    beyond_result = one_arm(arm="beyond", pairs=beyond_pairs)
    verdict = finish(
        inside_result.changed_lines,
        gap_result.changed_lines,
        beyond_result.changed_lines,
    )
    document.update(verdict)
    document["beyond_changed_lines"] = beyond_result.changed_lines
    document["beyond_results"] = beyond_result.pairs
    document["content_blastp"] = content_budget.used
    document["comparator_blastp"] = comparator_budget.used
    if content_budget.used != PLAN:
        raise Stop(f"content blastp {content_budget.used} is not {PLAN}")
    write_result(out, document)
    print(
        f"outcome={document['outcome']} passed={document['passed']} "
        f"p_rho_adv={document['p_rho_adv']} "
        f"inside_changed_lines={document['inside_changed_lines']} "
        f"gap_changed_lines={document['gap_changed_lines']}",
        file=sys.stderr,
        flush=True,
    )


def guard_output(out: Path) -> None:
    refuse_job(out)
    refuse_shared(out)
    refuse_fresh(out)
    if not out.is_dir():
        raise Stop("output directory does not exist")
    if any(out.iterdir()):
        raise Stop("output directory is not empty")


def execute(out: Path, diamond: Path) -> int:
    try:
        refuse_invocation()
        guard_output(out)
        require_prediction()
        rho = require_rho(context_path(), review_path())
        require_expected_rho(rho)
        run_test(out, diamond, rho)
    except Stop as exc:
        print(f"exit_2: {exc.reason}", file=sys.stderr)
        return 2
    return 0


# --- self-check
def require_expected_rho(rho: RhoTable) -> None:
    got = (rho.before_q, rho.after_q, rho.before_e, rho.after_e)
    if got != (16, 31, 48, 36):
        raise Stop(
            "Radii sentence parsed to "
            f"{got[0]}, {got[1]}, {got[2]}, {got[3]}"
        )


def _self_check() -> int:
    global _SELF_CHECK
    _SELF_CHECK = True
    try:
        rho = require_rho(context_path(), review_path())
        require_expected_rho(rho)
    except Stop as exc:
        print(f"exit_2: {exc.reason}", file=sys.stderr)
        return 2
    fails: list[str] = []

    def expect(cond: bool, msg: str) -> None:
        if not cond:
            fails.append(msg)

    source = Path(__file__).read_text(encoding="utf-8")
    body, _rest = source.split("# --- self-check", 1)
    expect(body.count("# --- self-check") == 0, "the marker was repeated")
    for text in (
        "16, 31, 48, 36",
        "(16, 31, 48, 36)",
        "rho_before_Q = 16",
        "rho_after_Q = 31",
        "rho_before_E = 48",
        "rho_after_E = 36",
    ):
        expect(text not in body, f"search body contains {text}")
    expect("random.Random" not in body and "randrange" not in body, "the driver redraws")
    expect(HALO_BEFORE == 16 and HALO_AFTER == 32, "halo call arguments drifted")
    expect(PLAN == 480, "plan arithmetic drifted")
    expect(
        (INSIDE_PAIRS + GAP_PAIRS + BEYOND_PAIRS) * CONTENTS * REPLICATES == 480,
        "the 480 formula drifted",
    )
    expect(PHASE_C_SUFFICIENCY is False and RANDOM_CONTENT_PASS is False, "a closed job was a pass")
    expect(len(BLOSUM62) == 20 and all(len(row) == 20 for row in BLOSUM62), "BLOSUM62 shape drifted")
    expect(BLOSUM62[ALPHABET.index("W")][ALPHABET.index("W")] == 11, "BLOSUM62 W drifted")
    expect(BLOSUM62[ALPHABET.index("C")][ALPHABET.index("C")] == 9, "BLOSUM62 C drifted")
    expect(
        all(BLOSUM62[i][j] == BLOSUM62[j][i] for i in range(20) for j in range(20)),
        "BLOSUM62 is not symmetric",
    )
    expect("blosum62.h" in BLOSUM62_SOURCE and "6dc57174369ba131d35a21db9735a48ac01e6610" in BLOSUM62_SOURCE,
           "BLOSUM62 source was not named")
    expect(mismatch_letter("A") == "W", "mismatch(A) drifted")
    expect(mismatch_letter("E") == "C", "mismatch(E) drifted")
    expect(mismatch_letter("M") == "D", "mismatch(M) tie broke late")
    expect(mismatch_letter("V") == "R", "mismatch(V) tie broke late")
    try:
        mismatch_letter("X")
        expect(False, "mismatch accepted a letter outside the alphabet")
    except Stop as exc:
        expect("BLOSUM62" in exc.reason, exc.reason)

    halo_fn = fast().halo
    halo_file = Path(halo_fn.__code__.co_filename).resolve()
    expect(halo_file == FAST_UPDATE_PATH.resolve(), f"halo file {halo_file}")
    expect("while got < before" in inspect.getsource(halo_fn), "halo loop missing")
    expect("while" not in inspect.getsource(coverage), "coverage copied the halo loop")
    expect("fast().halo(" in inspect.getsource(coverage), "coverage does not call halo")
    diamond_source = inspect.getsource(run_diamond)
    expect(
        diamond_source.find("create_tmpdir") >= 0
        and diamond_source.find("create_tmpdir") < diamond_source.find("subprocess.run"),
        "create_tmpdir is not before every DIAMOND process",
    )
    expect(body.count("subprocess.run") == 1, "a DIAMOND process bypasses run_diamond")
    run_source = inspect.getsource(run_test)
    expect(
        run_source.find('arm="inside"') < run_source.find('arm="gap"') < run_source.find('arm="beyond"'),
        "the arms are out of order",
    )
    expect(run_source.count("Budget(PLAN)") == 1, "the content budget was reset")
    expect(run_source.find("inside_result") < run_source.find('arm="gap"'),
           "the gap arm starts before the inside result is stored")

    table = RhoTable(16, 31, 48, 36, "synthetic")
    before, after = read_intervals(10, table)
    expect(list(before) == list(range(-47, 0)), f"before reads {list(before)[:2]}..{list(before)[-1]}")
    expect(list(after) == list(range(12, 47)), f"after reads {list(after)[0]}..{list(after)[-1]}")
    expect(0 not in before and 11 not in after, "a delimiter is a read position")

    spots = [
        ("a", "a", "AAA"),
        ("e", "e", "EEEEE"),
        ("z", "z", "ZZ"),
    ]
    expect(letter_positions(spots, 1, 0) == [-3, -2, -1], "before coordinates drifted")
    expect(letter_positions(spots, 1, 1) == [1, 2, 3, 4, 5], "seed coordinates drifted")
    expect(letter_positions(spots, 1, 2) == [7, 8], "after coordinates drifted")
    natural_before = apply_natural(spots, 1, (0,), {-3: "X", -2: "Y", -1: "Z"})
    expect(natural_before[0] == "XYZ", f"before natural {natural_before}")
    untouched = apply_natural(spots, 1, (2,), {-1: "M"})
    expect(untouched[2] == "ZZ", "a natural write left its record")

    reference: list[Record] = []
    for index in range(20):
        sequence = "A" * 200 if index in (0, 2) else "ACDEFGHIKL"
        reference.append((f"e{index}", f"e{index} synthetic", sequence))
    query = [("q0", "q0 synthetic", "M" * 40)]
    gap_at = 12
    expect(annulus(reference, gap_at, table.before_e, table.after_e) == (7, 8, 9, 16), "annulus drifted")
    expect(first_beyond(reference, gap_at, table.before_e, table.after_e) == 6, "first_beyond drifted")
    expect(letter_window(reference, gap_at, table.before_e, table.after_e)[0] == 7, "the window starts at 0")
    sides = reaching(1, 10, 10, table)
    expect(sides == ("before", "after"), f"sides {sides}")
    content = content_at("M" * 40, 40, 1, 40, 10, 10, table, "match")
    expect(content.get(-1) == "M" and all(letter == "M" for letter in content.values()), "match drifted")
    expect(all(p in set(before) or p >= 12 for p in content), "match left the read interval")
    mismatched = content_at("M" * 40, 40, 1, 40, 10, 10, table, "mismatch")
    expect(mismatched.get(-1) == "D" and mismatched.keys() == content.keys(), "mismatch drifted")
    gap_map, gap_targets = replacements_for("gap", reference, gap_at, content, table, sides)
    inside_map, inside_targets = replacements_for("inside", reference, gap_at, content, table, sides)
    beyond_body = beyond_content_at(
        "M" * 40, 40, 1, 40, 10, 10, table, "match", reference, gap_at, 6,
    )
    beyond_map, beyond_targets = replacements_for(
        "beyond", reference, gap_at, beyond_body, table, sides,
    )
    expect(gap_targets == (7, 8, 9, 16), f"gap targets {gap_targets}")
    expect(inside_targets == (11, 13), f"inside targets {inside_targets}")
    expect(beyond_targets == (6,), f"beyond targets {beyond_targets}")
    expect(11 not in gap_map and gap_map[9] == "M" * 10, "the gap arm edited the adjacent record")
    expect(9 not in inside_map and inside_map[11] == "M" * 10, "the inside arm missed the neighbor")
    expect(inside_map[13] == reference[13][2], "the after neighbor changed without a partner")
    expect(set(beyond_map) == {6} and len(beyond_map[6]) == 10, "beyond length drifted")
    expect(
        all(p < -47 for p in letter_positions(reference, gap_at, 6)),
        "first_beyond letters entered the ρ_E read interval",
    )
    if beyond_body:
        expect(beyond_map[6] != reference[6][2], "the beyond edit was empty")
        for offset, p in enumerate(letter_positions(reference, gap_at, 6)):
            expect(
                beyond_map[6][offset] == (beyond_body[p] if p in beyond_body else reference[6][2][offset]),
                f"beyond letter {offset}",
            )
    expect(10 not in gap_map and 10 not in inside_map and 10 not in beyond_map,
           "a non-adjacent halo record was edited")
    for record, updated in gap_map.items():
        positions = letter_positions(reference, gap_at, record)
        original = reference[record][2]
        for offset, p in enumerate(positions):
            expect(updated[offset] == (content[p] if p in content else original[offset]),
                   f"gap letter {record}:{offset}")
    expect(all(len(updated) == len(reference[index][2]) for index, updated in beyond_map.items()),
           "length changed")
    expect(not hasattr(sys.modules[__name__], "shift_beyond"), "shift_beyond remains in the driver")

    query_rows, reference_rows, _repl, _targets = arm_databases(
        "inside", reference, gap_at, query, 0, table, sides, content
    )
    expect(len(query_rows) == 1 and query_rows[0][2] == "M" * 40, "the inside query is a window")
    expect(len(reference_rows) == len(reference), "the inside arm embedded the reference")
    expect(reference_rows[11][2].endswith("M") and reference_rows[9][2] == reference[9][2],
           "the inside stream edited the annulus")
    _query_rows, gap_rows, _repl, _targets = arm_databases(
        "gap", reference, gap_at, query, 0, table, sides, content
    )
    gap_ids = [row[0] for row in gap_rows]
    expect("e6" not in gap_ids and "e9" in gap_ids, "the gap embedding has the wrong records")
    expect(gap_rows[gap_ids.index("e9")][2] == "M" * 10, "the annulus letters were not written")
    expect(gap_rows[gap_ids.index("e11")][2] == reference[11][2], "the gap arm wrote the neighbor")
    _query_rows, beyond_rows, _repl, _targets = arm_databases(
        "beyond", reference, gap_at, query, 0, table, sides, beyond_body
    )
    beyond_ids = [row[0] for row in beyond_rows]
    expect("e6" in beyond_ids and beyond_rows[beyond_ids.index("e9")][2] == reference[9][2],
           "the beyond arm wrote inside rho")
    if beyond_body:
        expect(beyond_rows[beyond_ids.index("e6")][2] != reference[6][2],
               "the beyond arm left the beyond record unchanged")
    else:
        expect(beyond_rows[beyond_ids.index("e6")][2] == reference[6][2],
               "empty beyond content still rewrote the record")

    quiet = finish(0, 4, 0)
    expect(quiet["outcome"] == "inside_failed" and quiet["passed"] is False and quiet["gap_informative"] is False,
           f"inside failure {quiet}")
    expect(finish(3, 0, 0)["outcome"] == "gap_unchanged" and finish(3, 0, 0)["passed"] is False,
           "a quiet gap arm passed")
    held = finish(2, 2, 0)
    expect(held["outcome"] == "predictions_hold" and held["passed"] is True and held["p_rho_adv"] == "holds",
           f"pass {held}")
    try:
        finish(2, 2, 1)
        expect(False, "finish ran after a beyond change")
    except Stop:
        pass
    try:
        reaching(49, 10, 80, table)
        expect(False, "neither side was skipped")
    except Stop as exc:
        expect(exc.reason == NEITHER, exc.reason)

    gap_ids_bound, control_ids = load_bound_draws()
    raw_draws = json.loads(DRAWS_LOCAL.read_text(encoding="utf-8"))
    expect(gap_ids_bound == raw_draws["gap"] and control_ids == raw_draws["control"], "bound order drifted")
    expect(len(gap_ids_bound) == 30 and len(control_ids) == 30, "the draw was not 30 and 30")
    expect(gap_ids_bound[0] == "W1 WP_000007283.1 sp|P0AGD5|SODF_ECO57", "the first gap id drifted")
    expect(gap_ids_bound[-1] == "TE WP_001297144.1 sp|P10577|NTRC_RHIME", "the last gap id drifted")
    expect(control_ids[0] == "W1 WP_000029466.1 sp|Q322E8|ZNUC_SHIBS", "the first control id drifted")
    expect(control_ids[-1] == "TE WP_001295469.1 sp|Q9AKQ3|DAPA_RICMO", "the last control id drifted")
    try:
        load_remote_draws(gap_ids_bound, control_ids)
        expect(False, "self-check opened the scratch draw file")
    except Stop as exc:
        expect("CARC" in exc.reason, exc.reason)

    replacement = Budget(PLAN)
    comparator = Budget(None)
    replacement.reserve(2)
    expect(replacement.used == 2 and comparator.used == 0, "the comparator entered the plan")
    replacement.used = 478
    replacement.reserve(2)
    expect(replacement.used == 480, "the 480th run was refused")
    try:
        replacement.reserve(2)
        expect(False, "run 481 started")
    except Stop as exc:
        expect("481" in exc.reason and "before that process starts" in exc.reason, exc.reason)
    comparator.reserve(2)
    expect(comparator.used == 2 and replacement.used == 480, "a comparator run incremented the plan")

    require_prediction()
    loaded = load_theta()
    expect(loaded == THETA_NR and loaded[loaded.index("--threads") + 1] == "2", "theta_nr drifted")
    argv = blast_argv(Path("diamond"), Path("db"), Path("query.faa"), Path("out.m8"), Path("tmp1"))
    made = makedb_argv(Path("reference.faa"), Path("db"), Path("makedb-tmp"))
    expect(argv.count("--dbsize") == 1 and argv[argv.index("--dbsize") + 1] == str(DBSIZE), "dbsize drifted")
    expect("--dbsize" not in made and "-b" not in made and "--tmpdir" in made, "makedb argv drifted")
    try:
        blast_argv(Path("diamond"), Path("db"), Path("GCF_000001405.40_GRCh38.p14_protein.faa"), Path("o"), Path("t"))
        expect(False, "a fresh proteome was accepted as a search")
    except Stop as exc:
        expect("fresh proteome" in exc.reason, exc.reason)
    try:
        refuse_job(Path(f"/scratch1/jjt_373/halo-carc/{PHASE_C_JOB}/x"))
        expect(False, "job 14387477 was opened")
    except Stop as exc:
        expect(PHASE_C_JOB in exc.reason, exc.reason)
    try:
        read_records(E_FASTA)
        expect(False, "a CARC fasta opened")
    except Stop as exc:
        expect("fasta" in exc.reason, exc.reason)

    live = context_path().read_text(encoding="utf-8")
    expect(radii_from_text(live + "\n\n" + live) is None, "two Radii sentences were accepted")
    review = review_path().read_text(encoding="utf-8")
    expect(review_accepts(review), "the live review gate is closed")
    expect(not review_accepts(review + "\nrho_blocking_total: 1\n"), "a later 1 left the gate open")
    expect(review_accepts("rho_blocking_total: 1\n\nrho_blocking_total: 0\n"), "the last line was ignored")
    expect(not review_accepts("gap_test_blocking_total: 0\n"), "another section's total was the gate")

    sample = base_document(table)
    sample.update(quiet)
    sample["beyond_changed_lines"] = 0
    lines = result_lines(sample)
    expect(not any("speed" in line.split(":", 1)[0].lower() for line in lines), "a speed field was written")
    expect("phase_c_sufficiency: False" in lines and "random_content_passed: False" in lines, "the sample result drifted")
    expect("outcome: inside_failed" in lines, "the inside failure was renamed")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        written = write_result(directory, sample)
        expect(written.read_text(encoding="utf-8") == "\n".join(lines) + "\n", "result bytes drifted")
        try:
            bad = dict(sample)
            bad["speed"] = 1
            write_result(directory / "bad", bad)
            expect(False, "a speed field was stored")
        except Stop as exc:
            expect("speed" in exc.reason, exc.reason)

    sbatch = (HERE / "adversarial.sbatch").read_text(encoding="utf-8")
    env = (ROOT / "carc" / "env.sh").read_text(encoding="utf-8")
    code_lines = [line for line in sbatch.splitlines() if line.strip() and not line.strip().startswith("#")]
    code_blob = "\n".join(code_lines)
    expect("python/3.11.9" in env, "the clone env does not load python/3.11.9")
    expect("halo_modules" in sbatch and "carc/env.sh" in sbatch, "the sbatch does not use the clone env")
    expect("python3 -I" in sbatch and "HALO_GAP_ADV" in sbatch, "the driver invocation drifted")
    expect("--job-name=HALO_GAP_ADV" in sbatch, "job name drifted")
    expect("--account=biyik_1165" in sbatch, "account drifted")
    expect("--partition=main" in sbatch, "partition drifted")
    expect("--constraint=epyc-7513" in sbatch, "constraint drifted")
    expect("--cpus-per-task=4" in sbatch and "--mem=32G" in sbatch and "--time=24:00:00" in sbatch, "resources drifted")
    expect("gap-adv-${SLURM_JOB_ID}" in sbatch, "output directory drifted")
    expect(SHARED_CHECKOUT in sbatch, "the shared checkout is not refused")
    expect("--exclusive" not in code_blob, "the job requests the node")
    expect("sbatch" not in code_blob and "curl" not in code_blob and "wget" not in code_blob, "the script submits or downloads")
    expect("GCF_" not in sbatch and "workloads-20261120" not in sbatch and "protein.faa" not in sbatch,
           "the sbatch names the fresh proteome")
    expect("create_tmpdir" in sbatch, "the sbatch does not require create_tmpdir")
    expect(not any("speed" in line.lower() for line in code_lines), "the sbatch has a speed field")
    expect("O1=open" in sbatch and "O8=open" in sbatch and "O6_global_dependency=open" in sbatch, "obligations missing")
    expect("phase_c_sufficiency=false" in sbatch and PHASE_C_JOB in sbatch, "phase (c) sufficiency missing")
    expect("14394751" in sbatch and "random_content_passed=false" in sbatch, "job 14394751 was treated as a pass")
    expect(_FASTA_OPENS == 0, f"fasta opens {_FASTA_OPENS}")
    expect(not any(path.startswith("/scratch1/") for path in _OPENED), f"CARC paths opened {_OPENED}")

    if fails:
        for msg in fails:
            print(f"self-check failed: {msg}", file=sys.stderr)
        return 1
    print(
        "gap-adv: self-check passed"
        f"; plan={PLAN}"
        f"; gap_ids={len(gap_ids_bound)}"
        f"; control_ids={len(control_ids)}"
        "; redrawn=0"
        "; annulus=7,8,9,16"
        "; beyond=6"
        "; inside_targets=11,13"
        "; run_481=refused"
        "; phase_c_sufficiency=0"
        "; random_content_passed=0"
        "; arms=inside,gap,beyond"
        "; live_rho=16,31,48,36"
        "; rho_blocking_total_last=0"
    )
    return 0


def main(argv: list[str]) -> int:
    if "--self-check" in argv:
        return _self_check()
    if len(argv) != 3:
        print("usage: driver.py OUT DIAMOND", file=sys.stderr)
        return 2
    return execute(Path(argv[1]), Path(argv[2]))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
