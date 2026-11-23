# R5 review of revised unregistered S3 design

Reviewer: R5.

Scope read: `carc/s3/PROTOCOL.md`, `research/phase2/S3_DESIGN.md`, and every `carc/s3/*.sbatch`.

This review replaced only `research/phase2/REVIEW_S3.md`. It did not edit `carc/s3/PROTOCOL.md`, `research/phase2/S3_DESIGN.md`, `carc/s3`, `paper/`, or `halo/`. It did not submit a job and did not set `HALO_S3_SUBMIT`.

## Blocking defects

None found in this pass.

The three previously reported protocol defects are gone:

1. `carc/s3/PROTOCOL.md` now says every DIAMOND S3 search uses \(\theta^{*}_{\mathrm{nr}}=\theta_{\mathrm{nr}}+\texttt{--algo 0}\), including stock, `--multiprocessing`, discovery, and replay. Q1, Q3, Q4, and Q7 use \(\theta^{*}_{\mathrm{nr}}\) where required, and every such log must contain `Algorithm: Double-indexed`.
2. `carc/s3/PROTOCOL.md` now separates \(m_D\) and \(m_B\): arithmetic candidates are \(m_D=8\) and \(m_B=32\), both pending \(L^\star\) and Q0, with \(8\mid32\) and \(E^{(m_B)}\subseteq E^{(m_D)}\).
3. `carc/s3/PROTOCOL.md` now splits Q7 into Q7a and Q7b: Q7a is random \(10^3\) edits on \(Q_{10^4}\), full rule only, prediction \(d=0\); Q7b is targeted edits with controls `without_N` and `without_mod`, prediction \(d\ge1\).

## Required re-checks

- No `2e9`-under-the-fence claim remains. `research/phase2/S3_DESIGN.md` says \(2\times10^9\) is not under the \(2^{28}\) automatic-algorithm fence and is about six times past it.
- \(\theta^{*}_{\mathrm{nr}}\) is \(\theta_{\mathrm{nr}}+\texttt{--algo 0}\). The design and protocol say the driver appends `--algo 0`; `halo/contract.py` is not edited, and targeted git status did not show `halo/contract.py` modified.
- \(m_D=8\) and \(m_B=32\) are arithmetic candidates pending \(L^\star\) and Q0, with \(8\mid32\). The arithmetic shown is \(L/8=1{,}590{,}923{,}310\) and \(L/32=397{,}730{,}827.5\).
- Q6 is on \(E^{(m_B)}\). Q1-Q4 and Q7 are on \(E^{(m_D)}\).
- Q7a is the full-rule \(d=0\) random-edit cell. Q7b is the targeted-control cell with \(d\ge1\).
- Q4 waits on the second release and job `14432988`: if 2026_03 yields a usable FASTA, Q4 uses 2026_03 to 2026_04; otherwise it waits for 2026_04 to the next release.
- \(C_{\mathrm{S3}}\) is not an integer yet. It waits on \(L^\star\), Q0, and measured components.
- No task exceeds 8 h of wall time in the design, protocol, or current `carc/s3/*.sbatch` templates.
- No stock run is split by query. Runs that cannot fit are moved by increasing \(m_D\) or \(m_B\), or use the stated conditional `--multiprocessing` path.
- Every `carc/s3/*.sbatch` template exits 2 before any search unless `HALO_S3_SUBMIT` is exactly `APPROVED`; after approval the scaffold templates still contain no installed search command.
- Q0 is not an S3 cell. It is a registered pilot / development calibration and not O1.

s3_design_blocking_total: 0
verdict: do not submit.

---

# R5 re-check: Q4 update instrumentation (2026-11-22)

Reviewer: R5. Edited only this file’s trailer and verified `research/phase2/S3_DESIGN.md` / `carc/s3/PROTOCOL.md`. No sbatch, no `HALO_S3_SUBMIT`, no driver code in this pass.

## Checks

| Item | Result |
|---|---|
| Instrumentation is **reported, not gated** | **PASS** — S3_DESIGN table states fields do not enter the 1.5 threshold; PROTOCOL says reports (not gated). |
| \(R_m\) / \(R_{\mathrm{full}}\) formulas unchanged | **PASS** — same numerators/denominators; instrumentation sits after the F3 paragraph as a separate subsection. |
| Discovery vs replay CPU and wall separated | **PASS** — both listed. |
| \(\lvert A\rvert/\lvert Q\rvert\) defined | **PASS** — fraction of queries with nonempty discovery-admitted \(A_q\). |
| \(\lvert W\rvert\), \(\lvert W\cup H(W)\rvert\) records + letters / \(L(E_1)\) | **PASS**. |
| Window-only share of \(W\) | **PASS** — \(\lvert n_{\mathrm{rec}}\rvert/\lvert W\rvert\). |
| No new gate on the S3 gate list | **PASS** — §0 gate table untouched; Q4 still not on the S3 gate. |
| No speed claim introduced | **PASS** — timings remain report columns; Swiss-Prot 14458824 labeled calibration only. |

## Non-blocking

- Driver/sbatch templates in `carc/s3/` still have no installed update search; instrumentation is design/protocol obligation for when the driver is written.
- \(\lvert A\rvert/\lvert Q\rvert\) uses discovery-admitted \(A_q\) before merge with old targets; if an implementation merges first, the report must still expose the discovery-only set under that name.

s3_design_blocking_total: 0
verdict: do not submit.
