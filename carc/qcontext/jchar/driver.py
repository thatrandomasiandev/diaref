#!/usr/bin/env python3
"""J characterization on development data.

One W1 sequence at query index 999, four pairs, four variants, two replicates.
Not O1, not S3, and not a speed claim. H_E is not this experiment. The letter-radius
walk is not called. A miss is recorded. A replicate difference stops the job.

Usage:
  python3 -I carc/qcontext/jchar/driver.py --self-check
  python3 -I carc/qcontext/jchar/driver.py OUT DIAMOND
"""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def install_path() -> Path:
    # This file sits one directory below carc/qcontext/driver.py.
    root = Path(__file__).resolve().parents[3]
    entries = [str(root), str(root / "engineering")]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries
    return root


ROOT = install_path()

import fast_update  # noqa: E402

HERE = Path(__file__).resolve().parent
PREDICTION_PATH = HERE / "PREDICTION.md"
PROTOCOL_HERE = HERE / "PROTOCOL.md"
MP_PROTOCOL = ROOT / "carc" / "mp" / "PROTOCOL.md"
CUTS_PATH = ROOT / "carc" / "shard" / "cuts.json"

LABEL = "exploratory"
EXPERIMENTAL_BUDGET = 32
PROBE_BUDGET = 1
DBSIZE = 209017843
REFERENCE_N = 575748
REFERENCE_L = 209017843
RECORD_BEFORE = 16
RECORD_AFTER = 32
SHUFFLE_SEED = 20261122
J_ID = "WP_434006137.1"
J_INDEX = 999
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
FRESH_MARK = "workloads-20261120"
AMINO_ACIDS = "ARNDCQEGHILKMFPSTWYV"
REDUCTION_DEFINITION = "A KR EDNQ C G H ILVM FYW P ST"
SHAPES = ("111101110111", "111011010010111")
MASK_LETTERS = frozenset("XUO-")
FREQUENCY_CUTOFF = None

BINARY_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
REFERENCE = Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz")
REFERENCE_MD5 = "bc9d398533e6df582b563c6c03093bd0"
W1 = Path(
    "/scratch1/jjt_373/halo-carc/transfer_20261116/files/"
    "pilots/pilot4b_two_axis/work/q1000.faa"
)
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
STOCK = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/ablation-14370248/W1/stock_F1/out.m8"
)
STOCK_SHA256 = "4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857"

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

EXPECTED = (
    {"name": "CAIB_SHIFL", "workload": "W1", "q": "WP_000106759.1", "e": "sp|P59394|CAIB_SHIFL", "i": 52798, "q_index": 89, "distance": 910, "start": 34511, "end": 52799},
    {"name": "ATP6_ARTS2", "workload": "W1", "q": "WP_000135625.1", "e": "sp|A0JY70|ATP6_ARTS2", "i": 34442, "q_index": 120, "distance": 879, "start": 34442, "end": 34443},
    {"name": "ATP6_CERS5", "workload": "W1", "q": "WP_000135625.1", "e": "sp|A4WNY6|ATP6_CERS5", "i": 34510, "q_index": 120, "distance": 879, "start": 34510, "end": 34511},
    {"name": "COX3_MYTED", "workload": "W1", "q": "WP_000179819.1", "e": "sp|P41775|COX3_MYTED", "i": 79092, "q_index": 150, "distance": 849, "start": 64317, "end": 79093},
)

VARIANTS = ("index0", "shuffle", "mutate", "random")

REQUIRED = (
    "Query position does not matter: J at index 0 suppresses the same line.",
    "The shuffled variant does not suppress.",
    "The random length-matched variant does not suppress.",
    "Mutating the most frequent seed's positions to X removes the suppression.",
    "A miss is a finding.",
    "The driver does not repair a failed prediction.",
    "A replicate difference is nondeterminism under --threads 2.",
    "The driver writes that difference and stops before any later variant.",
)
REQUIRED_PROTOCOL = (
    "H_E is not this experiment.",
    "The masker that still runs is tantan.",
    "--freq-masking is off. There is no frequency cutoff.",
    "111101110111",
    "111011010010111",
    "A replicate difference stops the job before any later variant.",
)
REFUSALS = {
    "PREDICTION", "PROTOCOL", "CHECKOUT", "BUDGET", "PIN", "PAIRS",
    "THETA", "STOCK", "FASTA", "FRESH", "MASK", "TMP", "M8", "VARIANT", "NO_SEED",
}
MASK_LINE = re.compile(
    r"Masked letters:\s+tantan:\s+(\d+)\s+seg:\s+(\d+)\s+motif:\s+(\d+)"
)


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


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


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


def checkout_refused(realpath: str) -> bool:
    return realpath == SHARED_CHECKOUT


def refuse_fresh(path: Path) -> None:
    text = str(path)
    name = Path(text).name
    if FRESH_MARK in text or (name.startswith("GCF_") and "protein.faa" in name):
        raise Stop("FRESH", f"fresh proteome workload is not called: {path}")


def require_sentences(text: str, required: tuple[str, ...], outcome: str, label: str) -> None:
    missing = [sentence for sentence in required if sentence not in text]
    if missing:
        raise Stop(outcome, f"{label} is missing {missing[0]}")


def require_prediction_text(text: str) -> None:
    require_sentences(text, REQUIRED, "PREDICTION", "PREDICTION.md")


