# S3 integration review (sections ↔ `S3_RESULTS.md` ↔ `numbers.tex`)

Independent integration pass over the listed section files and S3 campaign artifacts. Scope: numeric integration, F3 wording, executor limits sentence, Q2 reporting, and \(H_Q\) framing.

## Sources

| Source | Role |
|--------|------|
| `research/paper2/draft/S3_RESULTS.md` | Canonical measured values and verdicts |
| `research/paper2/draft/numbers.tex` | `\Siii...` macros (regenerated) |
| `sections/{abstract,introduction,correctness,scale,limits,conclusion}.tex` | Prose under review |

## Check 1 — S3 numbers via `\Siii...` macros

**Rule:** Any digit in those sections that states an S3 *measurement* must appear only as a `\Siii...` macro; macro values must match `S3_RESULTS.md`.

### Macros used in sections (spot crosswalk)

| Macro | `numbers.tex` | `S3_RESULTS.md` | Used in |
|-------|---------------|-----------------|---------|
| `\SiiiQfourd` | 0 | Q1/Q4 \(d=0\) | abstract, scale, conclusion |
| `\SiiiQfourJob` | 15107172 | Q4 job 15107172_0 | abstract, scale, conclusion |
| `\SiiiQfourReqOk` / `\SiiiQfourReq` | 22 / 22 | 22 of 22 checks | scale |
| `\SiiiRm` | 0.43236098642946896 | \(R\) | abstract, scale, conclusion |
| `\SiiiNum` / `\SiiiDen` | 0.646… / 1.494… | CPU-hours split | scale |
| `\SiiiDisc`–`\SiiiBook` | matches file | denominator split | scale |
| `\SiiiQthreed` / `\SiiiQthreeNaln` / `\SiiiQthreeJob` | 0 / 37041269 / 15013728 | Q3 | scale |
| `\SiiiQtwod` / `\SiiiQtwophi` / `\SiiiQtwoJob` | 14 / \(6\times10^{-5}\) / 15013727 | Q2 | introduction |
| `\SiiiQfiveJob` | 15013729 | Q5 | limits |
| `\SiiiBlastCz` / `\SiiiQsixDumps` / `\SiiiQsixEJob` | 0 / 48 / 15013730 | Q6 | limits |
| `\SiiiUpdKib` / `\SiiiChkKib` / `\SiiiFloor` / `\SiiiMemReq` | 39778004 / 47486380 / 30.806 / 48128 | memory block | limits |
| `\SiiiExecSig` | \(-9\) | signal −9 | limits |
| Q7 set (`\SiiiQseven*`, `\SiiiG`, `\SiiiH`, …) | matches file | Q7 row | correctness |

No literal S3 measured quantities (e.g. 14, 37041269, 2431, 0.432…) appear typed in the listed sections.

**Non-S3 literals (allowed):** Registered rule threshold \(1.5\) for \(R\) (`scale.tex`, `abstract.tex`, `conclusion.tex`); development \(d=0\) / grid counts; obligation labels O1–O9; `introduction.tex` cap **25** as prose for “25-cap ruled out” (same value as `\Kcap{}`, not an extracted S3 field); protocol “phase 9”; line-range citation in `correctness.tex`.

**Verdict:** Pass.

## Check 2 — F3: exactness held, value did not (no speedup)

| Location | Finding |
|----------|---------|
| `scale.tex` | States measured \(R=\SiiiRm\) below rule 1.5; “F3 is the registered outcome: exactness held and value did not.” No speedup language. |
| `conclusion.tex` | “value did not hold …; exactness held (registered outcome~F3 …).” No speedup language. |

**Verdict:** Pass.

## Check 3 — Executor cross-check in `limits.tex`

Sentence pair: cross-check **not measured** at UniRef scale; signal `\SiiiExecSig` (\(-9\)), **no result file**; phase 9 excluded from `required_pass`. Qualification agreement cited only at `\JobQual`.

Does not claim executor output differs or a measured byte difference at UniRef scale.

**Verdict:** Pass.

## Check 4 — Q2 reporting

`introduction.tex`: job `\SiiiQtwoJob`, distance `\SiiiQtwod`, \(\phi\) `\SiiiQtwophi`; **no registered prediction**; **cause is open**; **per-query cap of 25 does not explain it** (25-cap ruled out).

**Verdict:** Pass.

## Check 5 — \(H_Q\) false as failed prediction, not a bug

`correctness.tex`: “\(H_Q\) was predicted true and is false.” / “That failure stands; we do not call it a bug.”

**Verdict:** Pass.

## Blocking items

None.

paper_blocking_total: 0