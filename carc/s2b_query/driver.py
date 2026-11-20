#!/usr/bin/env python3
"""S2b query axis. Only the query axis changes: E0 = E1 = Swiss-Prot 2026_03.

Q0 is W1. Q1 is W1 with one edit next to the flipping query
WP_000135625.1 (pair line against sp|A4WNY6|ATP6_CERS5).

Verification (--verify) builds the edited Q1 files and checks, with at most
12 blastp, which edits change the ATP6 pair line. It does not run the main cells.

Reverse verification (--verify-reverse) swaps direction after a forward
UNCONSTRUCTIBLE: each former Q1^tgt is Q0 and stock W1 is Q1. A modified
query is in both Delta Q- and Delta Q+. Keep modify when a line appears for
the modified query (modified-query rule). Keep delete/insert when a line
appears for q notin Delta Q+ cup Delta Q^mod (neighbor clause). Budget
remains 12. Untargeted is not built in either verification job.

The main cells (--verified RESULT) run only on edits that survived with
outcome EDITS_REMAIN.

Development equality is not O1. O1, O8 and the global-dependency part of O6
stay open. Phase (c) of job 14387477 is not a sufficiency result. This file
records no timings.

Usage:
  python3 -I carc/s2b_query/driver.py --self-check
  python3 -I carc/s2b_query/driver.py OUT DIAMOND --verify
  python3 -I carc/s2b_query/driver.py OUT DIAMOND --verify-reverse
  python3 -I carc/s2b_query/driver.py OUT DIAMOND --verified OUT/result.json
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

sys.dont_write_bytecode = True

Record = tuple[str, str, str]

LABEL = "S2B_QUERY"
ROOT = Path(__file__).resolve().parents[2]
DBSIZE = 209017843
SEARCH_BUDGET = 12
QUERY_ID = "WP_000135625.1"
SUBJECT_ID = "sp|A4WNY6|ATP6_CERS5"
PAIR_NAME = "ATP6_CERS5"
BOUNDARY_RESULT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json"
)
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")
PREDICTION_RELATIVE = Path("carc/s2b_query/PREDICTION.md")
RHO_GATE = "rho_blocking_total: 0"
SEED_INDEX = 252
SEED_SPAN = 12
NEIGHBOR_GAP = 7
QUERY_LENGTH = SEED_INDEX + SEED_SPAN + NEIGHBOR_GAP
NEIGHBOR_INDEX = QUERY_LENGTH + 1
PUBLIC_KEYS = (
    "stage", "pair_id", "name", "workload", "q", "e", "i", "draw",
    "q_layout", "e_layout", "first_q", "last_q", "first_e", "last_e",
    "ell", "axis", "letter_offset_shift",
)
INSERT_ID = "S2BQ_INSERT"
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
UNTARGETED_SEED = 20261127
UNTARGETED_COUNTS = {"delete": 10, "insert": 10, "modify": 10}
PREDICTION_LINES = (
    "Targeted surviving edit: d_full = 0.",
    "Targeted surviving modify without the modified-query rule: d >= 3.",
    "Targeted surviving delete without N_Q1(Delta Q): d >= 1.",
    "Untargeted file (unbuilt): d_full = 0 only.",
)
OPEN_ITEMS = ("O1", "O8", "O6 global-dependency part")
CONTENT_ORDER = ("match", "mismatch")
EDITS = (
    ("insert", "match"),
    ("insert", "mismatch"),
    ("modify", "match"),
    ("modify", "mismatch"),
    ("delete", "none"),
)

# BLOSUM62 in the order of ALPHABET.
BLOSUM62 = {
    "A": (4, -1, -2, -2, 0, -1, -1, 0, -2, -1, -1, -1, -1, -2, -1, 1, 0, -3, -2, 0),
    "R": (-1, 5, 0, -2, -3, 1, 0, -2, 0, -3, -2, 2, -1, -3, -2, -1, -1, -3, -2, -3),
    "N": (-2, 0, 6, 1, -3, 0, 0, 0, 1, -3, -3, 0, -2, -3, -2, 1, 0, -4, -2, -3),
    "D": (-2, -2, 1, 6, -3, 0, 2, -1, -1, -3, -4, -1, -3, -3, -1, 0, -1, -4, -3, -3),
    "C": (0, -3, -3, -3, 9, -3, -4, -3, -3, -1, -1, -3, -1, -2, -3, -1, -1, -2, -2, -1),
    "Q": (-1, 1, 0, 0, -3, 5, 2, -2, 0, -3, -2, 1, 0, -3, -1, 0, -1, -2, -1, -2),
    "E": (-1, 0, 0, 2, -4, 2, 5, -2, 0, -3, -3, 1, -2, -3, -1, 0, -1, -3, -2, -2),
    "G": (0, -2, 0, -1, -3, -2, -2, 6, -2, -4, -4, -2, -3, -3, -2, 0, -2, -2, -3, -3),
    "H": (-2, 0, 1, -1, -3, 0, 0, -2, 8, -3, -3, -1, -2, -1, -2, -1, -2, -2, 2, -3),
    "I": (-1, -3, -3, -3, -1, -3, -3, -4, -3, 4, 2, -3, 1, 0, -3, -2, -1, -3, -1, 3),
    "L": (-1, -2, -3, -4, -1, -2, -3, -4, -3, 2, 4, -2, 2, 0, -3, -2, -1, -2, -1, 1),
    "K": (-1, 2, 0, -1, -3, 1, 1, -2, -1, -3, -2, 5, -1, -3, -1, 0, -1, -3, -2, -2),
    "M": (-1, -1, -2, -3, -1, 0, -2, -3, -2, 1, 2, -1, 5, 0, -2, -1, -1, -1, -1, 1),
    "F": (-2, -3, -3, -3, -2, -3, -3, -3, -1, 0, 0, -3, 0, 6, -4, -2, -2, 1, 3, -1),
    "P": (-1, -2, -2, -1, -3, -1, -1, -2, -2, -3, -3, -1, -2, -4, 7, -1, -1, -4, -3, -2),
    "S": (1, -1, 1, 0, -1, 0, 0, 0, -1, -2, -2, 0, -1, -2, -1, 4, 1, -3, -2, -2),
    "T": (0, -1, 0, -1, -1, -1, -1, -2, -2, -1, -1, -1, -1, -2, -1, 1, 5, -2, -2, 0),
    "W": (-3, -3, -4, -4, -2, -2, -3, -2, -2, -3, -2, -3, -1, 1, -4, -3, -2, 11, 2, -3),
    "Y": (-2, -2, -2, -3, -2, -1, -2, -3, 2, -1, -1, -2, -1, 3, -3, -2, -2, 2, 7, -1),
    "V": (0, -3, -3, -3, -1, -2, -2, -3, -3, 3, 1, -2, 1, -1, -2, -2, 0, -3, -1, 4),
}


class Invalid(Exception):
    """An input or a registration is not what the protocol names."""


class Execution(Exception):
    """A run step failed."""


class Stop(Exception):
    """A registered stop condition fired."""


# ------------------------------------------------------------------ s2b helpers
def load_s2b():
    """Import carc/s2b/driver.py as s2b. It reads no fasta at import."""
    path = ROOT / "carc" / "s2b" / "driver.py"
    spec = importlib.util.spec_from_file_location("s2b", path)
    if spec is None or spec.loader is None:
        raise Invalid(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["s2b"] = module
    spec.loader.exec_module(module)
    return module


s2b = load_s2b()
fast_update = s2b.fast_update
compare = s2b.compare
contract = s2b.contract


# ------------------------------------------------------------------ rho
@dataclass(frozen=True)
class Radii:
    before_q: int
    after_q: int
    before_e: int
    after_e: int
    sentence_sha256: str


_RHO_RE = re.compile(r"\\rho_\{\\mathrm\{(before|after)\},(Q|E)\}\s*=\s*(\d+)")


def parse_radii(text: str) -> Radii:
    """Rho from the one Radii sentence. Query calls use (before_q, after_q)."""
    paragraphs = [line for line in text.splitlines() if line.startswith("**Radii.**")]
    if len(paragraphs) != 1:
        raise Invalid(f"expected one Radii paragraph, found {len(paragraphs)}")
    sentences = re.split(r"(?<=\.)\s+(?=[A-Z])", paragraphs[0])
    counted = [s for s in sentences if "counted maxima" in s]
    if len(counted) != 1:
        raise Invalid(f"expected one counted-maxima sentence, found {len(counted)}")
    sentence = counted[0]
    found = _RHO_RE.findall(sentence)
    values = {(side, axis): int(number) for side, axis, number in found}
    if len(found) != 4 or len(values) != 4:
        raise Invalid("the Radii sentence does not give four distinct rho values")
    return Radii(
        before_q=values[("before", "Q")],
        after_q=values[("after", "Q")],
        before_e=values[("before", "E")],
        after_e=values[("after", "E")],
        sentence_sha256=hashlib.sha256(sentence.encode("utf-8")).hexdigest(),
    )


def require_rho_gate(text: str) -> None:
    lines = [ln for ln in text.splitlines() if ln.startswith("rho_blocking_total:")]
    if not lines or lines[-1] != RHO_GATE:
        found = lines[-1] if lines else "no such line"
        raise Invalid(f"last rho_blocking_total line is {found!r}, not {RHO_GATE!r}")


def load_radii(root: Path) -> Radii:
    require_rho_gate((root / REVIEW_RELATIVE).read_text(encoding="utf-8"))
    return parse_radii((root / CONTEXT_RELATIVE).read_text(encoding="utf-8"))


# ------------------------------------------------------------------ edits
def min_blosum_letter(subject_letter: str) -> str:
    """BLOSUM62 minimizer against the subject letter. Ties by ALPHABET order."""
    if subject_letter not in BLOSUM62:
        raise Stop(f"subject letter {subject_letter!r} is not in {ALPHABET}")
    row = BLOSUM62[subject_letter]
    best = min(row)
    return ALPHABET[row.index(best)]


def diagonal_body(
    successor: str, q_length: int, delta: int, subject: str, content: str
) -> str:
    """The successor's body with the diagonal written at every read position.

    Read position p is the stream offset with q at 0..q_length-1, the
    separator at q_length, and the successor's residue k at q_length + 1 + k.
    Its partner is subject index i(p) = p + delta. match(p) is that subject
    letter; mismatch(p) is its BLOSUM62 minimizer. A position with no partner
    (i(p) outside the subject, or a subject letter outside the twenty
    standard letters) keeps its original letter.
    """
    if content not in CONTENT_ORDER:
        raise Invalid(f"content {content!r}")
    letters = list(successor)
    for k in range(len(letters)):
        index = q_length + 1 + k + delta
        if 0 <= index < len(subject) and subject[index] in BLOSUM62:
            letters[k] = (
                subject[index] if content == "match" else min_blosum_letter(subject[index])
            )
    return "".join(letters)


def apply_edit(
    q0: list[Record], i: int, kind: str, content: str, subject: str, delta: int
) -> list[Record]:
    """Q1 from Q0. i is the index of q. Unmodified records keep their bytes."""
    if not 0 <= i < len(q0) - 1:
        raise Stop("q has no successor")
    successor = q0[i + 1]
    out = list(q0)
    if kind == "delete":
        del out[i + 1]
        return out
    body = diagonal_body(successor[2], len(q0[i][2]), delta, subject, content)
    if kind == "modify":
        out[i + 1] = (successor[0], successor[1], body)
    elif kind == "insert":
        if any(record[0] == INSERT_ID for record in q0):
            raise Invalid(f"{INSERT_ID} already names a query")
        out.insert(i + 1, (INSERT_ID, INSERT_ID, body))
    else:
        raise Invalid(f"edit kind {kind!r}")
    return out


def serialize(records: list[Record]) -> str:
    return "".join(f">{header}\n{sequence}\n" for _id, header, sequence in records)


def put_text(path: Path, text: str) -> None:
    """Write text with LF endings on every Python version."""
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ delta Q and neighborhood
def delta_q(q0: list[Record], q1: list[Record]) -> tuple[set[str], set[str]]:
    """(Delta Q-, Delta Q+) as identifiers. A modified query is in both."""
    old = {r[0]: (r[1], r[2]) for r in q0}
    new = {r[0]: (r[1], r[2]) for r in q1}
    minus = {k for k, v in old.items() if new.get(k) != v}
    plus = {k for k, v in new.items() if old.get(k) != v}
    return minus, plus


def deletion_sites(
    q0: list[Record], q1: list[Record], minus: set[str], plus: set[str]
) -> set[int]:
    """Q1 index of the nearest retained neighbor of each pure deletion.

    Retained means the identifier and bytes are unchanged. The successor is
    taken first; the predecessor only when no retained successor exists.
    """
    index_new = {r[0]: j for j, r in enumerate(q1)}
    retained = [
        k for k, r in enumerate(q0) if r[0] in index_new and r[0] not in minus
    ]
    sites: set[int] = set()
    for k, record in enumerate(q0):
        if record[0] not in minus or record[0] in plus:
            continue
        after = [m for m in retained if m > k]
        before = [m for m in retained if m < k]
        pick = after[0] if after else (before[-1] if before else None)
        if pick is not None:
            sites.add(index_new[q0[pick][0]])
    return sites


def query_neighborhood(
    q0: list[Record], q1: list[Record], radii: Radii
) -> tuple[set[int], set[int], set[int]]:
    """(plus indices, deletion sites, N_Q1) in the Q1 stream.

    N_Q1 is the unchanged queries fast_update.halo returns around any changed
    index, plus the retained neighbor of each deletion.
    """
    minus, plus = delta_q(q0, q1)
    plus_idx = {j for j, r in enumerate(q1) if r[0] in plus}
    sites = deletion_sites(q0, q1, minus, plus)
    keep = plus_idx | sites
    halo = fast_update.halo(q1, keep, radii.before_q, radii.after_q)
    return plus_idx, sites, (halo | sites) - plus_idx


def reference_halo(
    entries: list[Record], keep: set[int], radii: Radii
) -> set[int]:
    """Reference calls use (before_e, after_e)."""
    return fast_update.halo(entries, keep, radii.before_e, radii.after_e) | keep


def build_u_q(
    q1: list[Record],
    plus_idx: set[int],
    nbhd: set[int],
    out0_targets: dict[str, set[str]],
    discovery_targets: dict[str, set[str]],
    *,
    reuse_out0: set[int] | None = None,
) -> dict[str, set[str]]:
    """Out(Q0, E) outside Delta Q+ and N_Q1; a discovery search inside.

    reuse_out0 forces those Q1 indices to keep Out(Q0, E) even if they sit in
    Delta Q+ (the without_mod control for modified queries).
    """
    forced = reuse_out0 or set()
    built: dict[str, set[str]] = {}
    for j, record in enumerate(q1):
        if j in forced:
            source = out0_targets
        elif j in plus_idx or j in nbhd:
            source = discovery_targets
        else:
            source = out0_targets
        built[record[0]] = set(source.get(record[0], set()))
    return built


# ------------------------------------------------------------------ boundary file
def boundary_rows(payload: dict, name: str = PAIR_NAME) -> list[dict]:
    """The pair's public cells from the boundary result, identified by name.

    The cells carry the keys ``cell_public`` writes in carc/boundary/driver.py.
    They carry no neighbor sequence and none is read. A row lacking a public
    key refuses the file before any DIAMOND call.
    """
    rows = payload.get("factorial")
    if not isinstance(rows, list) or not rows:
        raise Invalid("the boundary result has no factorial cells")
    for row in rows:
        missing = [key for key in PUBLIC_KEYS if key not in row]
        if missing:
            raise Invalid(f"a boundary cell lacks public keys: {missing}")
    mine = [row for row in rows if row["name"] == name]
    if not mine:
        raise Invalid(f"the boundary result has no {name} cell")
    for row in mine:
        if row["q"] != QUERY_ID or row["e"] != SUBJECT_ID:
            raise Invalid(f"a {name} cell names {row['q']} / {row['e']}")
    return mine


def require_seed_geometry(q_length: int) -> None:
    """carc/attrib/STAGES.md: the seed starts at query index 252 and spans 12
    letters, and the 7 counts the letters after that span. The query length is
    252 + 12 + 7 = 271 and the neighbor's first residue is index 272, which is
    stream offset q_length + 1, one past the record. Any other length refuses.
    """
    if q_length != QUERY_LENGTH:
        raise Invalid(
            f"query length is {q_length}, not {QUERY_LENGTH} "
            f"(seed {SEED_INDEX} + span {SEED_SPAN} + {NEIGHBOR_GAP})"
        )
    if q_length + 1 != NEIGHBOR_INDEX:
        raise Invalid(f"neighbor index {q_length + 1} is not {NEIGHBOR_INDEX}")


# ------------------------------------------------------------------ DIAMOND
def create_tmpdir(path: Path) -> None:
    """Job 14384614 passed --tmpdir of a directory that did not exist."""
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise Execution(f"tmpdir was not created: {path}")


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> str:
    if argv.count("--tmpdir") != 1:
        raise Execution("DIAMOND argv does not carry one --tmpdir")
    create_tmpdir(Path(argv[argv.index("--tmpdir") + 1]))
    log_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(binary), *argv],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    log_path.write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr[-2000:].decode("utf-8", "replace")
        raise Execution(f"{argv[0]} exited {proc.returncode}: {tail}")
    return proc.stderr.decode("utf-8", "replace")


class Engine:
    """makedb and blastp. Every call creates its tmpdir first. Counts blastp."""

    def __init__(self, binary: Path, work: Path, budget: int | None = None):
        self.binary = binary
        self.work = work
        self.budget = budget
        self.blastp_count = 0

    def makedb(self, fasta: Path, db: Path, tag: str) -> None:
        run_diamond(
            self.binary,
            [
                "makedb", "--in", str(fasta), "--db", str(db),
                "--threads", "8", "--tmpdir", str(self.work / "tmp" / f"mk-{tag}"),
            ],
            self.work / "logs" / f"makedb-{tag}.log",
        )
        if not Path(str(db) + ".dmnd").is_file():
            raise Execution(f"makedb did not write {db}.dmnd")

    def blastp(
        self, db: Path, query: Path, out: Path, *, dbsize: int | None,
        db_letters: int, query_letters: int, tag: str,
    ) -> bytes:
        if self.budget is not None and self.blastp_count >= self.budget:
            raise Stop(f"{tag}: refusing blastp number {self.blastp_count + 1}")
        self.blastp_count += 1
        contract.check_preconditions(db_letters, query_letters, tag)
        if db_letters >= s2b.FENCE:
            raise Execution(f"{tag}: db_letters {db_letters} is not below {s2b.FENCE}")
        argv = s2b.blast_argv(
            db, query, out, self.work / "tmp" / f"bp-{tag}", dbsize=dbsize
        )
        if dbsize is None and "--dbsize" in argv:
            raise Execution(f"{tag}: stock argv carries --dbsize")
        if dbsize is not None and argv[argv.index("--dbsize") + 1] != str(dbsize):
            raise Execution(f"{tag}: --dbsize drifted")
        log = run_diamond(self.binary, argv, self.work / "logs" / f"blastp-{tag}.log")
        contract.check_log(log, tag)
        return out.read_bytes()


# ------------------------------------------------------------------ pair lines
def pair_lines(body: bytes, query_id: str, subject_id: str) -> tuple[str, ...]:
    """The twelve-field lines whose qseqid is q and whose sseqid is e."""
    found = []
    for line in compare.lines_of(body):
        if compare.pair_of(line) != (query_id, subject_id):
            continue
        if len(line.split("\t")) != 12:
            raise Stop(f"a pair line does not have twelve fields: {line!r}")
        found.append(line)
    return tuple(found)


def hsp_of(line: str) -> tuple[int, int, int, int]:
    """(qstart, qend, sstart, send), 1-based, from outfmt 6 columns 6 to 9."""
    columns = line.split("\t")
    return int(columns[6]), int(columns[7]), int(columns[8]), int(columns[9])


def carrying_hsp(lines: tuple[str, ...]) -> tuple[int, int, int, int] | None:
    """The one stock HSP whose query interval holds the carrying seed."""
    holding = [
        hsp for hsp in map(hsp_of, lines) if hsp[0] <= SEED_INDEX + 1 <= hsp[1]
    ]
    if len(holding) > 1:
        raise Stop(f"{len(holding)} stock HSPs hold seed {SEED_INDEX}")
    return holding[0] if holding else None


# ------------------------------------------------------------------ verification
@dataclass
class VerifyInputs:
    q0: list[Record]
    subjects: dict[str, str]
    radii: Radii
    work: Path


def replicated(
    run: Callable[[Path, str], bytes], query_path: Path, tag: str, work: Path
) -> bytes:
    """Two replicates of one search over the same bytes. A difference stops."""
    before = query_path.read_bytes()
    first = run(work / f"{tag}.r0.m8", f"{tag}-r0")
    second = run(work / f"{tag}.r1.m8", f"{tag}-r1")
    if query_path.read_bytes() != before:
        raise Stop(f"{tag}: query bytes changed between replicates")
    if first != second:
        raise Stop(f"{tag}: replicate outputs differ")
    return first


def verify(inputs: VerifyInputs, engine, db: Path, db_letters: int) -> dict:
    """Full W1 against full E, then each full edited Q1 against full E.

    The W1 search runs once (two replicates) and is reused by every edit.
    An edit is kept when its pair line differs from the W1 pair line.
    """
    q0, work = inputs.q0, inputs.work
    ids = [r[0] for r in q0]
    if ids.count(QUERY_ID) != 1:
        raise Invalid(f"{QUERY_ID} is not exactly once in Q0")
    i = ids.index(QUERY_ID)
    if SUBJECT_ID not in inputs.subjects:
        raise Invalid(f"{SUBJECT_ID} is not in E")
    subject = inputs.subjects[SUBJECT_ID]
    require_seed_geometry(len(q0[i][2]))

    def search(path: Path, records: list[Record], tag: str) -> bytes:
        letters = sum(len(r[2]) for r in records)
        return replicated(
            lambda out, t: engine.blastp(
                db, path, out, dbsize=DBSIZE, db_letters=db_letters,
                query_letters=letters, tag=f"{tag}-{t.rsplit('-', 1)[1]}",
            ),
            path, tag, work,
        )

    w1_path = work / "q0.faa"
    put_text(w1_path, serialize(q0))
    w1_lines = pair_lines(search(w1_path, q0, "w1"), QUERY_ID, SUBJECT_ID)
    result: dict = {"w1_pair_lines": list(w1_lines), "edits": [], "survivors": []}
    hsp = carrying_hsp(w1_lines)
    if hsp is None:
        result["outcome"] = "UNCONSTRUCTIBLE"
        result["reason"] = f"no stock HSP of the pair holds seed {SEED_INDEX}, so there is no diagonal"
        return result
    q_start, q_end, s_start, s_end = hsp
    delta = s_end - q_end
    result["hsp"] = {
        "qstart": q_start, "qend": q_end, "sstart": s_start, "send": s_end,
        "delta": delta, "delta_at_start": s_start - q_start,
    }

    for kind, content in EDITS:
        q1 = apply_edit(q0, i, kind, content, subject, delta)
        q1_text = serialize(q1)
        full = work / f"q1_{kind}_{content}.faa"
        put_text(full, q1_text)
        lines = pair_lines(search(full, q1, f"{kind}-{content}"), QUERY_ID, SUBJECT_ID)
        changed = lines != w1_lines
        row = {
            "kind": kind, "content": content,
            "q1_file": full.name, "q1_sha256": sha256_text(q1_text),
            "n_queries": len(q1), "pair_lines": list(lines), "changed": changed,
        }
        if kind != "delete":
            edited = next(r for r in q1 if r[0] == (INSERT_ID if kind == "insert" else q0[i + 1][0]))
            row["letters_changed"] = sum(a != b for a, b in zip(edited[2], q0[i + 1][2]))
        result["edits"].append(row)
        if changed:
            result["survivors"].append(f"{kind}:{content}")
    result["outcome"] = "EDITS_REMAIN" if result["survivors"] else "UNCONSTRUCTIBLE"
    if not result["survivors"]:
        result["reason"] = "no edit changed the pair line"
    return result


def kept_edits(result: dict) -> list[dict]:
    """First surviving content per kind, in CONTENT_ORDER."""
    rows = {(r["kind"], r["content"]): r for r in result["edits"] if r["changed"]}
    kept = []
    for kind in ("insert", "modify", "delete"):
        for content in (("none",) if kind == "delete" else CONTENT_ORDER):
            if (kind, content) in rows:
                kept.append(rows[(kind, content)])
                break
    return kept


def appearing_pairs(baseline: bytes, later: bytes, allowed_queries: set[str]) -> list[str]:
    """Lines present in later and absent from baseline whose query is allowed."""
    from carc.shard import compare as shard_compare
    base_lines = set(shard_compare.lines_of(baseline))
    later_lines = set(shard_compare.lines_of(later))
    found: list[str] = []
    for line in sorted(later_lines - base_lines):
        query, _subject = shard_compare.pair_of(line)
        if query in allowed_queries:
            found.append(line)
    return found


def modified_ids(q0: list[Record], q1: list[Record]) -> set[str]:
    """Identifiers in both Delta Q- and Delta Q+ (sequence changed, id kept)."""
    minus, plus = delta_q(q0, q1)
    return minus & plus


def verify_reverse(inputs: VerifyInputs, engine, db: Path, db_letters: int) -> dict:
    """Swap direction: each former Q1^tgt is Q0; stock W1 is Q1.

    modify: keep on appearing lines for the modified query (modified-query rule).
    delete/insert: keep on appearing lines for q notin DeltaQ+ cup DeltaQ^mod.
    Budget ≤ 12.
    """
    w1, work = inputs.q0, inputs.work
    ids = [r[0] for r in w1]
    if ids.count(QUERY_ID) != 1:
        raise Invalid(f"{QUERY_ID} is not exactly once in Q0")
    i = ids.index(QUERY_ID)
    if SUBJECT_ID not in inputs.subjects:
        raise Invalid(f"{SUBJECT_ID} is not in E")
    subject = inputs.subjects[SUBJECT_ID]
    require_seed_geometry(len(w1[i][2]))

    def search(path: Path, records: list[Record], tag: str) -> bytes:
        letters = sum(len(r[2]) for r in records)
        return replicated(
            lambda out, t: engine.blastp(
                db, path, out, dbsize=DBSIZE, db_letters=db_letters,
                query_letters=letters, tag=f"{tag}-{t.rsplit('-', 1)[1]}",
            ),
            path, tag, work,
        )

    # Need a diagonal for building the same edit files as forward verification.
    w1_path = work / "q0.faa"
    put_text(w1_path, serialize(w1))
    w1_body = search(w1_path, w1, "w1")
    w1_lines = pair_lines(w1_body, QUERY_ID, SUBJECT_ID)
    result: dict = {
        "direction": "reverse",
        "w1_pair_lines": list(w1_lines),
        "edits": [],
        "survivors": [],
        "appearing_rule": (
            "modify: q in DeltaQ^mod; "
            "delete/insert: q notin DeltaQ+ cup DeltaQ^mod; "
            "line in Out(W1,E)\\Out(edited,E)"
        ),
    }
    hsp = carrying_hsp(w1_lines)
    if hsp is None:
        result["outcome"] = "UNCONSTRUCTIBLE"
        result["reason"] = f"no stock HSP of the pair holds seed {SEED_INDEX}, so there is no diagonal"
        return result
    q_start, q_end, s_start, s_end = hsp
    delta = s_end - q_end
    result["hsp"] = {
        "qstart": q_start, "qend": q_end, "sstart": s_start, "send": s_end,
        "delta": delta, "delta_at_start": s_start - q_start,
    }

    for kind, content in EDITS:
        edited = apply_edit(w1, i, kind, content, subject, delta)
        # Reverse: Q0 = edited, Q1 = W1.
        q0_rev, q1_rev = edited, w1
        minus, plus = delta_q(q0_rev, q1_rev)
        mod = minus & plus
        q1_text = serialize(edited)
        full = work / f"q1_{kind}_{content}.faa"
        put_text(full, q1_text)
        edit_body = search(full, edited, f"{kind}-{content}")
        if kind == "modify":
            allowed = mod
            clause = "modified_query"
        else:
            allowed = {r[0] for r in q1_rev} - plus - mod
            clause = "neighbor_N_Q1"
        appearing = appearing_pairs(edit_body, w1_body, allowed)
        changed = bool(appearing)
        row = {
            "kind": kind, "content": content,
            "q1_file": full.name, "q1_sha256": sha256_text(q1_text),
            "n_queries": len(edited), "changed": changed,
            "clause": clause,
            "n_delta_plus": len(plus),
            "n_delta_mod": len(mod),
            "appearing_n": len(appearing),
            "appearing_sample": appearing[:5],
            "pair_lines": list(pair_lines(edit_body, QUERY_ID, SUBJECT_ID)),
        }
        result["edits"].append(row)
        if changed:
            result["survivors"].append(f"{kind}:{content}")
    result["outcome"] = "EDITS_REMAIN" if result["survivors"] else "UNCONSTRUCTIBLE"
    if not result["survivors"]:
        result["reason"] = "no reverse edit exercised its registered clause"
    return result


# ------------------------------------------------------------------ main cells
def targets_by_query(body: bytes) -> dict[str, set[str]]:
    return s2b.targets_of(body, None)


def run_cell(
    *, engine, db: Path, work: Path, q1: list[Record], q1_path: Path,
    stock1: bytes, out0: dict[str, set[str]], plus_idx: set[int],
    nbhd: set[int], radii: Radii, subjects: list[Record], l_total: int,
    with_neighborhood: bool, blind_modified: bool = False,
    mod_idx: set[int] | None = None,
) -> dict:
    """One cell.

    without_N: N_Q1 queries keep Out(Q0, E).
    without_mod: modified queries keep Out(Q0, E) (reuse old U_q).
    """
    nbhd_used = nbhd if with_neighborhood else set()
    reuse = (mod_idx or set()) if blind_modified else set()
    discover = sorted((plus_idx | nbhd_used) - reuse)
    discovery: dict[str, set[str]] = {}
    if discover:
        dq = work / "disc_q.faa"
        put_text(dq, serialize([q1[j] for j in discover]))
        body = engine.blastp(
            db, dq, work / "disc.m8", dbsize=l_total, db_letters=l_total,
            query_letters=sum(len(q1[j][2]) for j in discover), tag="disc",
        )
        discovery = targets_by_query(body)
    u_q = build_u_q(q1, plus_idx, nbhd_used, out0, discovery, reuse_out0=reuse)
    groups = s2b.group_ranges(len(q1), s2b.G)
    subject_index = {r[0]: j for j, r in enumerate(subjects)}
    bodies = []
    for g, (start, end) in enumerate(groups):
        u_g = set().union(*(u_q[q1[j][0]] for j in range(start, end)))
        keep = {subject_index[s] for s in u_g}
        indices = sorted(reference_halo(subjects, keep, radii))
        gdir = work / f"g{g}"
        rfa, qfa, rdb = gdir / "r.faa", gdir / "q.faa", gdir / "r"
        s2b.write_fasta(subjects, indices, rfa)
        s2b.write_fasta(q1, list(range(start, end)), qfa)
        engine.makedb(rfa, rdb, f"g{g}")
        bodies.append(engine.blastp(
            rdb, qfa, gdir / "replay.m8", dbsize=l_total,
            db_letters=s2b.letter_total(subjects, indices),
            query_letters=s2b.letter_total(q1, list(range(start, end))), tag=f"g{g}",
        ))
    publication, tau = s2b.candidate_bytes(bodies, groups, q1, u_q)
    delta = compare.multiset_delta(stock1, publication)
    return {
        "with_neighborhood": with_neighborhood,
        "blind_modified": blind_modified,
        "discovery_queries": len(discover),
        "n_groups": len(groups),
        "d": delta["d"],
        "tau": tau,
        "publication_equals_stock": publication == stock1,
    }


def main_cells(
    out: Path, engine: Engine, verified: dict, inputs: VerifyInputs,
    subjects: list[Record], l_total: int,
) -> dict:
    """Run full and without-N cells for each kept edit.

    Forward: Q0 = W1, Q1 = edited. Reverse (direction=reverse): Q0 = edited,
    Q1 = W1, so the appearing lines from verification are the ones the rule must
    reproduce.
    """
    w1 = inputs.q0
    reverse = verified.get("direction") == "reverse"
    db = out / "db" / "e"
    (out / "db").mkdir(parents=True, exist_ok=True)
    efa = out / "db" / "e.faa"
    s2b.write_fasta(subjects, list(range(len(subjects))), efa)
    engine.makedb(efa, db, "e")
    i = [r[0] for r in w1].index(QUERY_ID)
    cells = []
    for row in kept_edits(verified):
        edited = apply_edit(
            w1, i, row["kind"], row["content"],
            inputs.subjects[SUBJECT_ID], verified["hsp"]["delta"],
        )
        text = serialize(edited)
        if sha256_text(text) != row["q1_sha256"]:
            raise Stop(f"{row['kind']}:{row['content']} Q1 does not match verification")
        if reverse:
            q0, q1 = edited, w1
        else:
            q0, q1 = w1, edited
        work = out / f"cell_{row['kind']}_{row['content']}"
        work.mkdir(parents=True, exist_ok=True)
        q0_path = work / "q0.faa"
        q1_path = work / "q1.faa"
        put_text(q0_path, serialize(q0))
        put_text(q1_path, serialize(q1))
        engine.work = work
        out0 = targets_by_query(engine.blastp(
            db, q0_path, work / "out_q0.m8", dbsize=None, db_letters=l_total,
            query_letters=s2b.letter_total(q0), tag="stock-q0",
        ))
        stock1 = engine.blastp(
            db, q1_path, work / "stock_q1.m8", dbsize=None, db_letters=l_total,
            query_letters=s2b.letter_total(q1), tag="stock-q1",
        )
        plus_idx, sites, nbhd = query_neighborhood(q0, q1, inputs.radii)
        mod = modified_ids(q0, q1)
        mod_idx = {j for j, r in enumerate(q1) if r[0] in mod}
        # Matching control: modify → without_mod; delete/insert → without_N.
        if row["kind"] == "modify":
            plans = (
                (True, False, "full"),
                (True, True, "without_mod"),
            )
        else:
            plans = (
                (True, False, "full"),
                (False, False, "without_N"),
            )
        for with_nbhd, blind_mod, name in plans:
            cdir = work / name
            cdir.mkdir(parents=True, exist_ok=True)
            engine.work = cdir
            cell = run_cell(
                engine=engine, db=db, work=cdir, q1=q1, q1_path=q1_path,
                stock1=stock1, out0=out0, plus_idx=plus_idx, nbhd=nbhd,
                radii=inputs.radii, subjects=subjects, l_total=l_total,
                with_neighborhood=with_nbhd, blind_modified=blind_mod,
                mod_idx=mod_idx,
            )
            cell.update(
                kind=row["kind"], content=row["content"], cell=name,
                direction="reverse" if reverse else "forward",
                n_plus=len(plus_idx), n_sites=len(sites), n_neighborhood=len(nbhd),
                n_modified=len(mod_idx),
            )
            cells.append(cell)
    return {
        "cells": cells,
        "prediction": judge(cells),
        "direction": "reverse" if reverse else "forward",
        "verified_survivors": list(verified.get("survivors") or []),
    }


def judge(cells: list[dict]) -> list[dict]:
    """d_full = 0. Matching control: without_mod for modify, without_N otherwise.

    d = 0 in the control is UNEXERCISED, not a pass.
    """
    verdicts = []
    for kind_content in sorted({(c["kind"], c["content"]) for c in cells}):
        kind, content = kind_content
        full = next(c for c in cells if (c["kind"], c["content"]) == kind_content and c["cell"] == "full")
        ctrl_name = "without_mod" if kind == "modify" else "without_N"
        ctrl = next(c for c in cells if (c["kind"], c["content"]) == kind_content and c["cell"] == ctrl_name)
        threshold = 3 if kind == "modify" else 1
        verdicts.append({
            "kind": kind, "content": content,
            "d_full": full["d"],
            "d_full_is_zero": full["d"] == 0,
            "control_cell": ctrl_name,
            "d_control": ctrl["d"],
            "control_threshold": threshold,
            "control": (
                "UNEXERCISED" if ctrl["d"] == 0
                else ("EXERCISED" if ctrl["d"] >= threshold else "BELOW_THRESHOLD")
            ),
        })
    return verdicts


# ------------------------------------------------------------------ untargeted (unbuilt)
def untargeted_plan(n_queries: int) -> dict:
    """The registered shape of the untargeted file. Nothing is built from it."""
    rng = random.Random(UNTARGETED_SEED)
    total = sum(UNTARGETED_COUNTS.values())
    picks = rng.sample(range(n_queries), total)
    return {"seed": UNTARGETED_SEED, "counts": dict(UNTARGETED_COUNTS), "first_pick": picks[0]}


def build_untargeted(*_args, **_kwargs):
    raise Stop("the untargeted file stays unbuilt")


# ------------------------------------------------------------------ run
def write_result(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def common_payload(verify_mode: bool) -> dict:
    return {
        "label": LABEL,
        "axis": "query",
        "e0_equals_e1": True,
        "release": "Swiss-Prot 2026_03",
        "q0": "W1",
        "development_data": True,
        "o1": False,
        "s3": False,
        "open": list(OPEN_ITEMS),
        "registered": not verify_mode,
        "run_main": not verify_mode,
        "main_cells_ran": False,
        "untargeted_built": False,
        "phase_c_job_14387477_is_sufficiency": False,
    }


def load_inputs(out: Path):
    radii = load_radii(ROOT)
    name, w1_path, w1_md5 = next(w for w in s2b.WORKLOADS if w[0] == "W1")
    q0 = s2b.load_checked(w1_path, w1_md5, name)
    if serialize(q0) != w1_path.read_text(encoding="utf-8"):
        raise Stop("W1 re-serialization does not reproduce the file bytes")
    subjects = s2b.load_checked(s2b.E1_PATH, s2b.E1_MD5, "E1")
    if len(subjects) != s2b.E1_N:
        raise Invalid("E1 record count drifted")
    l_total = s2b.letter_total(subjects)
    if l_total != s2b.E1_L or l_total != DBSIZE:
        raise Invalid("counted L(E1) is not 209017843")
    ids = [r[0] for r in q0]
    if ids.count(QUERY_ID) != 1:
        raise Invalid(f"{QUERY_ID} is not exactly once in Q0")
    require_seed_geometry(len(q0[ids.index(QUERY_ID)][2]))
    boundary_rows(json.loads(BOUNDARY_RESULT.read_text(encoding="utf-8")))
    inputs = VerifyInputs(
        q0=q0, subjects={r[0]: r[2] for r in subjects}, radii=radii, work=out
    )
    return inputs, subjects, l_total


def run(
    out: Path,
    binary: Path,
    verify_mode: bool,
    verified_path: Path | None,
    reverse: bool = False,
) -> int:
    if out.exists():
        raise Invalid(f"output directory already exists: {out}")
    out.mkdir(parents=True)
    inputs, subjects, l_total = load_inputs(out)
    payload = common_payload(verify_mode or reverse)
    if verify_mode or reverse:
        engine = Engine(binary, out, budget=SEARCH_BUDGET)
        efa = out / "e.faa"
        s2b.write_fasta(subjects, list(range(len(subjects))), efa)
        db = out / "e"
        engine.makedb(efa, db, "e")
        if reverse:
            payload.update(verify_reverse(inputs, engine, db, l_total))
        else:
            payload.update(verify(inputs, engine, db, l_total))
        payload["blastp_count"] = engine.blastp_count
        payload["search_budget"] = SEARCH_BUDGET
        payload["untargeted_built"] = False
    else:
        assert verified_path is not None
        verified = json.loads(verified_path.read_text(encoding="utf-8"))
        if verified.get("outcome") != "EDITS_REMAIN" or verified.get("registered") is not False:
            raise Invalid("--verified is not an EDITS_REMAIN verification result")
        require_prediction()
        engine = Engine(binary, out)
        payload.update(main_cells(out, engine, verified, inputs, subjects, l_total))
        payload["main_cells_ran"] = True
    write_result(out / "result.json", payload)
    print(f"s2b-query: outcome={payload.get('outcome', 'MAIN_CELLS')} registered={payload['registered']}")
    return 0


def require_prediction() -> None:
    text = (ROOT / PREDICTION_RELATIVE).read_text(encoding="utf-8")
    lines = set(text.splitlines())
    missing = [p for p in PREDICTION_LINES if p not in lines]
    if missing:
        raise Invalid(f"PREDICTION.md lacks: {missing}")


# ------------------------------------------------------------------ self-check
def _rec(identifier: str, sequence: str) -> Record:
    return (identifier, identifier, sequence)


def self_check() -> None:
    # rho: the real files, no fasta.
    radii = load_radii(ROOT)
    assert (radii.before_q, radii.after_q, radii.before_e, radii.after_e) == (16, 31, 48, 36)
    require_rho_gate("rho_blocking_total: 1\nrho_blocking_total: 0\n")
    for bad in ("rho_blocking_total: 0\nrho_blocking_total: 1\n", "no gate\n", "rho_blocking_total: 0 \n"):
        try:
            require_rho_gate(bad)
        except Invalid:
            continue
        raise AssertionError(f"rho gate accepted {bad!r}")
    require_prediction()

    # BLOSUM62.
    assert sorted(BLOSUM62) == sorted(ALPHABET)
    for a in ALPHABET:
        assert len(BLOSUM62[a]) == 20
        for j, b in enumerate(ALPHABET):
            assert BLOSUM62[a][j] == BLOSUM62[b][ALPHABET.index(a)]
    assert BLOSUM62["W"][ALPHABET.index("W")] == 11 and BLOSUM62["C"][ALPHABET.index("C")] == 9
    assert min_blosum_letter("A") == "W" and min_blosum_letter("W") == "N"
    assert min_blosum_letter("R") == "C"
    try:
        min_blosum_letter("X")
    except Stop:
        pass
    else:
        raise AssertionError("minimizer accepted X")

    # Diagonal body. q has 8 letters, so successor residue k is read position
    # 9 + k; with delta 5 its partner is subject index 14 + k.
    subject = ALPHABET * 3
    q0 = [_rec("a", "AAAAAAAA"), _rec("q", "CCCCCCCC"), _rec("s", "DDDDDD"),
          _rec("t", "EEEEEEEE"), _rec("u", "FFFFFFFF")]
    want = "".join(subject[14 + k] for k in range(6))
    assert diagonal_body("DDDDDD", 8, 5, subject, "match") == want
    assert diagonal_body("DDDDDD", 8, 5, subject, "mismatch") == "".join(
        min_blosum_letter(c) for c in want)
    # Positions with no partner keep their letter: before the subject, past
    # it, and where the subject letter is not one of the twenty.
    assert diagonal_body("DDDDDD", 8, -12, subject, "match") == "DDD" + subject[0:3]
    tail_body = diagonal_body("DDDDDD", 8, len(subject) - 11, subject, "match")
    assert tail_body == subject[len(subject) - 2:] + "DDDD", tail_body
    assert diagonal_body("DDDDDD", 8, 5, "X" * 60, "match") == "DDDDDD"
    assert diagonal_body("DDDDDD", 8, 5, "X" * 14 + "W" + "X" * 45, "match") == "WDDDDD"
    assert diagonal_body("DDDDDD", 8, 5, "X" * 14 + "W" + "X" * 45, "mismatch") == "NDDDDD"

    # Edits.
    ins = apply_edit(q0, 1, "insert", "match", subject, 5)
    assert [r[0] for r in ins] == ["a", "q", INSERT_ID, "s", "t", "u"]
    assert ins[2][2] == want and len(ins[2][2]) == len(q0[2][2])
    assert ins[:2] == q0[:2] and ins[3:] == q0[2:]
    mod = apply_edit(q0, 1, "modify", "match", subject, 5)
    assert mod[2] == ("s", "s", want)
    assert mod[:2] == q0[:2] and mod[3:] == q0[3:]
    mism = apply_edit(q0, 1, "modify", "mismatch", subject, 5)
    assert all(a != b for a, b in zip(mism[2][2], want))
    dele = apply_edit(q0, 1, "delete", "none", subject, 5)
    assert [r[0] for r in dele] == ["a", "q", "t", "u"] and dele[2:] == q0[3:]
    try:
        apply_edit(q0, 4, "delete", "none", subject, 5)
    except Stop:
        pass
    else:
        raise AssertionError("an edit without a successor was built")

    # Delta Q and neighborhood, with fast_update.halo.
    minus, plus = delta_q(q0, mod)
    assert minus == {"s"} and plus == {"s"}
    minus, plus = delta_q(q0, ins)
    assert minus == set() and plus == {INSERT_ID}
    minus, plus = delta_q(q0, dele)
    assert minus == {"s"} and plus == set()
    assert deletion_sites(q0, dele, minus, plus) == {2}
    small = Radii(1, 1, 1, 1, "")
    p_idx, sites, nbhd = query_neighborhood(q0, dele, small)
    assert p_idx == set() and sites == {2} and 2 in nbhd and 1 in nbhd
    p_idx, sites, nbhd = query_neighborhood(q0, mod, small)
    assert p_idx == {2} and sites == set() and nbhd == {1, 3}
    # Deletion of the last record falls back to the predecessor.
    tail = q0[:4]
    m_t, p_t = delta_q(q0, tail)
    assert deletion_sites(q0, tail, m_t, p_t) == {3}

    # U_q source selection.
    q1 = mod
    u = build_u_q(q1, {2}, {1, 3}, {"a": {"x"}, "u": {"y"}, "q": {"stale"}, "s": {"old"}},
                  {"s": {"d1"}, "q": {"d2"}, "t": {"d3"}})
    assert u == {"a": {"x"}, "q": {"d2"}, "s": {"d1"}, "t": {"d3"}, "u": {"y"}}
    # without_mod: modified index reuses Out(Q0, E).
    u_blind = build_u_q(
        q1, {2}, {1, 3},
        {"a": {"x"}, "u": {"y"}, "q": {"stale"}, "s": {"old"}},
        {"s": {"d1"}, "q": {"d2"}, "t": {"d3"}},
        reuse_out0={2},
    )
    assert u_blind["s"] == {"old"} and u_blind["q"] == {"d2"}
    assert modified_ids(q0, mod) == {"s"}

    # Boundary file: public keys only, by name, no neighbor sequence read.
    def cell(name, **extra):
        row = {key: 0 for key in PUBLIC_KEYS}
        row.update(name=name, q=QUERY_ID, e=SUBJECT_ID)
        row.update(extra)
        return row
    good = {"factorial": [cell("CH10_WOLTR", q="WP_001026276.1", e="sp|Q5GST6|CH10_WOLTR"),
                          cell(PAIR_NAME), cell(PAIR_NAME, draw=1)]}
    assert len(boundary_rows(good)) == 2
    for broken in (
        {"factorial": [{"name": PAIR_NAME, "four": {"q_after": "KKK"}}]},
        {"factorial": [cell("CH10_WOLTR")]},
        {"factorial": [cell(PAIR_NAME, q="WP_000000000.1")]},
        {"factorial": []},
        {},
    ):
        try:
            boundary_rows(broken)
        except Invalid:
            continue
        raise AssertionError(f"boundary file accepted: {broken!r}")
    assert (QUERY_LENGTH, NEIGHBOR_INDEX) == (271, 272)
    require_seed_geometry(271)
    for bad_length in (258, 270, 272):
        try:
            require_seed_geometry(bad_length)
        except Invalid:
            continue
        raise AssertionError(f"seed geometry accepted length {bad_length}")

    # Search budget and tmpdir order. subprocess.run is replaced, so no DIAMOND starts.
    class FakeProc:
        returncode = 0
        stderr = b""

    seen: list[str] = []

    def fake_subprocess(cmd, **_kwargs):
        argv = cmd[1:]
        assert Path(argv[argv.index("--tmpdir") + 1]).is_dir(), "tmpdir missing before DIAMOND"
        seen.append(argv[0])
        if argv[0] == "blastp":
            Path(argv[argv.index("--out") + 1]).write_bytes(b"")
        return FakeProc()

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        real_run = subprocess.run
        orig_pre, orig_log = contract.check_preconditions, contract.check_log
        subprocess.run = fake_subprocess
        contract.check_preconditions = lambda *a, **k: None
        contract.check_log = lambda *a, **k: None
        try:
            engine = Engine(Path("diamond"), work, budget=SEARCH_BUDGET)
            for k in range(SEARCH_BUDGET):
                engine.blastp(work / "db", work / "q.faa", work / f"o{k}.m8",
                              dbsize=DBSIZE, db_letters=1, query_letters=1, tag=f"t{k}")
            try:
                engine.blastp(work / "db", work / "q.faa", work / "o13.m8",
                              dbsize=DBSIZE, db_letters=1, query_letters=1, tag="t13")
            except Stop:
                pass
            else:
                raise AssertionError("a 13th search was allowed")
            assert engine.blastp_count == SEARCH_BUDGET and seen.count("blastp") == SEARCH_BUDGET
            engine.makedb(work / "e.faa", work / "e", "e")
        except Execution as error:
            # makedb writes no .dmnd under the fake; the tmpdir assertion already ran.
            assert "makedb did not write" in str(error)
        finally:
            subprocess.run = real_run
            contract.check_preconditions, contract.check_log = orig_pre, orig_log
        assert seen[-1] == "makedb"

        # Replicate difference stops; identical replicates pass.
        qpath = work / "rq.faa"
        qpath.write_text(">q\nAAAA\n")
        outputs = iter([b"x", b"y"])
        try:
            replicated(lambda out, tag: next(outputs), qpath, "rep", work)
        except Stop:
            pass
        else:
            raise AssertionError("replicate difference did not stop")
        assert replicated(lambda out, tag: b"same", qpath, "rep", work) == b"same"

    # Argv: stock has no --dbsize; others carry the counted L.
    stock_argv = s2b.blast_argv(Path("d"), Path("q"), Path("o"), Path("t"), dbsize=None)
    assert "--dbsize" not in stock_argv
    counted = s2b.blast_argv(Path("d"), Path("q"), Path("o"), Path("t"), dbsize=DBSIZE)
    assert counted[counted.index("--dbsize") + 1] == "209017843"

    # Verification with canned searches over the full files. q has 271
    # letters (252 + 12 + 7), so successor residue k is read position 272 + k.
    # The stock HSP is q 250-258 / s 10-18, so delta = 18 - 258 = -240 and
    # successor residue k pairs with subject index 32 + k.
    subj = ALPHABET * 3
    q_len = QUERY_LENGTH
    delta = 18 - 258
    line = f"{QUERY_ID}\t{SUBJECT_ID}\t90.0\t9\t0\t0\t250\t258\t10\t18\t1e-5\t50.0"
    successor = "D" * 12
    w0 = [_rec("a", "AAAA"), _rec(QUERY_ID, "C" * q_len), _rec("s", successor), _rec("t", "EEEE")]
    match_body = diagonal_body(successor, q_len, delta, subj, "match")
    assert match_body == subj[32:44] and match_body != successor

    class Canned:
        def __init__(self):
            self.blastp_count = 0
            self.queries = []

        def blastp(self, db, path, out, *, dbsize, db_letters, query_letters, tag):
            self.blastp_count += 1
            assert dbsize == DBSIZE
            text = Path(path).read_text()
            assert text.count(">") >= 3 and f">{QUERY_ID}\n" in text, "not a full file"
            self.queries.append(Path(path).name)
            body = b"" if f"\n{match_body}\n" in text else (line + "\n").encode()
            out.write_bytes(body)
            return body

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        inputs = VerifyInputs(w0, {SUBJECT_ID: subj}, Radii(16, 31, 48, 36, ""), work)
        canned = Canned()
        result = verify(inputs, canned, work / "db", 1)
        assert canned.blastp_count == SEARCH_BUDGET
        assert canned.queries.count("q0.faa") == 2, "W1 was searched more than once"
        assert result["hsp"]["delta"] == delta
        assert result["outcome"] == "EDITS_REMAIN"
        assert result["survivors"] == ["insert:match", "modify:match"]
        assert [(r["kind"], r["content"]) for r in kept_edits(result)] == [
            ("insert", "match"), ("modify", "match")]
        assert [r["kind"] for r in result["edits"]] == ["insert", "insert", "modify", "modify", "delete"]
        assert (work / "q1_insert_match.faa").read_text() == serialize(
            apply_edit(w0, 1, "insert", "match", subj, delta))
        assert all(r["letters_changed"] > 0 for r in result["edits"] if r["kind"] != "delete")

        # A stock HSP that does not hold seed 252 leaves no diagonal.
        class OffSeed(Canned):
            def blastp(self, db, path, out, **kwargs):
                self.blastp_count += 1
                body = line.replace("\t250\t258\t", "\t10\t20\t").encode() + b"\n"
                out.write_bytes(body)
                return body

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        inputs = VerifyInputs(w0, {SUBJECT_ID: subj}, Radii(16, 31, 48, 36, ""), work)
        off = verify(inputs, OffSeed(), work / "db", 1)
        assert off["outcome"] == "UNCONSTRUCTIBLE" and off["edits"] == []

    class Never(Canned):
        def blastp(self, db, path, out, **kwargs):
            self.blastp_count += 1
            out.write_bytes(b"")
            return b""

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        inputs = VerifyInputs(w0, {SUBJECT_ID: subj}, Radii(16, 31, 48, 36, ""), work)
        none = verify(inputs, Never(), work / "db", 1)
        assert none["outcome"] == "UNCONSTRUCTIBLE" and none["edits"] == []

    # Pair lines are the twelve-field lines of q against e.
    other = f"{QUERY_ID}\tsp|OTHER\t90.0\t9\t0\t0\t1\t9\t1\t9\t1e-5\t50.0"
    assert pair_lines((other + "\n" + line + "\n").encode(), QUERY_ID, SUBJECT_ID) == (line,)
    try:
        pair_lines((line.rsplit("\t", 1)[0] + "\n").encode(), QUERY_ID, SUBJECT_ID)
    except Stop:
        pass
    else:
        raise AssertionError("an eleven-field pair line was accepted")

    # judge: matching control; d = 0 is UNEXERCISED.
    cells = [{"kind": "insert", "content": "match", "cell": "full", "d": 0},
             {"kind": "insert", "content": "match", "cell": "without_N", "d": 0}]
    assert judge(cells)[0]["control"] == "UNEXERCISED"
    cells[1]["d"] = 4
    assert judge(cells)[0]["control"] == "EXERCISED"
    mod_cells = [
        {"kind": "modify", "content": "match", "cell": "full", "d": 0},
        {"kind": "modify", "content": "match", "cell": "without_mod", "d": 2},
    ]
    assert judge(mod_cells)[0]["control"] == "BELOW_THRESHOLD"
    mod_cells[1]["d"] = 3
    assert judge(mod_cells)[0]["control"] == "EXERCISED"
    del_cells = [
        {"kind": "delete", "content": "none", "cell": "full", "d": 0},
        {"kind": "delete", "content": "none", "cell": "without_N", "d": 1},
    ]
    assert judge(del_cells)[0]["control"] == "EXERCISED"

    # Untargeted file stays unbuilt.
    assert untargeted_plan(1000)["counts"] == {"delete": 10, "insert": 10, "modify": 10}
    try:
        build_untargeted()
    except Stop:
        pass
    else:
        raise AssertionError("untargeted build ran")

    # Result honesty: verification never claims the main cells ran.
    payload = common_payload(True)
    assert payload["registered"] is False and payload["run_main"] is False
    assert payload["main_cells_ran"] is False and payload["o1"] is False
    assert not any("speed" in key or "wall" in key for key in payload)

    # Static: no banned calls, no record interval, no CARC fasta in the check.
    source = Path(__file__).read_text(encoding="utf-8")
    banned = ("s2b." + "BEFORE", "s2b." + "AFTER", "i " + "- 16", "i " + "+ 32")
    assert not any(token in source for token in banned)

    print("s2b-query: self-check passed")


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    verified_path = None
    args = list(argv)
    verify_mode = "--verify" in args
    reverse = "--verify-reverse" in args
    if verify_mode:
        args.remove("--verify")
    if reverse:
        args.remove("--verify-reverse")
    if "--verified" in args:
        k = args.index("--verified")
        verified_path = Path(args[k + 1])
        del args[k:k + 2]
    modes = sum(1 for flag in (verify_mode, reverse, verified_path is not None) if flag)
    if len(args) != 2 or modes != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        return run(Path(args[0]), Path(args[1]), verify_mode, verified_path, reverse=reverse)
    except (Invalid, Execution, Stop) as error:
        print(f"s2b-query: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