def require_prediction(path: Path = PREDICTION_PATH) -> None:
    if not path.is_file():
        raise Stop("PREDICTION", "PREDICTION.md is missing")
    require_prediction_text(path.read_text(encoding="utf-8"))


def require_protocol(path: Path = PROTOCOL_HERE) -> None:
    if not path.is_file():
        raise Stop("PROTOCOL", "jchar PROTOCOL.md is missing")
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
    if loaded[loaded.index("--threads") + 1] != "2":
        raise Stop("THETA", "THETA_NR dropped --threads 2")
    if loaded[loaded.index("--motif-masking") + 1] != "0":
        raise Stop("THETA", "motif masking is not 0")
    if loaded[loaded.index("--comp-based-stats") + 1] != "1":
        raise Stop("THETA", "comp-based-stats is not 1")
    return list(loaded)


def replace_outfmt(flags: list[str], fields: tuple[str, ...]) -> list[str]:
    start = flags.index("--outfmt")
    end = start + 2
    while end < len(flags) and not str(flags[end]).startswith("--"):
        end += 1
    return [*flags[:start], "--outfmt", "6", *fields, *flags[end:]]


def blast_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for path in (database, query, out, tmp):
        refuse_fresh(Path(path))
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
    if argv[argv.index("--motif-masking") + 1] != "0":
        raise Stop("THETA", "experimental blastp changed motif masking")
    if "full_qseq" in argv:
        raise Stop("THETA", "experimental blastp is the mask probe")
    return argv


def probe_argv(binary: Path, database: Path, query: Path, out: Path, tmp: Path) -> list[str]:
    for path in (database, query, out, tmp):
        refuse_fresh(Path(path))
    flags = replace_outfmt(THETA_NR, ("qseqid", "sseqid", "full_qseq"))
    argv = [
        str(binary), "blastp",
        "--db", str(database),
        "--query", str(query),
        "--out", str(out),
        "--tmpdir", str(tmp),
        *flags,
        "--dbsize", str(DBSIZE),
    ]
    if "full_qseq" not in argv or argv[argv.index("--motif-masking") + 1] != "0":
        raise Stop("THETA", "mask probe is not the tantan self-blastp")
    if argv[argv.index("--comp-based-stats") + 1] != "1":
        raise Stop("THETA", "mask probe dropped comp-based-stats 1")
    if argv[argv.index("--threads") + 1] != "2" or argv[argv.index("--dbsize") + 1] != str(DBSIZE):
        raise Stop("THETA", "mask probe dropped threads or dbsize")
    return argv


def makedb_argv(binary: Path, fasta: Path, database: Path) -> list[str]:
    refuse_fresh(fasta)
    argv = [str(binary), "makedb", "--in", str(fasta), "--db", str(database), "--threads", "2"]
    if "--dbsize" in argv or "-b" in argv or argv[argv.index("--threads") + 1] != "2":
        raise Stop("THETA", "makedb argv changed")
    return argv


def take_experimental(used: int) -> int:
    """Refuse before experimental blastp 33. ``used`` is how many have already run."""
    if used >= EXPERIMENTAL_BUDGET:
        raise Stop("BUDGET", f"refusing experimental blastp {used + 1}; cap is {EXPERIMENTAL_BUDGET}")
    return used + 1


def take_probe(used: int) -> int:
    if used >= PROBE_BUDGET:
        raise Stop("BUDGET", "refusing a second mask probe")
    return used + 1


def plan_budget(n_pairs: int, n_variants: int, reps: int) -> None:
    replicates = n_pairs * n_variants * reps
    if replicates != EXPERIMENTAL_BUDGET:
        raise Stop("BUDGET", f"plan replicates={replicates} is not 32")


