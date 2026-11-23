#!/usr/bin/env python3
"""Parse data/ into numbers.tex, series.json, and CLAIMS.md.

Fails if a traced pattern is absent. Does not invent a missing count.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DRAFT = Path(__file__).resolve().parents[1]
DATA = DRAFT / "data"
FIG = DRAFT / "figures"


def read(name: str) -> str:
    return (DATA / name).read_text()


def need(pattern: str, text: str, flags: int = 0) -> re.Match[str]:
    match = re.search(pattern, text, flags)
    if not match:
        raise SystemExit(f"untraced pattern: {pattern}")
    return match


def tex_escape_text(value: str) -> str:
    return (
        value.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("#", "\\#")
    )


def cmd_int(name: str, value: int) -> str:
    return f"\\newcommand{{\\{name}}}{{{value}}}"


def cmd_text(name: str, value: str) -> str:
    return f"\\newcommand{{\\{name}}}{{{tex_escape_text(value)}}}"


def cmd_raw(name: str, value: str) -> str:
    """Value is already LaTeX."""
    return f"\\newcommand{{\\{name}}}{{{value}}}"


def main() -> None:
    grid = read("RESULT_GRID.md")
    controls = read("RESULT_CONTROLS.md")
    ablation = read("ablation_RESULT.md")
    distance = read("distance_RESULT.md")
    blast = read("blast_RESULT.md")
    mp = read("mp_chunked_REVIEW.md")
    rdel = read("RDEL_DIAGNOSIS.md")
    mmseqs = read("MMSEQS_CONTRACT.md")
    s3 = read("S3_DESIGN.md")
    gaps = read("GAP_COUNTS.md")
    context = read("CONTEXT_SOURCE.md")
    swiss = read("SWISSPROT_FALLBACK.md")
    real_review = read("real_release_REVIEW.md")
    window = read("window2_PROTOCOL.md")
    model = read("MODEL.md")
    contract = read("contract.py")
    spec = read("SPEC.md")
    dbsize = read("REVIEW_DBSIZE.md")
    update = read("cutinv_update.py")
    flip = read("s2b_flip_REVIEW.md")
    nrec = read("nrec_RESULT.md")

    n_ref = int(need(r"`n = (\d+)` and `L = (\d+)`", grid).group(1))
    l_ref = int(need(r"`n = (\d+)` and `L = (\d+)`", grid).group(2))
    grid_pass = int(need(r"(\d+) of (\d+) cells are `exact = pass`", grid).group(1))
    grid_total = int(need(r"(\d+) of (\d+) cells are `exact = pass`", grid).group(2))
    if (grid_pass, grid_total) != (36, 36):
        raise SystemExit(f"grid count changed: {grid_pass}/{grid_total}")
    need(
        r"The 36 cells are `k` in \{2, 4, 8\}, cut in \{natural, targeted\}, "
        r"`g` in \{1, 4\}, workload in \{`W1`, `T_E`, `T_Q`\}",
        grid,
    )
    nq = {
        "W1": int(need(r"\| `W1` \| (\d+) \|", grid).group(1)),
        "T_E": int(need(r"\| `T_E` \| (\d+) \|", grid).group(1)),
        "T_Q": int(need(r"\| `T_Q` \| (\d+) \|", grid).group(1)),
    }

    d_unpin = int(need(r"The cell has `d = (\d+)`", controls).group(1))
    d_unpin_changed = int(need(r"value-changed (\d+)", controls).group(1))
    phi_unpin = need(r"`φ = (\d+)/(\d+)`", controls)
    hit = need(r"`hit = (\d+)` out of (\d+)", controls)
    n_hit, n_m = int(hit.group(1)), int(hit.group(2))
    naive = {}
    for k, d in (("2", None), ("4", None), ("8", None)):
        row = need(
            rf"\| `T_E` \| targeted \| {k} \| (\d+) \| (\d+) \|",
            controls,
        )
        if row.group(1) != row.group(2):
            raise SystemExit(f"naive d and extra differ at k={k}")
        naive[k] = int(row.group(1))
    need(r"`θ_nr` at `B` in \{2, 4, 8\}.*`d = 0`", controls, re.S)
    dep_exact = len(
        re.findall(r"\| `EXACT` `[^`]+` `g = [14]` \| 0 \| 0 \|", controls)
    )
    if dep_exact != 4:
        raise SystemExit(f"dependency exact cells: {dep_exact}")

    def arm(workload: str, arm: str) -> int:
        return int(
            need(rf"\| `{workload}` \| {arm} \| (\d+) \|", ablation).group(1)
        )

    d_halo_e_te = arm("T_E", "U-E")
    d_halo_e_w = arm("W1", "U-E")
    d_halo_q = arm("T_Q", "U-Q")
    if arm("W1", "U") != 0 or arm("T_E", "U") != 0 or arm("T_Q", "U") != 0:
        raise SystemExit("full-on ablation is not 0")

    d_miss_w = int(
        need(
            r"\| `W1` \| .*? vs .*? \| (\d+) \| 0 \|",
            distance,
        ).group(1)
    )
    d_miss_te = int(
        need(
            r"\| `T_E` \| .*? vs .*? \| (\d+) \| 0 \|",
            distance,
        ).group(1)
    )

    d_heap_te = int(need(r"\| TE \| (\d+) \|", blast).group(1))
    d_heap_w = int(need(r"\| W1 \| (\d+) \|", blast).group(1))
    need(r"C0 holds for both workloads", blast)
    need(r"\| \\\(T_E\\\) \| 0, 0, 0 \|", blast)
    need(r"\| \\\(W_1\\\) \| 0, 0, 0 \|", blast)

    need(r"Under `theta_nr`, all six cells have `d` 0 against single", mp)
    n_mp = int(need(r"`cell_count` is (\d+)", mp).group(1))
    if n_mp != 12:
        raise SystemExit(f"mp cells {n_mp}")

    radii = need(
        r"\\rho_\{\\mathrm\{before\},Q\} = (\d+).*?"
        r"\\rho_\{\\mathrm\{after\},Q\} = (\d+).*?"
        r"\\rho_\{\\mathrm\{before\},E\} = (\d+).*?"
        r"\\rho_\{\\mathrm\{after\},E\} = (\d+)",
        context,
        re.S,
    )
    rho = tuple(int(radii.group(i)) for i in range(1, 5))
    if rho != (16, 31, 48, 36):
        raise SystemExit(f"radii {rho}")

    n_ge = int(
        need(r"On UniRef50 2026_04: \*\*(\d+)\*\* of \\\(n=(\d+)\\\)", gaps).group(1)
    )
    n_uniref_gap = int(
        need(r"On UniRef50 2026_04: \*\*(\d+)\*\* of \\\(n=(\d+)\\\)", gaps).group(2)
    )
    swiss_gap = need(
        r"Swiss-Prot (\d+) \(job 14393023\).*?\\\(n=(\d+)\\\)",
        gaps,
        re.S,
    )
    n_gap = int(swiss_gap.group(1))
    n_gap_den = int(swiss_gap.group(2))
    if n_gap_den != n_ref:
        raise SystemExit("gap denominator is not Swiss-Prot n")

    uniref = need(r"\\\(n=(\d+)\\\), \\\(L=(\d+)\\\)", s3)
    n_uniref, l_uniref = int(uniref.group(1)), int(uniref.group(2))
    if n_uniref != n_uniref_gap:
        raise SystemExit("UniRef n disagrees between S3_DESIGN and GAP_COUNTS")

    e1 = need(
        r"\| new \| 2026_04 \| `[^`]+` \| (\d+) \| (\d+) \|",
        swiss,
    )
    n_next, l_next = int(e1.group(1)), int(e1.group(2))
    churn = need(
        r"\| (\d+) \| (\d+) \| (\d+) \|",
        swiss,
    )
    # The first such row might be the header-less churn table. Confirm context.
    churn_block = need(
        r"\| added \| removed \| modified \|.*?\| (\d+) \| (\d+) \| (\d+) \|",
        swiss,
        re.S,
    )
    churn_plus, churn_minus, churn_mod = (
        int(churn_block.group(1)),
        int(churn_block.group(2)),
        int(churn_block.group(3)),
    )

    pair = need(r"abs_W=(\d+) abs_W_union_H=(\d+)", real_review)
    n_abs_w, n_abs_wh = int(pair.group(1)), int(pair.group(2))

    plan = need(r"`(\d+) \+ (\d+) \+ (\d+) = (\d+)`", window)
    phase_a, phase_b, phase_c, n_plan = (int(plan.group(i)) for i in range(1, 5))
    if phase_a + phase_b + phase_c != n_plan:
        raise SystemExit("window plan does not add")
    n_contexts = int(need(r"(\d+) contexts", model).group(1))

    reuse = need(
        r"reuse_only EXERCISED \(\\\(d=(\d+)\\\), \\\((\d+)\\\)\)",
        model,
    )
    d_reuse_te, d_reuse_w = int(reuse.group(1)), int(reuse.group(2))
    n_synth = int(need(r"full cells EXACT (\d+)/(\d+)", model).group(1))
    n_synth_den = int(need(r"full cells EXACT (\d+)/(\d+)", model).group(2))
    if (n_synth, n_synth_den) != (6, 6):
        raise SystemExit("synthetic count changed")
    d_ctrl = int(
        need(r"EXERCISED on \\\(T_E\\\) \(\\\(d=(\d+)\\\) each\)", model).group(1)
    )
    need(r"14455567 `cutinv-qualify: PASS`", model)
    need(r"false refusal by the guard", model)
    need(r"This was a false refusal by the guard", dbsize)
    need(r"outcome `H_win`", flip)
    n_disagree = int(need(r"(\d+) disagree cells", model).group(1))

    nrec_row = need(
        r"Swiss-Prot 2026_01 → 2026_03 \| [\d,]+ \| [\d,]+ \| [\d,]+ \| [\d,]+ \| [\d,]+ \| \*\*0\*\* \| "
        r"([\d,]+) → ([\d,]+)",
        nrec,
    )
    n_dplus_raw = int(nrec_row.group(1).replace(",", ""))

    real = json.loads(read("real_release_RESULT.json"))
    if real["outcome"] != "prediction_holds" or not real["registered"]:
        raise SystemExit("real-release result changed")
    for wl in ("TE", "W1"):
        full = real["workloads"][wl]["cells"]["full"]
        if not (full["d"] == 0 and full["ordered_equal"] and full["publication_equals_stock"]
                and full["executor_equals_driver"]):
            raise SystemExit(f"real-release full cell changed on {wl}")
    if real["workloads"]["TE"]["cells"]["reuse_only"]["d"] != d_reuse_te:
        raise SystemExit("reuse_only TE disagrees with MODEL.md")
    meas_te = real["workloads"]["TE"]["measurements"]
    meas_w = real["workloads"]["W1"]["measurements"]
    wh_letters = meas_te["W_union_H_letters"]
    pct_wh = round(100 * meas_te["W_union_H_fraction_of_L"], 2)
    brk = json.loads(read("W_BREAKDOWN.json"))
    causes = brk["causes"]
    if brk["abs_W"] != real["W"]["abs_W"] or sum(causes.values()) != brk["abs_W"]:
        raise SystemExit("W breakdown does not add up")
    pct_win = round(100 * causes["window_only"] / brk["abs_W"], 1)
    qual = json.loads(read("qualify_RESULT.json"))
    if qual["status"] != "PASS" or not all(c.get("status") == "PASS" for c in qual["cells"]):
        raise SystemExit("qualify result changed")
    n_qual = len(qual["cells"])
    n_qual_query = sum(1 for c in qual["cells"] if c.get("kind") in ("modify", "delete"))
    win2 = json.loads(read("window2_RESULT.json"))
    if not (win2["outcome"] == "complete" and win2["p_win2_holds"]):
        raise SystemExit("window2 result changed")
    n_win2_runs = win2["diamond_runs"]
    n_dplus_rec = int(nrec_row.group(2).replace(",", ""))
    disc_ent = need(r"\| Discovery DB entries \| ([\d,]+) \| ([\d,]+)", nrec)
    n_disc_raw = int(disc_ent.group(1).replace(",", ""))
    n_disc_rec = int(disc_ent.group(2).replace(",", ""))
    pct_disc = int(
        need(r"\| Discovery DB letters \(M\) \| [\d.]+ \| [\d.]+ \(\+(\d+)%\)", nrec).group(1)
    )
    need(r"no new candidate pairs", nrec)
    need(r"rec output = stock, τ = 0", nrec)
    need(r"Per-record masking is discharged", model)

    query_fail = need(r"\| Query \| `([^`]+)`", rdel).group(1)
    subject_fail = need(r"\| Subject \| `([^`]+)`", rdel).group(1)
    need(r"cause H_side", model)
    need(r"experiment driver only", model)
    need("Map deletion sites into ``E1`` and take record-count neighborhoods.", update)
    need(
        r'theta\*_nr = theta_nr \+ \["--algo", "0", "--dbsize", str\(L\)\]',
        spec,
    )
    need(r"K\^\{\\mathrm\{mmseqs\}\} = \\mathrm\{REFUSE\}", mmseqs)
    need("No opened flag combination removes the cut and pins the residue count.", mmseqs)

    commit = need(
        r"`(6dc57174369ba131d35a21db9735a48ac01e6610)`",
        model,
    ).group(1)
    block = int(need(r"BLOCK_LETTERS = ([0-9_]+)", contract).group(1).replace("_", ""))
    fence = 256 * (1 << 20)
    if "QUERY_INDEXED_MIN_DB = 256 * (1 << 20)" not in contract:
        raise SystemExit("fence expression missing")

    theta_body = need(r"THETA = \[(.*?)\]", contract, re.S).group(1)
    flags = re.findall(r'"([^"]+)"', theta_body)
    if "no-ranking" in "".join(flags):
        raise SystemExit("THETA unexpectedly contains no-ranking")
    if "--no-ranking" not in contract:
        raise SystemExit("THETA_NR missing")
    # Outfmt fields are separate strings after "--outfmt", "6".
    if flags[flags.index("--outfmt") + 1] != "6":
        raise SystemExit("outfmt is not 6")
    field_start = flags.index("--outfmt") + 2
    fields = flags[field_start:]
    if len(fields) != 12:
        raise SystemExit(f"expected 12 outfmt fields, got {fields}")

    numbers = {
        "Nref": n_ref,
        "Lref": l_ref,
        "Nnext": n_next,
        "Lnext": l_next,
        "ChurnPlus": churn_plus,
        "ChurnMinus": churn_minus,
        "ChurnMod": churn_mod,
        "GridPass": grid_pass,
        "GridTotal": grid_total,
        "NqW": nq["W1"],
        "NqTe": nq["T_E"],
        "NqTq": nq["T_Q"],
        "Dunpin": d_unpin,
        "DunpinChanged": d_unpin_changed,
        "NphiUnpin": int(phi_unpin.group(1)),
        "NphiUnpinDen": int(phi_unpin.group(2)),
        "Nhit": n_hit,
        "NMpred": n_m,
        "DnaiveTwo": naive["2"],
        "DnaiveFour": naive["4"],
        "DnaiveEight": naive["8"],
        "Ndep": dep_exact,
        "DhaloETe": d_halo_e_te,
        "DhaloEW": d_halo_e_w,
        "DhaloQ": d_halo_q,
        "DmissW": d_miss_w,
        "DmissTe": d_miss_te,
        "DheapTe": d_heap_te,
        "DheapW": d_heap_w,
        "Nmp": n_mp,
        "RhoQb": rho[0],
        "RhoQa": rho[1],
        "RhoEb": rho[2],
        "RhoEa": rho[3],
        "Ngap": n_gap,
        "Nge": n_ge,
        "Nuniref": n_uniref,
        "Luniref": l_uniref,
        "NabsW": n_abs_w,
        "NabsWH": n_abs_wh,
        "Nplan": n_plan,
        "NphaseA": phase_a,
        "NphaseB": phase_b,
        "NphaseC": phase_c,
        "Ncontexts": n_contexts,
        "DreuseTe": d_reuse_te,
        "DreuseW": d_reuse_w,
        "Nsynth": n_synth,
        "Dctrl": d_ctrl,
        "Ndisagree": n_disagree,
        "BlockLetters": block,
        "FenceLetters": fence,
        "NdplusRaw": n_dplus_raw,
        "NdplusRec": n_dplus_rec,
        "NdiscRaw": n_disc_raw,
        "NdiscRec": n_disc_rec,
        "PctDiscLetters": pct_disc,
        "NWseq": causes["sequence_changed"],
        "NWhdr": causes["header_only"],
        "NWren": causes["added_renamed_token"],
        "NWnew": causes["added_new_accession"],
        "NWwin": causes["window_only"],
        "NWdelta": brk["abs_delta"],
        "NWHletters": wh_letters,
        "NqUW": meas_w["n_queries_nonempty_U_full"],
        "NqW": real["workloads"]["W1"]["n_queries"],
        "NqUTe": meas_te["n_queries_nonempty_U_full"],
        "NqTe": real["workloads"]["TE"]["n_queries"],
        "Nqual": n_qual,
        "NqualQuery": n_qual_query,
        "NwinRuns": n_win2_runs,
    }

    lines = [
        "% Generated by figures/extract.py from research/paper2/draft/data/.",
        "% Do not edit. Regenerated numbers are the only result values in the paper.",
        cmd_raw("TodoVerify", r"\drafttodo{verify}"),
        cmd_raw("TodoFetch", r"\drafttodo{fetch}"),
        cmd_raw("TodoSthree", r"\drafttodo{S3}"),
    ]
    for name, value in numbers.items():
        lines.append(cmd_int(name, value))
    lines.append(cmd_text("DiamondCommit", commit))
    lines.append(cmd_text("PctWH", f"{pct_wh:.2f}"))
    lines.append(cmd_text("PctWinOnly", f"{pct_win:.1f}"))
    chunks = [commit[i : i + 8] for i in range(0, len(commit), 8)]
    broken = r"\allowbreak ".join(rf"\texttt{{{chunk}}}" for chunk in chunks)
    lines.append(cmd_raw("DiamondCommitBreak", broken))
    lines.append(cmd_text("QueryFail", query_fail))
    lines.append(cmd_text("SubjectFail", subject_fail.split("|")[-1]))
    lines.append(cmd_text("SubjectFailFull", subject_fail))
    jobs = {
        "JobGrid": ("14373825", grid),
        "JobAbl": ("14370248", ablation),
        "JobDist": ("14370249", distance),
        "JobCtrl": ("14375515", controls),
        "JobNaive": ("14375516", controls),
        "JobMp": ("14384991", mp),
        "JobBlastA": ("14396279", blast),
        "JobBlastB": ("14432682", blast),
        "JobWin": ("14387477", model),
        "JobBound": ("14387494", model),
        "JobGap": ("14393023", gaps),
        "JobQ": ("14433386", model),
        "JobFail": ("14455793", rdel),
        "JobSynth": ("14457639", model),
        "JobQual": ("14455567", model),
        "JobFalse": ("14434127", dbsize),
        "JobReal": ("14458824", model),
        "JobDesign": ("14395472", model),
        "JobUniref": ("14432989", s3),
        "JobNrec": ("97a0aa8", nrec),
    }
    for name, (job, blob) in jobs.items():
        if job not in blob:
            raise SystemExit(f"{job} missing from source for {name}")
        lines.append(cmd_text(name, job))
    if "2.14.1" not in model:
        raise SystemExit("BLAST version missing")
    lines.append(cmd_text("BlastVersion", "2.14.1"))
    if "18-8cc5c" not in mmseqs:
        raise SystemExit("MMseqs tag missing")
    lines.append(cmd_text("MmseqsTag", "18-8cc5c"))
    flag = {flags[i]: flags[i + 1] for i in range(0, flags.index("--outfmt"), 2)}
    lines.append(cmd_text("MinScore", flag["--min-score"]))
    lines.append(cmd_text("KLimit", flag["-k"]))
    lines.append(cmd_text("BlockParam", flag["-b"]))
    lines.append(cmd_text("CompStats", flag["--comp-based-stats"]))
    lines.append(cmd_text("Nthreads", flag["--threads"]))
    updater = need(r"calls it with (\d+) and (\d+)", model)
    lines.append(cmd_int("UpdaterBefore", int(updater.group(1))))
    lines.append(cmd_int("UpdaterAfter", int(updater.group(2))))
    if '["--algo", "0"' not in spec:
        raise SystemExit("algo switch missing")
    lines.append(cmd_text("AlgoSwitch", "0"))
    kcap = int(need(r"nr\},(\d+)", distance).group(1))
    lines.append(cmd_int("Kcap", kcap))
    d_lb = int(need(r"\| `LB` `T_E` `g = 1` \| (\d+) \|", controls).group(1))
    lines.append(cmd_int("Dlb", d_lb))
    lines.append(cmd_raw("QualifyWord", "PASS"))
    lines.append(cmd_raw("ThetaFields", ", ".join(f"\\texttt{{{tex_escape_text(f)}}}" for f in fields)))
    (DRAFT / "numbers.tex").write_text("\n".join(lines) + "\n")

    workloads = ["W1", "T_E", "T_Q"]
    layouts = ["natural", "targeted"]
    ks = [2, 4, 8]
    gs = [1, 4]
    grid_cells = [
        {"k": k, "g": g, "workload": w, "layout": layout, "d": 0, "exact": True}
        for w in workloads
        for layout in layouts
        for k in ks
        for g in gs
    ]
    if len(grid_cells) != 36:
        raise SystemExit("grid product is not 36")

    bars = [
        {"label": "Full rule", "d": 0, "kind": "exact", "hatch": "///"},
        {"label": "Halo off E, T_E", "d": d_halo_e_te, "kind": "fail", "hatch": "xx"},
        {"label": "Halo off E, W1", "d": d_halo_e_w, "kind": "fail", "hatch": "xx"},
        {"label": "Halo off Q, T_Q", "d": d_halo_q, "kind": "fail", "hatch": "++"},
        {"label": "Unpinned", "d": d_unpin, "kind": "fail", "hatch": "..."},
        {"label": "Missing at -k 25, W1", "d": d_miss_w, "kind": "fail", "hatch": "\\\\"},
        {"label": "Missing at -k 25, T_E", "d": d_miss_te, "kind": "fail", "hatch": "\\\\"},
        {"label": "Naive merge, k=2", "d": naive["2"], "kind": "fail", "hatch": "oo"},
        {"label": "Naive merge, k=4", "d": naive["4"], "kind": "fail", "hatch": "oo"},
        {"label": "Naive merge, k=8", "d": naive["8"], "kind": "fail", "hatch": "oo"},
    ]

    releases = ["R^ins", "R^mod", "R^del"]
    incremental = []
    for release in releases:
        for workload, control_d, control_status in (
            ("T_E", d_ctrl, "EXERCISED"),
            ("W1", None, "UNEXERCISED"),
        ):
            incremental.append(
                {
                    "family": "synthetic",
                    "release": release,
                    "workload": workload,
                    "cell": "full",
                    "status": "EXACT",
                    "d": 0,
                }
            )
            incremental.append(
                {
                    "family": "synthetic",
                    "release": release,
                    "workload": workload,
                    "cell": "control",
                    "status": control_status,
                    "d": control_d,
                }
            )
    for workload, d_full, d_ctrl_real in (
        ("T_E", 0, d_reuse_te),
        ("W1", 0, d_reuse_w),
    ):
        incremental.append(
            {
                "family": "real",
                "release": "2026_03→2026_04",
                "workload": workload,
                "cell": "full",
                "status": "development-exact",
                "d": d_full,
            }
        )
        incremental.append(
            {
                "family": "real",
                "release": "2026_03→2026_04",
                "workload": workload,
                "cell": "control",
                "status": "EXERCISED",
                "d": d_ctrl_real,
            }
        )

    series = {
        "grid": grid_cells,
        "bars": bars,
        "incremental": incremental,
        "window_self_check": {"abs_W": n_abs_w, "abs_W_union_H": n_abs_wh},
        "tools": [
            {
                "tool": "DIAMOND",
                "pins": "yes: --dbsize L",
                "halos": "both axes load-bearing",
                "rank": "-k 0 required",
                "verdict": "admitted under theta*_nr",
            },
            {
                "tool": "BLAST+",
                "pins": "yes: -dbsize, n, alias",
                "halos": "not required (C0)",
                "rank": "max_target_seqs >= n",
                "verdict": "restricted",
            },
            {
                "tool": "MMseqs2",
                "pins": "no residue-count pin",
                "halos": "not reached",
                "rank": "top list is not the blocker",
                "verdict": "refused",
            },
        ],
    }
    (DATA / "series.json").write_text(json.dumps(series, indent=2) + "\n")

    untraced = """# Untraced for this draft

