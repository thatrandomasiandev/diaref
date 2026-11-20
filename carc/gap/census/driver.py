#!/usr/bin/env python3
"""Gap census. Counting only. The counts are arithmetic.

Rho is read from the Radii sentence in research/phase2/CONTEXT_SOURCE.md.
The review gate is the last line of research/phase2/REVIEW_CONTEXT.md that
starts with rho_blocking_total:. That line must be rho_blocking_total: 0.
A missing line, or a last line that is not zero, exits 2 before any fasta
is opened. Job 14380067 is not opened.

Coverage calls engineering/fast_update.py halo with before=16 and after=32.
Those two integers are the call. They are not the rho source. A record is
in G when the before sum is below that stream's rho_before or the after
sum is below that stream's rho_after. E uses rho_before_E and rho_after_E.
W1, TE, and Q use rho_before_Q and rho_after_Q.

O1 stays open. O8 stays open. The global-dependency part of O6 stays open.
Development equality is not O1. The result has no speed field.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENGINEERING = ROOT / "engineering"
if str(ENGINEERING) not in sys.path:
    sys.path.insert(0, str(ENGINEERING))

import fast_update  # noqa: E402

# Call arguments of engineering/fast_update.py halo. Not the rho source.
HALO_BEFORE = 16
HALO_AFTER = 32

SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FORBIDDEN_JOB = "14380067"
LABEL = "exploratory"

CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")

E_FASTA = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
E_MD5 = "bc9d398533e6df582b563c6c03093bd0"
E_N = 575748

W1_FASTA = Path(
    "/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"
)
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"

TE_FASTA = Path("/scratch1/jjt_373/halo-carc/inputs/s0_te_q300_20261119.faa")
TE_MD5 = "a703200e3967517b57f8f7469bb1bd8c"

Q_DIR = Path("/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120")
Q_PARTS = (
    (Q_DIR / "fasta" / "GCF_000001405.40_GRCh38.p14_protein.faa.gz", 137108),
    (Q_DIR / "fasta" / "GCF_000001635.27_GRCm39_protein.faa.gz", 97339),
    (Q_DIR / "fasta" / "GCF_000002035.6_GRCz11_protein.faa.gz", 53509),
)
Q_INDEX = Q_DIR / "indices" / "Q.json"
Q_SHA = "f49bad96c33ce3bf2cec56b22f4bbaa3458cc85a40d2cfb58bd5bb7a7cf3240d"
Q_COUNT = 100000

W1_STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"
)
W1_STOCK_SHA = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"
TE_STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/TE/stock_F1/out.m8"
)
TE_STOCK_SHA = "6dd9e70b12c33409acd8c90a8a31791cb9ff428de2436c9d02ec99086adbf48a"
STOCK_COLUMNS = 12

PINS = (
    (E_FASTA, "md5", E_MD5),
    (W1_FASTA, "md5", W1_MD5),
    (TE_FASTA, "md5", TE_MD5),
    (Q_INDEX, "sha256", Q_SHA),
    (W1_STOCK, "sha256", W1_STOCK_SHA),
    (TE_STOCK, "sha256", TE_STOCK_SHA),
)

REQUIRED_LINES = (
    "O1: open",
    "O8: open",
    "O6_global_dependency: open",
    "development_equality_is_not_O1: true",
)

_RHO_NAMES = (
    ("before_q", r"(?:rho_before_Q|\\rho_\{\\mathrm\{before\},Q\})"),
    ("after_q", r"(?:rho_after_Q|\\rho_\{\\mathrm\{after\},Q\})"),
    ("before_e", r"(?:rho_before_E|\\rho_\{\\mathrm\{before\},E\})"),
    ("after_e", r"(?:rho_after_E|\\rho_\{\\mathrm\{after\},E\})"),
)
_RHO_BLOCK_LINE = "rho_blocking_total: 0"
_SENTENCE_ABSENT = (
    "research/phase2/CONTEXT_SOURCE.md does not contain the Radii sentence "
    "naming rho_before_Q, rho_after_Q, rho_before_E, and rho_after_E"
)
_REVIEW_ABSENT = (
    "research/phase2/REVIEW_CONTEXT.md last rho_blocking_total line is not "
    "rho_blocking_total: 0"
)

_SELF_CHECK = False
_FASTA_OPENS = 0
_OPENED: list[str] = []

Record = tuple[str, str, str]


class Stop(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class RhoTable:
    before_q: int
    after_q: int
    before_e: int
    after_e: int
    sentence_sha256: str


@dataclass(frozen=True)
class StreamCount:
    n: int
    g: int
    gap_ids: frozenset[str]


@dataclass(frozen=True)
class StockCount:
    rows: int
    q_in_gap: int
    e_in_gap: int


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
    if FORBIDDEN_JOB in raw:
        raise Stop("job 14380067 is not opened")
    if _SELF_CHECK:
        return
    if os.path.exists(path) and FORBIDDEN_JOB in real(path):
        raise Stop("job 14380067 is not opened")


def refuse_invocation() -> None:
    refuse_shared(Path(__file__).resolve())
    clone = os.environ.get("HALO_GAP_CENSUS", "")
    if clone:
        refuse_shared(clone)


def _note_open(path: Path) -> None:
    _OPENED.append(str(path))


def file_digest(path: Path, algorithm: str) -> str:
    refuse_job(path)
    if _SELF_CHECK and str(path).startswith("/scratch1/"):
        raise Stop("self-check does not open a CARC path")
    _note_open(path)
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_records(path: Path) -> list[Record]:
    """Parse one FASTA with engineering/fast_update.py read_fasta_fast."""
    refuse_job(path)
    if _SELF_CHECK:
        raise Stop("self-check does not open a fasta")
    global _FASTA_OPENS
    _note_open(path)
    _FASTA_OPENS += 1
    return fast_update.read_fasta_fast(path)


def read_gate_text(path: Path) -> str:
    name = path.name.lower()
    if name.endswith((".fasta", ".faa", ".fa", ".gz", ".m8")):
        raise Stop("gate does not open a fasta")
    refuse_job(path)
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _named_radius(sentence: str, name: str) -> int | None:
    found = re.findall(name + r"(?![A-Za-z0-9_])\s*=\s*([1-9][0-9]*)", sentence)
    if len(found) != 1:
        return None
    return int(found[0])


def radii_from_text(text: str) -> RhoTable | None:
    """Four radii from the one sentence that names all four."""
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
    """True when the last rho_blocking_total line is exactly zero.

    An earlier rho_blocking_total line does not decide the gate.
    """
    lines = review_lines(text)
    return bool(lines) and lines[-1] == _RHO_BLOCK_LINE


def rho_gate(context: Path, review: Path) -> tuple[bool, str, RhoTable | None]:
    reasons: list[str] = []
    table = None
    try:
        context_text = read_gate_text(context)
        review_text = read_gate_text(review)
    except Stop as exc:
        return False, exc.reason, None
    table = radii_from_text(context_text)
    if table is None:
        reasons.append(_SENTENCE_ABSENT)
    if not review_accepts(review_text):
        reasons.append(_REVIEW_ABSENT)
    if reasons or table is None:
        return False, " ".join(reasons), None
    return True, "Radii sentence present and rho_blocking_total: 0", table


def require_rho(context: Path, review: Path) -> RhoTable:
    ok, reason, rho = rho_gate(context, review)
    if not ok or rho is None:
        raise Stop(reason)
    return rho


def after_gate(context: Path, review: Path, continue_with):
    """Run continue_with only after the review gate has accepted the sentence."""
    rho = require_rho(context, review)
    return continue_with(rho)


def thresholds(kind: str, rho: RhoTable) -> tuple[int, int]:
    if kind == "E":
        return rho.before_e, rho.after_e
    if kind in {"W1", "TE", "Q"}:
        return rho.before_q, rho.after_q
    raise Stop(f"unknown stream {kind}")


def coverage(entries: list[Record], index: int) -> tuple[int, int]:
    """Sum of len(sequence)+1 on each side of the indices halo returns.

    The call is fast_update.halo(entries, {index}, 16, 32). The seed index
    is not a side. Indices below index are the before side.
    """
    neighbors = fast_update.halo(entries, {index}, HALO_BEFORE, HALO_AFTER)
    before = 0
    after = 0
    for neighbor in neighbors:
        if neighbor == index:
            continue
        weight = len(entries[neighbor][2]) + 1
        if neighbor < index:
            before += weight
        elif neighbor > index:
            after += weight
    return before, after


def in_gap(cov_before: int, cov_after: int, rho_before: int, rho_after: int) -> bool:
    return cov_before < rho_before or cov_after < rho_after


def require_unique(entries: list[Record], label: str) -> None:
    seen: set[str] = set()
    for ident, _header, _sequence in entries:
        if ident in seen:
            raise Stop(f"duplicate record id in {label}: {ident}")
        seen.add(ident)


def gap_of(entries: list[Record], rho_before: int, rho_after: int, label: str) -> StreamCount:
    require_unique(entries, label)
    gaps: set[str] = set()
    count = 0
    total = len(entries)
    for index in range(total):
        cov_before, cov_after = coverage(entries, index)
        if in_gap(cov_before, cov_after, rho_before, rho_after):
            count += 1
            gaps.add(entries[index][0])
        if index and index % 50000 == 0:
            print(f"counting: {label} {index} of {total}", file=sys.stderr, flush=True)
    if len(gaps) != count:
        raise Stop(f"{label} gap id count {len(gaps)} != record count {count}")
    return StreamCount(n=total, g=count, gap_ids=frozenset(gaps))


def select_stream(concat: list[Record], indices: list[int]) -> list[Record]:
    """Records in index order. The index is not sorted again."""
    n = len(concat)
    stream: list[Record] = []
    for value in indices:
        if type(value) is not int:
            raise Stop("index value is not an int")
        if value < 0 or value >= n:
            raise Stop(f"index {value} outside the concatenation of {n}")
        stream.append(concat[value])
    return stream


def checked_indices(values: object) -> list[int]:
    if type(values) is not list:
        raise Stop("Q.json is not a JSON array")
    if len(values) != Q_COUNT:
        raise Stop(f"Q.json count {len(values)} != {Q_COUNT}")
    indices: list[int] = []
    for value in values:
        if type(value) is not int:
            raise Stop("Q.json value is not an int")
        indices.append(value)
    return indices


def read_query_index(path: Path, n_concat: int) -> list[int]:
    if path.name != "Q.json":
        raise Stop(f"{path.name} is not counted")
    refuse_job(path)
    if _SELF_CHECK and str(path).startswith("/scratch1/"):
        raise Stop("self-check does not open a CARC path")
    _note_open(path)
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != Q_SHA:
        raise Stop(f"Q.json sha256 {got} != {Q_SHA}")
    try:
        values = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise Stop(f"Q.json is not a UTF-8 JSON array: {exc}") from exc
    indices = checked_indices(values)
    for value in indices:
        if value < 0 or value >= n_concat:
            raise Stop(f"index {value} outside the concatenation of {n_concat}")
    return indices


def count_stock_lines(lines, gap_q: set[str], gap_e: set[str]) -> StockCount:
    rows = 0
    q_hits = 0
    e_hits = 0
    for line in lines:
        if line.endswith("\n"):
            line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
        if line == "":
            continue
        fields = line.split("\t")
        if len(fields) != STOCK_COLUMNS:
            raise Stop(f"stock row has {len(fields)} fields")
        rows += 1
        if fields[0] in gap_q:
            q_hits += 1
        if fields[1] in gap_e:
            e_hits += 1
    return StockCount(rows=rows, q_in_gap=q_hits, e_in_gap=e_hits)


def touch_counts(path: Path, gap_q: frozenset[str], gap_e: frozenset[str]) -> StockCount:
    refuse_job(path)
    if _SELF_CHECK and str(path).startswith("/scratch1/"):
        raise Stop("self-check does not open a CARC path")
    _note_open(path)
    query = set(gap_q)
    reference = set(gap_e)

    def lines():
        with path.open("rb") as handle:
            for raw in handle:
                yield raw.decode("utf-8")

    return count_stock_lines(lines(), query, reference)


def require_pins() -> None:
    for path, algorithm, expected in PINS:
        got = file_digest(path, algorithm)
        if got != expected:
            raise Stop(f"{path} {algorithm} {got} != {expected}")


def load_streams() -> dict[str, list[Record]]:
    reference = read_records(E_FASTA)
    if len(reference) != E_N:
        raise Stop(f"E n {len(reference)} != {E_N}")
    require_unique(reference, "E")
    w1 = read_records(W1_FASTA)
    require_unique(w1, "W1")
    te = read_records(TE_FASTA)
    require_unique(te, "TE")
    parts: list[list[Record]] = []
    for path, expected in Q_PARTS:
        records = read_records(path)
        if len(records) != expected:
            raise Stop(f"{path.name} n {len(records)} != {expected}")
        parts.append(records)
    concat = [record for part in parts for record in part]
    del parts
    indices = read_query_index(Q_INDEX, len(concat))
    stream = select_stream(concat, indices)
    del concat
    require_unique(stream, "Q")
    return {"E": reference, "W1": w1, "TE": te, "Q": stream}


def count_streams(streams: dict[str, list[Record]], rho: RhoTable) -> dict[str, StreamCount]:
    counted: dict[str, StreamCount] = {}
    for kind in ("E", "W1", "TE", "Q"):
        rho_before, rho_after = thresholds(kind, rho)
        print(f"counting: {kind} n={len(streams[kind])}", file=sys.stderr, flush=True)
        counted[kind] = gap_of(streams[kind], rho_before, rho_after, kind)
        streams[kind].clear()
    return counted


def _reject_result(lines: list[str]) -> None:
    for line in lines:
        if "\n" in line:
            raise Stop("result line contains a newline")
        key = line.split(":", 1)[0].strip().lower()
        if "speed" in key:
            raise Stop("result has a speed field")
    for required in REQUIRED_LINES:
        if required not in lines:
            raise Stop(f"result missing {required}")


def document(rho: RhoTable, counted: dict[str, StreamCount], stocks: dict[str, StockCount]) -> list[str]:
    return [
        f"label: {LABEL}",
        "registered: false",
        "counting_only: true",
        "arithmetic: true",
        "search_binary: false",
        "fresh_workload_searched: false",
        "fresh_workload_counted: true",
        "download: false",
        "s3: false",
        "O1: open",
        "O8: open",
        "O6_global_dependency: open",
        "development_equality_is_not_O1: true",
        "job_14380067: not_opened",
        "query_fasta_written: false",
        "Q_1e4_counted: false",
        "Q_1e3_counted: false",
        "prediction: none",
        f"rho_before_Q: {rho.before_q}",
        f"rho_after_Q: {rho.after_q}",
        f"rho_before_E: {rho.before_e}",
        f"rho_after_E: {rho.after_e}",
        f"rho_sentence_sha256: {rho.sentence_sha256}",
        "rho_source: research/phase2/CONTEXT_SOURCE.md Radii sentence",
        "rho_review: research/phase2/REVIEW_CONTEXT.md",
        "rho_blocking_total: 0",
        "halo_function: engineering/fast_update.py halo",
        f"halo_before: {HALO_BEFORE}",
        f"halo_after: {HALO_AFTER}",
        "halo_reimplemented: false",
        "id_rule: read_fasta_fast record id, the FASTA header's first whitespace-delimited token",
        "gap_rule: cov_before < rho_before or cov_after < rho_after",
        "cov_rule: sum of len(sequence)+1 over halo indices on that side of i",
        "E_thresholds: rho_before_E rho_after_E",
        "query_thresholds: rho_before_Q rho_after_Q",
        "stock_match: qseqid against that workload's G ids; sseqid against G_E ids",
        "stock_columns: 12",
        f"E_path: {E_FASTA}",
        f"E_md5: {E_MD5}",
        f"E_n: {counted['E'].n}",
        f"E_G: {counted['E'].g}",
        f"W1_path: {W1_FASTA}",
        f"W1_md5: {W1_MD5}",
        f"W1_n: {counted['W1'].n}",
        f"W1_G: {counted['W1'].g}",
        f"TE_path: {TE_FASTA}",
        f"TE_md5: {TE_MD5}",
        f"TE_n: {counted['TE'].n}",
        f"TE_G: {counted['TE'].g}",
        f"Q_index: {Q_INDEX}",
        f"Q_index_sha256: {Q_SHA}",
        f"Q_index_count: {Q_COUNT}",
        "Q_order: GRCh38 GRCm39 GRCz11",
        f"Q_n_GRCh38: {Q_PARTS[0][1]}",
        f"Q_n_GRCm39: {Q_PARTS[1][1]}",
        f"Q_n_GRCz11: {Q_PARTS[2][1]}",
        f"Q_n: {counted['Q'].n}",
        f"Q_G: {counted['Q'].g}",
        f"W1_stock_path: {W1_STOCK}",
        f"W1_stock_sha256: {W1_STOCK_SHA}",
        f"W1_stock_rows: {stocks['W1'].rows}",
        f"W1_stock_q_in_gap: {stocks['W1'].q_in_gap}",
        f"W1_stock_e_in_gap: {stocks['W1'].e_in_gap}",
        f"TE_stock_path: {TE_STOCK}",
        f"TE_stock_sha256: {TE_STOCK_SHA}",
        f"TE_stock_rows: {stocks['TE'].rows}",
        f"TE_stock_q_in_gap: {stocks['TE'].q_in_gap}",
        f"TE_stock_e_in_gap: {stocks['TE'].e_in_gap}",
    ]


def write_result(out: Path, lines: list[str]) -> Path:
    _reject_result(lines)
    destination = out / "result.txt"
    refuse_job(destination)
    refuse_shared(destination)
    if _SELF_CHECK and str(destination).startswith("/scratch1/"):
        raise Stop("self-check does not write a CARC result")
    if destination.exists():
        raise Stop("result.txt already exists")
    temporary = out / "result.txt.partial"
    text = "\n".join(lines) + "\n"
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, destination)
    return destination


def run_census(out: Path, rho: RhoTable) -> None:
    require_pins()
    streams = load_streams()
    counted = count_streams(streams, rho)
    stocks = {
        "W1": touch_counts(W1_STOCK, counted["W1"].gap_ids, counted["E"].gap_ids),
        "TE": touch_counts(TE_STOCK, counted["TE"].gap_ids, counted["E"].gap_ids),
    }
    path = write_result(out, document(rho, counted, stocks))
    print(f"result: {path}", file=sys.stderr, flush=True)


def guard_output(out: Path) -> None:
    refuse_job(out)
    refuse_shared(out)
    if not out.is_dir():
        raise Stop("output directory does not exist")


def census(out: Path) -> int:
    try:
        refuse_invocation()
        guard_output(out)

        def body(rho: RhoTable) -> None:
            run_census(out, rho)

        after_gate(context_path(), review_path(), body)
    except Stop as exc:
        print(f"exit_2: {exc.reason}", file=sys.stderr)
        return 2
    return 0


# --- self-check
def _self_check_body() -> int:
    pin = _live_pin()
    if pin != 0:
        return pin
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
        "while",
        "subprocess",
        "PREDICTION.md",
        "write_fasta",
    ):
        expect(text not in body, f"census body contains {text}")
    expect(HALO_BEFORE == 16 and HALO_AFTER == 32, "halo call arguments drifted")
    halo_source = Path(fast_update.halo.__code__.co_filename).resolve()
    expect(halo_source == (ROOT / "engineering" / "fast_update.py").resolve(), f"halo file {halo_source}")
    expect("while got < before" in inspect.getsource(fast_update.halo), "halo loop missing")
    expect("while" not in inspect.getsource(coverage), "coverage copied the halo loop")
    expect("fast_update.halo(" in inspect.getsource(coverage), "coverage does not call halo")

    entries = [
        ("endL", "endL", "A" * 15),
        ("mid", "mid", "M" * 31),
        ("endR", "endR", "C" * 31),
    ]
    original = fast_update.halo
    cov_b, cov_a = coverage(entries, 1)
    neighbors = original(entries, {1}, 16, 32)
    manual_before = sum(len(entries[j][2]) + 1 for j in neighbors if j < 1)
    manual_after = sum(len(entries[j][2]) + 1 for j in neighbors if j > 1)
    expect(neighbors == {0, 2} and 1 not in neighbors, f"halo return {neighbors}")
    expect((manual_before, manual_after) == (cov_b, cov_a) == (16, 32), f"coverage {cov_b} {cov_a}")
    outside = not in_gap(cov_b, cov_a, 16, 31)
    inside = in_gap(cov_b, cov_a, 48, 31)
    expect(outside, "coverage 16 and 32 was inside G at rho 16 and 31")
    expect(inside, "the same record was outside G at rho_before 48")
    expect(in_gap(cov_b, cov_a, 16, 33), "a below-rho after side stayed outside G")
    expect(not in_gap(16, 32, 16, 32), "coverage equal to rho was inside G")
    end_l = coverage(entries, 0)
    end_r = coverage(entries, 2)
    end_inside = in_gap(*end_l, 16, 31) and end_l[0] < 16 and in_gap(*end_r, 16, 31) and end_r[1] < 31
    expect(end_l[0] == 0 and end_r[1] == 0 and end_inside, f"end coverage {end_l} {end_r}")
    at_query = gap_of(entries, 16, 31, "synthetic")
    at_reference = gap_of(entries, 48, 31, "synthetic")
    expect(at_query.g == 2 and at_query.gap_ids == frozenset({"endL", "endR"}), f"query gaps {at_query}")
    expect(at_reference.g == 3 and "mid" in at_reference.gap_ids, f"reference gaps {at_reference}")

    seen: list[tuple[int, int, frozenset[int]]] = []

    def spy(records, keep, before, after):
        seen.append((before, after, frozenset(keep)))
        return original(records, keep, before, after)

    fast_update.halo = spy
    try:
        again = coverage(entries, 1)
    finally:
        fast_update.halo = original
    call_ok = seen == [(16, 32, frozenset({1}))]
    expect(call_ok, f"halo call {seen}")
    expect(again == (cov_b, cov_a), "spy changed the coverage")
    expect(fast_update.halo is original, "halo was not restored")
    expect(original.__code__.co_filename.endswith("fast_update.py"), "halo is a copy")

    toy = RhoTable(3, 5, 7, 11, "abc")
    expect(thresholds("E", toy) == (7, 11), "E thresholds ignored rho_E")
    expect(thresholds("W1", toy) == (3, 5), "W1 thresholds ignored rho_Q")
    expect(thresholds("TE", toy) == (3, 5), "TE thresholds ignored rho_Q")
    expect(thresholds("Q", toy) == (3, 5), "Q thresholds ignored rho_Q")
    expect(thresholds("E", toy) != (16, 32), "E thresholds became the halo call")

    named = (
        r"The counted maxima are \(\rho_{\mathrm{before},Q} = 3\), "
        r"\(\rho_{\mathrm{after},Q} = 5\), "
        r"\(\rho_{\mathrm{before},E} = 7\), and "
        r"\(\rho_{\mathrm{after},E} = 11\). "
    )
    decoy = "Halo radii are 16 before and 32 after. The reference pair exceeds them: 48 before, 36 after. "
    parsed = radii_from_text(decoy + named)
    expect(
        parsed is not None and (parsed.before_q, parsed.after_q, parsed.before_e, parsed.after_e) == (3, 5, 7, 11),
        f"nearby integers became rho {parsed}",
    )
    doubled = named + " " + named.replace("= 3", "= 4").replace("= 5", "= 6").replace("= 7", "= 8").replace("= 11", "= 9")
    expect(radii_from_text(doubled) is None, "two Radii sentences were accepted")
    expect(radii_from_text("rho_before_Q = 4, rho_after_Q = 6, and rho_before_E = 8.") is None, "three names supplied rho")
    one_then_zero = "rho_blocking_total: 1\nrho_blocking_total: 0\n"
    only_one = "rho_blocking_total: 1\n"
    zero_then_one = "rho_blocking_total: 0\nrho_blocking_total: 1\n"
    mention = "see rho_blocking_total: 0 in the note\n"
    older = "blocking_total: 0\n"
    expect(review_accepts(one_then_zero), "an earlier one closed the gate")
    expect(not review_accepts(only_one), "a lone one opened the gate")
    expect(not review_accepts(zero_then_one), "a later one was ignored")
    expect(not review_accepts(mention), "a mention was the gate")
    expect(not review_accepts(older), "an older blocking_total line opened the gate")
    expect(not review_accepts(""), "a missing line opened the gate")
    live_review = review_path().read_text(encoding="utf-8")
    live_rho_lines = review_lines(live_review)
    expect(live_rho_lines[-1] == _RHO_BLOCK_LINE, "the live last line is not zero")
    expect("rho_blocking_total: 1" in live_rho_lines[:-1], "the live earlier one is absent")
    prefix_lines = live_review.splitlines()
    last_at = max(i for i, line in enumerate(prefix_lines) if line.strip().startswith("rho_blocking_total:"))
    prefix = "\n".join(prefix_lines[:last_at]) + "\n"
    earlier_open = review_accepts(one_then_zero) and not review_accepts(prefix) and review_accepts(live_review)
    expect(earlier_open, "the earlier live line closed the gate")

    import tempfile

    called: list[int] = []

    def bad_body(_rho: RhoTable) -> None:
        called.append(1)
        read_records(E_FASTA)

    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        context = directory / "CONTEXT_SOURCE.md"
        review = directory / "REVIEW_CONTEXT.md"
        context.write_text(named, encoding="utf-8")
        review.write_text(only_one, encoding="utf-8")
        try:
            after_gate(context, review, bad_body)
            expect(False, "a nonzero last line continued")
        except Stop:
            pass
        expect(called == [], "a fasta continuation ran after a closed gate")
        review.write_text(zero_then_one, encoding="utf-8")
        try:
            after_gate(context, review, bad_body)
            expect(False, "a later one continued")
        except Stop:
            pass
        expect(called == [], "a fasta continuation ran after a later one")
        review.write_text(one_then_zero, encoding="utf-8")
        try:
            after_gate(context, review, lambda rho: called.append(rho.before_q))
        except Stop as exc:
            expect(False, exc.reason)
        expect(called == [3], f"an earlier one blocked the later zero {called}")
        try:
            read_gate_text(directory / "x.fasta")
            expect(False, "the gate read a fasta suffix")
        except Stop as exc:
            expect("fasta" in exc.reason, exc.reason)
        try:
            read_records(E_FASTA)
            expect(False, "a CARC fasta opened")
        except Stop as exc:
            expect("fasta" in exc.reason, exc.reason)
        try:
            read_records(Path(f"/tmp/job-{FORBIDDEN_JOB}.fasta"))
            expect(False, "job 14380067 opened")
        except Stop as exc:
            expect("14380067" in exc.reason, exc.reason)
        for name in ("Q_1e4.json", "Q_1e3.json"):
            secret = directory / name
            secret.write_text("[1,2,3]\n", encoding="utf-8")
            try:
                read_query_index(secret, 10)
                expect(False, f"{name} was counted")
            except Stop as exc:
                expect("not counted" in exc.reason, exc.reason)
        try:
            file_digest(Path(f"/scratch1/jjt_373/halo-carc/{FORBIDDEN_JOB}/x"), "md5")
            expect(False, "a forbidden digest opened")
        except Stop as exc:
            expect("14380067" in exc.reason, exc.reason)
        sample = directory / "sample.txt"
        sample.write_bytes(b"abc")
        expect(file_digest(sample, "md5") == hashlib.md5(b"abc").hexdigest(), "md5 drifted")
        qpath = directory / "Q.json"
        qpath.write_text("[0,1]\n", encoding="utf-8")
        try:
            read_query_index(qpath, 2)
            expect(False, "a short index was accepted")
        except Stop as exc:
            expect("sha256" in exc.reason, exc.reason)
        out = directory / "out"
        out.mkdir()
        toy_streams = {
            "E": StreamCount(1, 1, frozenset({"e"})),
            "W1": StreamCount(1, 0, frozenset()),
            "TE": StreamCount(1, 1, frozenset({"t"})),
            "Q": StreamCount(Q_COUNT, 2, frozenset({"q"})),
        }
        toy_stocks = {
            "W1": StockCount(4, 2, 1),
            "TE": StockCount(3, 0, 3),
        }
        lines = document(toy, toy_streams, toy_stocks)
        expect(all(required in lines for required in REQUIRED_LINES), "obligations missing")
        expect(not any("speed" in line.split(":", 1)[0].lower() for line in lines), "a speed field was written")
        written = write_result(out, lines)
        expect(written.read_text(encoding="utf-8") == "\n".join(lines) + "\n", "result bytes drifted")
        expect(not (out / "PREDICTION.md").exists(), "a prediction file was written")
        other = directory / "bad"
        other.mkdir()
        try:
            write_result(other, lines + ["speed: 1"])
            expect(False, "a speed field was stored")
        except Stop as exc:
            expect("speed" in exc.reason, exc.reason)
        expect(not (other / "result.txt").exists(), "a rejected result was stored")

    expect(checked_indices(list(range(Q_COUNT))) == list(range(Q_COUNT)), "index count drifted")
    try:
        checked_indices(list(range(Q_COUNT - 1)))
        expect(False, "a short index list was accepted")
    except Stop:
        pass
    try:
        checked_indices([True])
        expect(False, "a boolean index was accepted")
    except Stop:
        pass
    records = [(str(i), str(i), "A") for i in range(5)]
    picked = select_stream(records, [4, 1, 0])
    expect([item[0] for item in picked] == ["4", "1", "0"], "the index was re-sorted")
    try:
        select_stream(records, [5])
        expect(False, "an outside index was accepted")
    except Stop:
        pass
    try:
        gap_of([("a", "a", "A"), ("a", "a", "T")], 1, 1, "dup")
        expect(False, "a duplicate id entered the gap count")
    except Stop as exc:
        expect("duplicate" in exc.reason, exc.reason)
    expect(sum(part[1] for part in Q_PARTS) == 287956, "proteome n sum drifted")
    row = lambda q, s: "\t".join([q, s, *["0"] * 10])
    stock = count_stock_lines(
        [row("q1", "e9") + "\n", "\n", row("q9", "e2"), row("q1", "e2") + "\r\n", row("q9", "e9")],
        {"q1"},
        {"e2"},
    )
    expect((stock.rows, stock.q_in_gap, stock.e_in_gap) == (4, 2, 2), f"stock counts {stock}")
    try:
        count_stock_lines(["only-one-field\n"], set(), set())
        expect(False, "a short stock row was counted")
    except Stop as exc:
        expect("fields" in exc.reason, exc.reason)

    sbatch = (ROOT / "carc" / "gap" / "census" / "census.sbatch").read_text(encoding="utf-8")
    env = (ROOT / "carc" / "env.sh").read_text(encoding="utf-8")
    code_lines = [line for line in sbatch.splitlines() if line.strip() and not line.strip().startswith("#")]
    code_blob = "\n".join(code_lines).lower()
    expect("python/3.11.9" in env, "the clone env does not load python/3.11.9")
    expect("halo_modules" in sbatch and "carc/env.sh" in sbatch, "the sbatch does not use the clone env")
    expect("python3 -I" in sbatch, "python3 -I is absent")
    expect("HALO_GAP_CENSUS" in sbatch, "HALO_GAP_CENSUS is absent")
    expect("--account=biyik_1165" in sbatch, "account drifted")
    expect("--partition=main" in sbatch, "partition drifted")
    expect("--constraint=epyc-7513" in sbatch, "constraint drifted")
    expect("--cpus-per-task=2" in sbatch, "cpu request drifted")
    expect("--mem=16G" in sbatch, "memory request drifted")
    expect("--time=02:00:00" in sbatch, "time request drifted")
    expect("gap-census-${SLURM_JOB_ID}" in sbatch, "output directory drifted")
    expect(SHARED_CHECKOUT in sbatch, "the shared checkout is not refused")
    expect("does not call diamond" in sbatch, "the diamond refusal is absent")
    expect("diamond" not in code_blob, "a code line calls diamond")
    expect("curl" not in code_blob and "wget" not in code_blob, "a code line downloads")
    expect("sbatch" not in code_blob, "a code line submits a job")
    expect("--exclusive" not in code_blob, "the job requests the node")
    expect(not any("speed" in line.lower() for line in code_lines), "the sbatch has a speed field")
    expect("O1=open" in sbatch and "O8=open" in sbatch and "O6_global_dependency=open" in sbatch, "obligations missing")
    expect("development_equality_is_not_O1=true" in sbatch, "development equality missing")
    expect(_FASTA_OPENS == 0, f"fasta opens {_FASTA_OPENS}")
    expect(not any(path.startswith("/scratch1/") for path in _OPENED), f"CARC paths opened {_OPENED}")
    expect(not any(FORBIDDEN_JOB in path for path in _OPENED), f"job {FORBIDDEN_JOB} opened {_OPENED}")

    if fails:
        for msg in fails:
            print(f"self-check failed: {msg}", file=sys.stderr)
        return 1
    print(
        "gap-census: self-check passed"
        f"; mid_coverage={cov_b},{cov_a}"
        f"; outside_G_at_rho_16_31={int(outside)}"
        f"; inside_G_at_rho_before_48={int(inside)}"
        f"; left_end_before={end_l[0]}"
        f"; right_end_after={end_r[1]}"
        f"; end_inside_G={int(end_inside)}"
        "; halo=fast_update.halo"
        f"; halo_call={seen[0][0]},{seen[0][1]}"
        "; live_rho=16,31,48,36"
        "; rho_blocking_total_last=0"
        f"; earlier_rho_blocking_total_does_not_close={int(earlier_open)}"
        f"; fasta_opened={_FASTA_OPENS}"
    )
    return 0


def _live_pin() -> int:
    """Stop unless the current Radii sentence parses to the reviewed quadruple."""
    try:
        rho = require_rho(context_path(), review_path())
    except Stop as exc:
        print(f"exit_2: {exc.reason}", file=sys.stderr)
        return 2
    got = (rho.before_q, rho.after_q, rho.before_e, rho.after_e)
    if got != (16, 31, 48, 36):
        print(
            "exit_2: Radii sentence parsed to "
            f"{got[0]}, {got[1]}, {got[2]}, {got[3]}",
            file=sys.stderr,
        )
        return 2
    return 0


def self_check() -> int:
    global _SELF_CHECK, _FASTA_OPENS, _OPENED
    _SELF_CHECK = True
    _FASTA_OPENS = 0
    _OPENED = []
    try:
        try:
            refuse_invocation()
        except Stop as exc:
            print(f"exit_2: {exc.reason}", file=sys.stderr)
            return 2
        return _self_check_body()
    finally:
        _SELF_CHECK = False


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        try:
            return self_check()
        except Stop as exc:
            print(f"self-check failed: {exc.reason}", file=sys.stderr)
            return 1
    if len(argv) != 1:
        print(
            "usage: python3 -I carc/gap/census/driver.py --self-check | OUT",
            file=sys.stderr,
        )
        return 2
    return census(Path(argv[0]))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
