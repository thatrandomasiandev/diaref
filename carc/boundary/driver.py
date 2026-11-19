#!/usr/bin/env python3
"""Boundary factorial on development data.

Eleven registered pairs, sixteen layouts, two r draws, two replicates,
then an ell sweep on five pairs. Not O1, not S3, and not a speed claim.
The decision rules are in PREDICTION.md. This driver does not pick one
before the runs.

Usage:
  python3 -I carc/boundary/driver.py --self-check
  python3 -I carc/boundary/driver.py OUT DIAMOND
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
import random
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
PROTOCOL_HERE = HERE / "PROTOCOL.md"
SBATCH_PATH = HERE / "boundary.sbatch"
MP_PROTOCOL = ROOT / "carc" / "mp" / "PROTOCOL.md"
CUTS_PATH = ROOT / "carc" / "shard" / "cuts.json"
FAST_UPDATE_PATH = ROOT / "engineering" / "fast_update.py"

LABEL = "exploratory"
N_PAIRS = 11
N_LAYOUTS = 4
N_DRAWS = 2
REPLICATES = 2
N_SWEEP_PAIRS = 5
N_ELL = 32
N_AXES = 2
R_LEN = 100
SHIFT_LEN = 32
SEED = 20261123
AMINO_ACIDS = "ARNDCQEGHILKMFPSTWYV"
WIDTHS = (8, 16, 32, 64)
FACTORIAL_RUNS = N_PAIRS * N_LAYOUTS * N_LAYOUTS * N_DRAWS * REPLICATES
SWEEP_RUNS = N_SWEEP_PAIRS * N_ELL * N_AXES * REPLICATES
CAP = FACTORIAL_RUNS + SWEEP_RUNS
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FRESH_MARK = "workloads-20261120"
SELF_CHECK_ENV = "HALO_BOUNDARY_SELF_CHECK"

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"

# Names and accessions only, in carc/window/driver.py REGISTERED order.
# Subject indices are loaded from cuts.json.
REGISTERED = (
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|A9BCC5|CH10_PROM4", "name": "CH10_PROM4"},
    {"workload": "TE", "q": "WP_001026276.1", "e": "sp|Q5GST6|CH10_WOLTR", "name": "CH10_WOLTR"},
    {"workload": "W1", "q": "WP_000070491.1", "e": "sp|P26319|FIMZ_SALTY", "name": "FIMZ_SALTY"},
    {"workload": "TE", "q": "WP_000107384.1", "e": "sp|Q00407|VHUA_METVO", "name": "VHUA_METVO"},
    {"workload": "TE", "q": "WP_000137873.1", "e": "sp|Q31S42|RPAA_SYNE7", "name": "RPAA_SYNE7"},
    {"workload": "TE", "q": "WP_000256438.1", "e": "sp|Q0WWW9|XYLL3_ARATH", "name": "XYLL3_ARATH"},
    {"workload": "TE", "q": "WP_000493792.1", "e": "sp|Q39QB5|NUOI2_GEOMG", "name": "NUOI2_GEOMG"},
    {"workload": "W1", "q": "WP_000106759.1", "e": "sp|P59394|CAIB_SHIFL", "name": "CAIB_SHIFL"},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A0JY70|ATP6_ARTS2", "name": "ATP6_ARTS2"},
    {"workload": "W1", "q": "WP_000135625.1", "e": "sp|A4WNY6|ATP6_CERS5", "name": "ATP6_CERS5"},
    {"workload": "W1", "q": "WP_000179819.1", "e": "sp|P41775|COX3_MYTED", "name": "COX3_MYTED"},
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

# (name, x is first, x is last), in the registered layout order.
LAYOUTS = (
    ("only", True, True),
    ("after", True, False),
    ("before", False, True),
    ("both", False, False),
)
AXES = ("query", "reference")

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
    "H_end survives if and only if every outcome is a function of (first_q, last_q, first_e, last_e) alone, across both r draws and all ell.",
    "H_align survives if and only if there exists w in {8,16,32,64} such that the outcome over ell is periodic with a period that divides w, and the outcome is not constant.",
    "H_win is the remaining description: neighbor content changes the outcome. It is not a third statistical test. Report it only when H_end fails because the two r draws disagree.",
    "A replicate difference stops the job before any hypothesis call.",
    "It is not O1, not S3, and not a speed claim.",
    "O1, O8, and the global-dependency part of O6 stay open.",
    "If H_align survives, the outcome is H_align.",
    "It does not start another experiment.",
)
REQUIRED_PROTOCOL = (
    "Absence is a recorded outcome.",
    "random.Random(20261123)",
    "0 < p < 32",
    "shifts the letter offset of `x` by `ell + 1`",
    "The query axis and the reference axis are separate.",
    "A replicate difference stops the job before any hypothesis call.",
    "704 + 640 = 1344",
    "HALO_BOUNDARY",
    "/scratch1/jjt_373/halo-carc/checkout",
    "exploratory/boundary-${SLURM_JOB_ID}/",
    "It does not start another experiment.",
    "209017843",
    "Pair identity stays in the function.",
    "Variation across pairs, with every ell series constant, is not a period.",
)

_FAST = None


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


class SearchBudget:
    def __init__(self, cap: int = CAP):
        self.cap = cap
        self.used = 0

    def reserve(self, planned: int) -> None:
        if planned > self.cap:
            raise Stop("BUDGET", f"planned blastp runs {planned} exceed {self.cap}")

    def take(self) -> None:
        if self.used + 1 > self.cap:
            raise Stop("BUDGET", f"refusing blastp {self.used + 1}; cap is {self.cap}")
        self.used += 1


def plan_for(n_pairs: int, n_sweep_pairs: int, n_ell: int = N_ELL) -> int:
    factorial = n_pairs * N_LAYOUTS * N_LAYOUTS * N_DRAWS * REPLICATES
    sweep = n_sweep_pairs * n_ell * N_AXES * REPLICATES
    return factorial + sweep


def digest(path: Path, algo: str) -> str:
    hashed = hashlib.new(algo)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hashed.update(chunk)
    return hashed.hexdigest()


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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
        raise Stop("PROTOCOL", "boundary PROTOCOL.md is missing")
    require_sentences(path.read_text(encoding="utf-8"), REQUIRED_PROTOCOL, "PROTOCOL", "PROTOCOL.md")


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
    if loaded[-1] != "--no-ranking" or "--dbsize" in loaded:
        raise Stop("THETA", "THETA_NR list is not the protocol list")
    if loaded[loaded.index("--threads") + 1] != "2" or loaded[loaded.index("-b") + 1] != "2.0":
        raise Stop("THETA", "THETA_NR dropped --threads 2 or -b 2.0")
    return list(loaded)


def refuse_fresh(path: Path) -> None:
    text = str(path)
    name = Path(text).name
    if FRESH_MARK in text or (name.startswith("GCF_") and "protein.faa" in name):
        raise Stop("FRESH", f"fresh proteome workload is not called: {path}")


def refuse_checkout(path: Path) -> None:
    if os.path.realpath(path) == SHARED_CHECKOUT:
        raise Stop("CHECKOUT", "HALO_BOUNDARY must not be the shared checkout")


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
        raise Stop("THETA", "blastp dropped --threads 2")
    if argv[argv.index("-b") + 1] != "2.0":
        raise Stop("THETA", "blastp changed -b")
    if argv[1] != "blastp":
        raise Stop("THETA", "command is not blastp")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(fasta)
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "-b" in argv or "--dbsize" in argv or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "makedb carries -b or --dbsize or dropped --threads 2")
    return argv


def ensure_tmpdir(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    if not tmp.is_dir():
        raise Stop("TMP", f"tmpdir was not created: {tmp}")


def load_pairs(path: Path = CUTS_PATH) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the pinned reference")
    dependency = payload["dependency"]
    sides = dependency["sides"]
    if dependency["M"] != N_PAIRS or len(sides) != N_PAIRS:
        raise Stop("PAIRS", f"dependency M is {dependency['M']} with {len(sides)} sides")
    by_key = {(row["workload"], row["q"], row["e"]): row for row in sides}
    registered_keys = {(row["workload"], row["q"], row["e"]) for row in REGISTERED}
    if set(by_key) != registered_keys:
        raise Stop("PAIRS", "dependency.sides and REGISTERED name different pairs")
    pairs = []
    for spec in REGISTERED:
        side = by_key[(spec["workload"], spec["q"], spec["e"])]
        index = side["i"]
        if type(index) is not int or not 0 <= index < payload["n"]:
            raise Stop("PAIRS", f"{spec['name']} index is not an int inside E")
        pairs.append({
            **spec,
            "i": index,
            "id": f"{spec['q']} {spec['e']}",
        })
    if [pair["name"] for pair in pairs] != [row["name"] for row in REGISTERED]:
        raise Stop("PAIRS", "REGISTERED order changed")
    return pairs


def draw_protein(rng: random.Random, length: int) -> str:
    if length < 1:
        raise Stop("LAYOUT", "a random protein has length below 1")
    return "".join(rng.choice(AMINO_ACIDS) for _ in range(length))


def draw_four(rng: random.Random) -> dict[str, str]:
    """Query r_before, query r_after, reference r_before, reference r_after."""
    return {
        "q_before": draw_protein(rng, R_LEN),
        "q_after": draw_protein(rng, R_LEN),
        "e_before": draw_protein(rng, R_LEN),
        "e_after": draw_protein(rng, R_LEN),
    }


def require_distinct_draws(proteins: dict, pairs: list[dict]) -> None:
    """Refuse a plan whose two draws of one pair are the same four proteins."""
    for pair in pairs:
        if proteins[(pair["id"], 0)] == proteins[(pair["id"], 1)]:
            raise Stop("LAYOUT", f"{pair['name']} draw 0 proteins equal draw 1 proteins")


def assemble(x: tuple[str, str, str], before: str | None, after: str | None,
             first: bool, last: bool, prefix: str | None = None) -> list[tuple[str, str, str]]:
    """One axis, and nothing else. first/last describe x."""
    ident, _header, _sequence = x
    if ident in {"shift", "r_before", "r_after"}:
        raise Stop("LAYOUT", f"{ident} collides with a layout id")
    if prefix is not None and (first or last):
        raise Stop("LAYOUT", "a shift record is prepended only when x is neither first nor last")
    if prefix is not None and len(prefix) < 1:
        raise Stop("LAYOUT", "the shift record is empty")
    if not first and (before is None or len(before) != R_LEN):
        raise Stop("LAYOUT", "r_before is missing")
    if not last and (after is None or len(after) != R_LEN):
        raise Stop("LAYOUT", "r_after is missing")
    records: list[tuple[str, str, str]] = []
    if prefix is not None:
        records.append(("shift", "shift", prefix))
    if not first:
        records.append(("r_before", "r_before", before))
    records.append(x)
    if not last:
        records.append(("r_after", "r_after", after))
    ids = [record[0] for record in records]
    if len(ids) != len(set(ids)):
        raise Stop("LAYOUT", "a layout repeats an id")
    allowed = {ident, "shift", "r_before", "r_after"}
    if any(record[0] not in allowed for record in records):
        raise Stop("LAYOUT", "a layout contains another record")
    at = ids.index(ident)
    if (at == 0) != first or (at == len(records) - 1) != last:
        raise Stop("LAYOUT", "first/last flags do not match the records")
    return records


def stream_start(records: list[tuple[str, str, str]], ident: str) -> int:
    """Letter offset of ident. One separator between records, none at either end."""
    offset = 0
    for rec_id, _header, sequence in records:
        if rec_id == ident:
            return offset
        offset += len(sequence) + 1
    raise Stop("LAYOUT", f"{ident} is not in the layout")


def sequence_named(records: list[tuple[str, str, str]], ident: str) -> str:
    hits = [sequence for rec_id, _header, sequence in records if rec_id == ident]
    if len(hits) != 1:
        raise Stop("LAYOUT", f"{ident} occurred {len(hits)} times")
    return hits[0]


def ends_of(records: list[tuple[str, str, str]], ident: str) -> tuple[bool, bool]:
    ids = [record[0] for record in records]
    at = ids.index(ident)
    return at == 0, at == len(ids) - 1


def check_shift(bare: list[tuple[str, str, str]], shifted: list[tuple[str, str, str]],
                ident: str, ell: int, before: str, after: str) -> int:
    delta = stream_start(shifted, ident) - stream_start(bare, ident)
    if delta != ell + 1:
        raise Stop("LAYOUT", f"letter offset shift is {delta}, not {ell + 1}")
    if sequence_named(shifted, "r_before") != before or sequence_named(shifted, "r_after") != after:
        raise Stop("LAYOUT", "the shift record changed r_before or r_after")
    if ends_of(bare, ident) != (False, False) or ends_of(shifted, ident) != (False, False):
        raise Stop("LAYOUT", "the shift record changed whether x is first or last")
    return delta


def build_factorial(pairs: list[dict]) -> tuple[list[dict], dict, str]:
    """One Random(20261123). Each pair takes draw 0, then draw 1, then the shift follows."""
    if len(pairs) != N_PAIRS:
        raise Stop("PAIRS", f"{len(pairs)} pairs")
    rng = random.Random(SEED)
    cells: list[dict] = []
    proteins: dict = {}
    for pair in pairs:
        for draw in (0, 1):
            four = draw_four(rng)
            proteins[(pair["id"], draw)] = four
            for q_name, q_first, q_last in LAYOUTS:
                for e_name, e_first, e_last in LAYOUTS:
                    cells.append({
                        "stage": "factorial",
                        "pair_id": pair["id"],
                        "name": pair["name"],
                        "workload": pair["workload"],
                        "q": pair["q"],
                        "e": pair["e"],
                        "i": pair["i"],
                        "draw": draw,
                        "q_layout": q_name,
                        "e_layout": e_name,
                        "first_q": q_first,
                        "last_q": q_last,
                        "first_e": e_first,
                        "last_e": e_last,
                        "q_before": None if q_first else four["q_before"],
                        "q_after": None if q_last else four["q_after"],
                        "q_prefix": None,
                        "e_before": None if e_first else four["e_before"],
                        "e_after": None if e_last else four["e_after"],
                        "e_prefix": None,
                        "ell": None,
                        "axis": None,
                        "letter_offset_shift": None,
                        "stock_line": pair["stock_line"],
                    })
    shift = draw_protein(rng, SHIFT_LEN)
    if len(cells) * REPLICATES != FACTORIAL_RUNS:
        raise Stop("BUDGET", f"factorial cells {len(cells)} are not the 704-run plan")
    require_distinct_draws(proteins, pairs)
    return cells, proteins, shift


def build_sweep(chosen: list[dict], proteins: dict, shift: str) -> list[dict]:
    """Prefix one axis at a time. r_before and r_after stay the draw-0 proteins."""
    if len(chosen) != N_SWEEP_PAIRS:
        raise Stop("BUDGET", f"the sweep has {len(chosen)} pairs")
    if len(shift) != SHIFT_LEN:
        raise Stop("LAYOUT", "the shift protein is not 32 letters")
    dummy_q = ("X", "X", "M")
    dummy_e = ("E", "E", "M")
    cells: list[dict] = []
    for pair in chosen:
        four = proteins[(pair["id"], 0)]
        for ell in range(1, N_ELL + 1):
            prefix = shift[:ell]
            for axis in AXES:
                q_prefix = prefix if axis == "query" else None
                e_prefix = prefix if axis == "reference" else None
                bare_q = assemble(dummy_q, four["q_before"], four["q_after"], False, False, None)
                bare_e = assemble(dummy_e, four["e_before"], four["e_after"], False, False, None)
                got_q = assemble(dummy_q, four["q_before"], four["q_after"], False, False, q_prefix)
                got_e = assemble(dummy_e, four["e_before"], four["e_after"], False, False, e_prefix)
                query_delta = stream_start(got_q, "X") - stream_start(bare_q, "X")
                reference_delta = stream_start(got_e, "E") - stream_start(bare_e, "E")
                if axis == "query":
                    check_shift(bare_q, got_q, "X", ell, four["q_before"], four["q_after"])
                    if reference_delta != 0 or e_prefix is not None:
                        raise Stop("LAYOUT", "the query axis moved the reference")
                else:
                    check_shift(bare_e, got_e, "E", ell, four["e_before"], four["e_after"])
                    if query_delta != 0 or q_prefix is not None:
                        raise Stop("LAYOUT", "the reference axis moved the query")
                cells.append({
                    "stage": "sweep",
                    "pair_id": pair["id"],
                    "name": pair["name"],
                    "workload": pair["workload"],
                    "q": pair["q"],
                    "e": pair["e"],
                    "i": pair["i"],
                    "draw": 0,
                    "q_layout": "both",
                    "e_layout": "both",
                    "first_q": False,
                    "last_q": False,
                    "first_e": False,
                    "last_e": False,
                    "q_before": four["q_before"],
                    "q_after": four["q_after"],
                    "q_prefix": q_prefix,
                    "e_before": four["e_before"],
                    "e_after": four["e_after"],
                    "e_prefix": e_prefix,
                    "ell": ell,
                    "axis": axis,
                    "letter_offset_shift": ell + 1,
                    "stock_line": pair["stock_line"],
                })
    if len(cells) * REPLICATES != SWEEP_RUNS:
        raise Stop("BUDGET", f"sweep cells {len(cells)} are not the 640-run plan")
    return cells


def sensitivity(completed: list[dict], pairs: list[dict]) -> list[bool]:
    """True when two cells of one r draw disagree on the stock line."""
    flags = []
    for pair in pairs:
        sensitive = False
        for draw in (0, 1):
            presents = [
                cell["present"] for cell in completed
                if cell["pair_id"] == pair["id"] and cell["draw"] == draw and cell["stage"] == "factorial"
            ]
            if len(presents) != N_LAYOUTS * N_LAYOUTS:
                raise Stop("LAYOUT", f"{pair['name']} draw {draw} does not have 16 cells")
            if len(set(presents)) > 1:
                sensitive = True
        flags.append(sensitive)
    return flags


def select_sweep_pairs(pairs: list[dict], flags: list[bool]) -> list[dict]:
    if len(pairs) != len(flags):
        raise Stop("PAIRS", "sensitivity flags do not match the pairs")
    sensitive = [pair for pair, flag in zip(pairs, flags) if flag]
    if len(sensitive) >= N_SWEEP_PAIRS:
        return sensitive[:N_SWEEP_PAIRS]
    return list(pairs[:N_SWEEP_PAIRS])


def stock_present(body: bytes, stock_line: str) -> bool:
    """Absence is false. A line that is not twelve fields is an error."""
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


def cell_public(cell: dict) -> dict:
    keys = (
        "stage", "pair_id", "name", "workload", "q", "e", "i", "draw",
        "q_layout", "e_layout", "first_q", "last_q", "first_e", "last_e",
        "ell", "axis", "letter_offset_shift",
    )
    public = {key: cell[key] for key in keys}
    if "out_dir" in cell:
        public["out_dir"] = cell["out_dir"]
    return public


def run_cell_list(cells: list[dict], search) -> dict:
    """Two replicates. A byte difference returns before any later cell."""
    completed = []
    for cell in cells:
        bodies = []
        for replicate in (1, 2):
            bodies.append(search(cell, replicate))
        if bodies[0] != bodies[1]:
            return {
                "stopped": True,
                "cell": cell_public(cell),
                "completed": completed,
                "rep_sha256": [sha256_bytes(bodies[0]), sha256_bytes(bodies[1])],
            }
        done = cell_public(cell)
        done["present"] = stock_present(bodies[0], cell["stock_line"])
        done["sha256"] = sha256_bytes(bodies[0])
        completed.append(done)
    return {"stopped": False, "completed": completed}


def has_period(values: list[bool], period: int) -> bool:
    return all(values[index] == values[index % period] for index in range(len(values)))


def series_divides(values: list[bool], width: int) -> bool:
    """A repeating period p with 0 < p < 32 that divides width."""
    if len(values) != N_ELL:
        raise Stop("LAYOUT", "an ell series is not 32 values")
    return any(has_period(values, period) for period in range(1, N_ELL) if width % period == 0)


def ell_series(sweep_completed: list[dict]) -> list[list[bool]]:
    groups: dict = {}
    for cell in sweep_completed:
        groups.setdefault((cell["pair_id"], cell["axis"]), []).append(cell)
    series = []
    for key in sorted(groups):
        rows = sorted(groups[key], key=lambda row: row["ell"])
        if [row["ell"] for row in rows] != list(range(1, N_ELL + 1)):
            raise Stop("LAYOUT", "an ell series is not 1..32")
        series.append([bool(row["present"]) for row in rows])
    return series


def h_end(observations: list[dict]) -> bool:
    """Per pair, the four flags determine the bit across both draws and all ell."""
    seen: dict = {}
    for obs in observations:
        key = (obs["pair_id"], obs["first_q"], obs["last_q"], obs["first_e"], obs["last_e"])
        seen.setdefault(key, set()).add(bool(obs["present"]))
    if not seen:
        raise Stop("LAYOUT", "there is no outcome to score")
    return all(len(values) == 1 for values in seen.values())


def h_align(series_list: list[list[bool]]) -> tuple[bool, int | None]:
    if not series_list:
        return False, None
    if all(len(set(series)) <= 1 for series in series_list):
        return False, None
    for width in WIDTHS:
        if all(series_divides(series, width) for series in series_list):
            return True, width
    return False, None


def draws_disagree(factorial_completed: list[dict]) -> bool:
    seen: dict = {}
    for cell in factorial_completed:
        if cell["stage"] != "factorial":
            continue
        key = (cell["pair_id"], cell["first_q"], cell["last_q"], cell["first_e"], cell["last_e"])
        bucket = seen.setdefault(key, {})
        if cell["draw"] in bucket and bucket[cell["draw"]] != cell["present"]:
            raise Stop("LAYOUT", "one draw has two outcomes for the same flags")
        bucket[cell["draw"]] = cell["present"]
    return any(
        0 in bucket and 1 in bucket and bucket[0] != bucket[1]
        for bucket in seen.values()
    )


def layout_index(first: bool, last: bool) -> int:
    for index, (_name, is_first, is_last) in enumerate(LAYOUTS):
        if is_first is first and is_last is last:
            return index
    raise Stop("LAYOUT", "flags are not a layout")


def truth_tables(factorial_completed: list[dict], pairs: list[dict]) -> list[dict]:
    """Full (first, last) table on both axes, per pair, per draw."""
    tables = []
    for pair in pairs:
        for draw in (0, 1):
            rows = [
                cell for cell in factorial_completed
                if cell["pair_id"] == pair["id"] and cell["draw"] == draw and cell["stage"] == "factorial"
            ]
            if len(rows) != N_LAYOUTS * N_LAYOUTS:
                raise Stop("LAYOUT", f"{pair['name']} draw {draw} truth table is not 16 cells")
            grid = [[None, None, None, None] for _ in range(N_LAYOUTS)]
            packed = []
            for cell in rows:
                item = {
                    "first_q": cell["first_q"],
                    "last_q": cell["last_q"],
                    "first_e": cell["first_e"],
                    "last_e": cell["last_e"],
                    "present": cell["present"],
                }
                packed.append(item)
                grid[layout_index(cell["first_q"], cell["last_q"])][layout_index(cell["first_e"], cell["last_e"])] = cell["present"]
            if any(bit is None for line in grid for bit in line):
                raise Stop("LAYOUT", "a truth-table corner is empty")
            tables.append({
                "pair": pair["name"],
                "id": pair["id"],
                "draw": draw,
                "query_layouts": [name for name, _first, _last in LAYOUTS],
                "reference_layouts": [name for name, _first, _last in LAYOUTS],
                "grid": grid,
                "cells": packed,
            })
    return tables


def decide(factorial_completed: list[dict], sweep_completed: list[dict], pairs: list[dict]) -> dict:
    """Apply the registered rules. H_align writes its outcome and does not start another stage."""
    end_ok = h_end(list(factorial_completed) + list(sweep_completed))
    align_ok, width = h_align(ell_series(sweep_completed))
    disagree = draws_disagree(factorial_completed)
    if align_ok:
        outcome = "H_align"
    elif end_ok:
        outcome = "H_end"
    elif disagree:
        outcome = "H_win"
    else:
        outcome = "none"
    return {
        "outcome": outcome,
        "H_end": end_ok,
        "H_align": align_ok,
        "w": width,
        "draws_disagree": disagree,
        "truth_tables": truth_tables(factorial_completed, pairs),
        "hypothesis_called": True,
    }


def encode_proteins(proteins: dict) -> dict[str, dict[str, str]]:
    encoded = {}
    for (pair_id, draw), four in proteins.items():
        encoded[f"{pair_id} draw {draw}"] = four
    return encoded


def run_protocol(pairs: list[dict], search) -> dict:
    """Factorial, then the sweep, then one hypothesis call. A replicate stop returns earlier."""
    cells, proteins, shift = build_factorial(pairs)
    ran = run_cell_list(cells, search)
    base = {
        "proteins": encode_proteins(proteins),
        "shift": shift,
        "factorial": ran["completed"],
    }
    if ran["stopped"]:
        return {
            **base,
            "outcome": "nondeterminism",
            "stage": "factorial",
            "hypothesis_called": False,
            "sweep_started": False,
            "stopped": {"cell": ran["cell"], "rep_sha256": ran["rep_sha256"]},
            "sweep_pairs": [],
            "sensitive": [],
            "sweep": [],
            "decision": None,
        }
    flags = sensitivity(ran["completed"], pairs)
    chosen = select_sweep_pairs(pairs, flags)
    sweep_cells = build_sweep(chosen, proteins, base["shift"])
    swept = run_cell_list(sweep_cells, search)
    sensitive_names = [pair["name"] for pair, flag in zip(pairs, flags) if flag]
    chosen_names = [pair["name"] for pair in chosen]
    if swept["stopped"]:
        return {
            **base,
            "outcome": "nondeterminism",
            "stage": "sweep",
            "hypothesis_called": False,
            "sweep_started": True,
            "stopped": {"cell": swept["cell"], "rep_sha256": swept["rep_sha256"]},
            "sweep_pairs": chosen_names,
            "sensitive": sensitive_names,
            "sweep": swept["completed"],
            "decision": None,
        }
    decision = decide(ran["completed"], swept["completed"], pairs)
    return {
        **base,
        "outcome": decision["outcome"],
        "stage": "decision",
        "hypothesis_called": True,
        "sweep_started": True,
        "stopped": None,
        "sweep_pairs": chosen_names,
        "sensitive": sensitive_names,
        "sweep": swept["completed"],
        "decision": decision,
    }


def load_fast():
    global _FAST
    if _FAST is None:
        spec = importlib.util.spec_from_file_location("halo_boundary_fast_update", FAST_UPDATE_PATH)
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


def one_record(records, ident: str, label: str) -> tuple[str, str, str]:
    matched = [record for record in records if record[0] == ident]
    if len(matched) != 1:
        raise Stop("QUERY", f"{label} {ident} occurred {len(matched)} times")
    return matched[0]


def write_fasta(records, path: Path) -> bytes:
    text = "".join(f">{header}\n{sequence}\n" for _ident, header, sequence in records)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = text.encode("utf-8")
    path.write_bytes(payload)
    return payload


def safe_id(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)


def slot_for(out: Path, cell: dict) -> Path:
    slug = safe_id(cell["name"])
    if cell["stage"] == "factorial":
        return out / "factorial" / slug / f"d{cell['draw']}" / f"{cell['q_layout']}__{cell['e_layout']}"
    return out / "sweep" / slug / f"ell{cell['ell']:02d}" / cell["axis"]


def axis_records(cell: dict, which: str, x_record: tuple[str, str, str]) -> list[tuple[str, str, str]]:
    if which == "q":
        return assemble(
            x_record, cell["q_before"], cell["q_after"], cell["first_q"], cell["last_q"], cell["q_prefix"],
        )
    return assemble(
        x_record, cell["e_before"], cell["e_after"], cell["first_e"], cell["last_e"], cell["e_prefix"],
    )


def assert_runtime_shift(cell: dict, query_records, reference_records) -> None:
    """The sweep shift is ell+1 on one axis and 0 on the other."""
    if cell["stage"] != "sweep":
        return
    q_focal = next(record for record in query_records if record[0] == cell["q"])
    e_focal = next(record for record in reference_records if record[0] == cell["e"])
    bare_query = assemble(q_focal, cell["q_before"], cell["q_after"], False, False, None)
    bare_reference = assemble(e_focal, cell["e_before"], cell["e_after"], False, False, None)
    query_delta = stream_start(query_records, cell["q"]) - stream_start(bare_query, cell["q"])
    reference_delta = stream_start(reference_records, cell["e"]) - stream_start(bare_reference, cell["e"])
    if cell["axis"] == "query":
        if query_delta != cell["ell"] + 1 or reference_delta != 0:
            raise Stop("LAYOUT", f"query-axis shift is {query_delta}/{reference_delta}")
    elif cell["axis"] == "reference":
        if reference_delta != cell["ell"] + 1 or query_delta != 0:
            raise Stop("LAYOUT", f"reference-axis shift is {query_delta}/{reference_delta}")
    else:
        raise Stop("LAYOUT", f"axis {cell['axis']}")


def run_proc(argv: list[str], log_path: Path) -> None:
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_blast(budget: SearchBudget, binary: Path, out: Path, library: dict, cell: dict, replicate: int) -> bytes:
    slot = slot_for(out, cell)
    cell["out_dir"] = str(slot)
    query_record = one_record(library[cell["workload"]], cell["q"], cell["name"])
    reference_record = library["reference"][cell["i"]]
    if reference_record[0] != cell["e"]:
        raise Stop("PAIRS", f"{cell['name']} index {cell['i']} is {reference_record[0]}")
    query_records = axis_records(cell, "q", query_record)
    reference_records = axis_records(cell, "e", reference_record)
    assert_runtime_shift(cell, query_records, reference_records)
    query_path = slot / "query.faa"
    reference_path = slot / "reference.faa"
    write_fasta(query_records, query_path)
    write_fasta(reference_records, reference_path)
    database = slot / "db"
    if replicate == 1:
        run_proc(makedb_argv(binary, reference_path, database), slot / "makedb.err")
    elif not (slot / "makedb.err").is_file():
        raise Stop("TMP", "replicate 2 started without makedb")
    tmp = slot / f"tmp{replicate}"
    ensure_tmpdir(tmp)
    budget.take()
    m8_path = slot / f"rep{replicate}.m8"
    run_proc(
        blast_argv(binary, database, query_path, m8_path, tmp),
        slot / f"rep{replicate}.err",
    )
    return m8_path.read_bytes()


def base_document(theta: list[str], plan: int) -> dict:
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
        "theta_nr": theta,
        "dbsize": DBSIZE,
        "threads": 2,
        "b": "2.0",
        "plan": plan,
        "cap": CAP,
        "factorial_runs": FACTORIAL_RUNS,
        "sweep_runs": SWEEP_RUNS,
        "seed": SEED,
        "alphabet": AMINO_ACIDS,
        "outcome": "partial",
        "retried": False,
        "flag_changed": False,
    }


def execute(out: Path, binary: Path) -> int:
    require_prediction()
    require_protocol()
    refuse_checkout(ROOT)
    checkout = os.environ.get("HALO_CHECKOUT")
    if checkout:
        refuse_checkout(Path(checkout))
    if os.environ.get(SELF_CHECK_ENV) == "1":
        raise Stop("FASTA", "self-check does not run the search")
    theta = load_theta()
    plan = plan_for(N_PAIRS, N_SWEEP_PAIRS)
    if plan != CAP:
        raise Stop("BUDGET", f"plan {plan} is not {CAP}")
    budget = SearchBudget(CAP)
    budget.reserve(plan)
    pin_file(binary, "sha256", BINARY_SHA256, "binary")
    pairs = load_pairs()
    library, stocks = load_inputs()
    for pair in pairs:
        pair["stock_line"] = stock_lines_for(stocks[pair["workload"]], pair["q"], pair["e"])[0]
        reference_record = library["reference"][pair["i"]]
        if reference_record[0] != pair["e"]:
            raise Stop("PAIRS", f"{pair['name']} index {pair['i']} is {reference_record[0]}")
        one_record(library[pair["workload"]], pair["q"], pair["name"])
    out.mkdir(parents=True, exist_ok=True)
    document = base_document(theta, plan)

    def search(cell: dict, replicate: int) -> bytes:
        return run_blast(budget, binary, out, library, cell, replicate)

    try:
        result = run_protocol(pairs, search)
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
        document["diamond_runs"] = budget.used
        write_json(out / "result.json", document)
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    document["outcome"] = result["outcome"]
    document["stage"] = result["stage"]
    document["hypothesis_called"] = result["hypothesis_called"]
    document["sweep_started"] = result["sweep_started"]
    document["diamond_runs"] = budget.used
    document["sensitive"] = result["sensitive"]
    document["sweep_pairs"] = result["sweep_pairs"]
    document["proteins"] = result["proteins"]
    document["shift"] = result["shift"]
    document["factorial"] = result["factorial"]
    document["sweep"] = result["sweep"]
    document["stopped"] = result["stopped"]
    if result["decision"] is not None:
        document["H_end"] = result["decision"]["H_end"]
        document["H_align"] = result["decision"]["H_align"]
        document["w"] = result["decision"]["w"]
        document["draws_disagree"] = result["decision"]["draws_disagree"]
        document["truth_tables"] = result["decision"]["truth_tables"]
    write_json(out / "result.json", document)
    if result["outcome"] == "nondeterminism":
        write_json(out / "NONDETERMINISM.json", {
            "outcome": "nondeterminism",
            "stage": result["stage"],
            "under": "--threads 2",
            "hypothesis_called": False,
            "retried": False,
            "stopped": result["stopped"],
        })
        print(f"nondeterminism stage={result['stage']}")
        return 0
    width = document.get("w")
    print(f"outcome={result['outcome']} w={width} runs={budget.used}")
    return 0


def synthetic_pairs(n: int = N_PAIRS) -> list[dict]:
    line = "q\te\t1\t2\t3\t4\t5\t6\t7\t8\t9\t10"
    return [
        {
            "id": f"q{i} e{i}",
            "name": f"N{i}",
            "workload": "TE",
            "q": f"q{i}",
            "e": f"e{i}",
            "i": i,
            "stock_line": line,
        }
        for i in range(n)
    ]


def self_check() -> int:
    """Local checks. No DIAMOND process and no FASTA read."""
    os.environ[SELF_CHECK_ENV] = "1"
    calls = []
    real_run = subprocess.run

    def wrapped(*args, **kwargs):
        calls.append(args)
        raise AssertionError("subprocess during self-check")

    subprocess.run = wrapped
    try:
        require_prediction()
        require_protocol()
        for sentence in REQUIRED_PREDICTION:
            kept = "\n".join(item for item in REQUIRED_PREDICTION if item != sentence)
            try:
                require_prediction_text(kept)
            except Stop as exc:
                if exc.outcome != "PREDICTION":
                    raise
            else:
                raise Stop("PREDICTION", f"a file missing {sentence} was accepted")
        theta = load_theta()
        if theta != THETA_NR or theta[theta.index("--threads") + 1] != "2":
            raise Stop("THETA", "theta drifted")
        argv = blast_argv(Path("diamond"), Path("db"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        if argv[argv.index("--dbsize") + 1] != str(DBSIZE) or argv[argv.index("--threads") + 1] != "2":
            raise Stop("THETA", "blastp dropped --dbsize 209017843 or --threads 2")
        if argv[argv.index("--tmpdir") + 1] != "tmp" or argv[argv.index("-b") + 1] != "2.0":
            raise Stop("THETA", "blastp dropped --tmpdir or -b 2.0")
        made = makedb_argv(Path("diamond"), Path("reference.faa"), Path("db"))
        if made[1] != "makedb" or "-b" in made or "--dbsize" in made or made[made.index("--threads") + 1] != "2":
            raise Stop("THETA", "makedb argv is wrong")
        try:
            blast_argv(
                Path("diamond"),
                Path("/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_protein.faa.gz"),
                Path("q.faa"), Path("out.m8"), Path("tmp"),
            )
            raise Stop("FRESH", "a fresh proteome database was accepted")
        except Stop as exc:
            if exc.outcome != "FRESH":
                raise
        try:
            refuse_checkout(Path(SHARED_CHECKOUT))
            raise Stop("CHECKOUT", "the shared checkout was accepted")
        except Stop as exc:
            if exc.outcome != "CHECKOUT":
                raise
        refuse_checkout(ROOT)
        blast_source = inspect.getsource(run_blast)
        if blast_source.index("ensure_tmpdir") > blast_source.index("blast_argv"):
            raise Stop("TMP", "tmpdir is created after the blastp process")
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            created = Path(tmp) / "diamond-tmp"
            ensure_tmpdir(created)
            if not created.is_dir():
                raise Stop("TMP", "tmpdir was not created")

        if FACTORIAL_RUNS != 704 or SWEEP_RUNS != 640 or CAP != 704 + 640:
            raise Stop("BUDGET", f"plan constants are {FACTORIAL_RUNS}+{SWEEP_RUNS}")
        if plan_for(N_PAIRS, N_SWEEP_PAIRS) != CAP:
            raise Stop("BUDGET", "plan_for(11, 5) is not 1344")
        SearchBudget().reserve(CAP)
        for planned in (CAP + 1, plan_for(N_PAIRS + 1, N_SWEEP_PAIRS), plan_for(N_PAIRS, N_SWEEP_PAIRS + 1), plan_for(N_PAIRS, N_SWEEP_PAIRS, N_ELL + 1)):
            try:
                SearchBudget().reserve(planned)
                raise Stop("BUDGET", f"plan {planned} was accepted")
            except Stop as exc:
                if exc.outcome != "BUDGET" or str(planned) not in exc.reason:
                    raise
        counter = SearchBudget()
        for _ in range(CAP):
            counter.take()
        try:
            counter.take()
            raise Stop("BUDGET", "blastp 1345 was accepted")
        except Stop as exc:
            if exc.outcome != "BUDGET" or "1345" not in exc.reason:
                raise

        sbatch = SBATCH_PATH.read_text(encoding="utf-8")
        for needle in (
            "HALO_BOUNDARY",
            "--account=biyik_1165",
            "--partition=main",
            "--constraint=epyc-7513",
            "/scratch1/jjt_373/halo-carc/checkout",
            "exploratory/boundary-${SLURM_JOB_ID}/",
        ):
            if needle not in sbatch:
                raise Stop("SBATCH", f"boundary.sbatch is missing {needle}")
        for line in sbatch.splitlines():
            if line.startswith("#SBATCH") and "exclusive" in line:
                raise Stop("SBATCH", "the job requests the node exclusively")
        if "\nsbatch " in sbatch:
            raise Stop("SBATCH", "boundary.sbatch submits a job")

        pairs = load_pairs()
        if len(pairs) != N_PAIRS:
            raise Stop("PAIRS", "registered pair count changed")
        if [pair["name"] for pair in pairs] != [row["name"] for row in REGISTERED]:
            raise Stop("PAIRS", "REGISTERED order changed")
        raw = json.loads(CUTS_PATH.read_text(encoding="utf-8"))
        by_key = {(row["workload"], row["q"], row["e"]): row["i"] for row in raw["dependency"]["sides"]}
        for pair in pairs:
            if pair["i"] != by_key[(pair["workload"], pair["q"], pair["e"])]:
                raise Stop("PAIRS", f"{pair['name']} index was not loaded from cuts.json")
            if type(pair["i"]) is not int:
                raise Stop("PAIRS", f"{pair['name']} index is not an int")

        try:
            read_fasta(REFERENCE)
            raise Stop("FASTA", "FASTA was read")
        except Stop as exc:
            if exc.outcome != "FASTA":
                raise
        try:
            read_fasta(Path("/no/such/boundary/file.faa"))
            raise Stop("FASTA", "a missing FASTA was opened")
        except Stop as exc:
            if exc.outcome != "FASTA":
                raise

        replay = random.Random(SEED)
        expected_proteins = {}
        for pair in synthetic_pairs():
            for draw in (0, 1):
                expected_proteins[(pair["id"], draw)] = draw_four(replay)
        expected_shift = draw_protein(replay, SHIFT_LEN)
        protein = expected_proteins[(synthetic_pairs()[0]["id"], 0)]["q_before"]
        if len(protein) != R_LEN or any(letter not in AMINO_ACIDS for letter in protein):
            raise Stop("LAYOUT", "r is not a length-100 protein on the 20 amino acids")
        if expected_shift == protein[:SHIFT_LEN]:
            raise Stop("LAYOUT", "the shift record repeats the first protein")

        focal = ("q", "q", "QQQQ")
        before, after = "B" * R_LEN, "A" * R_LEN
        only = assemble(focal, before, after, True, True, None)
        if only != [focal]:
            raise Stop("LAYOUT", "{x} contains another record")
        both = assemble(focal, before, after, False, False, None)
        if [record[0] for record in both] != ["r_before", "q", "r_after"]:
            raise Stop("LAYOUT", "the interior layout is not r_before, x, r_after")
        if ends_of(both, "q") != (False, False):
            raise Stop("LAYOUT", "interior x is first or last")
        for ell in range(1, N_ELL + 1):
            shifted = assemble(focal, before, after, False, False, expected_shift[:ell])
            check_shift(both, shifted, "q", ell, before, after)
            if [record[0] for record in shifted] != ["shift", "r_before", "q", "r_after"]:
                raise Stop("LAYOUT", "the shifted layout contains another record")

        synthetic = synthetic_pairs()
        built, proteins, shift = build_factorial(synthetic)
        if proteins != expected_proteins or shift != expected_shift:
            raise Stop("LAYOUT", "the plan did not draw both draws and then the shift from one generator")
        for pair in synthetic:
            if proteins[(pair["id"], 0)] == proteins[(pair["id"], 1)]:
                raise Stop("LAYOUT", f"{pair['name']} draw 0 proteins equal draw 1 proteins")
        planted = dict(proteins)
        planted[(synthetic[0]["id"], 1)] = dict(proteins[(synthetic[0]["id"], 0)])
        try:
            require_distinct_draws(planted, synthetic)
            raise Stop("LAYOUT", "equal draw proteins were accepted")
        except Stop as exc:
            if exc.outcome != "LAYOUT" or "equal" not in exc.reason:
                raise
        if len(built) != N_PAIRS * N_DRAWS * N_LAYOUTS * N_LAYOUTS:
            raise Stop("LAYOUT", "the factorial is not 11*2*16 cells")
        first_draw = [cell for cell in built if cell["pair_id"] == synthetic[0]["id"] and cell["draw"] == 0]
        flags = {(cell["first_q"], cell["last_q"], cell["first_e"], cell["last_e"]) for cell in first_draw}
        if len(first_draw) != 16 or len(flags) != 16:
            raise Stop("LAYOUT", "one draw is not the 16-cell flag cross")
        if (first_draw[0]["q_layout"], first_draw[0]["e_layout"]) != ("only", "only"):
            raise Stop("LAYOUT", "the cross does not start at {x} by {x}")
        if proteins[(synthetic[0]["id"], 0)]["q_before"] != protein:
            raise Stop("LAYOUT", "draw order is not query r_before first")
        chosen = select_sweep_pairs(synthetic, [True] * 6 + [False] * 5)
        if [pair["name"] for pair in chosen] != [f"N{i}" for i in range(5)]:
            raise Stop("LAYOUT", "the first 5 sensitive pairs were not kept in order")
        later_sensitive = [False, False, False, False, False, False, True, True, True, True, True]
        chosen = select_sweep_pairs(synthetic, later_sensitive)
        if [pair["name"] for pair in chosen] != ["N6", "N7", "N8", "N9", "N10"]:
            raise Stop("LAYOUT", "sensitive pairs were not taken in REGISTERED order")
        few = [False, True, False, False, False, False, True, False, False, False, False]
        chosen = select_sweep_pairs(synthetic, few)
        if [pair["name"] for pair in chosen] != [f"N{i}" for i in range(5)]:
            raise Stop("LAYOUT", "fewer than 5 sensitive pairs did not fall back to the first 5")
        sweep_cells = build_sweep(synthetic[:5], proteins, shift)
        if len(sweep_cells) != N_SWEEP_PAIRS * N_ELL * N_AXES:
            raise Stop("LAYOUT", "the sweep is not 5*32*2 cells")
        query_cell = next(cell for cell in sweep_cells if cell["ell"] == 7 and cell["axis"] == "query" and cell["name"] == "N0")
        reference_cell = next(cell for cell in sweep_cells if cell["ell"] == 7 and cell["axis"] == "reference" and cell["name"] == "N0")
        if query_cell["q_prefix"] != shift[:7] or query_cell["e_prefix"] is not None:
            raise Stop("LAYOUT", "the query axis prefix is not on the query only")
        if reference_cell["e_prefix"] != shift[:7] or reference_cell["q_prefix"] is not None:
            raise Stop("LAYOUT", "the reference axis prefix is not on the reference only")
        if query_cell["q_before"] != proteins[(synthetic[0]["id"], 0)]["q_before"]:
            raise Stop("LAYOUT", "the sweep redrew r_before")
        if query_cell["letter_offset_shift"] != 8 or reference_cell["letter_offset_shift"] != 8:
            raise Stop("LAYOUT", "letter_offset_shift is not ell+1")
        if query_cell["first_q"] or query_cell["last_q"] or query_cell["first_e"] or query_cell["last_e"]:
            raise Stop("LAYOUT", "the sweep changed whether x is first or last")
        q_rec = ("q0", "q0", "QQQQ")
        e_rec = ("e0", "e0", "EEEE")
        for cell in (query_cell, reference_cell):
            assert_runtime_shift(
                cell,
                assemble(q_rec, cell["q_before"], cell["q_after"], False, False, cell["q_prefix"]),
                assemble(e_rec, cell["e_before"], cell["e_after"], False, False, cell["e_prefix"]),
            )

        line = synthetic[0]["stock_line"]
        if stock_present(b"", line) is not False:
            raise Stop("STOCK", "absence was an error")
        if stock_present((line + "\n").encode(), line) is not True:
            raise Stop("STOCK", "the twelve-field line was not present")
        other_line = line[:-1] + "1"
        if stock_present((other_line + "\n").encode(), line) is not False:
            raise Stop("STOCK", "a different twelve-field line counted as the stock line")
        try:
            stock_present(b"only\n", line)
            raise Stop("M8", "a short m8 line was accepted")
        except Stop as exc:
            if exc.outcome != "M8":
                raise

        def constant_search(_cell, _replicate):
            return (line + "\n").encode()

        constant = run_protocol(synthetic, constant_search)
        if constant["outcome"] != "H_end" or not constant["hypothesis_called"] or not constant["decision"]["H_end"]:
            raise Stop("RULE", f"a flag-constant run was {constant['outcome']}")
        if constant["decision"]["H_align"] or constant["decision"]["w"] is not None:
            raise Stop("RULE", "a constant ell series survived as H_align")
        if len(constant["decision"]["truth_tables"]) != N_PAIRS * N_DRAWS:
            raise Stop("RULE", "the truth table is not per pair and per draw")
        if len(constant["decision"]["truth_tables"][0]["cells"]) != 16:
            raise Stop("RULE", "a truth table is not the 16-cell cross")

        def pair_local(cell, _replicate):
            if cell["name"] == "N0":
                return (line + "\n").encode()
            return b""

        local = run_protocol(synthetic, pair_local)
        if local["outcome"] != "H_end" or not local["decision"]["H_end"]:
            raise Stop("RULE", f"pairs with different bits were {local['outcome']}")

        def align_search(cell, _replicate):
            if cell["stage"] == "sweep" and (cell["ell"] % 8) >= 4:
                return b""
            return (line + "\n").encode()

        aligned = run_protocol(synthetic, align_search)
        if aligned["outcome"] != "H_align" or aligned["decision"]["w"] != 8 or aligned["decision"]["H_end"]:
            raise Stop("RULE", f"a period-8 sweep was {aligned['outcome']} w={aligned['decision']['w']}")
        if not aligned["decision"]["truth_tables"]:
            raise Stop("RULE", "H_align omitted the truth tables")

        def win_search(cell, _replicate):
            if cell["stage"] == "factorial" and cell["draw"] == 1:
                return b""
            return (line + "\n").encode()

        won = run_protocol(synthetic, win_search)
        if won["outcome"] != "H_win" or won["decision"]["H_align"] or not won["decision"]["draws_disagree"]:
            raise Stop("RULE", f"draw disagreement was {won['outcome']}")

        def none_search(cell, _replicate):
            if cell["stage"] == "sweep" and cell["ell"] == 1:
                return b""
            return (line + "\n").encode()

        unresolved = run_protocol(synthetic, none_search)
        if (
            unresolved["outcome"] != "none"
            or unresolved["decision"]["H_align"]
            or unresolved["decision"]["draws_disagree"]
            or unresolved["decision"]["H_end"]
        ):
            raise Stop("RULE", f"a non-periodic ell series was {unresolved['outcome']}")

        seen = []

        def disagree(cell, replicate):
            seen.append((cell["stage"], cell["name"], replicate))
            if replicate == 2:
                return b"b"
            return b"a"

        stopped = run_protocol(synthetic, disagree)
        if stopped["hypothesis_called"] or stopped["sweep_started"] or stopped["outcome"] != "nondeterminism":
            raise Stop("REPLICATE", "a replicate difference called a hypothesis or started the sweep")
        if seen != [("factorial", "N0", 1), ("factorial", "N0", 2)]:
            raise Stop("REPLICATE", "a replicate difference continued to the next cell")

        sweep_seen = []

        def sweep_disagree(cell, replicate):
            sweep_seen.append(cell["stage"])
            if cell["stage"] == "sweep" and replicate == 2:
                return b"b"
            return (line + "\n").encode()

        sweep_stopped = run_protocol(synthetic, sweep_disagree)
        if sweep_stopped["hypothesis_called"] or not sweep_stopped["sweep_started"] or sweep_stopped["stage"] != "sweep":
            raise Stop("REPLICATE", "a sweep replicate difference called a hypothesis")
        if sweep_seen.count("factorial") != FACTORIAL_RUNS or sweep_seen.count("sweep") != 2:
            raise Stop("REPLICATE", "a sweep replicate difference continued")

        if calls:
            raise Stop("DIAMOND", "self-check invoked a process")
        print(f"self-check ok plan={CAP} factorial={FACTORIAL_RUNS} sweep={SWEEP_RUNS}")
        return 0
    except (Stop, AssertionError) as exc:
        reason = exc.reason if isinstance(exc, Stop) else str(exc)
        outcome = exc.outcome if isinstance(exc, Stop) else "ASSERT"
        print(f"self-check failed: {outcome}: {reason}", file=sys.stderr)
        return 1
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
    except Stop as exc:
        print(f"{exc.outcome} {exc.reason}", file=sys.stderr)
        return 2
    if len(argv) == 3:
        return execute(Path(argv[1]), Path(argv[2]))
    print(
        "usage: python3 -I carc/boundary/driver.py --self-check | OUT DIAMOND",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
