#!/usr/bin/env python3
"""Two S2b flip releases.

Job 14394740 verified the two VHUA_METVO releases and exited 0.
The outcome is edits_remain. That payload has registered false and
run_main false. Both edits have d=1. E1_del deletes the preceding
neighbor. E1_mod keeps that accession and writes the flipping content.
Those edits share one slot, so they are not one file. This file does
not open that job. The measurement, without --verify, is the
registration. Its payload has registered true and run_main true.
The main cells have not run. Halo calls read the Radii sentence.

Not O1, not S3, and not a speed claim.

Usage:
  python3 -I carc/s2b_flip/driver.py --self-check
  python3 -I carc/s2b_flip/driver.py OUT DIAMOND [--verify] [--pairs FILE]
"""
from __future__ import annotations

import hashlib
import inspect
import json
import random
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True

Record = tuple[str, str, str]

LABEL = "S2B_FLIP"
SEED = 20261125
DBSIZE = 209017843
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
BOUNDARY_RESULT = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/boundary-14387494/result.json"
)
CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")
LAYOUTS = (
    ("only", True, True),
    ("after", True, False),
    ("before", False, True),
    ("both", False, False),
)
SIDES = ("before", "after")
FAMILIES = ("delete", "modify")
RELEASES = (
    ("E1_del", "delete", "no_deletion"),
    ("E1_mod", "modify", "no_modified"),
)
SENTENCES = (
    "The deletion release has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "The deletion release without N_E1(delta-minus) gives d > 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "The modification release has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "The modification release without the modified-record rule gives d > 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "A control with d = 0 is UNEXERCISED, not a pass.",
    "The driver does not edit the command and does not rerun the cell.",
)
RHO_BLOCK_LINE = "rho_blocking_total: 0"
_RHO_NAMES = (
    ("before_q", r"(?:rho_before_Q|\\rho_\{\\mathrm\{before\},Q\})"),
    ("after_q", r"(?:rho_after_Q|\\rho_\{\\mathrm\{after\},Q\})"),
    ("before_e", r"(?:rho_before_E|\\rho_\{\\mathrm\{before\},E\})"),
    ("after_e", r"(?:rho_after_E|\\rho_\{\\mathrm\{after\},E\})"),
)

# Present bits, query layout outer, reference layout inner, layout order
# only, after, before, both. Read from BOUNDARY_RESULT. P is the stock line.
GRIDS = {
    "CH10_WOLTR": ("PAPAPPPPPAPAPPPP", "PAPAPAPAPAPAPAPA"),
    "VHUA_METVO": ("AAAAAAAAAAAAAAAA", "AAPPAAPPAAPPAAPP"),
    "ATP6_CERS5": ("PPPPAAAAPPPPAAAA", "PPPPAPAPPPPPAPAP"),
}

PAIRS = (
    {
        "name": "CH10_WOLTR",
        "workload": "TE",
        "q": "WP_001026276.1",
        "e": "sp|Q5GST6|CH10_WOLTR",
        "i": 64316,
    },
    {
        "name": "VHUA_METVO",
        "workload": "TE",
        "q": "WP_000107384.1",
        "e": "sp|Q00407|VHUA_METVO",
        "i": 526587,
    },
    {
        "name": "ATP6_CERS5",
        "workload": "W1",
        "q": "WP_000135625.1",
        "e": "sp|A4WNY6|ATP6_CERS5",
        "i": 34510,
    },
)

# Four proteins per draw, length 100, from the same result file.
# CH10 and ATP6 stay here so the drop can be checked. They are not edits.
PROTEINS = {
    "CH10_WOLTR": {
        0: {
            "e_before": "IIHYQLGQIHPASWRGRKRCVDERTKLHMMADMGPENSGVNKGYSETYTRIFLAVTGWGTSPPGERYNTTNKGMHKYLIERINFTKTCPHRSDISCVPGE",
            "e_after": "NEKSLYLGWYWLNIKHWEVESLCEMGVFLVCPACSDFFREVKTMQSKMCMKFDHVYMSYKPNMHCGYVYQTDRCQPPWLHKYIWVYCFLHTDWQQFARKM",
            "q_before": "KMYYVPFMTYRDNNVANMLYRDHGAYCKIQWLKQIVHCKSNCHCHWICLNAMPYYVATVNGLWLHCTKYRLRMSATQTSDQRTHKNQLQDNRKFTETGGM",
            "q_after": "FWSKWDYYRISCASYNTHIWLYMSCYYVWAEGCHVCNSPEYHRYDGENMMEPNKEYASREFSQSMFLNRPWCADWFTQCHCFMPVIHVTIKGWQKIDIMK",
        },
        1: {
            "e_before": "VIVMEEQVMDMQYFLNGAHSILIQAPHISAEQPMDALRMMIAMHGAMVDSPQLSYGFGERVALMGLHSYRDANNMIWWFKWETQAPAQSATFGNMMCYTR",
            "e_after": "PYWYLVQMTSSIHWWIEALNCWMMNELDRNIRHGRPTILEIQLKLTMKRHYRNAIGPPSSADEMISFVETGAQALQLNAPSATEWQAVYHIRYPALKAVV",
            "q_before": "LDLHPDNNNLDGQMMRYLEHLENMDTVDYMSATQEYMTGKLTKVHRHCPCWMMKIQENLWFHQWIKVHRYQEGKMAALARWFKFASNQAAQSPSVFKATD",
            "q_after": "MKWSQMDWITGTVCTIPNYMWCIRYPKICHGTDIQYARHSWGICCSPWAGSQEGIVSSSANVPWKLWQGRPGKDPMQFPMMRWWFKIKPFSFLSTNSHID",
        },
    },
    "VHUA_METVO": {
        0: {
            "e_before": "GYNQAIGEFTDPLFEPQPQYNDFQAQSWGSLICPPEYAVQTKRGPWFCDEHGPMCKNMLHCKDVCVLPRRGCSPFTDNPMDCPMWWPIQEFIMFDHILAL",
            "e_after": "AYVWGYWNPPRVNFQNRMKDPLINQMHMNQWRRFKCRLAFGLEHWKLTCGVVDLFPRAYHNVWSIWICHKLKRNDKRPSMRGTEVGVKATGCEWFGGTQV",
            "q_before": "KDDLVWIENRLLGTKESKWCISPARVVLRKATHDRAANPPEEPCNIPPQKGLPNPMQRMCCIWEITITEETTPMYDGRLRIDVWMECTCKFVDLSNNHEV",
            "q_after": "NDAQHVESNEGWCMHRNNGGDWPAIFSWQGKMNTVRRLCTDLFATAIFKEGPTCWCNQSHWQTCHNCENFPIYYHWTDIAHGFHKTPWHVVLYRMSDMMC",
        },
        1: {
            "e_before": "YVLFREWHYCVYQRCWSQGNMHGTAVSHTHQNSYQQVDERNLTRHWAHYVLRRKDHRWYNKYEWCCQAAHHITCCTFQWYQHWQVCAVEWWLSDKATYSR",
            "e_after": "YSSNFVEERYPSGGLKQIYQMYETYMMVYKIQYVPDRYLQIQLRRESGMCINQSMKWYMCTQCFQAYQPDAGCKKQFCKNVKLHQQPIKTHMLQWWKYQM",
            "q_before": "KDAPVPARRIPFQEFEKEFWYAPMELIVTAVRAHRHHHHFEMKYIEDTHFFEFWMSWNQDWFNHQCAMIWQQSDREGTHTATINIYTFNFHGCKWTSIFM",
            "q_after": "YNWGGYVFSKQVIAFCGQRQRIDYAQYNEGRLVCEMQDMCVSYADEPWWNPQCKDVWGPSMKETNQCWGEVNISEYSQEIHCPCGLLFKCKTFRSEDRPR",
        },
    },
    "ATP6_CERS5": {
        0: {
            "e_before": "CMISQVSCHINKQYHVLNMNSDHNQCYNEAFYSQVPFEQKFKYYPAAPEWGPVLLITMKWRMINYKMIMCNTSKQCHHWQSDCWLLLHPFHTCIRCYDDS",
            "e_after": "VVQKGWDGFNLMEFEMTEMLWSQMADIQIMAMAPTTNMSPWELGKDIEEPQGGTGCGRLVQVNHHTFQCDWHFYFVAWKKELDIETKWNGEDAKWFAFMG",
            "q_before": "FYKIARQWFKQFDECNFTNCKGKHERGAERPNQIQHRTFYGTFDAPPGKQGEMLSYYNSRMQGQAPHKVAIMSHWQKIGQLYFYGPMAGIACKSNHKIFV",
            "q_after": "AAKWNSMHLWRCDIADLPEFCFILHRWPDQHFAETVDNQLEFFRYGRCYTLVYDHDSGFSVEFLSGDFEQCSKDYKWIEPQKSCAGPVLWKQEPAIVRRC",
        },
        1: {
            "e_before": "DLTDIEWRPEIAHRRVGTKILDPGAEGNAHSENNLIDKSFCVVGKSQWVNQTVVTMIYWLNWYVVIFAAEVLMAYDMWYYNGKRPVMHVEATINNVRNAK",
            "e_after": "QHHVMQQIQGTGVSEMQGSQRQWYETFRCGLKQAWAQSMPRLYCDMFVVNIITPEDAYMNKCQHSPCIICIRFNAQTAFIEEATLFHMISDMEEGNSKEW",
            "q_before": "LGPNGEQHHMGQCLKDWSQNMKQPLHLPHSMQCQGGPIYSNMNCFLHQRPRYDTYHHVCWPQTCMTAAGRGTLLQQFNKLHMYQICYHQKPCKLNFQPGQ",
            "q_after": "TWPNNSYAQVPGNTGLWNAGNGGRFWREHMVSMFANWSTRSNCEAYDVAYLNATGYSDFHYLIQTAQYLLWFINCNLHSTPKILGWYAGQMPDTQKPHHK",
        },
    },
}