def ensure_tmpdir(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    if not tmp.is_dir():
        raise Stop("TMP", f"tmpdir was not created: {tmp}")


def call_names(function) -> set[str]:
    tree = ast.parse(inspect.getsource(function))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                names.add(func.id)
            elif isinstance(func, ast.Attribute):
                names.add(func.attr)
    return names


def range_containing(index: int, ranges) -> tuple[int, int]:
    hits = [(int(start), int(end)) for start, end in ranges if start <= index < end]
    if len(hits) != 1:
        raise Stop("PAIRS", f"index {index} is in {len(hits)} ranges")
    return hits[0]


def load_dependency(path: Path = CUTS_PATH) -> list[dict]:
    """S(e) from dependency.ranges. The k=8 letter partition is not read here."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload["n"] != REFERENCE_N or payload["L"] != REFERENCE_L:
        raise Stop("PAIRS", "cuts.json n or L differs from the reference pin")
    dependency = payload["dependency"]
    sides = {(row["workload"], row["q"], row["e"]): row for row in dependency["sides"]}
    loaded = []
    for spec in EXPECTED:
        key = (spec["workload"], spec["q"], spec["e"])
        row = sides.get(key)
        if row is None:
            raise Stop("PAIRS", f"{spec['name']} is not in dependency.sides")
        if row["i"] != spec["i"]:
            raise Stop("PAIRS", f"{spec['name']} cuts index {row['i']} != {spec['i']}")
        span = range_containing(spec["i"], dependency["ranges"])
        if span != (spec["start"], spec["end"]):
            raise Stop("PAIRS", f"{spec['name']} range {span} is not the dependency pin")
        if J_INDEX - spec["q_index"] != spec["distance"]:
            raise Stop("PAIRS", f"{spec['name']} distance is not 999 minus the query index")
        loaded.append({**spec, "span": span})
    if len(loaded) != 4:
        raise Stop("PAIRS", f"{len(loaded)} pairs")
    return loaded


def record_window(n: int, index: int) -> set[int]:
    """16 records before and 32 records after, excluding the index."""
    if index < 0 or index >= n:
        raise Stop("PAIRS", f"index {index} outside 0..{n - 1}")
    before = set(range(max(0, index - RECORD_BEFORE), index))
    after = set(range(index + 1, min(n, index + 1 + RECORD_AFTER)))
    return before | after


def reduction_table(definition: str = REDUCTION_DEFINITION) -> dict[str, str]:
    groups = definition.split(" ")
    table: dict[str, str] = {}
    for index, group in enumerate(groups):
        label = str(index)
        for letter in group:
            table[letter] = label
    # The DIAMOND map leaves B, J, and Z at 0, the same bucket as A.
    for letter in "BJZ":
        table[letter] = table["A"]
    return table


REDUCTION = reduction_table()


def shape_ones(shape: str) -> tuple[int, ...]:
    if set(shape) - {"0", "1"}:
        raise Stop("MASK", f"shape {shape} is not a 0/1 pattern")
    return tuple(index for index, bit in enumerate(shape) if bit == "1")


def iter_seeds(sequence: str):
    text = sequence.upper()
    length = len(text)
    for shape in SHAPES:
        ones = shape_ones(shape)
        if length < len(shape):
            continue
        for start in range(length - len(shape) + 1):
            letters = []
            masked = False
            for offset in ones:
                letter = text[start + offset]
                if letter in MASK_LETTERS or letter not in REDUCTION:
                    masked = True
                    break
                letters.append(REDUCTION[letter])
            if not masked:
                yield shape, "".join(letters), start


def seed_set(sequence: str) -> set[tuple[str, str]]:
    return {(shape, word) for shape, word, _start in iter_seeds(sequence)}


def multiplicity(records, wanted: set[tuple[str, str]]) -> dict[tuple[str, str], int]:
    counts = {key: 0 for key in wanted}
    for record in records:
        for shape, word, _start in iter_seeds(record[2]):
            key = (shape, word)
            if key in counts:
                counts[key] += 1
    return counts


def choose_seed(seeds: set[tuple[str, str]], w1_counts: dict, se_tables: list[dict]) -> tuple[str, str]:
    if not seeds:
        raise Stop("NO_SEED", "J has no seed under the default patterns")
    if FREQUENCY_CUTOFF is not None:
        raise Stop("MASK", "a frequency cutoff was invented")

    def sort_key(seed: tuple[str, str]):
        total_s = sum(table.get(seed, 0) for table in se_tables)
        return (-w1_counts.get(seed, 0), -total_s, seed)

    return min(seeds, key=sort_key)


def seed_positions(sequence: str, shape: str, word: str) -> list[int]:
    ones = shape_ones(shape)
    found = []
    for got_shape, got_word, start in iter_seeds(sequence):
        if got_shape == shape and got_word == word:
            found.extend(start + offset for offset in ones)
    return sorted(set(found))


def shuffled_residues(sequence: str, seed: int = SHUFFLE_SEED) -> str:
    chars = list(sequence)
    random.Random(seed).shuffle(chars)
    return "".join(chars)


def drawn_residues(length: int, seed: int = SHUFFLE_SEED) -> str:
    generator = random.Random(seed)
    return "".join(generator.choice(AMINO_ACIDS) for _ in range(length))


def mutate_seed(sequence: str, positions: list[int]) -> str:
    chars = list(sequence)
    for index in positions:
        if index < 0 or index >= len(chars):
            raise Stop("MASK", f"seed position {index} outside J")
        chars[index] = "X"
    return "".join(chars)


def query_order(kind: str) -> tuple[str, str]:
    if kind == "index0":
        return ("J", "q")
    if kind in VARIANTS:
        return ("q", "J")
    raise Stop("VARIANT", f"unknown variant {kind}")


def variant_header(kind: str, original_header: str) -> str:
    if kind == "index0":
        return original_header
    if kind == "shuffle":
        return f"{J_ID}_shuffle"
    if kind == "mutate":
        return f"{J_ID}_seedx"
    if kind == "random":
        return f"{J_ID}_random"
    raise Stop("VARIANT", f"unknown variant {kind}")


def prediction_holds(kind: str, stock_line_is_present: bool) -> bool:
    suppressed = not stock_line_is_present
    if kind == "index0":
        return suppressed
    if kind in ("shuffle", "mutate", "random"):
        return not suppressed
    raise Stop("VARIANT", f"unknown variant {kind}")


def score_variant(kind: str, stock_line_is_present: bool) -> dict:
    """Score one finished pair of replicates. A miss is not rerun."""
    holds = prediction_holds(kind, stock_line_is_present)
    return {
        "suppressed": not stock_line_is_present,
        "hit": holds,
        "repaired": False,
    }


def stock_present(body: bytes, stock_line: str) -> bool:
    text = body.decode("utf-8")
    return stock_line in text.splitlines()


def run_grid(specs: list[dict], run_once) -> dict:
    """Stop before the next variant when the two m8 bodies differ."""
    completed = []
    for spec in specs:
        for kind in VARIANTS:
            first = run_once(spec, kind, 0)
            second = run_once(spec, kind, 1)
            if first != second:
                return {
                    "kind": "nondeterminism",
                    "pair": spec["name"],
                    "variant": kind,
                    "sha256": [
                        hashlib.sha256(first).hexdigest(),
                        hashlib.sha256(second).hexdigest(),
                    ],
                    "completed": completed,
                }
            present = stock_present(first, spec["stock_line"])
            scored = score_variant(kind, present)
            absent = None
            if "q" in spec and "e" in spec:
                absent = len(pair_lines(first, spec["q"], spec["e"])) == 0
            completed.append({
                "pair": spec["name"],
                "variant": kind,
                "query_order": list(query_order(kind)),
                "sha256": hashlib.sha256(first).hexdigest(),
                "stock_line_present": present,
                "pair_absent": absent,
                **scored,
            })
    return {"kind": "recorded", "completed": completed}


def read_records(path: Path):
    if os.environ.get("HALO_JCHAR_SELF_CHECK") == "1":
        raise Stop("SELF_CHECK", f"FASTA opened during self-check: {path}")
    refuse_fresh(path)
    return list(fast_update.read_fasta_fast(path))


def pin_file(path: Path, algo: str, expected: str, label: str) -> None:
    refuse_fresh(path)
    if not path.is_file():
        raise Stop("PIN", f"{label} missing: {path}")
    found = digest(path, algo)
    if found != expected:
        raise Stop("PIN", f"{label} {algo} {found}")


def index_ids(records, label: str) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for index, record in enumerate(records):
        ident = record[0]
        if ident in mapping:
            raise Stop("FASTA", f"duplicate {label} id {ident}")
        mapping[ident] = index
    return mapping


def write_fasta(rows: list[tuple[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for header, sequence in rows:
            handle.write(f">{header}\n{sequence}\n")


def write_indexed_fasta(records, indices, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index in indices:
            _ident, header, sequence = records[index]
            handle.write(f">{header}\n{sequence}\n")


def run_proc(argv: list[str], log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False)
    log_path.write_bytes(completed.stderr)
    if completed.returncode != 0:
        tail = completed.stderr[-400:].decode("utf-8", errors="replace")
        raise DiamondFailure(completed.returncode, tail)


def run_blast(argv: list[str], tmp: Path, log_path: Path) -> None:
    ensure_tmpdir(tmp)
    run_proc(argv, log_path)


def require_m8(body: bytes) -> None:
    try:
        text = body.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("M8", "m8 is not utf-8") from exc
    for line in text.splitlines():
        if line and len(line.split("\t")) != 12:
            raise Stop("M8", "m8 line is not twelve fields")


def load_stock_lines(path: Path) -> list[str]:
    pin_file(path, "sha256", STOCK_SHA256, "W1 stock")
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line:
            continue
        if len(line.split("\t")) != 12:
            raise Stop("STOCK", "stock line is not twelve fields")
        lines.append(line)
    return lines


def stock_line_for(lines: list[str], query: str, subject: str) -> str:
    matched = [
        line for line in lines
        if line.split("\t")[0] == query and line.split("\t")[1] == subject
    ]
    if len(matched) != 1:
        raise Stop("STOCK", f"{query} {subject} has {len(matched)} stock lines")
    return matched[0]


def pair_lines(body: bytes, query: str, subject: str) -> list[str]:
    text = body.decode("utf-8")
    found = []
    for line in text.splitlines():
        if not line:
            continue
        columns = line.split("\t")
        if columns[0] == query and columns[1] == subject:
            found.append(line)
    return found


def parse_mask_stats(stderr: str) -> tuple[int, int, int]:
    found = [(int(a), int(b), int(c)) for a, b, c in MASK_LINE.findall(stderr)]
    if not found:
        raise Stop("MASK", "probe stderr has no Masked letters line")
    tantan, seg, motif = found[0]
    if seg != 0 or motif != 0:
        raise Stop("MASK", f"probe masker reported seg {seg} motif {motif}")
    if any(row[0] != tantan for row in found[1:]):
        raise Stop("MASK", "query and reference tantan counts differ")
    return tantan, seg, motif


def read_full_qseq(body: bytes, ident: str) -> str | None:
    if not body.strip():
        return None
    try:
        text = body.decode("utf-8")
    except UnicodeError as exc:
        raise Stop("MASK", "probe m8 is not utf-8") from exc
    sequences = []
    for line in text.splitlines():
        if not line:
            continue
        columns = line.split("\t")
        if len(columns) != 3:
            raise Stop("MASK", "probe m8 is not qseqid, sseqid, full_qseq")
        if columns[0] != ident:
            raise Stop("MASK", f"probe qseqid {columns[0]}")
        sequences.append(columns[2])
    if not sequences:
        return None
    if any(item != sequences[0] for item in sequences):
        raise Stop("MASK", "probe full_qseq disagrees across hits")
    return sequences[0]


def accept_mask(original: str, masked: str, tantan: int) -> None:
    original_u = original.upper()
    if len(masked) != len(original_u):
        raise Stop("MASK", "full_qseq length differs from J")
    if any(character.islower() for character in masked):
        raise Stop("MASK", "full_qseq is soft-masked")
    changed = 0
    for left, right in zip(original_u, masked):
        if left != right:
            if right != "X":
                raise Stop("MASK", "full_qseq changed a residue to something other than X")
            changed += 1
    if tantan < changed:
        raise Stop("MASK", "tantan count is smaller than the X edits")
    original_mask = sum(1 for character in original_u if character in MASK_LETTERS)
    if original_mask == 0 and (tantan != changed or tantan != masked.count("X")):
        raise Stop("MASK", "tantan count does not equal the X edits")


def check_pins(reference, queries, specs: list[dict]) -> tuple[str, str, str]:
    letters = sum(len(record[2]) for record in reference)
    if len(reference) != REFERENCE_N or letters != REFERENCE_L:
        raise Stop("PIN", f"parsed reference n={len(reference)} L={letters}")
    if len(queries) <= J_INDEX:
        raise Stop("PAIRS", f"W1 has {len(queries)} records")
    ident, header, sequence = queries[J_INDEX]
    if ident != J_ID:
        raise Stop("PAIRS", f"W1 index 999 is {ident}")
    if not sequence:
        raise Stop("FASTA", "J is empty")
    query_at = index_ids(queries, "query")
    ref_at = index_ids(reference, "reference")
    for spec in specs:
        if spec["q"] not in query_at or spec["e"] not in ref_at:
            raise Stop("FASTA", f"{spec['name']} id is not in the pinned file")
        if query_at[spec["q"]] != spec["q_index"]:
            raise Stop("PAIRS", f"{spec['name']} q index is {query_at[spec['q']]}")
        if ref_at[spec["e"]] != spec["i"]:
            raise Stop("PAIRS", f"{spec['name']} subject index is {ref_at[spec['e']]}")
        if J_INDEX in record_window(len(queries), spec["q_index"]):
            raise Stop("PAIRS", f"J is inside the record window of {spec['name']}")
    return ident, header, sequence


def shared_report(q_sequence: str, j_seeds: set[tuple[str, str]], w1_counts: dict, se_counts: dict) -> dict:
    shared = seed_set(q_sequence) & j_seeds
    if not shared:
        return {
            "shared_seed_count": 0,
            "max_multiplicity_of_shared_in_w1": None,
            "max_multiplicity_of_shared_in_s": None,
        }
    return {
        "shared_seed_count": len(shared),
        "max_multiplicity_of_shared_in_w1": max(w1_counts[seed] for seed in shared),
        "max_multiplicity_of_shared_in_s": max(se_counts[seed] for seed in shared),
    }


def build_profile(masked: str, tantan: int, seg: int, motif: int, queries, reference, specs, method: str) -> dict:
    j_seeds = seed_set(masked)
    if not j_seeds:
        raise Stop("NO_SEED", "J has no seed under the default patterns")
    w1_counts = multiplicity(queries, j_seeds)
    se_tables = []
    per_s = {}
    shared = []
    for spec in specs:
        members = reference[spec["start"]:spec["end"]]
        counts = multiplicity(members, j_seeds)
        se_tables.append(counts)
        per_s[spec["name"]] = max(counts.values()) if counts else 0
        q_sequence = queries[spec["q_index"]][2]
        shared.append({"pair": spec["name"], "q": spec["q"], **shared_report(q_sequence, j_seeds, w1_counts, counts)})
    chosen = choose_seed(j_seeds, w1_counts, se_tables)
    positions = seed_positions(masked, chosen[0], chosen[1])
    length = len(masked)
    return {
        "id": J_ID,
        "index": J_INDEX,
        "length": length,
        "mask": {
            "algorithm": "tantan",
            "motif_masking": "0",
            "comp_based_stats": "1",
            "method": method,
            "reimplemented": False,
            "tantan_letters": tantan,
            "seg_letters": seg,
            "motif_letters": motif,
            "fraction": {"numerator": tantan, "denominator": length},
        },
        "shapes": list(SHAPES),
        "reduction": REDUCTION_DEFINITION,
        "distinct_seeds": len(j_seeds),
        "max_multiplicity_w1": max(w1_counts.values()),
        "max_multiplicity_s": per_s,
        "frequency_cutoff": FREQUENCY_CUTOFF,
        "frequency_note": "--freq-masking is off. There is no frequency cutoff. Maximum multiplicity is reported.",
        "shared": shared,
        "most_frequent_seed": {
            "shape": chosen[0],
            "word": chosen[1],
            "multiplicity_w1": w1_counts[chosen],
            "positions": positions,
        },
    }


def probe_mask(binary: Path, out: Path, header: str, sequence: str, probes: dict) -> tuple[str, int, int, int]:
    directory = out / "profile"
    fasta = directory / "query.faa"
    database = directory / "db"
    write_fasta([(header, sequence)], fasta)
    run_proc(makedb_argv(binary, fasta, database), directory / "makedb.log")
    tmp = directory / "tmp"
    m8 = directory / "out.m8"
    log_path = directory / "blastp.log"
    argv = probe_argv(binary, database, fasta, m8, tmp)
    probes["n"] = take_probe(probes["n"])
    run_blast(argv, tmp, log_path)
    tantan, seg, motif = parse_mask_stats(log_path.read_text(encoding="utf-8", errors="replace"))
    masked = read_full_qseq(m8.read_bytes(), J_ID)
    if masked is None:
        if tantan != 0:
            raise Stop("MASK", "the single-sequence blastp did not emit full_qseq")
        masked = sequence.upper()
    accept_mask(sequence, masked, tantan)
    return masked, tantan, seg, motif


def shell(out: Path) -> dict:
    return {
        "label": LABEL,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "not_S3": True,
        "open": {"O1": "open", "O8": "open", "O6_global_dependency": "open"},
        "h_e": "not this experiment",
        "outcome": "running",
        "reason": None,
        "output": str(out),
        "budget": {"experimental_blastp": EXPERIMENTAL_BUDGET, "mask_probe": PROBE_BUDGET},
        "frequency_cutoff": FREQUENCY_CUTOFF,
    }


def search(out: Path, binary: Path) -> int:
    require_prediction()
    require_protocol()
    if checkout_refused(os.path.realpath(ROOT)):
        raise Stop("CHECKOUT", "checkout realpath is /scratch1/jjt_373/halo-carc/checkout")
    load_theta()
    specs = load_dependency()
    plan_budget(len(specs), len(VARIANTS), 2)
    out.mkdir(parents=True, exist_ok=True)
    doc = shell(out)
    result_path = out / "result.json"

    def save() -> None:
        write_json(result_path, doc)

    save()
    try:
        pin_file(binary, "sha256", BINARY_SHA256, "binary")
        pin_file(REFERENCE, "md5", REFERENCE_MD5, "reference")
        pin_file(W1, "md5", W1_MD5, "W1 query")
        reference = read_records(REFERENCE)
        queries = read_records(W1)
        _ident, j_header, j_sequence = check_pins(reference, queries, specs)
        stock_lines = load_stock_lines(STOCK)
        for spec in specs:
            spec["stock_line"] = stock_line_for(stock_lines, spec["q"], spec["e"])
        masked, tantan, seg, motif = probe_mask(binary, out, j_header, j_sequence, {"n": 0})
        profile = build_profile(
            masked, tantan, seg, motif, queries, reference, specs,
            "one single-sequence self-blastp; full_qseq for positions; "
            "stderr Masked letters tantan count for the fraction",
        )
        doc["profile"] = profile
        save()
        positions = profile["most_frequent_seed"]["positions"]
        sequences = {
            "index0": j_sequence,
            "shuffle": shuffled_residues(j_sequence),
            "mutate": mutate_seed(j_sequence, positions),
            "random": drawn_residues(len(j_sequence)),
        }
        databases: dict[str, Path] = {}
        experimental = {"n": 0}

        def ensure_db(spec: dict) -> Path:
            name = spec["name"]
            if name in databases:
                return databases[name]
            directory = out / name / "S"
            fasta = directory / "ref.faa"
            database = directory / "db"
            write_indexed_fasta(reference, range(spec["start"], spec["end"]), fasta)
            run_proc(makedb_argv(binary, fasta, database), directory / "makedb.log")
            databases[name] = database
            return database

        def run_once(spec: dict, kind: str, rep: int) -> bytes:
            database = ensure_db(spec)
            cell = out / spec["name"] / kind / f"rep{rep}"
            q_header = queries[spec["q_index"]][1]
            q_sequence = queries[spec["q_index"]][2]
            added = (variant_header(kind, j_header), sequences[kind])
            query_row = (q_header, q_sequence)
            order = query_order(kind)
            rows = [added, query_row] if order == ("J", "q") else [query_row, added]
            query_path = cell / "query.faa"
            write_fasta(rows, query_path)
            out_m8 = cell / "out.m8"
            tmp = cell / "tmp"
            experimental["n"] = take_experimental(experimental["n"])
            run_blast(
                blast_argv(binary, database, query_path, out_m8, tmp),
                tmp,
                cell / "blastp.log",
            )
            body = out_m8.read_bytes()
            require_m8(body)
            return body

        grid = run_grid(specs, run_once)
        doc["experimental_blastp"] = experimental["n"]
        doc["grid"] = grid
        if grid["kind"] == "nondeterminism":
            doc["outcome"] = "nondeterminism"
            doc["reason"] = "replicate difference under --threads 2"
        else:
            doc["outcome"] = "recorded"
            doc["reason"] = None
            doc["misses"] = [row for row in grid["completed"] if row["hit"] is False]
        save()
        return 0
    except Stop as exc:
        doc["outcome"] = exc.outcome
        doc["reason"] = exc.reason
        save()
        raise
    except DiamondFailure as exc:
        doc["outcome"] = "execution_failure"
        doc["reason"] = f"diamond exit {exc.code}"
        doc["tail"] = exc.tail
        save()
        raise


def self_check() -> None:
    """No FASTA and no DIAMOND."""
    os.environ["HALO_JCHAR_SELF_CHECK"] = "1"
    calls = []
    real_run = subprocess.run

    def wrapped(*args, **kwargs):
        calls.append(args)
        raise AssertionError("subprocess during self-check")

    subprocess.run = wrapped
    try:
        source = Path(__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "halo":
                raise AssertionError("the letter-radius walk is called")
            if isinstance(node, ast.FunctionDef) and node.name == "halo":
                raise AssertionError("the letter-radius walk is defined")
        expect("natural" not in inspect.getsource(load_dependency), "loader reads natural k=8")
        expect(FREQUENCY_CUTOFF is None, "a frequency cutoff was invented")
        expect(SHAPES == ("111101110111", "111011010010111"), "default patterns")
        expect(all(shape.count("1") == 10 for shape in SHAPES), "shape weight")
        expect("run_proc" not in call_names(score_variant), "a miss is repaired")
        expect("take_experimental" not in call_names(score_variant), "a miss launches a search")
        blast_source = inspect.getsource(run_blast)
        expect(blast_source.index("ensure_tmpdir") < blast_source.index("run_proc"), "tmpdir follows the process")

        require_prediction()
        require_protocol()
        for sentence in REQUIRED:
            kept = "\n".join(item for item in REQUIRED if item != sentence)
            try:
                require_prediction_text(kept)
            except Stop as exc:
                expect(exc.outcome == "PREDICTION", exc.reason)
            else:
                raise AssertionError(f"a file missing {sentence} was accepted")

        theta = load_theta()
        expect(theta == THETA_NR, "theta drifted")
        argv = blast_argv(Path("diamond"), Path("db"), Path("q.faa"), Path("out.m8"), Path("tmp"))
        expect(argv[argv.index("--dbsize") + 1] == str(DBSIZE), "dbsize")
        expect(argv[argv.index("--tmpdir") + 1] == "tmp", "tmpdir")
        expect(argv[argv.index("--threads") + 1] == "2", "threads")
        expect("full_qseq" not in argv, "experimental outfmt")
        probe = probe_argv(Path("diamond"), Path("db"), Path("j.faa"), Path("out.m8"), Path("tmp"))
        expect("full_qseq" in probe, "probe full_qseq")
        expect(probe[probe.index("--motif-masking") + 1] == "0", "probe motif")
        expect(probe[probe.index("--comp-based-stats") + 1] == "1", "probe cbs")
        made = makedb_argv(Path("diamond"), Path("in.faa"), Path("db"))
        expect("--dbsize" not in made and "-b" not in made and made[1] == "makedb", "makedb")

        expect(checkout_refused(SHARED_CHECKOUT), "shared checkout was allowed")
        expect(not checkout_refused(os.path.realpath(ROOT)), "this checkout was treated as shared")
        try:
            blast_argv(
                Path("diamond"),
                Path("/scratch1/jjt_373/halo-carc/exploratory/workloads-20261120/fasta/GCF_000001405.40_protein.faa.gz"),
                Path("q.faa"), Path("out.m8"), Path("tmp"),
            )
            raise AssertionError("a fresh proteome path was accepted")
        except Stop as exc:
            expect(exc.outcome == "FRESH", exc.reason)

        launched = {"yes": False}
        try:
            take_experimental(EXPERIMENTAL_BUDGET)
            launched["yes"] = True
        except Stop as exc:
            expect(exc.outcome == "BUDGET", exc.reason)
        expect(launched["yes"] is False, "blastp 33 was admitted")
        expect(take_experimental(EXPERIMENTAL_BUDGET - 1) == EXPERIMENTAL_BUDGET, "blastp 32")
        try:
            take_probe(1)
            raise AssertionError("a second probe was admitted")
        except Stop as exc:
            expect(exc.outcome == "BUDGET", exc.reason)
        plan_budget(4, 4, 2)
        try:
            plan_budget(4, 5, 2)
            raise AssertionError("a 40-run plan was accepted")
        except Stop as exc:
            expect(exc.outcome == "BUDGET", exc.reason)

        specs = load_dependency()
        expect(len(specs) == 4, "pair count")
        expect(specs[0]["span"] == (34511, 52799), "CAIB_SHIFL")
        expect(specs[1]["span"] == (34442, 34443), "ATP6_ARTS2")
        expect(specs[2]["span"] == (34510, 34511), "ATP6_CERS5")
        expect(specs[3]["span"] == (64317, 79093), "COX3_MYTED")
        cuts = json.loads(CUTS_PATH.read_text(encoding="utf-8"))
        natural = range_containing(34442, cuts["natural"]["8"]["ranges"])
        expect(specs[1]["span"] != natural, "S(e) fell through to natural k=8")
        for spec in specs:
            window = record_window(1000, spec["q_index"])
            expect(J_INDEX not in window, f"J is inside the window of {spec['name']}")
            expect(len(window & set(range(spec["q_index"] - 16, spec["q_index"]))) == 16, "before")
        expect("halo" not in call_names(record_window), "record window calls the letter walk")

        try:
            read_records(W1)
            raise AssertionError("FASTA was read")
        except Stop as exc:
            expect(exc.outcome == "SELF_CHECK", exc.reason)

        sequence = "ACDEFGHIKLMNPQRSTVWY"
        shuffled = shuffled_residues(sequence)
        drawn = drawn_residues(len(sequence))
        expect(sorted(shuffled) == sorted(sequence), "shuffle is not a permutation")
        expect(len(drawn) == len(sequence), "draw length")
        expect(set(drawn) <= set(AMINO_ACIDS), "draw alphabet")
        expect(drawn == drawn_residues(len(sequence)), "draw is not deterministic")
        other = random.Random(SHUFFLE_SEED)
        chars = list(sequence)
        other.shuffle(chars)
        fresh = random.Random(SHUFFLE_SEED)
        again = "".join(fresh.choice(AMINO_ACIDS) for _ in range(len(sequence)))
        expect(again == drawn, "the draw shares the shuffle generator")
        expect(shuffled_residues("AAAAAB").count("B") == 1, "shuffle dropped a residue")

        ones = shape_ones(SHAPES[0])
        expect(4 not in ones and 0 in ones, "first pattern positions")
        blocked = "X" + "A" * (len(SHAPES[0]) - 1)
        expect(seed_set(blocked) == set(), "a mask letter on a 1 still seeded")
        gapped = "A" * 4 + "X" + "A" * (len(SHAPES[0]) - 5)
        expect((SHAPES[0], "0" * 10) in seed_set(gapped), "a 0-position X dropped the seed")
        expect(REDUCTION["K"] == REDUCTION["R"] != REDUCTION["A"], "murphy10")
        expect(REDUCTION["B"] == REDUCTION["A"], "B bucket")

        positions = seed_positions("A" * len(SHAPES[0]), SHAPES[0], "0" * 10)
        mutated = mutate_seed("A" * len(SHAPES[0]), positions)
        expect(mutated[0] == "X" and mutated[4] == "A", "mutation hit a gap")
        expect(query_order("index0") == ("J", "q"), "index 0 order")
        expect(query_order("shuffle") == ("q", "J"), "shuffle order")
        expect(query_order("mutate") == ("q", "J"), "mutate order")
        expect(query_order("random") == ("q", "J"), "random order")

        chosen = choose_seed(
            {("111101110111", "0000000000"), ("111011010010111", "1111111111")},
            {("111101110111", "0000000000"): 3, ("111011010010111", "1111111111"): 9},
            [{("111101110111", "0000000000"): 4, ("111011010010111", "1111111111"): 1}],
        )
        expect(chosen[1] == "1111111111", "most frequent seed ignored W1")
        tied = choose_seed(
            {("111101110111", "0000000001"), ("111101110111", "0000000000")},
            {("111101110111", "0000000001"): 2, ("111101110111", "0000000000"): 2},
            [{("111101110111", "0000000001"): 1, ("111101110111", "0000000000"): 1}],
        )
        expect(tied[1] == "0000000000", "tie break")

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            created = Path(tmp) / "diamond-tmp"
            ensure_tmpdir(created)
            expect(created.is_dir(), "tmpdir was not created")

        stock = "Q\tE\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0"
        present = (stock + "\n").encode()
        absent = b"Q\tE\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\n"
        names = [spec["name"] for spec in specs]

        def agreeing(body_for):
            seen = []

            def run_once(spec, kind, rep):
                seen.append((spec["name"], kind, rep))
                return body_for(kind)

            return run_once, seen

        def good_body(kind):
            return absent if kind == "index0" else present

        run_once, seen = agreeing(good_body)
        finished = run_grid(
            [{"name": name, "stock_line": stock} for name in names],
            run_once,
        )
        expect(finished["kind"] == "recorded", "grid")
        expect(len(seen) == 32, f"runs {len(seen)}")
        expect(all(row["hit"] is True and row["repaired"] is False for row in finished["completed"]), "hits")
        expect(finished["completed"][0]["suppressed"] is True, "index0")
        expect(finished["completed"][1]["suppressed"] is False, "shuffle")

        def miss_body(kind):
            return absent

        run_once, seen = agreeing(miss_body)
        missed = run_grid(
            [{"name": name, "stock_line": stock} for name in names],
            run_once,
        )
        expect(len(seen) == 32, "a miss stopped the grid")
        expect(missed["completed"][1]["hit"] is False, "shuffle miss")
        expect(missed["completed"][1]["repaired"] is False, "miss was repaired")
        expect(all(row["repaired"] is False for row in missed["completed"]), "repair flag")

        def disagree(spec, kind, rep):
            if kind == "index0" and rep == 1:
                return b"b"
            return b"a"

        stopped_calls = []

        def counting(spec, kind, rep):
            stopped_calls.append((spec["name"], kind, rep))
            return disagree(spec, kind, rep)

        stopped = run_grid(
            [{"name": name, "stock_line": stock} for name in names],
            counting,
        )
        expect(stopped["kind"] == "nondeterminism", "replicate difference did not stop")
        expect(stopped_calls == [(names[0], "index0", 0), (names[0], "index0", 1)], "a later variant ran")
        expect(stopped["completed"] == [], "a nondeterministic cell was scored")

        masked_line = "Masked letters:   tantan: 2  seg: 0  motif: 0\n"
        expect(parse_mask_stats(masked_line) == (2, 0, 0), "tantan field")
        accept_mask("AC", "XX", 2)
        try:
            accept_mask("AC", "AY", 1)
            raise AssertionError("a non-X edit was accepted")
        except Stop as exc:
            expect(exc.outcome == "MASK", exc.reason)
        try:
            parse_mask_stats("Masked letters:   tantan: 1  seg: 3  motif: 0\n")
            raise AssertionError("SEG was accepted as the masker")
        except Stop as exc:
            expect(exc.outcome == "MASK", exc.reason)

        expect(calls == [], "self-check invoked a process")
    finally:
        subprocess.run = real_run
        os.environ.pop("HALO_JCHAR_SELF_CHECK", None)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--self-check":
        try:
            self_check()
        except (Stop, AssertionError) as exc:
            print(f"self-check failed: {exc}", file=sys.stderr)
            return 1
        print("self-check ok")
        return 0
    if len(argv) != 3:
        print(
            "usage: python3 -I carc/qcontext/jchar/driver.py --self-check\n"
            "       python3 -I carc/qcontext/jchar/driver.py OUT DIAMOND",
            file=sys.stderr,
        )
        return 2
    try:
        return search(Path(argv[1]), Path(argv[2]))
    except Stop as exc:
        print(f"{exc.outcome}: {exc.reason}", file=sys.stderr)
        return 2 if exc.outcome in REFUSALS else 1
    except DiamondFailure as exc:
        print(f"diamond exit {exc.code}: {exc.tail}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
