#!/usr/bin/env python3
"""Gap test. Replacements between Halo's halo and reference rho.

Rho is read from the Radii sentence in research/phase2/CONTEXT_SOURCE.md.
The review gate is the last line of research/phase2/REVIEW_CONTEXT.md that
starts with rho_blocking_total:. That line must be rho_blocking_total: 0.

G_E calls engineering/fast_update.py halo with before=16 and after=32.
Those two integers are the call. They are not the rho source. A record is
in G_E when that coverage is below reference rho on either side.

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
import random
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"

# Call arguments of engineering/fast_update.py halo. Not the rho source.
HALO_BEFORE = 16
HALO_AFTER = 32

DRAW_N = 30
PROTEINS = 20
REPLICATES = 2
DRAW_SEED = 20261125
PROTEIN_SEED = 20261126
PLAN = DRAW_N * 2 * PROTEINS * REPLICATES
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
DBSIZE = 209017843
LABEL = "exploratory"
PHASE_C_JOB = "14387477"
PHASE_C_SUFFICIENCY = False

SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FRESH_MARK = "workloads-20261120"
CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")
PREDICTION_PATH = Path(__file__).resolve().parent / "PREDICTION.md"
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
WORKLOAD_ORDER = {"W1": 0, "TE": 1}

THETA_NR = [
    "--min-score", "40", "-k", "0", "--motif-masking", "0", "-b", "2.0",
    "--comp-based-stats", "1", "--threads", "2", "--outfmt", "6",
    "qseqid", "sseqid", "pident", "length", "mismatch", "gapopen",
    "qstart", "qend", "sstart", "send", "evalue", "bitscore", "--no-ranking",
]

REQUIRED_SENTENCES = (
    "at least one pair with e in G_E changes its line under a replacement "
    "outside Halo's halo and inside reference rho",
    "no pair with e not in G_E changes",
    "P_rho: zero changed lines when the halo is built at reference rho "
    "and the replacement is the first record beyond that halo",
    "A control-pair change stops the job before the rho half.",
    "A replicate difference stops the job.",
    'If no gap pair changes, the outcome is "gap not exercised", not a pass, '
    "and the rho half still runs only when no control changed.",
    "Phase (c) of job 14387477 is not a sufficiency result.",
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
    def __init__(self, reason: str, partial: "HalfResult | None" = None) -> None:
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
    """Replacement blastp counter. The cap is the 2400 of one half."""

    cap: int | None
    used: int = 0

    def reserve(self, n: int = REPLICATES) -> None:
        if n != REPLICATES:
            raise Stop("a cell does not reserve both replicates")
        if self.cap is not None and self.used + n > self.cap:
            raise Stop(f"run {self.used + 1} aborts before that process starts")
        self.used += n


@dataclass
class HalfResult:
    gap_pairs_changed: int = 0
    control_pairs_changed: int = 0
    changed_lines: int = 0
    replacement_blastp: int = 0
    comparator_blastp: int = 0
    pairs: list = field(default_factory=list)


def fast():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("gap_test_fast_update", FAST_UPDATE_PATH)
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
    clone = os.environ.get("HALO_GAP_TEST", "")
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


def gap_ids(entries: list[Record], rho: RhoTable) -> frozenset[str]:
    require_unique(entries, "E")
    gaps: set[str] = set()
    total = len(entries)
    for index in range(total):
        cov_before, cov_after = coverage(entries, index)
        if in_gap(cov_before, cov_after, rho.before_e, rho.after_e):
            gaps.add(entries[index][0])
        if index and index % 50000 == 0:
            print(f"counting: E {index} of {total}", file=sys.stderr, flush=True)
    return frozenset(gaps)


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


def windows(
    reference: list[Record],
    e_index: int,
    query: list[Record],
    q_index: int,
    rho: RhoTable,
    half: str,
) -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    query_index = letter_window(query, q_index, rho.before_q, rho.after_q)
    reference_window = letter_window(reference, e_index, rho.before_e, rho.after_e)
    if half == "gap":
        replaced = annulus(reference, e_index, rho.before_e, rho.after_e)
        if any(item not in reference_window or item == e_index for item in replaced):
            raise Stop("a replaced record is not inside reference rho")
        halo_set = fast().halo(reference, {e_index}, HALO_BEFORE, HALO_AFTER)
        if any(item in halo_set for item in replaced):
            raise Stop("a replaced record is inside Halo's halo")
        return query_index, reference_window, replaced
    if half == "rho":
        beyond = first_beyond(reference, e_index, rho.before_e, rho.after_e)
        if beyond in reference_window:
            raise Stop("the rho replacement is inside reference rho")
        reference_index = tuple(sorted(reference_window + (beyond,)))
        return query_index, reference_index, (beyond,)
    raise Stop(f"unknown half {half}")


def draw_protein(rng: random.Random, length: int) -> str:
    if length < 1:
        raise Stop("a replaced record has length below 1")
    return "".join(rng.choice(ALPHABET) for _ in range(length))


def assign_proteins(entries: list[Record], replaced: tuple[int, ...], rng: random.Random) -> dict[int, str]:
    proteins: dict[int, str] = {}
    for index in replaced:
        proteins[index] = draw_protein(rng, len(entries[index][2]))
    return proteins


def materialize(entries: list[Record], indices: tuple[int, ...], proteins: dict[int, str]) -> list[Record]:
    if indices != tuple(sorted(set(indices))):
        raise Stop("the embedding left stream order")
    if any(key not in indices for key in proteins):
        raise Stop("a replacement is outside the embedding")
    rows: list[Record] = []
    for index in indices:
        ident, header, sequence = entries[index]
        if index in proteins:
            protein = proteins[index]
            if len(protein) != len(sequence):
                raise Stop("a replacement length differs from the record")
            if any(letter not in ALPHABET for letter in protein):
                raise Stop("a replacement left the alphabet")
            sequence = protein
        elif proteins:
            pass
        rows.append((ident, header, sequence))
    return rows


def reaches(sstart: int, send: int, length: int, rho: RhoTable) -> bool:
    return sstart <= rho.before_e or send >= length - rho.after_e


def pair_key(row: dict) -> tuple:
    return (WORKLOAD_ORDER[row["workload"]], row["q"], row["e"])


def draw_exact(population: list[dict], n: int, rng: random.Random) -> list[dict]:
    """Partial Fisher-Yates. A short population is a stop, not a pad."""
    if len(population) < n:
        raise Stop(f"{len(population)} candidates; fewer than {n} is a stop, not a pad")
    pool = list(population)
    picked: list[dict] = []
    for rank in range(n):
        slot = rng.randrange(len(pool))
        picked.append({**pool.pop(slot), "pick_rank": rank})
    if len(picked) != n:
        raise Stop("the draw returned a short list")
    return picked


def rho_allowed(gap_changed: int, control_changed: int, replicate: bool) -> bool:
    """The rho half runs only when no control changed and no replicate differed."""
    del gap_changed
    if replicate or control_changed:
        return False
    return True


def finish(gap_changed: int, control_changed: int, rho_changed: int) -> dict:
    if control_changed:
        raise Stop("finish called after a control change")
    p_rho = "holds" if rho_changed == 0 else "fails"
    if gap_changed == 0:
        return {"outcome": "gap not exercised", "passed": False, "p_rho": p_rho, "rho_ran": True}
    if rho_changed == 0:
        return {"outcome": "predictions_hold", "passed": True, "p_rho": p_rho, "rho_ran": True}
    return {"outcome": "p_rho_failed", "passed": False, "p_rho": p_rho, "rho_ran": True}


def parse_coordinate(field: str, name: str) -> int:
    if not re.fullmatch(r"[0-9]+", field):
        raise Stop(f"{name} is not an integer field")
    return int(field)


def group_stock(text: str) -> tuple[dict[tuple[str, str], list[str]], int]:
    grouped: dict[tuple[str, str], list[str]] = {}
    rows = 0
    for raw in text.splitlines():
        if raw == "":
            continue
        fields = raw.split("\t")
        if len(fields) != 12:
            raise Stop(f"a stock row has {len(fields)} fields")
        rows += 1
        grouped.setdefault((fields[0], fields[1]), []).append(raw)
    return grouped, rows


def candidates_of(
    workload: str,
    grouped: dict[tuple[str, str], list[str]],
    query_ids: dict[str, int],
    reference_ids: dict[str, int],
    reference: list[Record],
    gaps: frozenset[str],
    rho: RhoTable,
) -> tuple[list[dict], list[dict], int]:
    gap_rows: list[dict] = []
    control_rows: list[dict] = []
    multiline = 0
    for (query, subject), lines in grouped.items():
        if len(lines) != 1:
            multiline += 1
            continue
        if query not in query_ids:
            raise Stop(f"{query} is not in {workload}")
        if subject not in reference_ids:
            raise Stop(f"{subject} is not in the reference")
        fields = lines[0].split("\t")
        sstart = parse_coordinate(fields[8], "sstart")
        send = parse_coordinate(fields[9], "send")
        e_index = reference_ids[subject]
        length = len(reference[e_index][2])
        if reference[e_index][0] != subject:
            raise Stop("the reference index does not name the subject")
        if not reaches(sstart, send, length, rho):
            continue
        row = {
            "workload": workload,
            "q": query,
            "e": subject,
            "q_index": query_ids[query],
            "e_index": e_index,
            "e_length": length,
            "sstart": sstart,
            "send": send,
            "stock_line": lines[0],
            "role": "gap" if subject in gaps else "control",
            "id": f"{workload} {query} {subject}",
        }
        if subject in gaps:
            gap_rows.append(row)
        else:
            control_rows.append(row)
    gap_rows.sort(key=pair_key)
    control_rows.sort(key=pair_key)
    return gap_rows, control_rows, multiline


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
    reference_rows: list[Record],
    budget: Budget,
    counted: bool,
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
    reference_path = slot / "reference.faa"
    fast().write_fasta(query_rows, query_path)
    fast().write_fasta(reference_rows, reference_path)
    database = slot / "db"
    run_diamond(binary, makedb_argv(reference_path, database, slot / "makedb-tmp"), slot / "makedb.err")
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
        raise Stop("replicate difference")
    return payloads[0]


def run_half(
    out: Path,
    binary: Path,
    half: str,
    pairs: list[dict],
    reference: list[Record],
    queries: dict[str, list[Record]],
    rho: RhoTable,
    rng: random.Random,
    replacement: Budget,
    comparator: Budget,
) -> HalfResult:
    result = HalfResult()
    try:
        return _run_pairs(
            result, out, binary, half, pairs, reference, queries, rho, rng, replacement, comparator
        )
    except Stop as exc:
        result.replacement_blastp = replacement.used
        result.comparator_blastp = comparator.used
        exc.partial = result
        raise


def _run_pairs(
    result: HalfResult,
    out: Path,
    binary: Path,
    half: str,
    pairs: list[dict],
    reference: list[Record],
    queries: dict[str, list[Record]],
    rho: RhoTable,
    rng: random.Random,
    replacement: Budget,
    comparator: Budget,
) -> HalfResult:
    for rank, pair in enumerate(pairs):
        query_entries = queries[pair["workload"]]
        if query_entries[pair["q_index"]][0] != pair["q"]:
            raise Stop("the query index does not name q")
        if reference[pair["e_index"]][0] != pair["e"]:
            raise Stop("the reference index does not name e")
        query_index, reference_index, replaced = windows(
            reference, pair["e_index"], query_entries, pair["q_index"], rho, half
        )
        base_query = materialize(query_entries, query_index, {})
        base_reference = materialize(reference, reference_index, {})
        print(
            f"half={half} pair={rank + 1}/{len(pairs)} role={pair['role']} draw=base",
            file=sys.stderr,
            flush=True,
        )
        base_bytes = two_reps(
            out / half / f"{rank:02d}-{pair['role']}" / "base",
            binary,
            base_query,
            base_reference,
            comparator,
            False,
        )
        base_lines = lines_of(base_bytes, pair["q"], pair["e"])
        changed: list[int] = []
        changed_rows: list[dict] = []
        for draw in range(PROTEINS):
            proteins = assign_proteins(reference, replaced, rng)
            replaced_reference = materialize(reference, reference_index, proteins)
            if materialize(query_entries, query_index, {}) != base_query:
                raise Stop("the query bytes changed")
            for index in reference_index:
                if index in proteins:
                    continue
                if replaced_reference[reference_index.index(index)] != reference[index]:
                    raise Stop("a record outside the replacement changed")
            print(
                f"half={half} pair={rank + 1}/{len(pairs)} role={pair['role']} draw={draw}",
                file=sys.stderr,
                flush=True,
            )
            payload = two_reps(
                out / half / f"{rank:02d}-{pair['role']}" / f"d{draw:02d}",
                binary,
                base_query,
                replaced_reference,
                replacement,
                True,
            )
            got = lines_of(payload, pair["q"], pair["e"])
            if got != base_lines:
                changed.append(draw)
                result.changed_lines += 1
                changed_rows.append({"draw": draw, "lines": list(got)})
                if half == "gap" and pair["role"] == "control":
                    result.control_pairs_changed += 1
                    result.replacement_blastp = replacement.used
                    result.comparator_blastp = comparator.used
                    result.pairs.append({
                        "id": pair["id"],
                        "role": pair["role"],
                        "changed_draws": changed,
                        "stopped": True,
                    })
                    return result
        if changed and pair["role"] == "gap":
            result.gap_pairs_changed += 1
        elif changed and pair["role"] == "control":
            result.control_pairs_changed += 1
        result.pairs.append({
            "id": pair["id"],
            "role": pair["role"],
            "pick_rank": pair["pick_rank"],
            "replaced": list(replaced),
            "changed_draws": changed,
            "baseline_lines": list(base_lines),
            "changed_lines": changed_rows,
        })
    result.replacement_blastp = replacement.used
    result.comparator_blastp = comparator.used
    return result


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
        "outcome",
        "passed",
        "rho_ran",
        "p_rho",
        "gap_pairs_changed",
        "control_pairs_changed",
        "rho_changed_lines",
        "plan_per_half",
        "halves",
        "replacement_blastp",
        "comparator_blastp",
        "gap_population",
        "control_population",
        "multiline_excluded",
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


def base_document(rho: RhoTable, populations: dict) -> dict:
    return {
        "label": LABEL,
        "O1": "open",
        "O8": "open",
        "O6_global_dependency": "open",
        "development_equality_is_not_O1": True,
        "phase_c_job": PHASE_C_JOB,
        "phase_c_sufficiency": PHASE_C_SUFFICIENCY,
        "outcome": "partial",
        "passed": False,
        "rho_ran": False,
        "p_rho": "not_run",
        "gap_pairs_changed": 0,
        "control_pairs_changed": 0,
        "rho_changed_lines": None,
        "plan_per_half": PLAN,
        "halves": 2,
        "replacement_blastp": 0,
        "comparator_blastp": 0,
        "gap_population": populations["gap"],
        "control_population": populations["control"],
        "multiline_excluded": populations["multiline"],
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


def select_pairs(
    reference: list[Record],
    queries: dict[str, list[Record]],
    stocks: dict[str, str],
    gaps: frozenset[str],
    rho: RhoTable,
) -> tuple[list[dict], list[dict], dict]:
    reference_ids = require_unique(reference, "E")
    gap_population: list[dict] = []
    control_population: list[dict] = []
    multiline = 0
    for workload in WORKLOADS:
        query_ids = require_unique(queries[workload], workload)
        grouped, _rows = group_stock(stocks[workload])
        gap_rows, control_rows, skipped = candidates_of(
            workload, grouped, query_ids, reference_ids, reference, gaps, rho
        )
        gap_population.extend(gap_rows)
        control_population.extend(control_rows)
        multiline += skipped
    rng = random.Random(DRAW_SEED)
    gap_pairs = sorted(draw_exact(gap_population, DRAW_N, rng), key=pair_key)
    control_pairs = sorted(draw_exact(control_population, DRAW_N, rng), key=pair_key)
    planned = (len(gap_pairs) + len(control_pairs)) * PROTEINS * REPLICATES
    if planned != PLAN or planned != 2400:
        raise Stop(f"plan {planned} is not 2400")
    populations = {
        "gap": len(gap_population),
        "control": len(control_population),
        "multiline": multiline,
    }
    return gap_pairs, control_pairs, populations


def note_replicate(document: dict, exc: Stop, half: str) -> None:
    """A replicate difference outranks the prediction. P_rho is not called."""
    document["outcome"] = "replicate_difference"
    document["passed"] = False
    document["rho_ran"] = False
    document["p_rho"] = "not_run"
    partial = exc.partial
    if partial is None:
        return
    if half == "gap":
        document["gap_pairs_changed"] = partial.gap_pairs_changed
        document["control_pairs_changed"] = partial.control_pairs_changed
        document["replacement_blastp"] = partial.replacement_blastp
        document["comparator_blastp"] = partial.comparator_blastp
        document["gap_pairs"] = partial.pairs
        return
    document["replacement_blastp"] += partial.replacement_blastp
    document["comparator_blastp"] += partial.comparator_blastp
    document["rho_pairs"] = partial.pairs


def run_test(out: Path, diamond: Path, rho: RhoTable) -> None:
    theta = load_theta()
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
        "W1": W1_STOCK.read_text(encoding="utf-8"),
        "TE": TE_STOCK.read_text(encoding="utf-8"),
    }
    gaps = gap_ids(reference, rho)
    gap_pairs, control_pairs, populations = select_pairs(reference, queries, stocks, gaps, rho)
    write_json(out / "draws.json", {
        "draw_seed": DRAW_SEED,
        "protein_seed": PROTEIN_SEED,
        "generator": "random.Random(20261125).randrange partial Fisher-Yates",
        "gap": [row["id"] for row in gap_pairs],
        "control": [row["id"] for row in control_pairs],
        "pick_rank": {
            row["id"]: row["pick_rank"] for row in gap_pairs + control_pairs
        },
        "plan_per_half": PLAN,
        "halves": 2,
        "theta_nr": theta,
    })
    document = base_document(rho, populations)
    protein_rng = random.Random(PROTEIN_SEED)
    ordered = gap_pairs + control_pairs
    try:
        gap_result = run_half(
            out, diamond, "gap", ordered, reference, queries, rho, protein_rng,
            Budget(PLAN), Budget(None),
        )
    except Stop as exc:
        if exc.reason == "replicate difference":
            note_replicate(document, exc, "gap")
            write_result(out, document)
        raise
    document["gap_pairs_changed"] = gap_result.gap_pairs_changed
    document["control_pairs_changed"] = gap_result.control_pairs_changed
    document["replacement_blastp"] = gap_result.replacement_blastp
    document["comparator_blastp"] = gap_result.comparator_blastp
    document["gap_pairs"] = gap_result.pairs
    if not rho_allowed(gap_result.gap_pairs_changed, gap_result.control_pairs_changed, False):
        document["outcome"] = "control_changed"
        document["passed"] = False
        document["rho_ran"] = False
        document["p_rho"] = "not_run"
        write_result(out, document)
        raise Stop("a control pair changed; the rho half does not start")
    try:
        rho_result = run_half(
            out, diamond, "rho", ordered, reference, queries, rho, protein_rng,
            Budget(PLAN), Budget(None),
        )
    except Stop as exc:
        if exc.reason == "replicate difference":
            note_replicate(document, exc, "rho")
            write_result(out, document)
        raise
    verdict = finish(
        gap_result.gap_pairs_changed,
        gap_result.control_pairs_changed,
        rho_result.changed_lines,
    )
    document.update(verdict)
    document["rho_changed_lines"] = rho_result.changed_lines
    document["replacement_blastp"] = gap_result.replacement_blastp + rho_result.replacement_blastp
    document["comparator_blastp"] = gap_result.comparator_blastp + rho_result.comparator_blastp
    document["gap_pairs"] = gap_result.pairs
    document["rho_pairs"] = rho_result.pairs
    write_result(out, document)
    print(
        f"outcome={document['outcome']} passed={document['passed']} "
        f"p_rho={document['p_rho']} gap_pairs_changed={document['gap_pairs_changed']}",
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
    expect(HALO_BEFORE == 16 and HALO_AFTER == 32, "halo call arguments drifted")
    expect(PLAN == 2400 and DRAW_N * 2 * PROTEINS * REPLICATES == 2400, "plan arithmetic drifted")
    expect(PHASE_C_SUFFICIENCY is False, "phase (c) was treated as sufficient")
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
    expect("makedb_argv" in inspect.getsource(two_reps) and "blast_argv" in inspect.getsource(two_reps), "a DIAMOND command skips two_reps")
    run_source = inspect.getsource(run_test)
    expect(run_source.find('half="gap"') < run_source.find("rho_allowed") < run_source.find('half="rho"') or
           run_source.find('"gap"') < run_source.find("rho_allowed") < run_source.find('"rho"'),
           "the rho half is not gated on the control result")

    table = RhoTable(16, 31, 48, 36, "synthetic")
    reference: list[Record] = []
    for index in range(20):
        sequence = "A" * 200 if index in (0, 2) else "ACDEFGHIKL"
        reference.append((f"e{index}", f"e{index} synthetic", sequence))
    query = [(f"q{index}", f"q{index}", "M" * 20) for index in range(6)]
    gap_at = 12
    control_at = 1
    gap_cov = coverage(reference, gap_at)
    control_cov = coverage(reference, control_at)
    gap_member = in_gap(*gap_cov, table.before_e, table.after_e)
    control_member = in_gap(*control_cov, table.before_e, table.after_e)
    gap_window = windows(reference, gap_at, query, 3, table, "gap")
    rho_window = windows(reference, gap_at, query, 3, table, "rho")
    control_window = windows(reference, control_at, query, 3, table, "gap")
    control_rho = windows(reference, control_at, query, 3, table, "rho")
    expect(gap_member and not control_member, f"membership {gap_member} {control_member} cov {gap_cov} {control_cov}")
    expect(gap_window[2] == (7, 8, 9, 16), f"annulus {gap_window[2]}")
    expect(control_window[2] == (), f"control annulus {control_window[2]}")
    expect(rho_window[2] == (6,), f"beyond {rho_window[2]}")
    expect(control_rho[2] == (3,), f"control beyond {control_rho[2]}")
    expect(6 not in gap_window[1] and 6 in rho_window[1], "the gap half included the beyond record")
    halo_16 = fast().halo(reference, {gap_at}, HALO_BEFORE, HALO_AFTER)
    rho_set = fast().halo(reference, {gap_at}, table.before_e, table.after_e)
    expect(all(item not in halo_16 and item in rho_set for item in gap_window[2]), "a replaced record left the gap")

    seen: list[tuple[int, int]] = []
    original = fast().halo

    def spy(records, keep, before, after):
        seen.append((before, after))
        return original(records, keep, before, after)

    fast().halo = spy
    try:
        queried = letter_window(query, 3, table.before_q, table.after_q)
    finally:
        fast().halo = original
    expect(seen == [(16, 31)], f"query halo call {seen}")
    expect(3 in queried and queried == tuple(sorted(queried)), "query window left stream order")

    boundary = [("L", "L", "A" * 47), ("e", "e", "M" * 10), ("R", "R", "C" * 35)]
    boundary_cov = coverage(boundary, 1)
    expect(boundary_cov == (48, 36) and not in_gap(*boundary_cov, 48, 36), f"equal rho was inside G_E {boundary_cov}")
    expect(annulus(boundary, 1, 48, 36) == (), "equal rho had an annulus")
    short = [("L", "L", "A" * 46), ("e", "e", "M" * 10), ("R", "R", "C" * 35)]
    short_cov = coverage(short, 1)
    expect(in_gap(*short_cov, 48, 36) and annulus(short, 1, 48, 36) == (), f"end gap {short_cov}")

    kept = reaches(10, 20, 80, table)
    dropped = not reaches(49, 43, 80, table)
    edge = reaches(50, 44, 80, table)
    expect(kept and dropped and edge, f"reach {kept} {dropped} {edge}")

    one = "\t".join(["q", "e", "1", "2", "0", "0", "1", "2", "10", "20", "1e-5", "40"])
    missed = "\t".join(["qx", "e2", "1", "2", "0", "0", "1", "2", "49", "43", "1e-5", "40"])
    other = "\t".join(["q2", "e2", "1", "2", "0", "0", "1", "2", "10", "20", "1e-5", "40"])
    grouped, nrows = group_stock(one + "\n" + one + "\n" + other + "\n")
    expect(nrows == 3 and len(grouped[("q", "e")]) == 2 and grouped[("q2", "e2")] == [other],
           "multiline stock was collapsed")
    tiny_ref = [("e", "e", "M" * 80), ("e2", "e2", "M" * 80)]
    gap_rows, control_rows, skipped = candidates_of(
        "W1",
        {("q2", "e2"): [other], ("q", "e"): [one, one], ("qx", "e2"): [missed]},
        {"q2": 1, "qx": 0},
        {"e": 0, "e2": 1},
        tiny_ref,
        frozenset(),
        table,
    )
    expect(
        skipped == 1 and gap_rows == [] and [row["id"] for row in control_rows] == ["W1 q2 e2"],
        f"candidate filter {skipped} {gap_rows} {control_rows}",
    )

    population = [
        {"workload": "W1", "q": f"q{i:02d}", "e": f"e{i:02d}", "id": f"W1 q{i:02d} e{i:02d}"}
        for i in range(40)
    ]
    first = draw_exact(population, 30, random.Random(DRAW_SEED))
    second = draw_exact(population, 30, random.Random(DRAW_SEED))
    expect(first == second and len(first) == 30, "the draw was not determined")
    expect([row["pick_rank"] for row in first] == list(range(30)), "pick_rank left the Fisher-Yates order")
    ordered = sorted(first, key=pair_key)
    expect(ordered == sorted(ordered, key=pair_key), "search order is not sorted")
    expect(len({row["id"] for row in first}) == 30, "the draw repeated a pair")
    short_draw = None
    try:
        short_draw = draw_exact(population[:29], 30, random.Random(DRAW_SEED))
        expect(False, "a short population was drawn")
    except Stop as exc:
        expect("not a pad" in exc.reason, exc.reason)
    expect(short_draw is None, "a short draw was padded")

    expect(rho_allowed(0, 0, False) and rho_allowed(4, 0, False), "a quiet control blocked rho")
    expect(not rho_allowed(4, 1, False), "a control change started rho")
    expect(not rho_allowed(0, 0, True), "a replicate difference started rho")
    quiet = finish(0, 0, 0)
    expect(quiet["outcome"] == "gap not exercised" and quiet["passed"] is False and quiet["rho_ran"] is True,
           f"unexercised {quiet}")
    expect(finish(0, 0, 3)["p_rho"] == "fails" and finish(0, 0, 3)["passed"] is False, "P_rho held with changes")
    held = finish(2, 0, 0)
    expect(held["outcome"] == "predictions_hold" and held["passed"] is True and held["p_rho"] == "holds", f"pass {held}")
    expect(finish(2, 0, 1)["outcome"] == "p_rho_failed" and finish(2, 0, 1)["passed"] is False, "a rho change passed")
    try:
        finish(1, 1, 0)
        expect(False, "finish ran after a control change")
    except Stop:
        pass

    replacement = Budget(PLAN)
    comparator = Budget(None)
    replacement.reserve(2)
    expect(replacement.used == 2 and comparator.used == 0, "the comparator entered the plan")
    replacement.used = 2398
    replacement.reserve(2)
    expect(replacement.used == 2400, "the 2400th run was refused")
    try:
        replacement.reserve(2)
        expect(False, "run 2401 started")
    except Stop as exc:
        expect("2401" in exc.reason and "before that process starts" in exc.reason, exc.reason)
    comparator.reserve(2)
    expect(comparator.used == 2 and replacement.used == 2400, "a comparator run incremented the plan")

    rng_a = random.Random(PROTEIN_SEED)
    rng_b = random.Random(PROTEIN_SEED)
    proteins_a = assign_proteins(reference, gap_window[2], rng_a)
    proteins_b = assign_proteins(reference, gap_window[2], rng_b)
    expect(proteins_a == proteins_b, "replicates redrew the protein")
    materialized = materialize(reference, gap_window[1], proteins_a)
    expect(all(len(proteins_a[index]) == len(reference[index][2]) for index in proteins_a), "length changed")
    expect(all(set(proteins_a[index]) <= set(ALPHABET) for index in proteins_a), "alphabet drifted")
    by_index = {gap_window[1][pos]: materialized[pos] for pos in range(len(gap_window[1]))}
    expect(by_index[10][2] == reference[10][2] and by_index[10][1] == reference[10][1], "a halo record changed")
    expect(by_index[7][2] == proteins_a[7] and by_index[7][1] == reference[7][1], "the replacement header changed")
    rho_proteins = assign_proteins(reference, rho_window[2], rng_a)
    rho_rows = materialize(reference, rho_window[1], rho_proteins)
    rho_by = {rho_window[1][pos]: rho_rows[pos] for pos in range(len(rho_window[1]))}
    expect(set(rho_proteins) == {6} and rho_by[7][2] == reference[7][2], "the rho half replaced the annulus")
    expect(rho_by[6][2] == rho_proteins[6] and len(rho_proteins[6]) == len(reference[6][2]), "beyond length changed")
    idle = random.Random(PROTEIN_SEED)
    before_state = idle.getstate()
    for _draw in range(PROTEINS):
        assign_proteins(reference, control_window[2], idle)
    expect(idle.getstate() == before_state, "an empty annulus consumed the generator")
    protein_digest = hashlib.sha256("".join(proteins_a[index] for index in gap_window[2]).encode()).hexdigest()[:12]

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

    sample = base_document(table, {"gap": 30, "control": 30, "multiline": 0})
    sample.update(quiet)
    sample["rho_changed_lines"] = 0
    lines = result_lines(sample)
    expect(not any("speed" in line.split(":", 1)[0].lower() for line in lines), "a speed field was written")
    expect("phase_c_sufficiency: False" in lines and "outcome: gap not exercised" in lines, "the sample result drifted")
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

    sbatch = (ROOT / "carc" / "gap" / "test" / "gap.sbatch").read_text(encoding="utf-8")
    env = (ROOT / "carc" / "env.sh").read_text(encoding="utf-8")
    code_lines = [line for line in sbatch.splitlines() if line.strip() and not line.strip().startswith("#")]
    code_blob = "\n".join(code_lines)
    expect("python/3.11.9" in env, "the clone env does not load python/3.11.9")
    expect("halo_modules" in sbatch and "carc/env.sh" in sbatch, "the sbatch does not use the clone env")
    expect("python3 -I" in sbatch and "HALO_GAP_TEST" in sbatch, "the driver invocation drifted")
    expect("--job-name=HALO_GAP_TEST" in sbatch, "job name drifted")
    expect("--account=biyik_1165" in sbatch, "account drifted")
    expect("--partition=main" in sbatch, "partition drifted")
    expect("--constraint=epyc-7513" in sbatch, "constraint drifted")
    expect("--cpus-per-task=4" in sbatch and "--mem=32G" in sbatch and "--time=24:00:00" in sbatch, "resources drifted")
    expect("gap-test-${SLURM_JOB_ID}" in sbatch, "output directory drifted")
    expect(SHARED_CHECKOUT in sbatch, "the shared checkout is not refused")
    expect("--exclusive" not in code_blob, "the job requests the node")
    expect("sbatch" not in code_blob and "curl" not in code_blob and "wget" not in code_blob, "the script submits or downloads")
    expect("GCF_" not in sbatch and "workloads-20261120" not in sbatch and "protein.faa" not in sbatch,
           "the sbatch names the fresh proteome")
    expect("create_tmpdir" in sbatch, "the sbatch does not require create_tmpdir")
    expect(not any("speed" in line.lower() for line in code_lines), "the sbatch has a speed field")
    expect("O1=open" in sbatch and "O8=open" in sbatch and "O6_global_dependency=open" in sbatch, "obligations missing")
    expect("phase_c_sufficiency=false" in sbatch and PHASE_C_JOB in sbatch, "phase (c) sufficiency missing")
    expect(_FASTA_OPENS == 0, f"fasta opens {_FASTA_OPENS}")
    expect(not any(path.startswith("/scratch1/") for path in _OPENED), f"CARC paths opened {_OPENED}")

    if fails:
        for msg in fails:
            print(f"self-check failed: {msg}", file=sys.stderr)
        return 1
    print(
        "gap-test: self-check passed"
        f"; annulus={','.join(str(item) for item in gap_window[2])}"
        f"; beyond={rho_window[2][0]}"
        f"; control_annulus={len(control_window[2])}"
        f"; control_beyond={control_rho[2][0]}"
        f"; gap_in_G_E={int(gap_member)}"
        f"; control_in_G_E={int(control_member)}"
        f"; boundary_cov={boundary_cov[0]},{boundary_cov[1]}"
        f"; boundary_in_G_E=0"
        f"; short_stream_in_G_E=1"
        f"; short_stream_annulus=0"
        f"; reach_drop={int(dropped)}"
        f"; draw_30={len(first)}"
        "; short_draw=stop"
        "; pad=0"
        "; control_blocks_rho=1"
        "; unexercised=gap not exercised"
        "; unexercised_rho=1"
        "; unexercised_pass=0"
        "; replicate_blocks_rho=1"
        "; plan=2400"
        "; halves=2"
        "; run_2401=refused"
        "; phase_c_sufficiency=0"
        f"; protein={protein_digest}"
        "; query_halo_call=16,31"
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