def install_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    entries = [str(root), str(root / "engineering"), str(root / "halo")]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries
    return root


ROOT = install_path()

import fast_update  # noqa: E402
from carc.s2b import driver as s2b  # noqa: E402


@dataclass(frozen=True)
class Edit:
    kind: str
    name: str
    workload: str
    q: str
    e: str
    e_index: int
    side: str
    neighbor_index: int
    content: str
    flip_accession: str
    removing: int | None
    cells: tuple
    release: str
    neighbor_accession: str = ""


@dataclass(frozen=True)
class Plan:
    cells: tuple
    query_only: tuple
    deletes: tuple
    modifies: tuple


@dataclass(frozen=True)
class Radii:
    before_q: int
    after_q: int
    before_e: int
    after_e: int
    sentence_sha256: str


def refuse_checkout(path: Path) -> None:
    if path == SHARED or (SHARED.exists() and path.resolve() == SHARED.resolve()):
        raise s2b.Invalid("refusing to run from the shared checkout")


def require_prediction(path: Path) -> None:
    if not path.is_file():
        raise s2b.Invalid(f"PREDICTION.md is required: {path}")
    text = path.read_text(encoding="utf-8")
    missing = [sentence for sentence in SENTENCES if sentence not in text]
    if missing:
        raise s2b.Invalid("PREDICTION.md is missing a committed sentence: " + missing[0])


def context_path() -> Path:
    return ROOT / CONTEXT_RELATIVE


def review_path() -> Path:
    return ROOT / REVIEW_RELATIVE


def _named_radius(sentence: str, name: str) -> int | None:
    found = re.findall(name + r"(?![A-Za-z0-9_])\s*=\s*([1-9][0-9]*)", sentence)
    if len(found) != 1:
        return None
    return int(found[0])