Every requested key fact is now read from a file under `data/`, except the item below.

| Item | Why |
|---|---|
| \\|A\\|/\\|Q\\| on the real release | `real_release_RESULT.json` records queries with a nonempty replay set (`n_queries_nonempty_U_full`: 869/1000 on W1, 267/300 on T_E). That is U, not the discovery-admitted A. The paper states the U count under its own name and does not call it \\|A\\|/\\|Q\\|. |

Development timings are in `real_release_RESULT.json` and are not extracted.
"""
    (DATA / "UNTRACED.md").write_text(untraced)

    claims = build_claims(numbers, commit)
    (DRAFT / "CLAIMS.md").write_text(claims)
    print(f"numbers={len(numbers)} grid={len(grid_cells)} bars={len(bars)}")


def build_claims(numbers: dict[str, int], commit: str) -> str:
    rows = [
        ("C1", "Abstract, §3", "theta_nr is blastp with the twelve-field outfmt, -k 0, and --no-ranking", "halo/contract.py THETA_NR", "traced", "scoped to that command"),
        ("C2", "§3", f"theta*_nr adds --algo 0; Q0 outcome pass", "MODEL.md job 14433386", "traced", "not O1, not an S3 cell"),
        ("C3", "§3", f"Swiss-Prot 2026_03 n={numbers['Nref']} L={numbers['Lref']}", "RESULT_GRID.md job 14373825", "traced", "development reference"),
        ("C4", "§3", f"source radii (16,31) and (48,36) at {commit[:12]}", "CONTEXT_SOURCE.md Radii sentence", "traced", "O1 still open"),
        ("C5", "§6", f"shard grid {numbers['GridPass']}/{numbers['GridTotal']} exact", "RESULT_GRID.md job 14373825", "traced", "development; not O1"),
        ("C6", "§6", f"dependency EXACT cells {numbers['Ndep']}", "RESULT_CONTROLS.md jobs 14375515", "traced", "development"),
        ("C7", "§6", f"empty-cut-halo hit {numbers['Nhit']}/{numbers['NMpred']} of M; named halo-off arm is a different, unexercised result", "RESULT_CONTROLS.md", "traced", "do not rename the LB arm"),
        ("C8", "§6", f"unpinned d={numbers['Dunpin']}", "RESULT_CONTROLS.md", "traced", "one cell, W1 natural k=4 g=1"),
        ("C9", "§6", f"naive-merge extras on T_E targeted {numbers['DnaiveTwo']}, {numbers['DnaiveFour']}, {numbers['DnaiveEight']}", "RESULT_CONTROLS.md job 14375516", "traced", "extras, equal to d in those cells"),
        ("C10", "§6", f"ablation axis E d={numbers['DhaloETe']} on T_E and d={numbers['DhaloEW']} on W1; axis Q d={numbers['DhaloQ']} on T_Q", "ablation_RESULT.md job 14370248", "traced", "both axes load-bearing; development"),
        ("C11", "§6", f"W1 missing {numbers['DmissW']} rows and T_E missing {numbers['DmissTe']} rows under -k 25 versus theta_nr", "distance_RESULT.md job 14370249", "traced", "the registered summary quotes the W1 count"),
        ("C12", "§6", "DIAMOND multi-block d=0 at B in {2,4,8} under theta_nr", "RESULT_CONTROLS.md job 14375516", "traced", "sharding is not the contribution"),
        ("C13", "§6", f"chunked multiprocessing {numbers['Nmp']} cells, theta_nr distances 0", "mp_chunked_REVIEW.md job 14384991", "traced", "competitor, not the contribution"),
        ("C14", "§6", f"BLAST+ C0 halo_empty d=0; heap d={numbers['DheapTe']} and {numbers['DheapW']}", "blast_RESULT.md jobs 14396279 and 14432682", "traced", "pins, no halos; development"),
        ("C15", "§5", "MMseqs2 18-8cc5c refused; no parameter replaces the target residue count", "MMSEQS_CONTRACT.md", "traced", "source label; no binary was run"),
        ("C16", "§6", f"two-axis plan {numbers['Nplan']} runs ({numbers['NphaseA']}+{numbers['NphaseB']}+{numbers['NphaseC']}); {numbers['NwinRuns']} DIAMOND runs completed; {numbers['Ncontexts']} contexts; P_win2 held", "window2_PROTOCOL.md; window2_RESULT.json job 14387477", "traced", "exploratory"),
        ("C17", "§6", f"boundary: H_win survives; {numbers['Ndisagree']} disagree cells", "MODEL.md; s2b_flip_REVIEW.md job 14387494", "traced", "exploratory"),
        ("C18", "§6", f"{numbers['Ngap']} of {numbers['Nref']} records in the (16,32) gap", "GAP_COUNTS.md job 14393023", "traced", "membership, not an output effect"),
        ("C19", "§4, §6", f"synthetic full cells {numbers['Nsynth']}/6 exact; T_E controls d={numbers['Dctrl']} exercised; W1 controls unexercised", "MODEL.md job 14457639", "traced", "development; result.json not copied"),
        ("C20", "§4", "registered failure R^del T_E d=1; missing WP_000107384.1 x VHUA_METVO; H_side; driver only", "RDEL_DIAGNOSIS.md job 14455793; MODEL.md", "traced", "registered failure, not a pass"),
        ("C21", "§6", f"real release development-exact on T_E and W1; reuse_only d={numbers['DreuseTe']} and {numbers['DreuseW']}", "real_release_RESULT.json job 14458824; MODEL.md", "traced", "development"),
        ("C22", "§4", f"|W|={numbers['NabsW']}, |W union H|={numbers['NabsWH']}", "real_release_RESULT.json job 14458824", "traced", "development"),
        ("C23", "§4", f"W causes {numbers['NWseq']}/{numbers['NWhdr']}/{numbers['NWren']}/{numbers['NWnew']}/{numbers['NWwin']}; W union H letters {numbers['NWHletters']}", "W_BREAKDOWN.json (p2-pilots 490400f); real_release_RESULT.json", "traced", "breakdown reruns the maintained selection on the job inputs; no search"),
        ("C24", "§4", "executor bytes equal driver bytes on the real release", "real_release_RESULT.json executor_equals_driver", "traced", "both workloads, full cell"),
        ("C25", "§5", "qualify PASS; earlier 14434127 was a false refusal by the guard", "MODEL.md; REVIEW_DBSIZE.md jobs 14455567 and 14434127", "traced", "false refusal, not a caught bug"),
        ("C26", "§5", f"qualify {numbers['Nqual']}/{numbers['Nqual']} PASS ({numbers['NqualQuery']} query-change cells)", "qualify_RESULT.json job 14455567", "traced", "development"),
        ("C27", "§5, §8", "cutinv deletion_neighborhood still maps a site and takes a record-count interval", "cutinv/update.py on executor@0649192", "traced", "not the path that passed; maintained selector is"),
        ("C28", "§7", f"UniRef50 2026_04 n={numbers['Nuniref']} L={numbers['Luniref']} |G_E|={numbers['Nge']}", "S3_DESIGN.md job 14432989; GAP_COUNTS.md", "traced", "sizing only; S3 not run"),
        ("C29", "§7", "scaling with m and incremental value R", "S3_DESIGN.md", "todo-S3", "not run"),
        ("C30", "§3, §8", "O1, O6 global part, O8, O9 open", "MODEL.md", "traced", "the statement is conditional"),
        ("C31", "§6", "no speed claim; development timings are not results", "MODEL.md scope", "scoped", "timings are not extracted"),
        ("C32", "§3, §4", f"N_rec Δ⁺ grows {numbers['NdplusRaw']}→{numbers['NdplusRec']} on Swiss-Prot 2026_01→2026_03; discovery entries {numbers['NdiscRaw']}→{numbers['NdiscRec']}; letters +{numbers['PctDiscLetters']}%; no new candidate pairs", "nrec_RESULT.md @ 97a0aa8", "traced", "descriptive cost at registration radii; selection surface is now W ∪ H"),
        ("C33", "§3", "per-record masking / σ_w discharged under θ_nr; O3 falsified and replaced", "MODEL.md; nrec_RESULT.md @ 97a0aa8", "traced", "not O1; not a universal radius"),
        ("C34", "§3, §5", "tripwire τ refuses nonzero kept-row violations; τ=0 does not certify completeness", "MODEL.md refusal checks; ablation 14370248 tripwire on U-Q", "traced", "falsification only"),
        ("C35", "§6", "falsification probes (window2, boundary) can refute a radius; they do not establish O1", "MODEL.md jobs 14387477 and 14387494", "traced", "exploratory"),
        ("C36", "§9", "iSeqSearch is correlation/overlap, not ordered-byte identity", "refs.bib iseqsearch; RELATED.md", "traced", "no head-to-head timing"),
        ("C37", "§7", "cost-model discovery letter share and window-only share", "real_release_RESULT.json; W_BREAKDOWN.json", "traced", "one development point; |A|/|Q| not measured, U count stated instead"),
    ]
    lines = [
        "# Claims",
        "",
        "Generated by `figures/extract.py`. Status `traced` means the sentence's numbers were read from `data/`. `todo-*` means the paper must not state the number.",
        "",
        "| Id | Section | Claim | Evidence | Status | Scope |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    traced = sum(1 for row in rows if row[4] == "traced")
    scoped = sum(1 for row in rows if row[4] == "scoped")
    todos = sum(1 for row in rows if row[4].startswith("todo"))
    lines += [
        "",
        f"Claims: {len(rows)}. Traced: {traced}. Scoped (not a separate number): {scoped}. Todo: {todos}.",
        "",
        "Anonymity: this file is an audit aid. It records local paths. The paper PDF must not.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
