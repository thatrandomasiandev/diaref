#!/usr/bin/env python3
"""S2b flip pilot.

The 16 layout cells are the draws that disagree in boundary job 14387494.
E1_flip is Swiss-Prot 2026_03 edited at those reference neighbors.
The replay is the registered rule in carc/s2b/PROTOCOL.md.
Not O1, not S3, and not a speed claim. This directory is not registered.

Usage:
  python3 -I carc/s2b_flip/driver.py --self-check
  python3 -I carc/s2b_flip/driver.py OUT DIAMOND [--verify] [--pairs FILE]
"""
from __future__ import annotations

import hashlib
import inspect
import json
import random
import subprocess
import sys
import time
from dataclasses import dataclass, replace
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
LAYOUTS = (
    ("only", True, True),
    ("after", True, False),
    ("before", False, True),
    ("both", False, False),
)
SIDES = ("before", "after")
FAMILIES = ("delete", "modify")
SENTENCES = (
    "The full rule gives d = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "The control that omits N_E1(delta-minus) gives d > 0, where d is multiset_delta from carc/shard/compare.py.",
    "The control that treats modified accessions as retained gives d > 0, where d is multiset_delta from carc/shard/compare.py.",
    "A control with d = 0 is UNEXERCISED, not a pass.",
    "The driver does not edit the command and does not rerun the cell.",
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
    neighbor_accession: str = ""


@dataclass(frozen=True)
class Plan:
    cells: tuple
    configs: tuple
    query_only: tuple
    measurement: tuple
    families: tuple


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
    """Layout cells whose two r draws disagree. No extra pairs."""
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
    )


def _require_text(item: dict, key: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value:
        raise s2b.Invalid(f"extra pair is missing {key}")
    return value


def load_extra(path: Path | None, rng: random.Random) -> tuple[tuple[dict, ...], tuple[dict, ...]]:
    """Reference rows become configurations. Query rows are held. Absent means none."""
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
                "content": item.get("content") or "",
            })
            continue
        if axis != "reference":
            raise s2b.Invalid(f"{name} axis is not reference or query")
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
            "cells": ({
                "name": name,
                "q_layout": "extra",
                "e_layout": side,
            },),
        })
    return tuple(configs), tuple(held)


def build_plan(extra: Path | None, rng: random.Random | None = None) -> Plan:
    """16 cells, plus an extra file when one is passed. The generator is drawn last."""
    if rng is None:
        rng = random.Random(SEED)
    if type(rng) is not random.Random:
        raise TypeError("the generator must be random.Random")
    cells = flipping_cells()
    configs, held = configurations(cells)
    extra_configs, extra_held = load_extra(extra, rng)
    configs = configs + extra_configs
    held = held + extra_held
    measurement = tuple(make_edit(config, rng.choice(FAMILIES)) for config in configs)
    families = tuple(
        edit
        for config in configs
        for edit in (make_edit(config, "delete"), make_edit(config, "modify"))
    )
    neighbors = [edit.neighbor_index for edit in measurement]
    if len(neighbors) != len(set(neighbors)):
        raise s2b.Invalid("two measurement edits share a neighbor index")
    e_indices = {edit.e_index for edit in measurement}
    if e_indices & set(neighbors):
        raise s2b.Invalid("a measurement edit targets e")
    return Plan(cells, configs, held, measurement, families)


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
    return replace(edit, neighbor_accession=accession)


def apply_edits(reference: list[Record], edits: tuple[Edit, ...] | list[Edit]) -> list[Record]:
    """Replace each neighbor slot. A deletion puts the flipping record there."""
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


