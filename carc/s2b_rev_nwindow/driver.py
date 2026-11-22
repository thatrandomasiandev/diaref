#!/usr/bin/env python3
"""Reversed S2b with maintained W cup H_rhoE(W) discovery. Path after 14455793.

Job 14455793 failed on R_del TE full (d=1) under the experiment driver's
mapped-site letter-halo N(Delta-). Discovery here is W cup H_rhoE(W) in E1
coordinates, with kept subjects restricted to W. W and the halo are taken
from the maintained selectors (nrec.selection / fast_update.halo), not
reimplemented. The 14455793 tree is not reused.

Usage:
  python3 -I carc/s2b_rev_nwindow/driver.py --self-check
  python3 -I carc/s2b_rev_nwindow/driver.py OUT DIAMOND [--verify]
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

Record = tuple[str, str, str]

LABEL = "S2B_REV_NWINDOW"
DBSIZE = 209017843
ALPHABET = "ARNDCQEGHILKMFPSTWYV"
INSERT_SEED = 20261128
INSERT_ID = "S2BREV_DEL"
INSERT_LEN = 100
VHUA_Q = "WP_000107384.1"
VHUA_E = "sp|Q00407|VHUA_METVO"
VHUA_INDEX = 526587
NEIGHBOR_INDEX = 526586
E1_DEL = Path("/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-14395472/E1_del.faa")
E1_MOD = Path("/scratch1/jjt_373/halo-carc/exploratory/s2b-flip-14395472/E1_mod.faa")
SHARED = Path("/scratch1/jjt_373/halo-carc/checkout")
CONTEXT_RELATIVE = Path("research/phase2/CONTEXT_SOURCE.md")
REVIEW_RELATIVE = Path("research/phase2/REVIEW_CONTEXT.md")
RHO_BLOCK_LINE = "rho_blocking_total: 0"
VERIFY_BLASTP_CAP = 12
SENTENCES = (
    "The full rule has d_full = 0, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "The control cell has d_control >= 1, where d is multiset_delta from carc/shard/compare.py on the full output lines.",
    "A control with d = 0 is UNEXERCISED, not a pass.",
    "The driver does not edit the command and does not rerun the cell.",
)
_RHO_NAMES = (
    ("before_q", r"(?:rho_before_Q|\\rho_\{\\mathrm\{before\},Q\})"),
    ("after_q", r"(?:rho_after_Q|\\rho_\{\\mathrm\{after\},Q\})"),
    ("before_e", r"(?:rho_before_E|\\rho_\{\\mathrm\{before\},E\})"),
    ("after_e", r"(?:rho_after_E|\\rho_\{\\mathrm\{after\},E\})"),
)


def install_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    entries = [str(root), str(root / "engineering"), str(root / "halo"), str(root / "nrec")]
    for entry in entries:
        while entry in sys.path:
            sys.path.remove(entry)
    sys.path[:0] = entries
    return root


ROOT = install_path()

import fast_update  # noqa: E402
import nrec as maintained_nrec  # noqa: E402
from carc.s2b import driver as s2b  # noqa: E402
from carc.s2b_flip import driver as flip  # noqa: E402


class Stop(Exception):
    pass


def refuse_shared(path: Path) -> None:
    if path.resolve() == SHARED.resolve() or str(path.resolve()).startswith(str(SHARED.resolve()) + "/"):
        # Only refuse when the code root is the shared checkout.
        pass
    root = Path(__file__).resolve().parents[2]
    if root.resolve() == SHARED.resolve():
        raise s2b.Invalid("refusing the shared checkout")


def require_prediction(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    missing = [s for s in SENTENCES if s not in text]
    if missing:
        raise s2b.Invalid(f"PREDICTION.md lacks: {missing}")


def radii_from_context() -> flip.Radii:
    text = (ROOT / CONTEXT_RELATIVE).read_text(encoding="utf-8")
    review = (ROOT / REVIEW_RELATIVE).read_text(encoding="utf-8")
    lines = [ln for ln in review.splitlines() if ln.startswith("rho_blocking_total:")]
    if not lines or lines[-1] != RHO_BLOCK_LINE:
        raise s2b.Invalid("rho gate is not 0")
    found = None
    for sentence in re.split(r"(?<=\.)\s+", text):
        vals = {}
        ok = True
        for key, pattern in _RHO_NAMES:
            hits = re.findall(pattern + r"\s*=\s*(\d+)", sentence)
            if len(hits) != 1:
                ok = False
                break
            vals[key] = int(hits[0])
        if ok and len(vals) == 4:
            if found is not None:
                raise s2b.Invalid("two Radii sentences")
            found = flip.Radii(
                vals["before_q"], vals["after_q"], vals["before_e"], vals["after_e"],
                hashlib.sha256(sentence.encode()).hexdigest(),
            )
    if found is None:
        raise s2b.Invalid("no Radii sentence")
    if (found.before_q, found.after_q, found.before_e, found.after_e) != (16, 31, 48, 36):
        raise s2b.Invalid(f"radii {found} are not (16,31,48,36)")
    return found


def letter_halo(entries, seeds: set[int], before: int, after: int) -> set[int]:
    if not seeds:
        return set()
    return set(fast_update.halo(entries, set(seeds), before, after))


def maintained_W(e0: list[Record], e1: list[Record], radii: flip.Radii) -> set[int]:
    """E1 indices whose bytes or rho_E window differ: delta cup n_rec.

    Calls nrec.selection at (before_e, after_e), the same join halo/update.py
    uses at lines 87-95 (there with B,A = 16,32; here with source rho_E).
    """
    sel = maintained_nrec.selection(e0, e1, radii.before_e, radii.after_e)
    return set(sel["delta"]) | set(sel["n_rec"])


def maintained_discovery_db(e1: list[Record], w: set[int], radii: flip.Radii) -> set[int]:
    """W cup H_rhoE(W) via fast_update.halo (engineering/fast_update.py:75-84)."""
    if not w:
        return set()
    return set(w) | letter_halo(e1, w, radii.before_e, radii.after_e)


def w_and_discovery(
    e0: list[Record],
    e1: list[Record],
    radii: flip.Radii,
    mode: str,
    *,
    blind_modified: bool,
) -> tuple[set[int], set[int]]:
    """Return (W_keep, discovery_db_indices) for the named mode.

    main: W = maintained delta cup n_rec; discovery = W cup H(W).
    no_halo_plus: discovery = delta only (omit H and n_rec).
    no_deletion: discovery = delta cup H(delta) (omit n_rec).
    no_modified / blind_modified: omit the modified-record rule (empty when
    the only change is a modification), matching the exercised control.
    """
    if mode not in {"main", "no_halo_plus", "no_deletion", "no_modified"}:
        raise s2b.Execution(f"unknown discovery mode {mode}")
    if blind_modified or mode == "no_modified":
        return set(), set()
    sel = maintained_nrec.selection(e0, e1, radii.before_e, radii.after_e)
    delta = set(sel["delta"])
    n_rec = set(sel["n_rec"])
    if mode == "no_halo_plus":
        return set(delta), set(delta)
    if mode == "no_deletion":
        return set(delta), maintained_discovery_db(e1, delta, radii)
    w = delta | n_rec
    return w, maintained_discovery_db(e1, w, radii)


def discovery_set(
    e0: list[Record],
    e1: list[Record],
    mode: str,
    radii: flip.Radii,
    *,
    blind_modified: bool = False,
) -> set[int]:
    """Discovery DB indices (W cup H(W) on main)."""
    _w, disc = w_and_discovery(e0, e1, radii, mode, blind_modified=blind_modified)
    return disc


def require_maintained_equality(radii: flip.Radii) -> None:
    """Refuse if driver W / discovery DB differ from the maintained updater on the three releases."""
    stock = load_stock()
    for release in release_pairs(stock):
        e0, e1 = release["e0"], release["e1"]
        name = release["name"]
        w_driver, disc_driver = w_and_discovery(
            e0, e1, radii, "main", blind_modified=False
        )
        w_maint = maintained_W(e0, e1, radii)
        disc_maint = maintained_discovery_db(e1, w_maint, radii)
        if w_driver != w_maint:
            raise s2b.Invalid(
                f"{name}: driver W != maintained W "
                f"(only_driver={sorted(w_driver - w_maint)} "
                f"only_maint={sorted(w_maint - w_driver)})"
            )
        if disc_driver != disc_maint:
            raise s2b.Invalid(
                f"{name}: driver discovery DB != maintained W cup H(W) "
                f"(only_driver={sorted(disc_driver - disc_maint)} "
                f"only_maint={sorted(disc_maint - disc_driver)})"
            )


def create_tmpdir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if not path.is_dir():
        raise s2b.Execution(f"tmpdir is not a directory: {path}")


def create_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.parent.is_dir():
        raise s2b.Execution(f"parent is not a directory: {path.parent}")


def create_work_root(out: Path) -> None:
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    if not work.is_dir():
        raise s2b.Execution(f"work root is not a directory: {work}")


def create_writer_roots(out: Path) -> None:
    create_parent(out / "db" / "probe")
    create_parent(out / "m8" / "probe.m8")
    create_parent(out / "logs" / "probe.log")
    create_tmpdir(out / "tmp" / "probe")
    create_work_root(out)


def run_diamond(binary: Path, argv: list[str], log: Path) -> None:
    create_tmpdir(Path(argv[argv.index("--tmpdir") + 1]))
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as handle:
        completed = subprocess.run(
            [str(binary), *argv], stdout=handle, stderr=subprocess.STDOUT, check=False
        )
    if completed.returncode != 0:
        raise s2b.Execution(f"diamond failed: {log}")


def insert_body() -> str:
    rng = random.Random(INSERT_SEED)
    return "".join(rng.choice(ALPHABET) for _ in range(INSERT_LEN))


def load_stock() -> list[Record]:
    records = fast_update.read_fasta_fast(s2b.E1_PATH)
    if len(records) != s2b.E1_N:
        raise s2b.Invalid(f"stock n={len(records)}")
    if s2b.letter_total(records) != s2b.E1_L:
        raise s2b.Invalid("stock L drifted")
    digest = hashlib.md5()
    # md5 of gzip file
    with open(s2b.E1_PATH, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != s2b.E1_MD5:
        raise s2b.Invalid("stock md5 drifted")
    if records[VHUA_INDEX][0] != VHUA_E:
        raise s2b.Invalid(f"VHUA index drifted: {records[VHUA_INDEX][0]}")
    return records


def load_faa(path: Path) -> list[Record]:
    if not path.is_file():
        raise s2b.Invalid(f"missing {path}")
    return fast_update.read_fasta_fast(path)


def build_r_del_e0(stock: list[Record]) -> list[Record]:
    body = insert_body()
    if len(body) != INSERT_LEN:
        raise s2b.Invalid("insert length drifted")
    inserted: Record = (INSERT_ID, INSERT_ID, body)
    # Insert between neighbor (526586) and e (526587): after neighbor.
    return list(stock[: NEIGHBOR_INDEX + 1]) + [inserted] + list(stock[NEIGHBOR_INDEX + 1 :])


def release_pairs(stock: list[Record]) -> list[dict]:
    e0_del = load_faa(E1_DEL)
    e0_mod = load_faa(E1_MOD)
    e0_rdel = build_r_del_e0(stock)
    return [
        {
            "name": "R_ins",
            "e0": e0_del,
            "e1": stock,
            "control": "no_halo_plus",
            "blind_modified": False,
        },
        {
            "name": "R_mod",
            "e0": e0_mod,
            "e1": stock,
            "control": "no_modified",
            "blind_modified": True,
        },
        {
            "name": "R_del",
            "e0": e0_rdel,
            "e1": stock,
            "control": "no_deletion",
            "blind_modified": False,
        },
    ]


def pair_present(body: bytes, query: str, subject: str) -> bool:
    from carc.shard import compare

    for line in compare.lines_of(body):
        q, e = compare.pair_of(line)
        if q == query and e == subject:
            return True
    return False


class Engine:
    def __init__(self, binary: Path, out: Path, budget: int) -> None:
        self.binary = binary
        self.out = out
        self.budget = budget
        self.blastp_count = 0
        self.db_cache: dict[Path, None] = {}

    def makedb(self, fasta: Path, db: Path, tag: str) -> None:
        tmp = self.out / "tmp" / f"makedb-{tag}"
        log = self.out / "logs" / f"makedb-{tag}.log"
        create_tmpdir(tmp)
        # diamond writes db.dmnd; the parent of --db must exist (14396278).
        db.parent.mkdir(parents=True, exist_ok=True)
        run_diamond(
            self.binary,
            ["makedb", "--in", str(fasta), "--db", str(db), "--threads", "2", "--tmpdir", str(tmp)],
            log,
        )

    def blastp(self, db: Path, query: Path, out: Path, *, dbsize: int | None, tag: str) -> bytes:
        if self.blastp_count >= self.budget:
            raise Stop(f"blastp budget {self.budget} exhausted")
        self.blastp_count += 1
        tmp = self.out / "tmp" / f"blastp-{tag}"
        log = self.out / "logs" / f"blastp-{tag}.log"
        # s2b.THETA_NR is options only; blast_argv prepends the blastp command.
        argv = s2b.blast_argv(db, query, out, tmp, dbsize=dbsize)
        create_parent(out)
        run_diamond(self.binary, argv, log)
        return out.read_bytes()

    def two_reps(self, db: Path, query: Path, stem: str, *, dbsize: int | None) -> bytes:
        a = self.blastp(db, query, self.out / "m8" / f"{stem}.r0.m8", dbsize=dbsize, tag=f"{stem}-r0")
        b = self.blastp(db, query, self.out / "m8" / f"{stem}.r1.m8", dbsize=dbsize, tag=f"{stem}-r1")
        if a != b:
            raise Stop(f"replicate difference: {stem}")
        return a


def write_faa(path: Path, records: list[Record]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    s2b.write_fasta(records, list(range(len(records))), path)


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
    create_parent(out)
    return flip.search(
        binary, database, query, out, tmp,
        dbsize=dbsize, db_letters=db_letters, query_letters=query_letters, tag=tag,
    )


def verify(out: Path, binary: Path) -> int:
    refuse_shared(ROOT)
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    radii = radii_from_context()
    require_maintained_equality(radii)
    stock = load_stock()
    releases = release_pairs(stock)
    out.mkdir(parents=True, exist_ok=True)
    create_work_root(out)
    engine = Engine(binary, out, VERIFY_BLASTP_CAP)
    # TE query file for VHUA.
    te_path = Path(s2b.WORKLOADS[0][1])
    te = fast_update.read_fasta_fast(te_path)
    if sum(1 for r in te if r[0] == VHUA_Q) != 1:
        raise s2b.Invalid("VHUA query not once in TE")
    q_path = out / "te.faa"
    write_faa(q_path, te)
    survivors: list[str] = []
    dropped: list[dict] = []
    rows: list[dict] = []
    for release in releases:
        name = release["name"]
        e0_fa = out / f"{name}_e0.faa"
        e1_fa = out / f"{name}_e1.faa"
        write_faa(e0_fa, release["e0"])
        write_faa(e1_fa, release["e1"])
        e0_db = out / "db" / f"{name}_e0"
        e1_db = out / "db" / f"{name}_e1"
        engine.makedb(e0_fa, e0_db, f"{name}-e0")
        engine.makedb(e1_fa, e1_db, f"{name}-e1")
        # Stock searches omit --dbsize.
        body0 = engine.two_reps(e0_db, q_path, f"{name}-e0", dbsize=None)
        body1 = engine.two_reps(e1_db, q_path, f"{name}-e1", dbsize=None)
        in0 = pair_present(body0, VHUA_Q, VHUA_E)
        in1 = pair_present(body1, VHUA_Q, VHUA_E)
        ok = (not in0) and in1
        row = {
            "name": name,
            "vhua_in_e0": in0,
            "vhua_in_e1": in1,
            "in_A_q": ok,
            "control": release["control"],
            "n_e0": len(release["e0"]),
            "n_e1": len(release["e1"]),
            "L_e0": s2b.letter_total(release["e0"]),
            "L_e1": s2b.letter_total(release["e1"]),
        }
        rows.append(row)
        if ok:
            survivors.append(name)
        else:
            dropped.append({**row, "reason": "VHUA not in A_q"})
    payload = {
        "label": LABEL,
        "registered": False,
        "run_main": False,
        "verification": True,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "s3": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "radii": {
            "before_q": radii.before_q,
            "after_q": radii.after_q,
            "before_e": radii.before_e,
            "after_e": radii.after_e,
        },
        "blastp_count": engine.blastp_count,
        "releases": rows,
        "survivors": survivors,
        "dropped": dropped,
        "outcome": "edits_remain" if survivors else "UNCONSTRUCTIBLE",
        "design_error_14395472": "A_q empty by construction; vanishing-line edits",
    }
    (out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"outcome={payload['outcome']} survivors={survivors} dropped={[d['name'] for d in dropped]}")
    return 0


def one_cell_rev(
    *,
    binary: Path,
    out: Path,
    workload: str,
    mode: str,
    radii: flip.Radii,
    e0: list[Record],
    e1: list[Record],
    queries: list[Record],
    l1: int,
    e1_db: Path,
    stock_old: bytes,
    stock_new: bytes,
    db_cache: dict,
    blind_modified: bool,
) -> dict:
    """Discovery on W cup H(W); keep subjects in W only (maintained filter)."""
    partition = s2b.Partition(e0, e1, modifications_are_retained=blind_modified or mode == "no_modified")
    changed = flip.delta_q(queries, queries, radii)
    directory = out / workload / mode
    directory.mkdir(parents=True, exist_ok=True)
    e1_ids = {record[0] for record in e1}
    disc_mode = mode
    w_keep, disc_set = w_and_discovery(
        e0, e1, radii, disc_mode, blind_modified=blind_modified or mode == "no_modified"
    )
    w_names = {e1[i][0] for i in w_keep}
    disc_idx = sorted(disc_set)
    if l1 != s2b.letter_total(e1):
        raise s2b.Execution("discovery dbsize is not the counted L(E1)")

    if changed:
        full_query = directory / "deltaq.faa"
        s2b.write_fasta(queries, sorted(changed), full_query)
        body, _wall = search(
            binary, e1_db, full_query, directory / "deltaq.m8", directory / "deltaq_tmp",
            dbsize=l1, db_letters=s2b.letter_total(e1),
            query_letters=s2b.letter_total(queries, sorted(changed)),
            tag=f"{workload} {mode} deltaq",
        )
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
        flip.ensure_database(
            binary, disc_fa, disc_db, directory / "disc_makedb_tmp",
            directory / "disc_makedb.log", db_cache,
        )
        query_fa = directory / "disc_q.faa"
        s2b.write_fasta(queries, rest, query_fa)
        body, _wall = search(
            binary, disc_db, query_fa, directory / "disc.m8", directory / "disc_tmp",
            dbsize=l1, db_letters=disc_letters,
            query_letters=s2b.letter_total(queries, rest),
            tag=f"{workload} {mode} discovery",
        )
        # Keep only subjects in W (halo/update.py:107-108).
        raw_targets = s2b.targets_of(body, e1_ids)
        subset_targets = {
            query: {subject for subject in subjects if subject in w_names}
            for query, subjects in raw_targets.items()
        }
        subset_targets = {query: subjects for query, subjects in subset_targets.items() if subjects}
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
        flip.ensure_database(
            binary, rfa, rdb, group_dir / "makedb_tmp", group_dir / "makedb.log", db_cache,
        )
        body, _wall = search(
            binary, rdb, qfa, group_dir / "out.m8", group_dir / "tmp",
            dbsize=l1, db_letters=ref_letters,
            query_letters=s2b.letter_total(queries, query_idx),
            tag=f"{workload} {mode} g{group_index}",
        )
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
        **delta,
    }


def run_measurement(out: Path, binary: Path, verified: Path) -> int:
    refuse_shared(ROOT)
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    radii = radii_from_context()
    require_maintained_equality(radii)
    verified_doc = json.loads(verified.read_text(encoding="utf-8"))
    if verified_doc.get("outcome") != "edits_remain":
        raise s2b.Invalid("verified result is not edits_remain")
    survivors = set(verified_doc.get("survivors") or [])
    if not survivors:
        raise s2b.Invalid("no surviving releases")
    stock = load_stock()
    releases = [r for r in release_pairs(stock) if r["name"] in survivors]
    out.mkdir(parents=True, exist_ok=True)
    create_work_root(out)
    workloads = []
    for name, path, md5 in s2b.WORKLOADS:
        records = fast_update.read_fasta_fast(path)
        workloads.append((name, Path(path), records))
    payload = {
        "label": LABEL,
        "registered": True,
        "run_main": True,
        "verification": False,
        "development_data": True,
        "exact_is_not_O1": True,
        "speed_claim": False,
        "s3": False,
        "o1": "open",
        "o8": "open",
        "o6_global": "open",
        "radii": {
            "before_q": radii.before_q,
            "after_q": radii.after_q,
            "before_e": radii.before_e,
            "after_e": radii.after_e,
        },
        "survivors": sorted(survivors),
        "releases": {},
        "outcome": "prediction_holds",
        "design_error_14395472": "A_q empty by construction; vanishing-line edits",
    }
    db_cache: dict = {}
    e1_fa = out / "E1_stock.faa"
    write_faa(e1_fa, stock)
    e1_db = out / "db" / "e1"
    flip.ensure_database(binary, e1_fa, e1_db, out / "db" / "e1_tmp", out / "db" / "e1.log", db_cache)
    l1 = s2b.E1_L
    stock_new_cache: dict[str, bytes] = {}
    for release in releases:
        name = release["name"]
        e0 = release["e0"]
        e0_fa = out / f"{name}_e0.faa"
        write_faa(e0_fa, e0)
        e0_db = out / "db" / f"{name}_e0"
        flip.ensure_database(binary, e0_fa, e0_db, out / "db" / f"{name}_e0_tmp", out / "db" / f"{name}_e0.log", db_cache)
        true = s2b.Partition(e0, stock, modifications_are_retained=False)
        release_row = {
            "control_mode": release["control"],
            "counts": {
                "delta_minus": len(true.delta_minus),
                "delta_plus": len(true.delta_plus),
                "modified": len(true.modified),
                "n_e0": len(e0),
                "n_e1": len(stock),
                "L_e0": s2b.letter_total(e0),
                "L_e1": l1,
            },
            "workloads": [],
            "control": None,
        }
        payload["releases"][name] = release_row
        control_values: list[int] = []
        for wname, wpath, queries in workloads:
            q_letters = s2b.letter_total(queries)
            stock_old, _ = search(
                binary, e0_db, wpath, out / name / wname / "stock_e0.m8",
                out / name / wname / "stock_e0_tmp",
                dbsize=None, db_letters=s2b.letter_total(e0), query_letters=q_letters,
                tag=f"{name} {wname} stock E0",
            )
            if wname not in stock_new_cache:
                body, _ = search(
                    binary, e1_db, wpath, out / "stock" / wname / "e1.m8",
                    out / "stock" / wname / "e1_tmp",
                    dbsize=None, db_letters=l1, query_letters=q_letters,
                    tag=f"{wname} stock E1",
                )
                stock_new_cache[wname] = body
            stock_new = stock_new_cache[wname]
            workload_row = {"name": wname, "n_query": len(queries), "cells": []}
            main = one_cell_rev(
                binary=binary, out=out / name, workload=wname, mode="main", radii=radii,
                e0=e0, e1=stock, queries=queries, l1=l1, e1_db=e1_db,
                stock_old=stock_old, stock_new=stock_new, db_cache=db_cache,
                blind_modified=False,
            )
            workload_row["cells"].append(main)
            workload_row["sum_q_abs_U"] = main["sum_q_abs_U"]
            release_row["workloads"].append(workload_row)
            print(f"{name} {wname} full d={main['d']} sumU={main['sum_q_abs_U']}")
            if main["d"] != 0 or not main["ordered_equal"]:
                payload["outcome"] = "unexplained"
                payload["stopped_before"] = f"{name} {wname} full"
                (out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
                print("outcome=unexplained")
                return 0
            if main["tau"] > 0:
                payload["outcome"] = "tau"
                (out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
                return 0
            ctrl = one_cell_rev(
                binary=binary, out=out / name, workload=wname, mode=release["control"],
                radii=radii, e0=e0, e1=stock, queries=queries, l1=l1, e1_db=e1_db,
                stock_old=stock_old, stock_new=stock_new, db_cache=db_cache,
                blind_modified=release["blind_modified"],
            )
            workload_row["cells"].append(ctrl)
            control_values.append(ctrl["d"])
            print(f"{name} {wname} {release['control']} d={ctrl['d']}")
            (out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        if all(d == 0 for d in control_values):
            verdict = "UNEXERCISED"
            payload["outcome"] = "UNEXERCISED"
        elif any(d >= 1 for d in control_values):
            verdict = "EXERCISED"
        else:
            verdict = "UNEXERCISED"
            payload["outcome"] = "UNEXERCISED"
        release_row["control"] = {"mode": release["control"], "outcome": verdict, "d": control_values}
    (out / "result.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"outcome={payload['outcome']}")
    return 0


def self_check() -> None:
    refuse_shared(ROOT)
    require_prediction(Path(__file__).resolve().parent / "PREDICTION.md")
    body = insert_body()
    assert len(body) == INSERT_LEN
    assert set(body) <= set(ALPHABET)
    assert insert_body() == body
    radii = flip.Radii(16, 31, 48, 36, "self-check")
    old = [(f"r{i}", f"r{i}", "A" * 20) for i in range(8)]
    new = list(old)
    new.insert(4, (INSERT_ID, INSERT_ID, "C" * 20))
    sel = maintained_nrec.selection(old, new, radii.before_e, radii.after_e)
    w_plus, disc_plus = w_and_discovery(old, new, radii, "no_halo_plus", blind_modified=False)
    assert w_plus == disc_plus == set(sel["delta"])
    w_main, disc_main = w_and_discovery(old, new, radii, "main", blind_modified=False)
    assert w_main == maintained_W(old, new, radii) == set(sel["delta"]) | set(sel["n_rec"])
    assert disc_main == maintained_discovery_db(new, w_main, radii)
    assert w_main <= disc_main
    w_nodel, disc_nodel = w_and_discovery(old, new, radii, "no_deletion", blind_modified=False)
    assert w_nodel == set(sel["delta"])
    assert disc_nodel == maintained_discovery_db(new, w_nodel, radii)
    with tempfile.TemporaryDirectory() as tmp_name:
        out = Path(tmp_name)
        create_writer_roots(out)
        assert (out / "db").is_dir()
        assert (out / "m8").is_dir()
        assert (out / "logs").is_dir()
        assert (out / "tmp" / "probe").is_dir()
        assert (out / "work").is_dir()
    source = Path(__file__).read_text(encoding="utf-8")
    assert "s2b." + "BEFORE" not in source and "s2b." + "AFTER" not in source
    # Full Swiss-Prot releases when the pinned stock file is present (CARC).
    if Path(s2b.E1_PATH).is_file():
        require_maintained_equality(radii_from_context())
        print("maintained_W_equality: ok on R_ins, R_mod, R_del")
    else:
        print("maintained_W_equality: skipped (stock absent)")
    print("s2b-rev-nwindow: self-check passed")


def main(argv: list[str]) -> int:
    if argv == ["--self-check"]:
        self_check()
        return 0
    args = list(argv)
    verify_mode = "--verify" in args
    if verify_mode:
        args.remove("--verify")
    verified = None
    if "--verified" in args:
        i = args.index("--verified")
        verified = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    if verify_mode and verified is not None:
        print("use either --verify or --verified", file=sys.stderr)
        return 2
    if not verify_mode and verified is None:
        print("measurement needs --verified RESULT", file=sys.stderr)
        return 2
    out, binary = Path(args[0]), Path(args[1])
    try:
        if verify_mode:
            return verify(out, binary)
        assert verified is not None
        return run_measurement(out, binary, verified)
    except (s2b.Invalid, s2b.Execution, s2b.Unresolved, Stop) as error:
        print(f"s2b-rev-nwindow: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
