# Results: PAIR interpret B1 (header attribution)

exploratory. s3=false. speed_claim=false.

| Field | Value |
|---|---|
| Job | 14925726 |
| Clone | `/scratch1/jjt_373/halo-carc/clones/pair-interpret-6c8004afe160` |
| Commit | `6c8004afe160974ba415b9015a6c81b5af71e013` |
| Review bind | `460625be4332a9ab244ce91d72752f68e10a2c6b` |
| Elapsed | 00:22:21 |
| MaxRSS | 4006532K (~3.82 GiB) |
| Exit | 0 |
| Out | `/scratch1/jjt_373/halo-carc/exploratory/pair-interpret-b1-14925726/` |

## Gate

- `header_only_accs = 4,001,496` (matches expect)
- `union_n = 4,001,496`
- `union_ok = true` → **B1_PASS**

## Counts (*measured*)

| Symbol | Value |
|---|---:|
| \(c_{\mathrm{name}}\) | 708,897 |
| \(c_n\) | 3,125,107 |
| \(c_{\mathrm{Tax}}\) | 1,391,967 |
| \(c_{\mathrm{TaxID}}\) | 1,275,398 |
| \(c_{\mathrm{RepID}}\) | 101,381 |

Top co-occurrence patterns (*measured*):

| Diff set | Count |
|---|---:|
| `{n}` | 1,946,723 |
| `{Tax,TaxID,n}` | 1,093,850 |
| `{name}` | 585,298 |
| `{Tax,TaxID}` | 87,665 |
| `{Tax}` | 62,418 |
| `{Tax,TaxID,name}` | 49,172 |
| `{RepID,Tax}` | 49,083 |
| `{n,name}` | 41,943 |
| `{Tax,TaxID,n,name}` | 28,796 |
| `{RepID}` | 28,409 |

(Full table in `B1_HEADER_ATTR.json`.)

## H1 note (interpretation deferred to Part C)

Metadata fields dominate (\(c_n\) largest). \(c_{\mathrm{name}}=708{,}897\) is **not** negligible (~17.7% of header-only). Absolute claim “no name edits” is false; relative claim “metadata-driven” is the surviving form.