def render_manifest(plan: Plan, bound: list[Edit], measurement: tuple[Edit, ...]) -> str:
    chosen = {(edit.name, edit.side, edit.kind) for edit in measurement}
    lines = [
        "# E1_flip edits",
        "",
        f"Boundary cells read from {BOUNDARY_RESULT}.",
        "Extra pairs are included only when a file was passed.",
        f"Seed {SEED}. The measurement file holds one family per neighbor slot.",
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
    lines.extend(["", "index\taccession\tkind\ttarget\tside\tin_measurement"])
    for edit in bound:
        flag = "yes" if (edit.name, edit.side, edit.kind) in chosen else "no"
        lines.append(
            f"{edit.neighbor_index}\t{edit.neighbor_accession}\t{edit.kind}\t{edit.name}\t{edit.side}\t{flag}"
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
    """Drop a family edit whose pair line did not change. Do not start the main cells."""
    rows = []
    for cell in query_only:
        rows.append({
            "name": cell["name"],
            "kind": None,
            "side": None,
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


def base_payload(outcome: str) -> dict:
    return {
        "label": LABEL,
        "registered": False,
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
    changed = s2b.delta_q(queries, queries)
    directory = out / workload / mode
    directory.mkdir(parents=True, exist_ok=True)
    e1_ids = {record[0] for record in e1}
    timings: list[dict] = []
    disc_idx = sorted(s2b.discovery_indices(partition, mode))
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
        query_idx = sorted(members | s2b.hq(len(queries), members))
        u_g: set[str] = set()
        for index in range(start, end):
            u_g |= u_q[queries[index][0]]
        unknown = u_g - e1_ids
        if unknown:
            raise s2b.Unresolved(sorted(unknown)[0])
        ref_idx = sorted(
            {partition.index_new[subject] for subject in u_g}
            | set(
                fast_update.halo(
                    e1,
                    {partition.index_new[subject] for subject in u_g},
                    s2b.BEFORE,
                    s2b.AFTER,
                )
            )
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


def run_verify(out: Path, binary: Path, pairs: Path | None) -> int:
    """Pair-line check. This does not start the main cells."""
    refuse_checkout(Path(__file__).resolve().parents[2])
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    pin_binary(binary)
    plan = build_plan(pairs)
    out.mkdir(parents=True, exist_ok=True)
    if not plan.families:
        scored = score_verification([], plan.query_only)
        payload = base_payload(scored["outcome"])
        payload["run_main"] = False
        payload["verification"] = True
        payload["dropped"] = scored["dropped"]
        payload["survived"] = scored["survived"]
        write_result(out / "result.json", payload)
        write_dropped(out / "DROPPED.md", scored["dropped"])
        print(f"outcome={scored['outcome']}")
        return 0
    reference, l0, _n0, workloads = load_inputs()
    bound_families = [bind_edit(reference, edit) for edit in plan.families]
    (out / "MANIFEST.md").write_text(
        render_manifest(plan, bound_families, plan.measurement),
        encoding="utf-8",
    )
    by_name = {name: records for name, _path, records in workloads}
    db_root = out / "verify"
    db_root.mkdir(parents=True, exist_ok=True)
    cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    ensure_database(binary, s2b.E1_PATH, e0_db, db_root / "e0_tmp", db_root / "e0_makedb.log", cache)
    e0_body: dict[tuple[str, str], bytes] = {}
    results: list[tuple[Edit, int]] = []
    for edit in bound_families:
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
        slot = db_root / f"{edit.name}_{edit.kind}_{edit.side}"
        fasta = slot / "e1.faa"
        s2b.write_fasta(edited, list(range(len(edited))), fasta)
        e1_letters = s2b.letter_total(edited)
        s2b.require_db_fence(e1_letters, f"verify {edit.name} {edit.kind}")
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
            tag=f"verify {edit.name} {edit.kind}",
        )
        results.append((edit, pair_d(e0_body[key], body, edit.q, edit.e)))
    scored = score_verification(results, plan.query_only)
    payload = base_payload(scored["outcome"])
    payload["run_main"] = False
    payload["verification"] = True
    payload["dropped"] = scored["dropped"]
    payload["survived"] = scored["survived"]
    write_result(out / "result.json", payload)
    write_dropped(out / "DROPPED.md", scored["dropped"])
    print(f"outcome={scored['outcome']} survived={len(scored['survived'])} dropped={len(scored['dropped'])}")
    return 0


def run_measurement(out: Path, binary: Path, pairs: Path | None) -> int:
    refuse_checkout(Path(__file__).resolve().parents[2])
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    pin_binary(binary)
    plan = build_plan(pairs)
    out.mkdir(parents=True, exist_ok=True)
    if not plan.measurement:
        payload = base_payload("UNCONSTRUCTIBLE")
        payload["run_main"] = False
        payload["reason"] = "no measurement edit"
        write_result(out / "result.json", payload)
        print("outcome=UNCONSTRUCTIBLE")
        return 0
    reference, l0, n0, workloads = load_inputs()
    bound = [bind_edit(reference, edit) for edit in plan.measurement]
    families = [bind_edit(reference, edit) for edit in plan.families]
    edited = apply_edits(reference, bound)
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
            if edit.neighbor_accession in {record[0] for record in edited}:
                raise s2b.Execution(f"{edit.name} deleted accession is still in E1")
        if edited[edit.e_index] != reference[edit.e_index]:
            raise s2b.Execution(f"{edit.name} changed e")
        if abs(edit.e_index - edit.neighbor_index) != 1:
            raise s2b.Execution(f"{edit.name} neighbor is not adjacent to e")
    forbidden = query_proteins()
    if any(edit.content in forbidden for edit in bound):
        raise s2b.Execution("a query protein was written next to e")
    s2b.contract.check_records(edited, "E1", hashes=False)
    l1 = s2b.letter_total(edited)
    s2b.require_db_fence(l0, "E0")
    s2b.require_db_fence(l1, "E1")
    fasta = out / "e1_flip.faa"
    s2b.write_fasta(edited, list(range(len(edited))), fasta)
    (out / "MANIFEST.md").write_text(render_manifest(plan, families, tuple(bound)), encoding="utf-8")
    true = s2b.Partition(reference, edited, modifications_are_retained=False)
    payload = base_payload("prediction_holds")
    payload.update({
        "run_main": True,
        "verification": False,
        "admission_reads_L": False,
        "identity": "(accession, sha256(sequence bytes with newline bytes removed))",
        "g": s2b.G,
        "counts": {
            "delta_minus": len(true.delta_minus),
            "delta_plus": len(true.delta_plus),
            "modified": len(true.modified),
            "n_e0": n0,
            "n_e1": len(edited),
            "L_e0": l0,
            "L_e1": l1,
        },
        "measurement": [
            {"name": edit.name, "kind": edit.kind, "side": edit.side} for edit in bound
        ],
        "workloads": [],
        "controls": {},
    })
    db_root = out / "db"
    db_root.mkdir(parents=True, exist_ok=True)
    db_cache: dict[Path, float] = {}
    e0_db = db_root / "e0"
    e1_db = db_root / "e1"
    ensure_database(binary, s2b.E1_PATH, e0_db, db_root / "e0_tmp", db_root / "e0_makedb.log", db_cache)
    ensure_database(binary, fasta, e1_db, db_root / "e1_tmp", db_root / "e1_makedb.log", db_cache)
    control_values: dict[str, list[int]] = {"no_deletion": [], "no_modified": []}
    outcome = "prediction_holds"
    for name, query_path, queries in workloads:
        q_letters = s2b.letter_total(queries)
        stock_old, wall_old = search(
            binary,
            e0_db,
            query_path,
            out / name / "stock_e0.m8",
            out / name / "stock_e0_tmp",
            dbsize=None,
            db_letters=l0,
            query_letters=q_letters,
            tag=f"{name} stock E0",
        )
        stock_new, wall_new = search(
            binary,
            e1_db,
            query_path,
            out / name / "stock_e1.m8",
            out / name / "stock_e1_tmp",
            dbsize=None,
            db_letters=l1,
            query_letters=q_letters,
            tag=f"{name} stock E1",
        )
        workload_row: dict = {
            "name": name,
            "n_query": len(queries),
            "stock_e0_wall_s": wall_old,
            "stock_e1_wall_s": wall_new,
            "cells": [],
        }
        main = one_cell(
            binary=binary,
            out=out,
            workload=name,
            mode="main",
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
        payload["workloads"].append(workload_row)
        print(
            f"{name} |Delta-|={payload['counts']['delta_minus']} "
            f"|Delta+|={payload['counts']['delta_plus']} "
            f"modified={payload['counts']['modified']} "
            f"sum_q_|U_q|={main['sum_q_abs_U']} |E1|={main['abs_E1']}"
        )
        print(f"{name} full d={main['d']}")
        if not main["ordered_equal"]:
            payload["outcome"] = "unexplained"
            payload["stopped_before"] = f"{name} controls"
            write_result(out / "result.json", payload)
            print("outcome=unexplained")
            return 0
        if main["tau"] > 0:
            payload["outcome"] = "tau"
            payload["stopped_before"] = f"{name} controls"
            write_result(out / "result.json", payload)
            print("outcome=tau")
            return 0
        if main["d"] != 0:
            raise s2b.Execution(f"{name}: ordered bytes match and d is {main['d']}")
        for mode, key in (("no_deletion", "C_no_deletion"), ("no_modified", "C_no_modified")):
            cell = one_cell(
                binary=binary,
                out=out,
                workload=name,
                mode=mode,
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
            control_values[mode].append(cell["d"])
            print(f"{name} {key} d={cell['d']}")
        write_result(out / "result.json", payload)
    for mode, key in (("no_deletion", "C_no_deletion"), ("no_modified", "C_no_modified")):
        verdict = control_outcome(control_values[mode])
        payload["controls"][key] = {"outcome": verdict, "d": control_values[mode]}
        if verdict == "UNEXERCISED":
            outcome = "UNEXERCISED"
        print(f"{key} outcome={verdict}")
    payload["outcome"] = outcome
    write_result(out / "result.json", payload)
    print(f"outcome={outcome}")
    return 0


def _self_check_body() -> None:
    if (s2b.BEFORE, s2b.AFTER) != (16, 32) or s2b.G != 4:
        raise AssertionError("registered radii or g drifted")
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
            require_prediction_text = kept
            missing = [item for item in SENTENCES if item not in require_prediction_text]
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

    for draws in PROTEINS.values():
        for key in ("e_before", "e_after", "q_before", "q_after"):
            if draws[0][key] == draws[1][key] or len(draws[0][key]) != 100:
                raise AssertionError("a draw protein was not a distinct 100-mer")
            if any(letter not in ALPHABET for letter in draws[0][key] + draws[1][key]):
                raise AssertionError("a draw protein left the alphabet")

    plan = build_plan(None)
    if len(plan.cells) != 16 or plan.query_only:
        raise AssertionError(f"cell count {len(plan.cells)} query-only {len(plan.query_only)}")
    names = [cell["name"] for cell in plan.cells]
    if names.count("CH10_WOLTR") != 4 or names.count("VHUA_METVO") != 8 or names.count("ATP6_CERS5") != 4:
        raise AssertionError("the 16 cells are not 4, 8, and 4")
    for cell in plan.cells:
        if cell["name"] == "VHUA_METVO":
            if cell["e_necessary"] != ("before",) or cell["q_necessary"] or cell["removing"] != 0:
                raise AssertionError("VHUA is not a reference-before flip on draw 0")
        elif cell["name"] == "CH10_WOLTR":
            if cell["e_necessary"] != ("after",) or cell["q_necessary"] != ("after",) or cell["removing"] != 1:
                raise AssertionError("CH10 is not an after-neighbor flip on draw 1")
        elif cell["e_necessary"] != ("after",) or cell["q_necessary"] != ("after",) or cell["removing"] != 0:
            raise AssertionError("ATP6 is not an after-neighbor flip on draw 0")
    if [edit.kind for edit in plan.measurement] != ["delete", "modify", "modify"]:
        raise AssertionError("measurement families drifted")
    if [edit.name for edit in plan.measurement] != ["CH10_WOLTR", "VHUA_METVO", "ATP6_CERS5"]:
        raise AssertionError("measurement order drifted")
    expected_content = {
        "CH10_WOLTR": "fd041bf8967d8cf791eba379534868e8050ff2016c6b89f858bf6a76509c9ba3",
        "VHUA_METVO": "0d69cf6dd3794f1e8fea6a0c15c9899f9a908781d934f93d1eb70e2798465a5f",
        "ATP6_CERS5": "b978f561d36866b28edff4ed5a5fcb8603a35851f2cdef0b2bb78a3957565c56",
    }
    forbidden = query_proteins()
    for edit in plan.measurement:
        digest = hashlib.sha256(edit.content.encode()).hexdigest()
        if digest != expected_content[edit.name] or edit.content in forbidden:
            raise AssertionError(f"{edit.name} content is not the removing reference neighbor")
        if edit.content == PROTEINS[edit.name][edit.removing]["q_" + edit.side]:
            raise AssertionError(f"{edit.name} placed the query protein")
    if [edit.neighbor_index for edit in plan.measurement] != [64317, 526586, 34511]:
        raise AssertionError("neighbor indices drifted")
    kinds: dict[str, set[str]] = {}
    for edit in plan.families:
        kinds.setdefault(edit.name, set()).add(edit.kind)
        if edit.content in forbidden:
            raise AssertionError("a family edit carries a query protein")
    if any(kinds[name] != {"delete", "modify"} for name in expected_content):
        raise AssertionError("a configuration is missing a family")
    replay = random.Random(SEED)
    if [replay.choice(FAMILIES) for _ in range(3)] != ["delete", "modify", "modify"]:
        raise AssertionError("Random(20261125) family draws drifted")
    again = build_plan(None)
    if again.measurement != plan.measurement or again.families != plan.families:
        raise AssertionError("the plan is not reproducible")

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
            "content": "ACDE",
            "sides": ["before", "after"],
        }]), encoding="utf-8")
        widened = build_plan(extra)
        mirror = random.Random(SEED)
        if mirror.choice(("before", "after")) != "before" or widened.configs[-1]["side"] != "before":
            raise AssertionError("an undetermined extra side was not the first draw")
        if [edit.kind for edit in widened.measurement] != [
            mirror.choice(FAMILIES) for _ in range(4)
        ]:
            raise AssertionError("extra-pair draws shifted the measurement families")
        query_file = Path(tmp) / "query.json"
        query_file.write_text(json.dumps([{
            "name": "QONLY",
            "workload": "TE",
            "q": "WP_q",
            "e": "sp|Z|Q",
            "i": 8,
            "axis": "query",
            "content": "QQQQQQ",
        }]), encoding="utf-8")
        held = build_plan(query_file)
        if [edit.kind for edit in held.measurement] != ["delete", "modify", "modify"]:
            raise AssertionError("a query pair changed the measurement")
        if len(held.query_only) != 1 or held.query_only[0]["name"] != "QONLY":
            raise AssertionError("a query pair was not held")
        if any(edit.content == "QQQQQQ" for edit in held.families):
            raise AssertionError("a query protein was placed next to e")
        try:
            build_plan(Path(tmp) / "missing.json")
        except s2b.Invalid:
            pass
        else:
            raise AssertionError("a missing extra file was treated as the 16 cells")
        created = Path(tmp) / "nested" / "diamond-tmp"
        create_tmpdir(created)
        if not created.is_dir():
            raise AssertionError("tmpdir was not created")

    reference = [(f"r{i}", f"r{i} h", "A" * 40) for i in range(30)]
    deletion = Edit(
        "delete", "T", "TE", "q", "r10", 10, "after", 11, "FLIP",
        "syn|20261125|T|after", 0, (), "",
    )
    modification = Edit(
        "modify", "U", "W1", "q2", "r20", 20, "before", 19, "WWWW",
        "syn|20261125|U|before", 0, (), "",
    )
    edited = apply_edits(reference, [deletion, modification])
    if edited[10] != reference[10] or edited[11] != ("syn|20261125|T|after", "syn|20261125|T|after", "FLIP"):
        raise AssertionError("the deletion did not put the flipping record on e")
    if any(record[0] == "r11" for record in edited):
        raise AssertionError("the deleted neighbor is still in E1")
    if edited[19] != ("r19", "r19 h", "WWWW") or edited[20] != reference[20]:
        raise AssertionError("the modification did not keep the accession and replace the sequence")
    if len(edited) != len(reference):
        raise AssertionError("n changed")
    try:
        apply_edits(reference, [deletion, replace(deletion, name="T2")])
    except s2b.Execution:
        pass
    else:
        raise AssertionError("two edits shared a neighbor")
    part = s2b.Partition(reference, edited, modifications_are_retained=False)
    blind = s2b.Partition(reference, edited, modifications_are_retained=True)
    if "r19" not in part.modified or 19 not in part.delta_minus:
        raise AssertionError("the modified neighbor is not in both delta sets")
    if any(reference[index][0] == "r19" for index in blind.delta_minus):
        raise AssertionError("C_no_modified left the modified accession in Delta-")
    if 11 not in part.delta_minus or "r11" in {record[0] for record in edited}:
        raise AssertionError("the deletion is not in Delta-")
    plus = set(part.delta_plus)
    letter = set(fast_update.halo(edited, plus, 16, 32))
    if s2b.discovery_indices(part, "no_deletion") != plus | letter:
        raise AssertionError("C_no_deletion did not omit only N_E1")
    if s2b.discovery_indices(part, "main") != plus | letter | s2b.n_e1(part):
        raise AssertionError("the full rule dropped N_E1")
    queries = [(f"q{i}", f"q{i}", "Q" * 20) for i in range(8)]
    if s2b.delta_q(queries, queries) != set():
        raise AssertionError("Q0 = Q1 did not make DeltaQ empty")
    stock = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=None)
    pinned = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=DBSIZE)
    counted = s2b.blast_argv(Path("db"), Path("q"), Path("out"), Path("tmp"), dbsize=s2b.letter_total(edited))
    if "--dbsize" in stock or pinned[pinned.index("--dbsize") + 1] != "209017843":
        raise AssertionError("verification dbsize drifted")
    if counted[counted.index("--dbsize") + 1] != str(s2b.letter_total(edited)):
        raise AssertionError("discovery dbsize is not L(E1)")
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
    verify_src = inspect.getsource(run_verify)
    measure_src = inspect.getsource(run_measurement)
    if "one_cell" in verify_src or "run_measurement" in verify_src:
        raise AssertionError("verification starts the main cells")
    if measure_src.index("UNCONSTRUCTIBLE") > measure_src.index("load_inputs"):
        raise AssertionError("an empty measurement reads FASTA")
    if "while" in measure_src:
        raise AssertionError("the driver retries a cell")
    empty = score_verification([(deletion, 0), (modification, 0)], ({"name": "QONLY"},))
    if empty["outcome"] != "UNCONSTRUCTIBLE" or empty["run_main"] or any(row["verified"] for row in empty["rows"]):
        raise AssertionError("a dropped set was not UNCONSTRUCTIBLE")
    query_rows = [row for row in empty["rows"] if row["reason"] == "query_neighbor"]
    if len(query_rows) != 1 or query_rows[0]["verified"]:
        raise AssertionError("a query neighbor was called verified")
    mixed = score_verification([(deletion, 2), (modification, 0)], ())
    if mixed["outcome"] != "edits_remain" or mixed["run_main"] or len(mixed["survived"]) != 1:
        raise AssertionError("a changed line was dropped or the main cells were started")
    if mixed["dropped"][0]["reason"] != "line_unchanged":
        raise AssertionError("an unchanged line was kept")
    if control_outcome([0, 4]) != "UNEXERCISED" or control_outcome([3, 1]) != "exercised":
        raise AssertionError("control outcome drifted")
    line = "q\te\t1\t1\t0\t0\t1\t1\t1\t1\t1\t40"
    same = (line + "\n").encode()
    changed = (line[:-2] + "41\n").encode()
    if pair_d(same, same, "q", "e") != 0 or pair_d(same, changed, "q", "e") == 0:
        raise AssertionError("pair d drifted")
    if s2b.compare.multiset_delta(same, changed)["d"] == 0:
        raise AssertionError("full-output d ignored a changed line")

    import tempfile as claim_tmp
    with claim_tmp.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "result.json"
        write_result(dest, base_payload("prediction_holds"))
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
    ):
        if needle not in sbatch:
            raise AssertionError(f"s2b_flip.sbatch is missing {needle}")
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
        seen: list[list[str]] = []

        def fake_run(argv, stdout=None, stderr=None, check=False):
            flag = argv.index("--tmpdir")
            if not Path(argv[flag + 1]).is_dir():
                raise AssertionError("tmpdir was missing when the process started")
            seen.append(list(argv))
            return subprocess.CompletedProcess(argv, 0, b"", b"")

        blocked = subprocess.run
        subprocess.run = fake_run
        try:
            run_diamond(Path("diamond"), ["blastp", "--tmpdir", str(root / "stock_e0_tmp")], root / "blast.log")
            run_diamond(Path("diamond"), makedb_argv(Path("in.faa"), Path("db"), root / "makedb_tmp"), root / "makedb.log")
            if len(seen) != 2 or seen[0][1] != "blastp" or seen[1][1] != "makedb":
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
            write_result(out / "result.json", {**base_payload("invalid_input"), "reason": str(error)})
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
            existing.update(base_payload("execution"))
            existing["reason"] = str(error)
            write_result(result_path, existing)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
