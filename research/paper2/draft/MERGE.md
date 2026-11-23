# Merge inventory: `paper/` → `research/paper2/draft`

Date: 2026-11-22.  
Source: `paper/main.tex` and `paper/sections/*` (read-only).  
Authority: `research/paper2/draft/data/MODEL.md`.  
Canonical draft: `research/paper2/draft`. Title: **Halo Replay**. Executor package name stays `cutinv`.

Verdicts: **CURRENT** (consistent with MODEL.md), **SUPERSEDED** (name the replacement), **UNTRACED** (not in checkout / not in MODEL evidence).

---

## Lemmas and proposition

| Item | paper/ location | Verdict | Where it went / replacement |
|---|---|---|---|
| Lemma Completeness (`lem:cc`) under (D)(G)(L)(R) and raw-context sufficiency | `model.tex` | SUPERSEDED (hypothesis) | Raw-context sufficiency (O3) falsified; completeness now rests on `W ∪ H_ρE(W)` plus open O9. Conditional proposition in draft §3 inherits locality/enumeration, not the raw-N proof. |
| Lemma Signature sufficiency (`lem:sig`) for `σ_w` under (R)(i) and (K) | `model.tex` | CURRENT (under θ_nr) | MODEL.md: “Per-record masking is discharged for this configuration.” Ported into draft §3 as the discharged (R)(i)/signature note; radii for the maintained walk are source `(16,31)/(48,36)`, not the lemma’s historic `(16,32)`. |
| Proposition Exact replay (`prop:replay`) | `model.tex` | CURRENT (conditional shape) | Draft §3 conditional proposition: grouped replay = Out under θ_nr if every cross-record read stays in `(ρ_Q,ρ_E)` and the enumeration is complete. Tripwire τ = 0 is a consequence under (CC), not a discharge. |
| Assumptions (D)(G)(L)(O)(R) | `model.tex` | CURRENT / SUPERSEDED mix | (L) CURRENT as open O1 at source radii. (G) CURRENT as open O6 global part (`--dbsize` pins L only). (D) CURRENT as open O8. (O) CURRENT as discharged inside one-block contract. (R)(i) CURRENT discharged (tantan). (R)(ii)/(K) SUPERSEDED as universal single-block: multi-block exact under θ_nr (14375516) + one-block-per-shard contract + sharding for larger DBs. |

---

## Obligations O1–O8 (paper discussion)

| Item | Verdict | Replacement / draft home |
|---|---|---|
| O1 bounded locality at `(16,32)` | SUPERSEDED (radius) | O1 at `ρ_Q=(16,31)`, `ρ_E=(48,36)`; still OPEN. Draft §3, §8. |
| O2 (R)(i) per-record / tantan | CURRENT | Discharged under θ_nr; draft §3. |
| O3 raw-context ⇒ internal | SUPERSEDED | Falsified; replaced by record-level `N_rec` / maintained `W`. |
| O4 single-block (K) as scope | SUPERSEDED | Multi-block `d=0` (14375516); chunked MP 12/12 (14384991); executor one-block-per-shard; larger DBs via sharding. Draft §2, §5, §6. |
| O5 output order | CURRENT | Discharged for one-block contract given content fidelity; draft §3. |
| O6 globals / ranking | CURRENT (scoped) | Ranking item discharged under θ_nr; global enumeration OPEN. Draft O6. |
| O7 identities | CURRENT | Enforced; draft executor checks. |
| O8 determinism | CURRENT | OPEN (finite tests only). |
| O9 group-candidate completeness | CURRENT (new id) | OPEN; draft §3. Not in paper/ PROOF_OBLIGATIONS numbering as O9 until MODEL named it. |

---

## Claims in paper abstract / intro / model / design / eval / discussion

