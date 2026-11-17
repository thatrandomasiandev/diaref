#!/usr/bin/env python3
"""CARC qualification controls (run under Slurm; see carc/jobs/qualify.sbatch). Fresh output directory.

1. identities: binary SHA-256 vs build manifest; inputs and transferred files vs their SHA-256 lists;
2. unit tests: nrec/test_nrec.py and halo/test_halo.py;
3. x86 buffer layout (diagnostic build): delimiter, perimeter padding, masking, record mapping;
4. small end-to-end control (θ_CARC): synthetic update of the first 3,000 Swiss-Prot 2026_01 entries,
   60 development queries; stock twice (determinism), mapping checks, maintained update, byte equality,
   tripwire 0.
A failing test is reported as TEST_FAILURE; a failing command or missing file as INFRASTRUCTURE_FAILURE.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import struct
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "halo")); sys.path.insert(0, str(ROOT / "nrec"))
import contract as C  # noqa: E402
import update as U  # noqa: E402
F = U.F

HALO_ROOT = Path(os.environ["HALO_ROOT"])
INPUTS = HALO_ROOT / "inputs"
XFER = HALO_ROOT / "transfer_20261116"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class TestFailure(Exception):
    pass


def check_sums(listing: Path, base: Path) -> dict:
    bad = {}
    for line in listing.read_text().splitlines():
        h, name = line.split(None, 1)
        p = base / name.lstrip("./") if not Path(name).is_absolute() else Path(name)
        if not p.exists() or sha(p) != h:
            bad[name] = "missing" if not p.exists() else "mismatch"
    return bad


def layout_check(diag: Path, w: Path) -> dict:
    """Dump the packed target buffer with the diagnostic build and check the source-derived layout."""
    w.mkdir(parents=True)
    recs = [("r0", "r0", "MKTAYIAKQRQISFVKSHFSRQ"), ("r1", "r1", "Q" * 40),
            ("r2", "r2", "MKVLAAGIVGLLLAAPWHCDEFNRST"), ("r3", "r3", "AC")]
    fa = F.write_fasta(recs, w / "t.faa")
    q = F.write_fasta([recs[0]], w / "q.faa")
    subprocess.run([str(diag), "makedb", "--in", str(fa), "--db", str(w / "t")], check=True, capture_output=True)
    d = w / "dump"; d.mkdir()
    env = dict(os.environ, DIAMOND_DIAG_DIR=str(d), DIAMOND_DIAG_TARGET="1")
    subprocess.run([str(diag), "blastp", "--db", str(w / "t"), "--query", str(q), "--out", str(w / "o.m8"),
                    "--tmpdir", str(w), *C.THETA], check=True, capture_output=True, env=env)
    raw = (d / "target.bin").read_bytes()
    (n,) = struct.unpack_from("<I", raw, 0); p = 4; out = []
    for _ in range(n):
        (L,) = struct.unpack_from("<I", raw, p); p += 4
        out.append(raw[p:p + L + 48]); p += L + 48
    alphabet = "ARNDCQEGHILKMFPSTWYVBJZX*_"
    enc = lambda s: bytes(alphabet.index(c) for c in s)  # noqa: E731
    res = {"n_records": n, "lengths_match": [len(r) - 48 for r in out] == [len(r[2]) for r in recs]}
    res["first_before_all_delim"] = set(out[0][:16]) == {31}
    res["last_after_all_delim"] = set(out[-1][16 + 2:16 + 2 + 32]) == {31}
    res["single_delimiter_between"] = all(out[k][16 + len(recs[k][2])] == 31 and out[k + 1][15] == 31 and
                                          out[k + 1][14] != 31 for k in range(n - 1) if len(recs[k][2]) >= 2)
    res["self_bytes_are_encoding_or_mask"] = all(all(a == b or a == 23 for a, b in zip(out[k][16:16 + len(recs[k][2])], enc(recs[k][2])))
                                                 for k in range(n))
    res["low_complexity_record_masked_letters"] = sum(b == 23 for b in out[1][16:56])
    res["neighbor_bytes_match_neighbor_record"] = out[2][:15] == out[1][16 + 40 - 15:16 + 40]
    res["passed"] = all(v for k, v in res.items() if isinstance(v, bool))
    return res


def e2e(binary: Path, w: Path) -> dict:
    w.mkdir(parents=True)
    sp = F.read_fasta_fast(INPUTS / "uniprot_sprot_2026_01.fasta.gz")[:3000]
    rng = random.Random(20261116)
    new = [e for i, e in enumerate(sp) if i % 11 != 5]
    for j in rng.sample(range(len(new)), 20):
        i, h, s = new[j]; p = rng.randrange(len(s))
        new[j] = (i, h, s[:p] + ("W" if s[p] != "W" else "Y") + s[p + 1:])
    qr = F.read_fasta_fast(XFER / "files/pilots/pilot4b_two_axis/work/q1000.faa")[:60]
    # Attempt 1 (job 14307509) had a single stock row, too few to exercise the tripwire fault injection.
    # Attempt 2 adds six query sequences to both releases (ids ref_copy_k) and duplicates three queries
    # under new ids, so subjects are shared between queries. Disclosed in carc/QUALIFICATION.md.
    # Attempt 3 (after 14307530: still no query with two rows): each query sequence is placed twice
    # (ref_copy_k_a / _b, far apart), so its query has two candidates and the injection has eligible rows.
    # Attempt 4 (after 14307535: copies sat in different neighbourhoods in the two releases, so every copy
    # entered N_rec — correct selection, but no stable subject): append to BOTH releases the same tail
    # [spacer, copy, spacer, copy, ...] so every copy has identical whole-record neighbours across releases.
    tail = []
    for k, (i, h, s_) in enumerate(qr[:6]):
        for tag in ("a", "b"):
            sid = f"spacer_{k}_{tag}"
            tail.append((sid, sid, "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(60))))
            tail.append((f"ref_copy_{k}_{tag}", f"ref_copy_{k}_{tag} copy of {i}", s_))
    tail.append(("spacer_end", "spacer_end", "".join(rng.choice("ACDEFGHIKLMNPQRSTVWY") for _ in range(60))))
    sp = sp + tail; new = new + tail
    qr = qr + [(f"qcopy_{k}", f"qcopy_{k} copy of {i}", s_) for k, (i, h, s_) in enumerate(qr[:3])]
    old_fa, new_fa = F.write_fasta(sp, w / "E0.faa"), F.write_fasta(new, w / "E1.faa")
    q = F.write_fasta(qr, w / "Q.faa")
    R = {"E0_sha256": sha(old_fa), "E1_sha256": sha(new_fa), "Q_sha256": sha(q)}
    s0 = U.stock(binary, old_fa, q, w / "S0.m8", w / "stock")
    s1 = U.stock(binary, new_fa, q, w / "S1.m8", w / "stock")
    s1b = U.stock(binary, new_fa, q, w / "S1b.m8", w / "stock_b")
    R["stock"] = {"S0": s0, "S1": s1, "S1b": s1b, "S1_rows": len((w / "S1.m8").read_bytes().splitlines())}
    R["stock_deterministic"] = (w / "S1.m8").read_bytes() == (w / "S1b.m8").read_bytes()
    qids, eids = {r[0] for r in F.read_fasta_fast(q)}, {e[0] for e in new}
    rows = [l.split("\t") for l in (w / "S1.m8").read_text().splitlines()]
    R["mapping"] = {"qseqids_subset_of_queries": {r[0] for r in rows} <= qids,
                    "sseqids_subset_of_reference": {r[1] for r in rows} <= eids,
                    "rows": len(rows)}
    info = subprocess.run([str(binary), "dbinfo", "--db", str(w / "stock" / "S1_db")], capture_output=True, text=True).stdout
    R["mapping"]["dbinfo"] = info.strip().splitlines()[-3:]
    R["mapping"]["dbinfo_sequences_match"] = any(l.split()[-1] == str(len(new)) for l in info.splitlines() if "sequences" in l.lower())
    meta = {"binary_sha256": sha(binary), "theta": C.THETA, "cache_sha256": sha(w / "S0.m8"), "query_sha256": sha(q),
            "stock_layout": s0["layout"]}
    st = U.update(diamond=binary, old_fasta=old_fa, new_fasta=new_fa, query=q, cache=w / "S0.m8", cache_meta=meta, work=w / "update")
    R["update"] = {k: v for k, v in st.items() if k != "candidates"}
    if st["status"] != "PUBLISHED":
        R["passed"] = False
        return R
    T = {tuple(r[:2]) for r in rows}
    Cset = {tuple(x) for x in st.get("candidates", [])}
    R["M"] = len(T - Cset)
    R["output_equals_stock"] = st["status"] == "PUBLISHED" and Path(st["output"]).read_bytes() == (w / "S1.m8").read_bytes()
    R["rejections"] = rejections(binary, w, old_fa, new_fa, q, meta, sp, new)
    R["passed"] = (R["rejections"]["passed"] and R["stock_deterministic"] and all(v for k, v in R["mapping"].items() if isinstance(v, bool))
                   and st["status"] == "PUBLISHED" and st.get("tripwire") == 0 and R["M"] == 0 and R["output_equals_stock"])
    return R


def rejections(binary: Path, w: Path, old_fa: Path, new_fa: Path, q: Path, meta: dict, old, new) -> dict:
    """Rejection paths with the real binary (fault injection; not θ workloads):
    (a) duplicate query identifier -> REFUSED before any DIAMOND call, nothing published;
    (b) a cache row deliberately removed for a stable pair whose subject stays in U -> the replay produces a
        non-candidate row, tripwire > 0 -> REFUSED; the provisional output is kept as a diagnostic."""
    R = {}
    qr = F.read_fasta_fast(q)
    dq = F.write_fasta(qr + [qr[0]], w / "Q_dupid.faa")
    m = dict(meta, query_sha256=sha(dq))
    st = U.update(diamond=binary, old_fasta=old_fa, new_fasta=new_fa, query=dq, cache=w / "S0.m8", cache_meta=m, work=w / "reject_dupq")
    R["dup_query"] = {"status": st["status"], "reasons": st["reasons"],
                      "diamond_invoked": any((w / "reject_dupq").glob("*.log")) or (w / "reject_dupq" / "P_disc.faa").exists(),
                      "published": (w / "reject_dupq" / "update_output.m8").exists()}
    import nrec as Rn  # noqa: E402  (registered selection, unchanged)
    s = Rn.selection(old, new, 16, 32)
    dplus = {new[i][0] for i in s["delta"] | s["n_rec"]}
    rows = [l for l in (w / "S0.m8").read_text().splitlines() if l.strip()]
    subj_q, q_rows = {}, {}
    for l in rows:
        a, b = l.split("\t")[:2]
        subj_q.setdefault(b, set()).add(a); q_rows[a] = q_rows.get(a, 0) + 1
    newids = {e[0] for e in new}
    pick = next((l for l in rows if l.split("\t")[1] in newids and l.split("\t")[1] not in dplus
                 and len(subj_q[l.split("\t")[1]]) >= 2 and q_rows[l.split("\t")[0]] >= 2), None)
    if pick is None:
        R["tripwire"] = {"status": "NO_ELIGIBLE_ROW"}
    else:
        c2 = w / "S0_minus_one.m8"; c2.write_text("".join(l + "\n" for l in rows if l != pick))
        m2 = dict(meta, cache_sha256=sha(c2))
        st2 = U.update(diamond=binary, old_fasta=old_fa, new_fasta=new_fa, query=q, cache=c2, cache_meta=m2, work=w / "reject_tau")
        R["tripwire"] = {"removed_row": pick.split("\t")[:2], "status": st2["status"], "reasons": st2["reasons"],
                         "predicates": st2.get("predicates"),
                         "published": (w / "reject_tau" / "update_output.m8").exists(),
                         "provisional_kept": (w / "reject_tau" / "update_output.provisional.m8").exists()}
    R["passed"] = (R["dup_query"]["status"] == "REFUSED" and not R["dup_query"]["diamond_invoked"] and not R["dup_query"]["published"]
                   and "duplicate identifier" in " ".join(R["dup_query"]["reasons"])
                   and R["tripwire"].get("status") == "REFUSED" and "tripwire" in " ".join(R["tripwire"].get("reasons", []))
                   and not R["tripwire"]["published"] and R["tripwire"]["provisional_kept"])
    return R


def main() -> int:
    out = Path(sys.argv[1]).resolve(); binary = Path(sys.argv[2]).resolve(); diag = Path(sys.argv[3]).resolve()
    manifest = Path(sys.argv[4]).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit("output directory must be empty")
    out.mkdir(parents=True, exist_ok=True)
    Q = {"job": os.environ.get("SLURM_JOB_ID"), "host": os.uname().nodename, "checkout_commit":
         subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
         "sources_sha256": {p: sha(ROOT / p) for p in ("halo/contract.py", "halo/update.py", "halo/test_halo.py",
                                                       "nrec/nrec.py", "engineering/fast_update.py", "carc/qualify.py")},
         "binary_sha256": sha(binary), "diag_sha256": sha(diag), "started": time.time()}
    save = lambda: (out / "qualify.json").write_text(json.dumps(Q, indent=1, default=str))  # noqa: E731
    try:
        mtxt = manifest.read_text()
        Q["identities"] = {"binary_in_manifest": Q["binary_sha256"] in mtxt, "diag_in_manifest": Q["diag_sha256"] in mtxt,
                           "inputs_bad": check_sums(INPUTS / "SHA256SUMS", HALO_ROOT),
                           "transfer_bad": check_sums(XFER / "SHA256SUMS.carc", XFER / "files")}
        Q["identities"]["transfer_bad"].pop("halo-repo.bundle", None); Q["identities"]["transfer_bad"].pop("diamond-src.bundle", None)
        if not (Q["identities"]["binary_in_manifest"] and Q["identities"]["diag_in_manifest"]) or \
                Q["identities"]["inputs_bad"] or Q["identities"]["transfer_bad"]:
            raise TestFailure("identity verification failed")
        save()
        ut = {}
        for t in ("nrec/test_nrec.py", "halo/test_halo.py"):
            p = subprocess.run([sys.executable, "-I", str(ROOT / t)], capture_output=True, text=True)
            ut[t] = {"exit": p.returncode, "tail": (p.stdout + p.stderr)[-1500:]}
        Q["unit_tests"] = ut; save()
        if any(v["exit"] for v in ut.values()):
            raise TestFailure("unit tests failed")
        Q["layout"] = layout_check(diag, out / "layout"); save()
        if not Q["layout"]["passed"]:
            raise TestFailure("x86 buffer layout check failed")
        Q["e2e"] = e2e(binary, out / "e2e"); save()
        if not Q["e2e"]["passed"]:
            raise TestFailure("end-to-end control failed")
        Q["outcome"] = "QUALIFIED"
    except TestFailure as e:
        Q["outcome"] = "TEST_FAILURE"; Q["reason"] = str(e)
    except Exception as e:  # command failure, missing file, crash
        Q["outcome"] = "INFRASTRUCTURE_FAILURE"; Q["reason"] = repr(e); Q["traceback"] = traceback.format_exc()
    Q["finished"] = time.time()
    save()
    print(Q["outcome"], Q.get("reason", ""))
    return 0 if Q["outcome"] == "QUALIFIED" else 1


if __name__ == "__main__":
    sys.exit(main())
