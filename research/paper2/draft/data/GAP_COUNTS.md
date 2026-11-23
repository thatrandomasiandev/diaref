# Two gap counts (do not conflate)

Collection round 3, 2026-11-21. Reporting rename only; no job was rerun.

## 1. \(\mathcal{G}_E\) (Halo-vs-\(\rho_E\) membership)

**Name.** \(|\mathcal{G}_E|\). On UniRef50 2026_04: **812924** of \(n=41243524\) (**1.97%**). Job `uniref-ge-14433730` / `G_E.txt`.

**Predicate.** Coverage from a Halo walk at before=16 and after=32 (seed excluded; weight `len(sequence)+1` per neighbor). The record is in \(\mathcal{G}_E\) iff that coverage is strictly below reference \(\rho_E=(48,36)\) on either side. Coverage equal to \(\rho_E\) is outside \(\mathcal{G}_E\).

| Code | Lines |
|---|---|
| `carc/gap/test/driver.py` `in_gap` | `:360–361` — `cov_before < rho_before or cov_after < rho_after` |
| `carc/gap/test/driver.py` `gap_ids` / `coverage` | `:346–357`, `:373–383` — `halo(..., 16, 32)` then `in_gap(..., rho.before_e, rho.after_e)` |
| `carc/gap/census/driver.py` | `:338–339`, `:350–364`, `:537–541` — same rule; E uses \(\rho_E\) |
| `carc/sizing/gap_ge.py` | `:66–72`, `:96–97` — UniRef reimplementation of the same comparison |

## 2. Stream-short-of-radius (former census `gap_records_*`)

**Name (after rename).** `stream_short_of_radius_16_32` and `stream_short_of_radius_48_36`. On UniRef50 2026_04 full-file census job `14433099`: both counts are **4**.

**Predicate.** For a requested radius pair \((b,a)\), a record is counted when the length+delimiter walk cannot accumulate \(b\) letters before the record or \(a\) letters after it (stream edge). This is **not** membership in \(\mathcal{G}_E\).

| Code | Lines |
|---|---|
| `carc/sizing/uniref50_2026_04_driver.py` `task_full_census` | `:236–240` — `if bl < radii[0] or al < radii[1]` |
| same file, field writers | `:252–255` (renamed keys; see below) |
| `carc/sizing/gap_ge.py` `short_at_both_radii` | `:73–76`, `:100` — short of (16,32) **and** short of (48,36) |

**Reporting rename.** Writers that previously emitted `gap_records_16_32` / `gap_records_48_36` now emit `stream_short_of_radius_16_32` / `stream_short_of_radius_48_36`. Existing on-disk results from finished jobs keep the old keys; readers must accept either name. No census job was resubmitted for the rename.

## Confirm / refute

1. **Swiss-Prot 11716 (job 14393023) is the \(\mathcal{G}_E\) predicate.** **Confirm.** Census job 14393023 wrote `E_G` via `carc/gap/census/driver.py` `gap_of` on Swiss-Prot 2026_03 (\(n=575748\)) with Halo (16,32) coverage compared to \(\rho_E=(48,36)\). That is the same predicate as \(|\mathcal{G}_E|\). Share \(11716/575748 \approx 2.03\%\).

2. **Census `gap_records = 4` is the 4 short-at-both records.** **Confirm.** On UniRef50 2026_04, `stream_short_of_radius_16_32 = 4` and `stream_short_of_radius_48_36 = 4` (job 14433099). Independently, `gap_ge.py` reported `short_at_both_radii: 4` with the same four indices. A record short of (16,32) is short of (48,36) on the same side, so the two radius-pair short counts and `short_at_both_radii` coincide here.