| Item | Verdict | Notes / destination |
|---|---|---|
| Title “Halo Replay…” | CURRENT | Draft title after rename (was Cut-Invariant). |
| TARE refused DIAMOND (neighbor reads) | CURRENT | Draft intro / related. |
| Query-side coupling / two-axis halo | CURRENT | Draft intro, §3, ablation 14370248. |
| Declared radii `(16,32)` from fingerprint | SUPERSEDED | Source radii `(16,31)/(48,36)`; updater still walks `(16,32)`. |
| BLAST+ refused | SUPERSEDED | BLAST+ C0 under pins (14396279 ∪ 14432682). |
| Neighbor-aware `Δ⁺ = Δ ∪ N` | SUPERSEDED (selection surface) | Maintained selection `W ∪ H_ρE(W)` (window differs + new ids). `N_rec` remains the discharged signature rule under (K) at registration radii. |
| Raw contexts insufficient (20/214, 22/214) | CURRENT | Underpins signature rule; cited via nrec evaluation / MODEL; draft §3 note. |
| `N ⊆ N_rec`; `|Δ⁺|` 16 285 → 27 094; discovery letters +27% on 2026_01→2026_03 | CURRENT | `nrec/RESULT.md` @ `97a0aa8`. Ported; CLAIMS C32–C34. Descriptive cost, no speed claim. |
| Tripwire `τ` definition and “τ=0 does not certify completeness” | CURRENT | Draft had informal tripwire; formal definition + non-certification sentence ported to §3 / §5. |
| Finite probes falsify, never establish, a radius | CURRENT | Draft §6 locality + appendix; escalation-pad design in paper is SUPERSEDED by window2/boundary exploratory probes (14387477, 14387494). |
| Table `tab:evidence` (pilots 1, 4b–4e, N_rec, CARC suite, …) | SUPERSEDED / CURRENT mix | Pilot radii and one-block framing SUPERSEDED; N_rec construction and θ_nr qualification CURRENT as development evidence → MODEL evidence table. No separate `tab:evidence` in draft; MODEL + CLAIMS replace it. |
| Exact replay end-to-end pilot 4b | SUPERSEDED (campaign) | Replaced by shard grid 36/36 (14373825), synthetic 6/6 (14457639), real 2026_03→2026_04 (14458824). |
| Independent validation 5/5 | UNTRACED in draft data | Not copied into `draft/data/`; not restated. |
| Engineering 27/27 equivalence | UNTRACED in draft data | Not restated. |
| Q1 exactness table (predecessor halo-off losses) | SUPERSEDED | Ablation + grid + controls in draft §6. |
| Q2 probe falsification figure (pilot 1 sweep) | SUPERSEDED | Window2 / boundary / fig10 locality. |
| Q3 registered benchmark 1.224× / 1.238×, T_F≈21.9 s | UNTRACED / out of scope | MODEL: no speed claim; draft does not extract development timings. |
| Q3 extended cost model (todo in paper) | CURRENT (request) | External-review cost model in draft §7 with `\TodoVerify` for 4.12%, 8184/12404, and break-even point (869/1000 not used: χ_Q=869 is ablation, not `|A|/|Q|`). |
| Q4 refusal map (`-k`, blocks, BLAST+ CBS, …) | SUPERSEDED / CURRENT | Draft executor + fig6 tools; BLAST+ admitted under C0; `-k>0` refused for DIAMOND. |
| Q5 iSeqSearch comparison | CURRENT | Draft related already distinguishes correlation/overlap vs byte identity; strengthened one sentence in §6/related. No head-to-head timing (would be speed claim). |
| Option gate unbounded coupling | CURRENT | Draft §5 refusal. |
| Discussion “why not patch upstream” (todo) | CURRENT (request) | Ported via external-review revision into intro. |
| Stencil / ghost-cell related work | CURRENT | Already in draft related (Ding & He; Kjolstad & Snir). |
| Paper eval setup “EPYC 7542” vs CARC 7513 | UNTRACED mismatch | Draft cites job ids, not that host string. |