def radii_from_text(text: str) -> Radii | None:
    """Four integers from the one sentence that names all four radii."""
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
    return Radii(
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
    """True when the last rho_blocking_total line is exactly zero."""
    lines = review_lines(text)
    return bool(lines) and lines[-1] == RHO_BLOCK_LINE


def require_radii() -> Radii:
    """Read the Radii sentence and require the last rho_blocking_total line to be 0."""
    context = context_path()
    review = review_path()
    if not context.is_file():
        raise s2b.Invalid(f"Radii sentence file is missing: {context}")
    if not review.is_file():
        raise s2b.Invalid(f"review file is missing: {review}")
    radii = radii_from_text(context.read_text(encoding="utf-8"))
    if radii is None:
        raise s2b.Invalid(
            "research/phase2/CONTEXT_SOURCE.md does not contain one Radii sentence "
            "naming rho_before_Q, rho_after_Q, rho_before_E, and rho_after_E"
        )
    if not review_accepts(review.read_text(encoding="utf-8")):
        raise s2b.Invalid(
            "research/phase2/REVIEW_CONTEXT.md last rho_blocking_total line is not "
            "rho_blocking_total: 0"
        )
    return radii


def radii_fields(radii: Radii) -> dict[str, int | str]:
    return {
        "before_q": radii.before_q,
        "after_q": radii.after_q,
        "before_e": radii.before_e,
        "after_e": radii.after_e,
        "source": "research/phase2/CONTEXT_SOURCE.md Radii sentence",
        "sentence_sha256": radii.sentence_sha256,
    }


def create_tmpdir(path: Path) -> None:
    """Job 14384614 passed --tmpdir of a directory that did not exist."""
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise s2b.Execution(f"tmpdir was not created: {path}")


def run_diamond(binary: Path, argv: list[str], log_path: Path) -> tuple[str, float]:
    if argv.count("--tmpdir") != 1:
        raise s2b.Execution("DIAMOND argv does not carry one --tmpdir")
    tmp = Path(argv[argv.index("--tmpdir") + 1])
    create_tmpdir(tmp)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    proc = subprocess.run(
        [str(binary), *argv],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    wall = time.perf_counter() - started
    log_path.write_bytes(proc.stderr)
    if proc.returncode != 0:
        tail = proc.stderr[-2000:].decode("utf-8", "replace")
        raise s2b.Execution(f"{argv[0]} exited {proc.returncode}: {tail}")
    return proc.stderr.decode("utf-8", "replace"), wall


def makedb_argv(fasta: Path, database: Path, tmp: Path) -> list[str]:
    argv = [
        "makedb",
        "--in",
        str(fasta),
        "--db",
        str(database),
        "--threads",
        "8",
        "--tmpdir",
        str(tmp),
    ]
    if "--dbsize" in argv or "-b" in argv or argv.count("--tmpdir") != 1:
        raise s2b.Execution("makedb argv changed")
    if argv[argv.index("--threads") + 1] != "8":
        raise s2b.Execution("makedb dropped --threads 8")
    return argv


def makedb(binary: Path, fasta: Path, database: Path, tmp: Path, log_path: Path) -> float:
    _log, wall = run_diamond(binary, makedb_argv(fasta, database, tmp), log_path)
    written = database.with_suffix(".dmnd")
    alternate = Path(str(database) + ".dmnd")
    if not written.is_file() and not alternate.is_file():
        raise s2b.Execution(f"makedb did not write {database}.dmnd")
    return wall


def ensure_database(
    binary: Path,
    fasta: Path,
    database: Path,
    tmp: Path,
    log_path: Path,
    cache: dict[Path, float],
) -> float:
    if database in cache:
        return cache[database]
    wall = makedb(binary, fasta, database, tmp, log_path)
    cache[database] = wall
    return wall


def search(
    binary: Path,
    database: Path,
    query: Path,
    out: Path,
    tmp: Path,
    *,
    dbsize: int | None,
    db_letters: int,
    query_letters: int,
    tag: str,
) -> tuple[bytes, float]:
    s2b.contract.check_preconditions(db_letters, query_letters, tag)
    s2b.require_db_fence(db_letters, tag)
    argv = s2b.blast_argv(database, query, out, tmp, dbsize=dbsize)
    if argv.count("--tmpdir") != 1:
        raise s2b.Execution(f"{tag}: blastp dropped --tmpdir")
    if dbsize is None and "--dbsize" in argv:
        raise s2b.Execution(f"{tag}: stock argv carries --dbsize")
    if dbsize is not None and argv[argv.index("--dbsize") + 1] != str(dbsize):
        raise s2b.Execution(f"{tag}: --dbsize drifted")
    log, wall = run_diamond(binary, argv, out.with_suffix(".log"))
    s2b.contract.check_log(log, tag)
    return out.read_bytes(), wall


def layout_index(name: str) -> int:
    for index, (layout, _first, _last) in enumerate(LAYOUTS):
        if layout == name:
            return index
    raise s2b.Invalid(f"layout {name} is not one of the four")


def placed(first: bool, last: bool) -> tuple[str, ...]:
    slots = []
    if not first:
        slots.append("before")
    if not last:
        slots.append("after")
    return tuple(slots)


def name_of(slots: tuple[str, ...] | list[str]) -> str:
    got = tuple(slots)
    if got == ():
        return "only"
    if got == ("before",):
        return "before"
    if got == ("after",):
        return "after"
    if set(got) == {"before", "after"}:
        return "both"
    raise s2b.Invalid(f"slots {got} are not a layout")


def _bits(text: str) -> tuple[bool, ...]:
    if len(text) != 16 or any(char not in "PA" for char in text):
        raise s2b.Invalid("a draw grid is not 16 present-bits")
    return tuple(char == "P" for char in text)


def necessary_slots(grids: tuple, qi: int, ei: int, axis: str) -> tuple[str, ...]:
    """A placed slot is necessary when dropping it makes the two draws agree."""
    index = qi if axis == "q" else ei
    _name, first, last = LAYOUTS[index]
    slots = placed(first, last)
    kept = []
    for slot in slots:
        reduced = tuple(item for item in slots if item != slot)
        new_i = layout_index(name_of(reduced))
        if axis == "q":
            left, right = grids[0][new_i * 4 + ei], grids[1][new_i * 4 + ei]
        else:
            left, right = grids[0][qi * 4 + new_i], grids[1][qi * 4 + new_i]
        if left == right:
            kept.append(slot)
    return tuple(kept)


def flipping_cells() -> tuple[dict, ...]:
    """Layout cells whose two r draws disagree. The releases keep VHUA only."""
    cells = []
    for pair in PAIRS:
        grids = tuple(_bits(GRIDS[pair["name"]][draw]) for draw in (0, 1))
        for qi, (q_name, q_first, q_last) in enumerate(LAYOUTS):
            for ei, (e_name, e_first, e_last) in enumerate(LAYOUTS):
                bit0 = grids[0][qi * 4 + ei]
                bit1 = grids[1][qi * 4 + ei]
                if bit0 == bit1:
                    continue
                removing = 0 if not bit0 else 1
                cells.append({
                    "name": pair["name"],
                    "workload": pair["workload"],
                    "q": pair["q"],
                    "e": pair["e"],
                    "i": pair["i"],
                    "q_layout": q_name,
                    "e_layout": e_name,
                    "removing": removing,
                    "q_placed": placed(q_first, q_last),
                    "e_placed": placed(e_first, e_last),
                    "q_necessary": necessary_slots(grids, qi, ei, "q"),
                    "e_necessary": necessary_slots(grids, qi, ei, "e"),
                })
    return tuple(cells)


def _content(name: str, removing: int, side: str) -> str:
    return PROTEINS[name][removing]["e_" + side]


def configurations(cells: tuple[dict, ...]) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    """One reference configuration per (e, necessary side). Query-only cells are held."""
    configs: list[dict] = []
    seen: dict[tuple[str, str], int] = {}
    held: list[dict] = []
    for cell in cells:
        if not cell["e_necessary"]:
            held.append(cell)
            continue
        for side in cell["e_necessary"]:
            content = _content(cell["name"], cell["removing"], side)
            key = (cell["name"], side)
            if key not in seen:
                seen[key] = len(configs)
                configs.append({
                    "name": cell["name"],
                    "workload": cell["workload"],
                    "q": cell["q"],
                    "e": cell["e"],
                    "i": cell["i"],
                    "side": side,
                    "removing": cell["removing"],
                    "content": content,
                    "cells": [cell],
                })
                continue
            current = configs[seen[key]]
            if current["content"] != content or current["removing"] != cell["removing"]:
                raise s2b.Invalid(f"{cell['name']} {side} does not have one flipping content")
            current["cells"].append(cell)
    frozen = []
    for config in configs:
        frozen.append({**config, "cells": tuple(config["cells"])})
    return tuple(frozen), tuple(held)


def vhua_cells() -> tuple[dict, ...]:
    cells = tuple(cell for cell in flipping_cells() if cell["name"] == "VHUA_METVO")
    if len(cells) != 8:
        raise s2b.Invalid("VHUA cell count is not 8")
    return cells


def neighbor_index(e_index: int, side: str) -> int:
    if side not in SIDES:
        raise s2b.Invalid(f"side {side} is not before or after")
    return e_index - 1 if side == "before" else e_index + 1


def make_edit(config: dict, kind: str) -> Edit:
    if kind not in FAMILIES:
        raise s2b.Invalid(f"kind {kind} is not a family")
    index = neighbor_index(config["i"], config["side"])
    if index < 0 or index == config["i"]:
        raise s2b.Invalid(f"{config['name']} has no neighbor on {config['side']}")
    cells = tuple(
        f"{cell['name']}|{cell['q_layout']}|{cell['e_layout']}"
        for cell in config["cells"]
    )
    release = "E1_del" if kind == "delete" else "E1_mod"
    return Edit(
        kind=kind,
        name=config["name"],
        workload=config["workload"],
        q=config["q"],
        e=config["e"],
        e_index=config["i"],
        side=config["side"],
        neighbor_index=index,
        content=config["content"],
        flip_accession=f"syn|{SEED}|{config['name']}|{config['side']}",
        removing=config.get("removing"),
        cells=cells,
        release=release,
    )


def _require_text(item: dict, key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value:
        raise s2b.Invalid(f"extra pair is missing {key}")
    return value


def load_extra(path: Path | None, rng: random.Random) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    """One reference flip joins the release of its kind. Absent means none."""
    if path is None:
        return (), ()
    if not path.is_file():
        raise s2b.Invalid(f"extra pairs missing: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise s2b.Invalid("extra pairs are not a list")
    configs = []
    held = []
    for item in data:
        if not isinstance(item, dict):
            raise s2b.Invalid("an extra pair is not an object")
        name = _require_text(item, "name")
        workload = _require_text(item, "workload")
        if workload not in {"TE", "W1"}:
            raise s2b.Invalid(f"{name} workload is not TE or W1")
        q = _require_text(item, "q")
        e = _require_text(item, "e")
        index = item.get("i")
        if type(index) is not int:
            raise s2b.Invalid(f"{name} index is not an integer")
        axis = _require_text(item, "axis")
        if axis == "query":
            held.append({
                "name": name,
                "workload": workload,
                "q": q,
                "e": e,
                "i": index,
                "q_layout": "extra",
                "e_layout": "extra",
                "removing": None,
                "q_placed": (),
                "e_placed": (),
                "q_necessary": ("query",),
                "e_necessary": (),
            })
            continue
        if axis != "reference":
            raise s2b.Invalid(f"{name} axis is not reference or query")
        kind = item.get("kind")
        if kind not in FAMILIES:
            raise s2b.Invalid(f"{name} kind is not delete or modify")
        content = _require_text(item, "content")
        if any(letter not in ALPHABET for letter in content):
            raise s2b.Invalid(f"{name} content is not the amino-acid alphabet")
        side = item.get("side")
        if side is not None:
            if side not in SIDES:
                raise s2b.Invalid(f"{name} side is not before or after")
        else:
            sides = item.get("sides")
            if not isinstance(sides, list) or not sides:
                raise s2b.Invalid(f"{name} does not determine a side")
            if any(entry not in SIDES for entry in sides):
                raise s2b.Invalid(f"{name} sides are not before or after")
            side = sides[0] if len(sides) == 1 else rng.choice(tuple(sides))
        configs.append({
            "name": name,
            "workload": workload,
            "q": q,
            "e": e,
            "i": index,
            "side": side,
            "removing": None,
            "content": content,
            "kind": kind,
            "cells": ({
                "name": name,
                "q_layout": "extra",
                "e_layout": side,
            },),
        })
    return tuple(configs), tuple(held)


def _refuse_shared_slot(edits: list[Edit], label: str) -> None:
    neighbors = [edit.neighbor_index for edit in edits]
    if len(neighbors) != len(set(neighbors)):
        raise s2b.Invalid(f"{label} has two edits on one neighbor")
    if any(edit.neighbor_index == edit.e_index for edit in edits):
        raise s2b.Invalid(f"{label} targets e")


def build_plan(extra: Path | None, rng: random.Random | None = None) -> Plan:
    """VHUA in both releases. An extra flip joins only the release of its kind."""
    if rng is None:
        rng = random.Random(SEED)
    if type(rng) is not random.Random:
        raise TypeError("the generator must be random.Random")
    started = rng.getstate()
    cells = vhua_cells()
    configs, held = configurations(cells)
    if held or len(configs) != 1 or configs[0]["side"] != "before":
        raise s2b.Invalid("VHUA is not the preceding-neighbor configuration")
    extra_configs, extra_held = load_extra(extra, rng)
    if extra is None and rng.getstate() != started:
        raise s2b.Invalid("the VHUA releases drew the generator")
    deletes = [make_edit(configs[0], "delete")]
    modifies = [make_edit(configs[0], "modify")]
    for config in extra_configs:
        edit = make_edit(config, config["kind"])
        if edit.kind == "delete":
            deletes.append(edit)
        else:
            modifies.append(edit)
    _refuse_shared_slot(deletes, "E1_del")
    _refuse_shared_slot(modifies, "E1_mod")
    return Plan(cells, extra_held, tuple(deletes), tuple(modifies))


def release_edits(plan: Plan, release: str) -> tuple[Edit, ...]:
    if release == "E1_del":
        return plan.deletes
    if release == "E1_mod":
        return plan.modifies
    raise s2b.Invalid(f"release {release} is not E1_del or E1_mod")


def letter_halo(entries, seeds: set[int], before: int, after: int) -> set[int]:
    """fast_update.halo at the radii that were passed in. Empty seeds are not a call."""
    if not seeds:
        return set()
    return set(fast_update.halo(entries, set(seeds), before, after))


def deletion_neighborhood(partition: s2b.Partition, radii: Radii) -> set[int]:
    """Reference halo around each deletion site's nearest preceding retained record."""
    mapped = {
        s2b.map_site(partition.old, site, partition.retained, partition.index_new)
        for site in partition.delta_minus
    }
    return letter_halo(partition.new, mapped, radii.before_e, radii.after_e)


def discovery_set(partition: s2b.Partition, mode: str, radii: Radii) -> set[int]:
    """Delta-plus, its reference halo, and, unless omitted, the deletion neighborhood."""
    if mode not in {"main", "no_deletion"}:
        raise s2b.Execution(f"discovery mode {mode} is not main or no_deletion")
    plus = set(partition.delta_plus)
    found = set(plus)
    found |= letter_halo(partition.new, plus, radii.before_e, radii.after_e)
    if mode != "no_deletion":
        found |= deletion_neighborhood(partition, radii)
    return found


def delta_q(old: list[Record], new: list[Record], radii: Radii) -> set[int]:
    """Changed queries, plus unchanged queries in the query-radius halo."""
    if len({record[0] for record in old}) != len(old):
        raise s2b.Invalid("duplicate accession in Q0")
    if len({record[0] for record in new}) != len(new):
        raise s2b.Invalid("duplicate accession in Q1")
    hash_old = {record[0]: s2b.identity_of(record)[1] for record in old}
    added: set[int] = set()
    modified: set[int] = set()
    unchanged: set[int] = set()
    for index, record in enumerate(new):
        accession, digest = s2b.identity_of(record)
        previous = hash_old.get(accession)
        if previous is None:
            added.add(index)
        elif previous != digest:
            modified.add(index)
        else:
            unchanged.add(index)
    changed = added | modified
    if not changed:
        return set()
    nearby = letter_halo(new, changed, radii.before_q, radii.after_q) & unchanged
    return changed | nearby


def bind_edit(reference: list[Record], edit: Edit) -> Edit:
    if not 0 <= edit.e_index < len(reference):
        raise s2b.Invalid(f"{edit.name} index {edit.e_index} is outside E0")
    if reference[edit.e_index][0] != edit.e:
        raise s2b.Invalid(
            f"{edit.name} index {edit.e_index} is {reference[edit.e_index][0]}"
        )
    if not 0 <= edit.neighbor_index < len(reference):
        raise s2b.Invalid(f"{edit.name} neighbor {edit.neighbor_index} is outside E0")
    accession, _header, sequence = reference[edit.neighbor_index]
    if accession == edit.e:
        raise s2b.Invalid(f"{edit.name} neighbor is e")
    if sequence == edit.content:
        raise s2b.Invalid(f"{edit.name} neighbor sequence is already the flipping content")
    if any(record[0] == edit.flip_accession for record in reference):
        raise s2b.Invalid(f"{edit.flip_accession} is already in E0")
    return Edit(
        kind=edit.kind,
        name=edit.name,
        workload=edit.workload,
        q=edit.q,
        e=edit.e,
        e_index=edit.e_index,
        side=edit.side,
        neighbor_index=edit.neighbor_index,
        content=edit.content,
        flip_accession=edit.flip_accession,
        removing=edit.removing,
        cells=edit.cells,
        release=edit.release,
        neighbor_accession=accession,
    )


def apply_edits(reference: list[Record], edits: tuple[Edit, ...] | list[Edit]) -> list[Record]:
    """One release. A deletion writes the flipping record. A modification keeps the accession."""
    by_index: dict[int, Edit] = {}
    for edit in edits:
        if edit.neighbor_index in by_index:
            raise s2b.Execution(f"{edit.name} shares a neighbor index")
        if edit.neighbor_index == edit.e_index:
            raise s2b.Execution(f"{edit.name} targets e")
        if edit.kind not in FAMILIES:
            raise s2b.Execution(f"unknown edit kind {edit.kind}")
        by_index[edit.neighbor_index] = edit
    built: list[Record] = []
    for index, record in enumerate(reference):
        edit = by_index.get(index)
        if edit is None:
            built.append(record)
            continue
        if edit.kind == "modify":
            built.append((record[0], record[1], edit.content))
            continue
        built.append((edit.flip_accession, edit.flip_accession, edit.content))
    if len(built) != len(reference):
        raise s2b.Execution("an edit changed n")
    return built


def query_proteins() -> set[str]:
    found = set()
    for draws in PROTEINS.values():
        for draw in draws.values():
            found.add(draw["q_before"])
            found.add(draw["q_after"])
    return found


def validate_release(reference: list[Record], edited: list[Record], bound: list[Edit]) -> None:
    forbidden = query_proteins()
    present = {record[0] for record in edited}
    if len(edited) != len(reference):
        raise s2b.Execution("an edit changed n")
    for edit in bound:
        slot = edited[edit.neighbor_index]
        if edit.kind == "modify":
            if slot[0] != edit.neighbor_accession or slot[1] != reference[edit.neighbor_index][1]:
                raise s2b.Execution(f"{edit.name} did not keep the neighbor accession")
            if slot[2] != edit.content:
                raise s2b.Execution(f"{edit.name} sequence is not the flipping content")
        else:
            if slot[0] != edit.flip_accession or slot[2] != edit.content:
                raise s2b.Execution(f"{edit.name} did not put the flipping record at the neighbor")
            if edit.neighbor_accession in present:
                raise s2b.Execution(f"{edit.name} deleted accession is still in E1")
        if edited[edit.e_index] != reference[edit.e_index]:
            raise s2b.Execution(f"{edit.name} changed e")
        if abs(edit.e_index - edit.neighbor_index) != 1:
            raise s2b.Execution(f"{edit.name} neighbor is not adjacent to e")
        if edit.content in forbidden:
            raise s2b.Execution("a query protein was written next to e")


def render_manifest(plan: Plan, bound: list[Edit]) -> str:
    lines = [
        "# E1_del and E1_mod",
        "",
        f"Boundary cells read from {BOUNDARY_RESULT}.",
        "CH10_WOLTR and ATP6_CERS5 are not in either release.",
        "Extra pairs are included only when a file was passed, each in the release of its kind.",
        f"Seed {SEED}. One release does not hold both VHUA edits.",
        "",
        "name\tq_layout\te_layout\tremoving_draw\treference_placed\tquery_placed\tflipping_reference\tflipping_query",
    ]
    for cell in plan.cells:
        lines.append(
            "\t".join([
                cell["name"],
                cell["q_layout"],
                cell["e_layout"],
                str(cell["removing"]),
                ",".join(cell["e_placed"]),
                ",".join(cell["q_placed"]),
                ",".join(cell["e_necessary"]),
                ",".join(cell["q_necessary"]),
            ])
        )
    for cell in plan.query_only:
        lines.append(
            "\t".join([
                cell["name"],
                str(cell.get("q_layout", "extra")),
                str(cell.get("e_layout", "extra")),
                "",
                "",
                "query",
                "",
                "query",
            ])
        )
    lines.extend(["", "index\taccession\tkind\ttarget\tside\trelease"])
    for edit in bound:
        lines.append(
            f"{edit.neighbor_index}\t{edit.neighbor_accession}\t{edit.kind}\t{edit.name}\t{edit.side}\t{edit.release}"
        )
    lines.append("")
    return "\n".join(lines)


def pair_body(body: bytes, query: str, subject: str) -> bytes:
    kept = []
    for line in s2b.compare.lines_of(body):
        qseqid, sseqid = s2b.compare.pair_of(line)
        if qseqid == query and sseqid == subject:
            kept.append(line)
    return "".join(f"{line}\n" for line in kept).encode("utf-8")


def pair_d(stock: bytes, candidate: bytes, query: str, subject: str) -> int:
    return s2b.compare.multiset_delta(
        pair_body(stock, query, subject),
        pair_body(candidate, query, subject),
    )["d"]


def score_verification(family_results: list[tuple[Edit, int]], query_only: tuple[dict, ...]) -> dict:
    """Drop an edit whose pair line did not change. Do not start the main cells."""
    rows = []
    for cell in query_only:
        rows.append({
            "name": cell["name"],
            "kind": None,
            "side": None,
            "release": None,
            "d": 0,
            "reason": "query_neighbor",
            "verified": False,
        })
    for edit, value in family_results:
        if type(value) is not int or value < 0:
            raise s2b.Execution(f"pair d is not a count: {value!r}")
        changed = value > 0
        rows.append({
            "name": edit.name,
            "kind": edit.kind,
            "side": edit.side,
            "release": edit.release,
            "q": edit.q,
            "e": edit.e,
            "d": value,
            "reason": None if changed else "line_unchanged",
            "verified": changed,
        })
    survived = [row for row in rows if row["verified"]]
    return {
        "outcome": "edits_remain" if survived else "UNCONSTRUCTIBLE",
        "run_main": False,
        "rows": rows,
        "dropped": [row for row in rows if not row["verified"]],
        "survived": survived,
    }


def control_outcome(values: list[int]) -> str:
    if not values:
        raise s2b.Execution("control has no score")
    for value in values:
        if type(value) is not int or value < 0:
            raise s2b.Execution(f"control d is not a count: {value!r}")
    if any(value == 0 for value in values):
        return "UNEXERCISED"
    return "exercised"


def write_result(path: Path, payload: dict) -> None:
    if any("speed" in key and key != "speed_claim" for key in payload):
        raise s2b.Execution("result carries a speed field")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def base_payload(outcome: str, *, registered: bool) -> dict:
    """Verification passes registered false. The measurement passes true."""
    return {
        "label": LABEL,
        "registered": registered,
        "development_data": True,
        "development_exact_is_o1": False,
        "exact_is_not_O1": True,
        "s3": False,
        "speed_claim": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "outcome": outcome,
        "source_commit": s2b.SOURCE_COMMIT,
        "seed": SEED,
    }


def load_inputs() -> tuple[list[Record], int, int, list[tuple[str, Path, list[Record]]]]:
    reference = s2b.load_checked(s2b.E1_PATH, s2b.E1_MD5, "E0")
    n_ref = len(reference)
    l_ref = s2b.letter_total(reference)
    if n_ref != s2b.E1_N or l_ref != s2b.E1_L:
        raise s2b.Invalid(f"E0 n {n_ref} L {l_ref} != {s2b.E1_N} {s2b.E1_L}")
    workloads = []
    for name, path, md5 in s2b.WORKLOADS:
        records = s2b.load_checked(path, md5, name)
        if not records:
            raise s2b.Invalid(f"{name} has no records")
        workloads.append((name, path, records))
    return reference, l_ref, n_ref, workloads


def pin_binary(binary: Path) -> None:
    if not binary.is_file():
        raise s2b.Invalid(f"binary missing: {binary}")
    found = s2b.file_sha256(binary)
    if found != s2b.BINARY_SHA256:
        raise s2b.Invalid(f"binary sha256 {found} != {s2b.BINARY_SHA256}")


def find_query(records: list[Record], accession: str, name: str) -> Record:
    hits = [record for record in records if record[0] == accession]
    if len(hits) != 1:
        raise s2b.Invalid(f"{name} query {accession} occurs {len(hits)} times")
    return hits[0]


def one_cell(
    *,
    binary: Path,
    out: Path,
    workload: str,
    mode: str,
    radii: Radii,
    e0: list[Record],
    e1: list[Record],
    queries: list[Record],
    l1: int,
    e1_db: Path,
    stock_old: bytes,
    stock_new: bytes,
    db_cache: dict[Path, float],
) -> dict:
    blinded = mode == "no_modified"
    partition = s2b.Partition(e0, e1, modifications_are_retained=blinded)
    changed = delta_q(queries, queries, radii)
    directory = out / workload / mode
    directory.mkdir(parents=True, exist_ok=True)
    e1_ids = {record[0] for record in e1}
    timings: list[dict] = []
    disc_mode = "no_deletion" if mode == "no_deletion" else "main"
    disc_idx = sorted(discovery_set(partition, disc_mode, radii))
    if l1 != s2b.letter_total(e1):
        raise s2b.Execution("discovery dbsize is not the counted L(E1)")

    if changed:
        full_query = directory / "deltaq.faa"
        s2b.write_fasta(queries, sorted(changed), full_query)
        body, wall = search(
            binary,
            e1_db,
            full_query,
            directory / "deltaq.m8",
            directory / "deltaq_tmp",
            dbsize=l1,
            db_letters=s2b.letter_total(e1),
            query_letters=s2b.letter_total(queries, sorted(changed)),
            tag=f"{workload} {mode} deltaq",
        )
        timings.append({"step": "deltaq", "wall_s": wall})
        full_targets = s2b.targets_of(body, e1_ids)
    else:
        full_targets = {}

    rest = [index for index in range(len(queries)) if index not in changed]
    if disc_idx and rest:
        disc_letters = s2b.letter_total(e1, disc_idx)
        s2b.require_db_fence(disc_letters, f"{workload} {mode} discovery")
        disc_fa = directory / "disc.faa"
        s2b.write_fasta(e1, disc_idx, disc_fa)
        disc_db = directory / "disc_db"
        wall_db = ensure_database(
            binary,
            disc_fa,
            disc_db,
            directory / "disc_makedb_tmp",
            directory / "disc_makedb.log",
            db_cache,
        )
        timings.append({"step": "disc_makedb", "wall_s": wall_db})
        query_fa = directory / "disc_q.faa"
        s2b.write_fasta(queries, rest, query_fa)
        body, wall = search(
            binary,
            disc_db,
            query_fa,
            directory / "disc.m8",
            directory / "disc_tmp",
            dbsize=l1,
            db_letters=disc_letters,
            query_letters=s2b.letter_total(queries, rest),
            tag=f"{workload} {mode} discovery",
        )
        timings.append({"step": "discovery", "wall_s": wall})
        subset_targets = s2b.targets_of(body, e1_ids)
    else:
        subset_targets = {}

    old_targets = s2b.targets_of(stock_old, None)
    u_q = s2b.build_u(queries, changed, e1_ids, old_targets, subset_targets, full_targets)
    groups = s2b.group_ranges(len(queries), s2b.G)
    replay_bodies: list[bytes] = []
    for group_index, (start, end) in enumerate(groups):
        members = set(range(start, end))
        query_idx = sorted(members | letter_halo(queries, members, radii.before_q, radii.after_q))
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise s2b.Unresolved(sorted(unknown)[0])
        ref_seeds = {partition.index_new[subject] for subject in u_g}
        ref_idx = sorted(
            ref_seeds | letter_halo(e1, ref_seeds, radii.before_e, radii.after_e)
        ) if u_g else []
        group_dir = directory / f"g{group_index}"
        if not query_idx or not ref_idx:
            replay_bodies.append(b"")
            continue
        ref_letters = s2b.letter_total(e1, ref_idx)
        s2b.require_db_fence(ref_letters, f"{workload} {mode} g{group_index}")
        qfa = group_dir / "q.faa"
        rfa = group_dir / "r.faa"
        s2b.write_fasta(queries, query_idx, qfa)
        s2b.write_fasta(e1, ref_idx, rfa)
        rdb = group_dir / "db"
        wall_db = ensure_database(
            binary,
            rfa,
            rdb,
            group_dir / "makedb_tmp",
            group_dir / "makedb.log",
            db_cache,
        )
        timings.append({"step": f"replay_{group_index}_makedb", "wall_s": wall_db})
        body, wall = search(
            binary,
            rdb,
            qfa,
            group_dir / "out.m8",
            group_dir / "tmp",
            dbsize=l1,
            db_letters=ref_letters,
            query_letters=s2b.letter_total(queries, query_idx),
            tag=f"{workload} {mode} g{group_index}",
        )
        timings.append({"step": f"replay_{group_index}", "wall_s": wall})
        replay_bodies.append(body)

    candidate, tau = s2b.candidate_bytes(replay_bodies, groups, queries, u_q)
    (directory / "candidate.m8").write_bytes(candidate)
    delta = s2b.compare.multiset_delta(stock_new, candidate)
    return {
        "mode": mode,
        "ordered_equal": s2b.compare.ordered_equal(stock_new, candidate),
        "tau": tau,
        "sum_q_abs_U": sum(len(subjects) for subjects in u_q.values()),
        "abs_E1": len(e1),
        "delta_minus": len(partition.delta_minus),
        "delta_plus": len(partition.delta_plus),
        "modified": len(partition.modified),
        "discovery_n": len(disc_idx),
        "wall": timings,
        "candidate": candidate,
        **delta,
    }


def write_dropped(path: Path, rows: list[dict]) -> None:
    lines = ["# dropped edits", ""]
    for row in rows:
        lines.append(
            f"{row['name']}\t{row['kind']}\t{row['side']}\t{row['reason']}\t{row['d']}"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _prepare(binary: Path, pairs: Path | None) -> tuple[Radii, Plan]:
    refuse_checkout(Path(__file__).resolve().parents[2])
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    radii = require_radii()
    pin_binary(binary)
    return radii, build_plan(pairs)


def run_verify(out: Path, binary: Path, pairs: Path | None) -> int:
    """One-edit re-verification. This does not start the main cells."""
    radii, plan = _prepare(binary, pairs)
    out.mkdir(parents=True, exist_ok=True)
    solo = list(plan.deletes) + list(plan.modifies)
    if not solo:
        scored = score_verification([], plan.query_only)
        payload = base_payload(scored["outcome"], registered=False)
        payload["run_main"] = False
        payload["verification"] = True
        payload["radii"] = radii_fields(radii)
        payload["dropped"] = scored["dropped"]
        payload["survived"] = scored["survived"]
        write_result(out / "result.json", payload)
        write_dropped(out / "DROPPED.md", scored["dropped"])
        print(f"outcome={scored['outcome']}")
        return 0
    reference, l0, _n0, workloads = load_inputs()
    bound = [bind_edit(reference, edit) for edit in solo]
    (out / "MANIFEST.md").write_text(render_manifest(plan, bound), encoding="utf-8")
    by_name = {name: records for name, _path, records in workloads}
    db_root = out / "verify"
    db_root.mkdir(parents=True, exist_ok=True)
    cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    s2b.require_db_fence(l0, "verify E0")
    ensure_database(binary, s2b.E1_PATH, e0_db, db_root / "e0_tmp", db_root / "e0_makedb.log", cache)
    e0_body: dict[tuple[str, str], bytes] = {}
    results: list[tuple[Edit, int]] = []
    for edit in bound:
        record = find_query(by_name[edit.workload], edit.q, edit.name)
        q_path = db_root / f"q_{edit.workload}_{edit.name}.faa"
        s2b.write_fasta([record], [0], q_path)
        key = (edit.workload, edit.q)
        if key not in e0_body:
            body, _wall = search(
                binary,
                e0_db,
                q_path,
                db_root / f"e0_{edit.workload}_{edit.name}.m8",
                db_root / f"e0_{edit.workload}_{edit.name}_tmp",
                dbsize=DBSIZE,
                db_letters=l0,
                query_letters=len(record[2]),
                tag=f"verify {edit.name} E0",
            )
            e0_body[key] = body
        edited = apply_edits(reference, [edit])
        slot = db_root / f"{edit.release}_{edit.name}_{edit.side}"
        fasta = slot / "e1.faa"
        s2b.write_fasta(edited, list(range(len(edited))), fasta)
        e1_letters = s2b.letter_total(edited)
        s2b.require_db_fence(e1_letters, f"verify {edit.release} {edit.name}")
        e1_db = slot / "e1"
        ensure_database(binary, fasta, e1_db, slot / "makedb_tmp", slot / "makedb.log", cache)
        body, _wall = search(
            binary,
            e1_db,
            q_path,
            slot / "out.m8",
            slot / "tmp",
            dbsize=DBSIZE,
            db_letters=e1_letters,
            query_letters=len(record[2]),
            tag=f"verify {edit.release} {edit.name}",
        )
        results.append((edit, pair_d(e0_body[key], body, edit.q, edit.e)))
    scored = score_verification(results, plan.query_only)
    payload = base_payload(scored["outcome"], registered=False)
    payload["run_main"] = False
    payload["verification"] = True
    payload["radii"] = radii_fields(radii)
    payload["dropped"] = scored["dropped"]
    payload["survived"] = scored["survived"]
    write_result(out / "result.json", payload)
    write_dropped(out / "DROPPED.md", scored["dropped"])
    print(f"outcome={scored['outcome']} survived={len(scored['survived'])} dropped={len(scored['dropped'])}")
    return 0


def run_measurement(out: Path, binary: Path, pairs: Path | None) -> int:
    radii, plan = _prepare(binary, pairs)
    out.mkdir(parents=True, exist_ok=True)
    if not plan.deletes or not plan.modifies:
        payload = base_payload("UNCONSTRUCTIBLE", registered=False)
        payload["run_main"] = False
        payload["verification"] = False
        payload["radii"] = radii_fields(radii)
        payload["reason"] = "a release has no edit"
        write_result(out / "result.json", payload)
        print("outcome=UNCONSTRUCTIBLE")
        return 0
    reference, l0, n0, workloads = load_inputs()
    prepared: list[tuple[str, list[Edit]]] = []
    manifest_edits: list[Edit] = []
    for release_name, _kind, _control in RELEASES:
        bound = [bind_edit(reference, edit) for edit in release_edits(plan, release_name)]
        prepared.append((release_name, bound))
        manifest_edits.extend(bound)
    (out / "MANIFEST.md").write_text(render_manifest(plan, manifest_edits), encoding="utf-8")
    s2b.require_db_fence(l0, "E0")
    payload = base_payload("prediction_holds", registered=True)
    payload.update({
        "run_main": True,
        "verification": False,
        "admission_reads_L": False,
        "identity": "(accession, sha256(sequence bytes with newline bytes removed))",
        "g": s2b.G,
        "radii": radii_fields(radii),
        "n_e0": n0,
        "L_e0": l0,
        "releases": {},
    })
    db_root = out / "db"
    db_root.mkdir(parents=True, exist_ok=True)
    db_cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    ensure_database(binary, s2b.E1_PATH, e0_db, db_root / "e0_tmp", db_root / "e0_makedb.log", db_cache)
    stock_e0: dict[str, tuple[bytes, float]] = {}
    outcome = "prediction_holds"
    for release_name, _kind, control_mode in RELEASES:
        bound = dict(prepared)[release_name]
        edited = apply_edits(reference, bound)
        validate_release(reference, edited, bound)
        s2b.contract.check_records(edited, release_name, hashes=False)
        l1 = s2b.letter_total(edited)
        s2b.require_db_fence(l1, release_name)
        fasta = out / f"{release_name}.faa"
        s2b.write_fasta(edited, list(range(len(edited))), fasta)
        true = s2b.Partition(reference, edited, modifications_are_retained=False)
        release_row: dict = {
            "edits": [
                {
                    "name": edit.name,
                    "kind": edit.kind,
                    "side": edit.side,
                    "index": edit.neighbor_index,
                }
                for edit in bound
            ],
            "counts": {
                "delta_minus": len(true.delta_minus),
                "delta_plus": len(true.delta_plus),
                "modified": len(true.modified),
                "n_e1": len(edited),
                "L_e1": l1,
            },
            "workloads": [],
            "control": None,
        }
        payload["releases"][release_name] = release_row
        e1_db = db_root / release_name
        ensure_database(
            binary,
            fasta,
            e1_db,
            db_root / f"{release_name}_tmp",
            db_root / f"{release_name}_makedb.log",
            db_cache,
        )
        control_values: list[int] = []
        for name, query_path, queries in workloads:
            q_letters = s2b.letter_total(queries)
            release_dir = out / release_name
            if name not in stock_e0:
                stock_e0[name] = search(
                    binary,
                    e0_db,
                    query_path,
                    out / "stock" / name / "e0.m8",
                    out / "stock" / name / "e0_tmp",
                    dbsize=None,
                    db_letters=l0,
                    query_letters=q_letters,
                    tag=f"{name} stock E0",
                )
            stock_old, wall_old = stock_e0[name]
            stock_new, wall_new = search(
                binary,
                e1_db,
                query_path,
                release_dir / name / "stock_e1.m8",
                release_dir / name / "stock_e1_tmp",
                dbsize=None,
                db_letters=l1,
                query_letters=q_letters,
                tag=f"{release_name} {name} stock E1",
            )
            workload_row: dict = {
                "name": name,
                "n_query": len(queries),
                "stock_e0_wall_s": wall_old,
                "stock_e0_reused": release_name != "E1_del",
                "stock_e1_wall_s": wall_new,
                "cells": [],
            }
            main = one_cell(
                binary=binary,
                out=release_dir,
                workload=name,
                mode="main",
                radii=radii,
                e0=reference,
                e1=edited,
                queries=queries,
                l1=l1,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )
            main.pop("candidate")
            workload_row["cells"].append(main)
            workload_row["sum_q_abs_U"] = main["sum_q_abs_U"]
            workload_row["abs_E1"] = main["abs_E1"]
            release_row["workloads"].append(workload_row)
            print(
                f"{release_name} {name} |Delta-|={release_row['counts']['delta_minus']} "
                f"|Delta+|={release_row['counts']['delta_plus']} "
                f"modified={release_row['counts']['modified']} "
                f"sum_q_|U_q|={main['sum_q_abs_U']} |E1|={main['abs_E1']}"
            )
            print(f"{release_name} {name} full d={main['d']}")
            if not main["ordered_equal"]:
                payload["outcome"] = "unexplained"
                payload["stopped_before"] = f"{release_name} {name} control"
                write_result(out / "result.json", payload)
                print("outcome=unexplained")
                return 0
            if main["tau"] > 0:
                payload["outcome"] = "tau"
                payload["stopped_before"] = f"{release_name} {name} control"
                write_result(out / "result.json", payload)
                print("outcome=tau")
                return 0
            if main["d"] != 0:
                raise s2b.Execution(f"{release_name} {name}: ordered bytes match and d is {main['d']}")
            cell = one_cell(
                binary=binary,
                out=release_dir,
                workload=name,
                mode=control_mode,
                radii=radii,
                e0=reference,
                e1=edited,
                queries=queries,
                l1=l1,
                e1_db=e1_db,
                stock_old=stock_old,
                stock_new=stock_new,
                db_cache=db_cache,
            )
            cell.pop("candidate")
            workload_row["cells"].append(cell)
            control_values.append(cell["d"])
            print(f"{release_name} {name} {control_mode} d={cell['d']}")
            write_result(out / "result.json", payload)
        verdict = control_outcome(control_values)
        release_row["control"] = {"mode": control_mode, "outcome": verdict, "d": control_values}
        if verdict == "UNEXERCISED":
            outcome = "UNEXERCISED"
        print(f"{release_name} {control_mode} outcome={verdict}")
    payload["outcome"] = outcome
    write_result(out / "result.json", payload)
    print(f"outcome={outcome}")
    return 0


def _self_check_body() -> None:
    if s2b.G != 4:
        raise AssertionError("registered g drifted")
    if (s2b.BEFORE, s2b.AFTER) != (16, 32):
        raise AssertionError("registered halo constants drifted")
    if s2b.E1_N != 575748 or s2b.E1_L != DBSIZE or DBSIZE != 209017843:
        raise AssertionError("Swiss-Prot 2026_03 pin drifted")
    if tuple(row[0] for row in s2b.WORKLOADS) != ("TE", "W1"):
        raise AssertionError("workloads are not TE then W1")
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    for sentence in SENTENCES:
        kept = "\n".join(item for item in SENTENCES if item != sentence)
        path = Path(__file__).resolve().parent / "PREDICTION.md"
        original = path.read_text(encoding="utf-8")
        try:
            missing = [item for item in SENTENCES if item not in kept]
            if not missing:
                raise AssertionError(f"a file missing {sentence} was accepted")
        finally:
            if path.read_text(encoding="utf-8") != original:
                path.write_text(original, encoding="utf-8")
    try:
        refuse_checkout(SHARED)
    except s2b.Invalid:
        pass
    else:
        raise AssertionError("the shared checkout was accepted")

    radii = require_radii()
    if (radii.before_q, radii.after_q, radii.before_e, radii.after_e) != (16, 31, 48, 36):
        raise AssertionError("the Radii sentence did not parse to 16, 31, 48, 36")
    if (radii.before_q, radii.after_q) == (s2b.BEFORE, s2b.AFTER):
        raise AssertionError("query radii are the registered halo constants")
    if (radii.before_e, radii.after_e) == (s2b.BEFORE, s2b.AFTER):
        raise AssertionError("reference radii are the registered halo constants")
    context_text = context_path().read_text(encoding="utf-8")
    if radii_from_text(context_text + "\n" + context_text) is not None:
        raise AssertionError("two Radii sentences were accepted")
    if not review_accepts("rho_blocking_total: 1\nrho_blocking_total: 0\n"):
        raise AssertionError("an earlier rho_blocking_total line closed the gate")
    if review_accepts("rho_blocking_total: 0\nrho_blocking_total: 1\n"):
        raise AssertionError("a later rho_blocking_total line was ignored")
    if review_accepts("rho_blocking_total: 1\n"):
        raise AssertionError("a nonzero rho_blocking_total was accepted")
    if review_accepts("attrib_blocking_total: 0\n") or review_accepts("see rho_blocking_total: 0 in the note\n"):
        raise AssertionError("another section's total was read as rho_blocking_total")
    if review_accepts("rho_blocking_total: 0\nrho_blocking_total: 2\n"):
        raise AssertionError("the last rho line was not required to be 0")
    for draws in PROTEINS.values():
        for key in ("e_before", "e_after", "q_before", "q_after"):
            if draws[0][key] == draws[1][key] or len(draws[0][key]) != 100:
                raise AssertionError("a draw protein was not a distinct 100-mer")
            if any(letter not in ALPHABET for letter in draws[0][key] + draws[1][key]):
                raise AssertionError("a draw protein left the alphabet")

    observed = flipping_cells()
    names = [cell["name"] for cell in observed]
    if len(observed) != 16 or names.count("CH10_WOLTR") != 4 or names.count("VHUA_METVO") != 8 or names.count("ATP6_CERS5") != 4:
        raise AssertionError("the boundary cells are not 4, 8, and 4")
    plan = build_plan(None)
    if len(plan.cells) != 8 or plan.query_only:
        raise AssertionError("the releases are not the eight VHUA cells")
    if any(cell["name"] != "VHUA_METVO" for cell in plan.cells):
        raise AssertionError("a dropped pair is in the VHUA cells")
    if len(plan.deletes) != 1 or len(plan.modifies) != 1:
        raise AssertionError("a release does not hold one VHUA edit")
    deletion, modification = plan.deletes[0], plan.modifies[0]
    if deletion.kind != "delete" or modification.kind != "modify":
        raise AssertionError("E1_del and E1_mod swapped kinds")
    if deletion.release != "E1_del" or modification.release != "E1_mod":
        raise AssertionError("an edit is in the wrong release")
    if deletion.name != "VHUA_METVO" or modification.name != "VHUA_METVO":
        raise AssertionError("a release edit is not VHUA_METVO")
    if {deletion.name, modification.name} & {"CH10_WOLTR", "ATP6_CERS5"}:
        raise AssertionError("a dropped pair was edited")
    if any(edit.name in {"CH10_WOLTR", "ATP6_CERS5"} for edit in plan.deletes + plan.modifies):
        raise AssertionError("CH10 or ATP6 is in a release")
    if deletion.side != "before" or modification.side != "before":
        raise AssertionError("VHUA is not the preceding neighbor")
    if deletion.neighbor_index != 526586 or modification.neighbor_index != 526586:
        raise AssertionError("the shared neighbor index drifted")
    if deletion.e_index != 526587 or modification.e_index != 526587:
        raise AssertionError("the VHUA target index drifted")
    if deletion.neighbor_index == deletion.e_index:
        raise AssertionError("the edit targets e")
    digest = hashlib.sha256(deletion.content.encode()).hexdigest()
    if digest != "0d69cf6dd3794f1e8fea6a0c15c9899f9a908781d934f93d1eb70e2798465a5f":
        raise AssertionError("VHUA content is not the removing reference neighbor")
    if deletion.content != modification.content:
        raise AssertionError("the two VHUA edits do not share the flipping content")
    if deletion.content != PROTEINS["VHUA_METVO"][0]["e_before"]:
        raise AssertionError("VHUA content is not draw 0 e_before")
    if deletion.content in query_proteins():
        raise AssertionError("VHUA placed a query protein")
    if deletion.removing != 0:
        raise AssertionError("VHUA is not the draw that removes the stock line")
    fresh = random.Random(SEED)
    used = random.Random(SEED)
    build_plan(None, used)
    if used.getstate() != fresh.getstate():
        raise AssertionError("the VHUA releases drew the generator")
    again = build_plan(None)
    if again.deletes != plan.deletes or again.modifies != plan.modifies:
        raise AssertionError("the releases are not reproducible")
    try:
        apply_edits([("r0", "r0", "A")], [deletion, modification])
    except s2b.Execution:
        pass
    else:
        raise AssertionError("the two VHUA edits were written into one file")

    rules = (letter_halo, deletion_neighborhood, discovery_set, delta_q, one_cell)
    forbidden = (
        "s2b.BEFORE",
        "s2b.AFTER",
        "s2b.hq",
        "s2b.n_e1",
        "s2b.discovery_indices",
        "s2b.delta_q",
        "s2b.window_indices",
        "i + 32",
        "i - 16",
    )
    for function in rules:
        source = inspect.getsource(function)
        for needle in forbidden:
            if needle in source:
                raise AssertionError(f"{function.__name__} uses {needle}")
    if "fast_update.halo" not in inspect.getsource(letter_halo):
        raise AssertionError("the halo call is not fast_update.halo")
    if "before_e" not in inspect.getsource(deletion_neighborhood) or "before_q" in inspect.getsource(deletion_neighborhood):
        raise AssertionError("the deletion neighborhood does not use the reference radii")
    if "before_q" not in inspect.getsource(delta_q) or "before_e" in inspect.getsource(delta_q):
        raise AssertionError("the query neighborhood does not use the query radii")
    cell_src = inspect.getsource(one_cell)
    if "before_q" not in cell_src or "before_e" not in cell_src:
        raise AssertionError("replay does not use both radius pairs")
    measure_src = inspect.getsource(run_measurement)
    verify_src = inspect.getsource(run_verify)
    if "one_cell" in verify_src or "run_measurement" in verify_src:
        raise AssertionError("verification starts the main cells")
    if "deletes + " in measure_src or "modifies + " in measure_src:
        raise AssertionError("the measurement applies both releases as one file")
    if measure_src.index("UNCONSTRUCTIBLE") > measure_src.index("load_inputs"):
        raise AssertionError("an empty release reads FASTA")
    if "while" in measure_src:
        raise AssertionError("the driver retries a cell")
    if "dbsize=DBSIZE" not in verify_src:
        raise AssertionError("verification does not pass --dbsize 209017843")
    if "dbsize=None" not in measure_src:
        raise AssertionError("a stock search passes --dbsize")
    if "apply_edits(reference, [edit])" not in verify_src:
        raise AssertionError("verification does not search a one-edit release")
    if 'base_payload("prediction_holds", registered=True)' not in measure_src or '"run_main": True' not in measure_src:
        raise AssertionError("the measurement payload is not registered")
    if "registered=True" in verify_src or 'payload["run_main"] = False' not in verify_src:
        raise AssertionError("the verification payload is registered")
    prediction = (Path(__file__).resolve().parent / "PREDICTION.md").read_text(encoding="utf-8")
    protocol = (Path(__file__).resolve().parent / "PROTOCOL.md").read_text(encoding="utf-8")
    for label, text in (("PREDICTION.md", prediction), ("PROTOCOL.md", protocol)):
        for needle in (
            "The measurement is the registration.",
            "The main cells have not run.",
            "Job 14394740 is the verification.",
        ):
            if needle not in text:
                raise AssertionError(f"{label} is missing {needle}")

    reference = [(f"r{i}", f"r{i} h", "A" * 20) for i in range(12)]
    synthetic_delete = Edit(
        "delete", "T", "TE", "q", "r6", 6, "before", 5, "C" * 20,
        "syn|20261125|T|before", 0, (), "E1_del",
    )
    synthetic_modify = Edit(
        "modify", "U", "W1", "q2", "r9", 9, "before", 8, "W" * 20,
        "syn|20261125|U|before", 0, (), "E1_mod",
    )
    edited = apply_edits(reference, [synthetic_delete])
    if edited[6] != reference[6] or edited[5][0] != "syn|20261125|T|before" or edited[5][2] != "C" * 20:
        raise AssertionError("E1_del did not delete the preceding neighbor")
    if any(record[0] == "r5" for record in edited):
        raise AssertionError("the deleted neighbor is still in E1")
    modified = apply_edits(reference, [synthetic_modify])
    if modified[8] != ("r8", "r8 h", "W" * 20) or modified[9] != reference[9]:
        raise AssertionError("E1_mod did not keep the accession and write the flipping content")
    if len(edited) != len(reference) or len(modified) != len(reference):
        raise AssertionError("n changed")
    part = s2b.Partition(reference, edited, modifications_are_retained=False)
    blind_source = s2b.Partition(reference, modified, modifications_are_retained=False)
    blind = s2b.Partition(reference, modified, modifications_are_retained=True)
    if "r8" not in blind_source.modified or 8 not in blind_source.delta_minus or 8 not in blind_source.delta_plus:
        raise AssertionError("the modified neighbor is not in both delta sets")
    if 8 in blind.delta_minus or 8 in blind.delta_plus or "r8" not in blind.retained:
        raise AssertionError("the modified-record rule was not removed")
    if 5 not in part.delta_minus or "r5" in {record[0] for record in edited}:
        raise AssertionError("the deletion is not in Delta-")
    neighborhood = deletion_neighborhood(part, radii)
    mapped = {
        s2b.map_site(part.old, site, part.retained, part.index_new)
        for site in part.delta_minus
    }
    if neighborhood != letter_halo(edited, mapped, radii.before_e, radii.after_e):
        raise AssertionError("the deletion neighborhood is not the reference halo")
    if neighborhood == s2b.window_indices(len(edited), mapped) or neighborhood == s2b.n_e1(part):
        raise AssertionError("the deletion neighborhood used the record interval")
    omitted = discovery_set(part, "no_deletion", radii)
    full = discovery_set(part, "main", radii)
    plus = set(part.delta_plus)
    halo_plus = letter_halo(edited, plus, radii.before_e, radii.after_e)
    if omitted != plus | halo_plus or full != omitted | neighborhood:
        raise AssertionError("discovery did not add the deletion neighborhood only on the full rule")
    if not (neighborhood - omitted):
        raise AssertionError("omitting N_E1(delta-minus) removed nothing")
    queries = [(f"q{i}", f"q{i}", "A" * 20) for i in range(12)]
    if delta_q(queries, queries, radii) != set():
        raise AssertionError("Q0 = Q1 did not make DeltaQ empty")
    changed_queries = list(queries)
    changed_queries[5] = ("q5", "q5", "C" * 20)
    nearby = delta_q(queries, changed_queries, radii) - {5}
    if nearby != letter_halo(changed_queries, {5}, radii.before_q, radii.after_q):
        raise AssertionError("the unchanged part of DeltaQ is not the query halo")
    if nearby == s2b.hq(len(changed_queries), {5}):
        raise AssertionError("the query halo used the record interval")
    seen: list[tuple[int, int]] = []
    real_halo = fast_update.halo

    def spy(entries, keep, before, after):
        seen.append((before, after))
        return real_halo(entries, keep, before, after)

    fast_update.halo = spy
    try:
        before = len(seen)
        delta_q(queries, queries, radii)
        if len(seen) != before:
            raise AssertionError("an empty query change called halo")
        deletion_neighborhood(part, radii)
        discovery_set(part, "main", radii)
        delta_q(queries, changed_queries, radii)
    finally:
        fast_update.halo = real_halo
    if (s2b.BEFORE, s2b.AFTER) in seen:
        raise AssertionError("a halo call used the registered s2b constants")
    if set(seen) != {(radii.before_e, radii.after_e), (radii.before_q, radii.after_q)}:
        raise AssertionError("a halo call did not use the Radii sentence")

    stock = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=None)
    pinned = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=DBSIZE)
    counted = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=123)
    if "--dbsize" in stock or pinned[pinned.index("--dbsize") + 1] != "209017843":
        raise AssertionError("verification dbsize drifted")
    if counted[counted.index("--dbsize") + 1] != "123":
        raise AssertionError("discovery dbsize is not the counted L")
    if stock[stock.index("--threads") + 1] != "2" or stock.count("--tmpdir") != 1:
        raise AssertionError("blastp dropped --threads 2 or --tmpdir")
    if inspect.getsource(search).count("s2b.blast_argv") != 1:
        raise AssertionError("search does not use the registered argv")
    made = makedb_argv(Path("in.faa"), Path("db"), Path("tmp"))
    if made[0] != "makedb" or "--dbsize" in made or "-b" in made:
        raise AssertionError("makedb argv drifted")
    diamond_src = inspect.getsource(run_diamond)
    if diamond_src.find("create_tmpdir") < 0 or diamond_src.find("create_tmpdir") > diamond_src.find("subprocess.run"):
        raise AssertionError("tmpdir is created after the DIAMOND process")
    for function in (run_verify, run_measurement, one_cell, makedb, ensure_database, search):
        if "s2b.makedb" in inspect.getsource(function) or "s2b.run_diamond" in inspect.getsource(function):
            raise AssertionError(f"{function.__name__} skips create_tmpdir")

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        extra = Path(tmp) / "extra.json"
        extra.write_text(json.dumps([{
            "name": "GAP",
            "workload": "W1",
            "q": "WP_x",
            "e": "sp|Z|GAP",
            "i": 4,
            "axis": "reference",
            "kind": "delete",
            "content": "ACDE",
            "sides": ["before", "after"],
        }]), encoding="utf-8")
        widened = build_plan(extra)
        mirror = random.Random(SEED)
        if mirror.choice(("before", "after")) != "before" or widened.deletes[-1].side != "before":
            raise AssertionError("an undetermined extra side was not the first draw")
        if [edit.name for edit in widened.deletes] != ["VHUA_METVO", "GAP"]:
            raise AssertionError("a delete flip did not join E1_del")
        if [edit.name for edit in widened.modifies] != ["VHUA_METVO"]:
            raise AssertionError("a delete flip was also written into E1_mod")
        other = Path(tmp) / "modify.json"
        other.write_text(json.dumps([{
            "name": "GAPM",
            "workload": "TE",
            "q": "WP_y",
            "e": "sp|Z|GAPM",
            "i": 9,
            "axis": "reference",
            "kind": "modify",
            "content": "ACDE",
            "side": "after",
        }]), encoding="utf-8")
        joined = build_plan(other)
        if [edit.name for edit in joined.modifies] != ["VHUA_METVO", "GAPM"]:
            raise AssertionError("a modify flip did not join E1_mod")
        if [edit.name for edit in joined.deletes] != ["VHUA_METVO"]:
            raise AssertionError("a modify flip was also written into E1_del")
        unkind = Path(tmp) / "nokind.json"
        unkind.write_text(json.dumps([{
            "name": "GAP",
            "workload": "W1",
            "q": "WP_x",
            "e": "sp|Z|GAP",
            "i": 4,
            "axis": "reference",
            "content": "ACDE",
            "side": "before",
        }]), encoding="utf-8")
        try:
            build_plan(unkind)
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("an extra pair without a kind was invented")
        collide = Path(tmp) / "collide.json"
        collide.write_text(json.dumps([{
            "name": "SAME",
            "workload": "TE",
            "q": "WP_z",
            "e": "sp|Q00407|VHUA_METVO",
            "i": 526587,
            "axis": "reference",
            "kind": "delete",
            "content": "ACDE",
            "side": "before",
        }]), encoding="utf-8")
        try:
            build_plan(collide)
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("two deletes shared the VHUA neighbor")
        query_file = Path(tmp) / "query.json"
        query_file.write_text(json.dumps([{
            "name": "QONLY",
            "workload": "TE",
            "q": "WP_q",
            "e": "sp|Z|Q",
            "i": 8,
            "axis": "query",
        }]), encoding="utf-8")
        held = build_plan(query_file)
        if [edit.kind for edit in held.deletes] != ["delete"] or [edit.kind for edit in held.modifies] != ["modify"]:
            raise AssertionError("a query pair changed a release")
        if len(held.query_only) != 1 or held.query_only[0]["name"] != "QONLY":
            raise AssertionError("a query pair was not held")
        try:
            build_plan(Path(tmp) / "missing.json")
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("a missing extra file was treated as VHUA only")
        created = Path(tmp) / "nested" / "diamond-tmp"
        create_tmpdir(created)
        if not created.is_dir():
            raise AssertionError("tmpdir was not created")

    empty = score_verification([(synthetic_delete, 0), (synthetic_modify, 0)], ({"name": "QONLY"},))
    if empty["outcome"] != "UNCONSTRUCTIBLE" or empty["run_main"] or any(row["verified"] for row in empty["rows"]):
        raise AssertionError("a dropped set was not UNCONSTRUCTIBLE")
    query_rows = [row for row in empty["rows"] if row["reason"] == "query_neighbor"]
    if len(query_rows) != 1 or query_rows[0]["verified"]:
        raise AssertionError("a query neighbor was called verified")
    mixed = score_verification([(synthetic_delete, 1), (synthetic_modify, 0)], ())
    if mixed["outcome"] != "edits_remain" or mixed["run_main"] or len(mixed["survived"]) != 1:
        raise AssertionError("a changed line was dropped or the main cells were started")
    if mixed["dropped"][0]["reason"] != "line_unchanged":
        raise AssertionError("an unchanged line was kept")
    if control_outcome([0, 4]) != "UNEXERCISED" or control_outcome([3, 1]) != "exercised":
        raise AssertionError("control outcome drifted")
    line = "q\te\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40"
    same = (line + "\n").encode()
    changed_line = (line[:-2] + "41\n").encode()
    if pair_d(same, same, "q", "e") != 0 or pair_d(same, changed_line, "q", "e") == 0:
        raise AssertionError("pair d drifted")
    if s2b.compare.multiset_delta(same, changed_line)["d"] == 0:
        raise AssertionError("full-output d ignored a changed line")

    import tempfile as claim_tmp
    with claim_tmp.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "result.json"
        measured = base_payload("prediction_holds", registered=True)
        verified = base_payload("edits_remain", registered=False)
        if not measured["registered"] or verified["registered"]:
            raise AssertionError("registered is not only the measurement")
        if '"registered": False' in inspect.getsource(base_payload) or '"registered": True' in inspect.getsource(base_payload):
            raise AssertionError("base_payload forces registered")
        for body in (measured, verified):
            if body["o1"] != "open" or body["o8"] != "open" or body["o6_global"] != "open" or body["s3"] or body["speed_claim"]:
                raise AssertionError("O1, O8, or the global part of O6 was closed, or S3 was started")
        write_result(dest, measured)
        try:
            write_result(dest, {"speed": 1.0})
        except s2b.Execution:
            pass
        else:
            raise AssertionError("a speed field was written")
    sbatch = (Path(__file__).resolve().parent / "s2b_flip.sbatch").read_text(encoding="utf-8")
    for needle in (
        "HALO_S2B_FLIP",
        "--account=biyik_1165",
        "--partition=main",
        "--constraint=epyc-7513",
        "/scratch1/jjt_373/halo-carc/checkout",
        "exploratory/s2b-flip-${SLURM_JOB_ID}/",
        "HALO_S2B_FLIP_VERIFY",
        "s3=false",
        'echo "registered=false"',
        'echo "registered=true"',
    ):
        if needle not in sbatch:
            raise AssertionError(f"s2b_flip.sbatch is missing {needle}")
    if sbatch.find('echo "registered=false"') > sbatch.find('echo "registered=true"'):
        raise AssertionError("the verification echo is the registered measurement")
    for line in sbatch.splitlines():
        if line.startswith("#SBATCH") and "exclusive" in line:
            raise AssertionError("the job requests the node exclusively")
        if line.startswith("python3 ") and "--verify" in line:
            raise AssertionError("sbatch always passes --verify")
    if "\nsbatch " in sbatch:
        raise AssertionError("s2b_flip.sbatch submits a job")
    import tempfile as tmpmod
    with tmpmod.TemporaryDirectory() as tmp:
        root = Path(tmp)
        seen_argv: list[list[str]] = []

        def fake_run(argv, stdout=None, stderr=None, check=False):
            flag = argv.index("--tmpdir")
            if not Path(argv[flag + 1]).is_dir():
                raise AssertionError("tmpdir was missing when the process started")
            seen_argv.append(list(argv))
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        blocked = subprocess.run
        subprocess.run = fake_run
        try:
            run_diamond(Path("diamond"), ["blastp", "--tmpdir", str(root / "stock_e0_tmp")], root / "blast.log")
            run_diamond(Path("diamond"), makedb_argv(Path("in.faa"), Path("db"), root / "makedb_tmp"), root / "makedb.log")
            if len(seen_argv) != 2 or seen_argv[0][1] != "blastp" or seen_argv[1][1] != "makedb":
                raise AssertionError("a DIAMOND process started without a created --tmpdir")
        finally:
            subprocess.run = blocked
    print("s2b_flip self-check ok")


def self_check() -> None:
    """No FASTA and no DIAMOND."""
    reads: list[str] = []
    real_read = fast_update.read_fasta_fast
    real_run = subprocess.run

    def opened(path):
        reads.append(str(path))
        raise AssertionError(f"self-check read a FASTA: {path}")

    def launched(*_args, **_kwargs):
        raise AssertionError("self-check started a process")

    fast_update.read_fasta_fast = opened
    subprocess.run = launched
    try:
        _self_check_body()
        if reads:
            raise AssertionError("self-check read a FASTA")
    finally:
        fast_update.read_fasta_fast = real_read
        subprocess.run = real_run


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    verify = False
    pairs: Path | None = None
    rest: list[str] = []
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--verify":
            verify = True
            index += 1
            continue
        if arg == "--pairs":
            if index + 1 >= len(argv):
                print("usage: driver.py OUT DIAMOND [--verify] [--pairs FILE]", file=sys.stderr)
                return 2
            pairs = Path(argv[index + 1])
            index += 2
            continue
        rest.append(arg)
        index += 1
    if len(rest) != 2:
        print("usage: driver.py OUT DIAMOND [--verify] [--pairs FILE]", file=sys.stderr)
        return 2
    out = Path(rest[0])
    binary = Path(rest[1])
    try:
        if verify:
            return run_verify(out, binary, pairs)
        return run_measurement(out, binary, pairs)
    except s2b.Invalid as error:
        print(f"INVALID_INPUT: {error}", file=sys.stderr)
        if out.exists():
            write_result(
                out / "result.json",
                {**base_payload("invalid_input", registered=False), "reason": str(error)},
            )
        return 2
    except (s2b.Execution, s2b.Unresolved, s2b.contract.ContractError) as error:
        print(f"EXECUTION: {error}", file=sys.stderr)
        if out.exists():
            result_path = out / "result.json"
            existing: dict = {}
            if result_path.is_file():
                try:
                    loaded = json.loads(result_path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    loaded = {}
                if isinstance(loaded, dict):
                    existing = loaded
            kept = existing.get("registered") is True and not verify
            existing.update(base_payload("execution", registered=kept))
            existing["reason"] = str(error)
            write_result(result_path, existing)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
