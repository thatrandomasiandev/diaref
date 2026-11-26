# Interpretation: UniRef50 2026_03→2026_04 PAIR (exploratory)

s3=false. speed_claim=false. Not O1. Method identity rule unchanged:
`sha256(utf8(header + '\n' + sequence))`. Counterfactuals below are labeled, not results.

Source: full run 14874901 (`RESULTS_PAIR_STREAM_FULL.md`, tip `fc542c2`).
PAIR sha256 `8eb81ddc36d2f60adb7588e876865e903fc1fa3ac32815c897d333ca6a4d61bb`.

---

## §1. What \(B\), \(A\), and \(\sigma\) are (*measured* from frozen code)

From `nrec/nrec.py` `sigma` (quoted):

> The before-region is the `before` positions immediately left of entry i's first
> residue; the after-region is the `after` positions starting immediately right of
> its last residue. … `E<n>` … `S` one separator … `R<id-hex>/<L>/<lo>/<hi>` residues.

```24:58:nrec/nrec.py
def sigma(ids: list[bytes], lens: list[int], i: int, before: int = 16, after: int = 32) -> bytes:
    """Whole-record dependency signature of entry i ...
    The before-region is the `before` positions immediately left of entry i's first residue;
    the after-region is the `after` positions starting immediately right of its last residue.
    ...
    """
    ...
        seg_b.append("S"); rem -= 1
        ...
        L = lens[k]; take = min(L, rem)
        seg_b.append(f"R{ids[k].hex()}/{L}/{L - take}/{L}"); rem -= take; k -= 1
```

**\(B\) and \(A\) count residue/separator positions in the concatenated raw stream, not records.**
Each neighboring record contributes one separator position plus up to its full length in residues until the budget is exhausted. \(\sigma(i)\) depends only on the ordered identities and lengths of records that intersect those position windows (plus edge padding). It does **not** store sequences.

`nrec` (*measured*):

```90:101:nrec/nrec.py
def nrec(...):
    """N_rec = {i retained unchanged in the new release : sigma(i; old) != sigma(i; new)} ..."""
    ...
        if sigma(oh, olens, j, before, after) != sigma(nh, nlens, i, before, after):
            out.add(i)
```

So “window-only” means: identity hash retained, but the \(\sigma\) signature at the new index differs from the matched old index — typically because a neighbor’s identity or length inside the **letter** window changed, or because the focal record moved relative to its neighbors. The brief’s phrase “a changed neighbour inside the window” matches only if “neighbour” means a record that contributes segments to \(\sigma\); it is not a fixed record-count radius.

### Where \(\Delta\) sits in 2026_04 order (*measured* from `delta_indices.txt`)

Recoverable without new code. \(n_1=41{,}243{,}524\), \(|\Delta|=8{,}910{,}702\):

| Statistic | Value |
|---|---|
| min index | 0 |
| max index | 41,243,523 |
| fraction of \(\Delta\) in first 10% of file order | 0.120 |
| fraction of \(\Delta\) in last 10% of file order | 0.098 |
| median gap (first 10k successive \(\Delta\) indices) | 2 |

**Not end-append-only.** New/changed identities are interleaved through the release; the last 10% of the file is not enriched relative to the first 10%.

---

## Part A — headline from existing numbers

### 1. Headline (*arithmetic* on *measured* PAIR)

\[
\frac{|W|}{n_1}=\frac{39{,}347{,}736}{41{,}243{,}524}=0.954.
\]

Cause split as a fraction of \(n_1\):

| Cause | Count (*measured*) | / \(n_1\) (*arithmetic*) |
|---|---:|---:|
| window-only | 30,437,034 | 0.738 |
| added | 4,909,196 | 0.119 |
| header-only | 4,001,496 | 0.097 |
| sequence | 10 | 0.000 |
| **\|W\|** | **39,347,736** | **0.954** |

Also (*arithmetic*): \(|\Delta|=8{,}910{,}702\), \(|\Delta|/n_1=0.216\), header-only/\(|\Delta|=0.449\).

### 2. Side-by-side vs Swiss-Prot

**Radii must match for a fair row.** Production UniRef PAIR uses \((B,A)=(48,36)\).

| Source | Pair | Radii | \(n_1\) | \|W\|/\(n_1\) | window/\(n_1\) | added/\(n_1\) | header/\(n_1\) | seq/\(n_1\) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| UniRef 14874901 | 2026_03→2026_04 | **(48,36)** | 41,243,524 | 0.954 | 0.738 | 0.119 | 0.097 | 0.000 |
| Swiss 14458824 (`W_BREAKDOWN.md`) | 2026_03→2026_04 | **(48,36)** | 575,748 | 0.0215 | 0.0142 | 0.0049† | 0.0024 | 0.00003 |
| Swiss §6 14873743 | **2026_01→2026_03**‡ | **(48,36)** | 575,748§ | 0.0473 | 0.0295 | 0.0073 | 0.0100 | 0.00046 |
| Swiss §6 14873743 | **2026_01→2026_03**‡ | **(16,32)** | 575,748§ | 0.0471 | 0.0293 | 0.0073 | 0.0100 | 0.00046 |

†14458824 “added” = renamed tokens (2493) + new accessions (332) = 2825; same \(\Delta\) partition language as UniRef `W_added` only after collapsing renames into \(\Delta\).  
‡PAIR files from 14873743 are labeled `pair: 2026_03 -> 2026_04` by the shared writer, but the job inputs were `uniprot_sprot_2026_01` → `uniprot_sprot_2026_03` (*measured* from the test sbatch exports). Treat as 2026_01→2026_03.  
§\(n_1=n_0+\texttt{AC\_added}-\texttt{AC\_removed}=574627+4230-3109=575748\) (*arithmetic*).

**Flag:** do not read the (16,32) row as comparable to UniRef (48,36) without the radius caveat. Even at matched (48,36), UniRef \(|W|/n_1\) is ~44× Swiss 2026_03→2026_04.

### 3. Hypotheses

- **H1 (*hypothesis*):** the 4,001,496 header-only \(\Delta\) records differ in UniRef metadata fields (`n=`, `Tax=`, `TaxID=`, `RepID=`), not in the cluster name text.
- **H2 (*hypothesis*):** window-only dominance (0.738 of \(n_1\)) comes from how dense \(\Delta\) is inside the **letter-budget** \(\sigma\) window, not from any property of the unchanged records themselves. Predicting: shrinking \((B,A)\) toward \((0,0)\) collapses `W_window_only` toward 0 while leaving \(\Delta\) and the non-window W causes fixed.

### 4. Open questions → Part B

| ID | Question | Registered test |
|---|---|---|
| B1 | Which header fields differ in header-only \(\Delta\)? | Field attribution; union = 4,001,496 |
| B2 | Does `W_window_only` track the \(\sigma\) radius as H2 says? | Radius sweep; (48,36) byte-repro of PAIR |
| B3 | How much of \(|W|/n_1\) is the header-in-identity rule? | Counterfactual \(h'(e)=\mathrm{SHA256}(\mathrm{id}\|\mathrm{n}\|\mathrm{seq})\) |

---

## Part C — results (filled after Part B)

*(To be completed when B1–B3 finish.)*