---

## Figures and tables in `paper/`

| Item | Verdict | Destination |
|---|---|---|
| `tab:evidence` | SUPERSEDED as live table | MODEL.md evidence + CLAIMS.md |
| No other `\begin{figure}` / `\includegraphics` in `paper/sections` (todos only) | — | Draft owns fig1–fig11 |
| Design / eval figure todos (halo sweep, iSeq bars, …) | SUPERSEDED | Draft figures from `data/` only |

---

## Port checklist (CURRENT gaps)

| Gap | Action | Status |
|---|---|---|
| `σ_w` / tantan lemma under θ_nr | Port short statement into draft §3; cite discharge in MODEL + `nrec_RESULT.md` @ `97a0aa8`. | Done (`sections/model.tex`; CLAIMS C33) |
| Tripwire `τ` | Port definition + non-certification into §3 and keep executor refuse-on-τ. | Done (`sections/model.tex`, `executor.tex`; CLAIMS C34) |
| Falsification probes | Keep window2/boundary as the CURRENT probes; state explicitly that they falsify only. | Done (`sections/correctness.tex`; CLAIMS C35) |
| iSeqSearch | Strengthen related contrast (byte identity vs correlation). | Done (`sections/related.tex`; CLAIMS C36) |
| N_rec cost 2026_01→2026_03 | Port `|Δ⁺|` 16285→27094, discovery letters +27%, no new candidate pairs; CLAIMS rows; copy `nrec_RESULT.md`. | Done (`sections/model.tex`, `incremental.tex`; CLAIMS C32; `data/nrec_RESULT.md`) |
| Untraced speed / 4.12% / 8184 / qualify 42/42 | Remain `\TodoVerify` / `\TodoFetch`; not invented. | Held (`UNTRACED.md`; CLAIMS C23, C26, C37) |

## Post-merge revisions applied

- Title / `\sys`: Halo Replay (executor package name unchanged: `cutinv`).
- External review: TARE vs stencil-coupled opener; why-not-patch-upstream; three tool classes; one-block-per-shard + sharding; cost-model subsection with todos for untraced 4.12% / 8184/12404 / break-even.
- Typography: `emergencystretch` 1.5em; fig1 label rename; overfull hboxes cleared in intro/executor.

## R1–R4 re-check (2026-11-22)

| Review | Blocking | Notes |
|---|---|---|
| R1 Claims | 0 | Traced numbers only via macros; C37/C23/C26 remain todo-verify; χ_Q=869 not used as `|A|/|Q|`. |
| R2 Visual | 0 | Superseded Okabe–Ito: HaloNavy / HaloCoral / HaloSlate / HaloTint; coral never on halos; no overfull `\hbox`; no `option clash`. |
| R3 Outsider | 0 | Abstract/intro answer problem, scale number, obvious-fix failure, idea (pin+halo+refuse), development evidence, open O1/O6/O8/O9. |
| R4 PC | 0 writing | Score 3/5 style: conditional exactness + open obligations named; S3-dependent weaknesses listed, not blocking. Not a best-paper candidate until UniRef value is measured. |

## Palette revision (2026-11-22)

- `\PassOptionsToPackage{table}{xcolor}` before `\documentclass`.
- ACM path skips `amssymb` (newtxmath already defines `\Bbbk`); IEEE path loads it.
- `figures/colors.tex` + `figures/style.py` mirrored; all figures regenerated.
- Macros: `\code`, `\deltap`, `\deltarec`, `\nrec`, `\Wset`, `\Wdisc`.

---

## Explicit non-ports

- Any wall-clock speedup from paper Q3.
- Declared radius `(16,32)` as the O1 radius.
- BLAST+ refusal as the live tool map.
- Single-block as the only exact DIAMOND mode under θ_nr.
- `N_rec` alone as the published selection surface (maintained surface is `W ∪ H_ρE(W)`).
