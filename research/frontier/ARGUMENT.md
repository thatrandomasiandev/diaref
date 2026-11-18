# Exact frontier invalidation

Status: prepared, not executed, not qualified. No test in `halo/test_frontier.py` has been run. No Slurm job has been submitted. This is not a speedup, not a \(3\times\) claim, and not a new selection rule.

The qualified oracle remains `ri_format.select_sets`. It calls `nrec.sigma` twice on every retained entry. `frontier.select_sets_frontier` is a separate function. `ri_update.update(..., selection="full")` is the default and calls the oracle. `selection="frontier"` calls the frontier function. Search options, publication, and the index schema are unchanged.

## Claim

Let \((B,A)=(16,32)\) unless a test passes another nonnegative pair. For a retained new index \(i\) with old position \(p_i\neq\bot\),

\[
i\notin F \Rightarrow \sigma_{\mathrm{old}}(p_i)=\sigma_{\mathrm{new}}(i).
\]

Therefore

\[
N_{\mathrm{rec}}^{\mathrm{full}}\subseteq F
\qquad\text{and}\qquad
N_{\mathrm{rec}}^{F}=N_{\mathrm{rec}}^{\mathrm{full}},
\]

where \(N_{\mathrm{rec}}^{F}\) keeps the qualified comparison, restricted to \(F\). \(\Delta\) and \(R\) are the same membership tests as `select_sets`. Equal raw residue windows are not the certificate.

## What is not claimed

- No change to \(N_{\mathrm{rec}}\), to \(\Delta\cup N_{\mathrm{rec}}\), or to the bytes DIAMOND must reproduce.
- No discharge of O1 (locality beyond the fingerprint), O8 (determinism), or the undischarged global-dependency part of O6. Ranking stays off under \(\theta_{nr}\). Single-block layout and the 256 MiB algorithm bound stay contract refusals.
- No sublinear bound. If every retained entry is its own run, \(|F|\) is the retained count and the signature work matches `select_sets`.
- No runtime prediction from the P0 work-count factor \(33.53\). That factor is \(1{,}131{,}018/(2\times 16{,}865)\). Sigma was not timed.
- Not GeStore, iBLAST, iSeqSearch, or self-adjusting computation. Those already decide that unaffected work can be reused. The delta here is a checked stream certificate for this existing signature. See the literature note `halo-frontier-signature-20261117`.

## Coordinates

Lengths below are the new-release lengths. On a certifying run they equal the stored old lengths.

\[
s(0)=0,\qquad s(i+1)=s(i)+L_i+1,\qquad t(i)=s(i)+L_i.
\]

\(s(i)\) is the first residue of record \(i\). \(t(i)\) is the exclusive end of that sequence. The separator between \(i\) and \(i+1\) occupies the one position \(t(i)\). There is no separator before record 0 and none after record \(n-1\). This is the coordinate system of `contexts_fast` (`SEP.join`) and of `frontier()` in `carc/perf/p0_profile.py`: that function sets `off += len(seq) + 1` and `ends[k] = starts[k] + len(seq)`. The extra step after the last record is not used as a coordinate. It is not a trailing separator in `sigma`.

Positions less than 0 and positions at or beyond \(t(n-1)\) are outside the file. `sigma` represents a deficit there by `E<n>` and does not read a residue.

`sigma` (`nrec/nrec.py`) never reads the focal identity or the focal length. The before walk starts at record \(i-1\) and the after walk at record \(i+1\). Each step emits `S` (width 1) and then an `R` slice of the record just reached, from the near end, of width \(\min(L,\mathrm{rem})\). The slice bounds are \([L-\mathrm{take},L)\) on the left and \([0,\mathrm{take})\) on the right. The segment also stores the whole-record identity and the whole length \(L\). The walk stops when the radius is consumed or the file ends.

So the before walk consumes the stream positions \([s(i)-B,s(i))\), or emits `E` for the part of that interval that lies left of 0. The after walk consumes \([t(i),t(i)+A)\), or emits `E` for the part at or beyond \(t(n-1)\). The widths add up because each intervening record \(k\) contributes its near separator and its residues, and

\[
s(i)-s(k)=\sum_{t=k}^{i-1}(L_t+1).
\]

Equality of the serialized bytes is equality of those segments: identity, length, slice, separator, and edge width. It is not equality of the raw characters in the window. A change anywhere in a contributing record changes the identity, which is why a raw boundary match was rejected (`nrec` masking counterexample). The run predicate uses the identity, not the raw slice.

## Certifying runs

\(p_i=\bot\) when the new digest is absent from `old.pos`. Those indices are \(\Delta\). They are not retained and they are not signed. This is the same branch as `select_sets` and as `nrec.nrec`.

A retained index may enter a certifying run only when both stored lengths are the same positive `int` and `old.identities[p_i]` equals the new digest. Otherwise it is a guard failure: it is retained, it is in \(F\), and it is signed. The same check stops a run from extending through a later failure. `load_index` builds `pos` by `setdefault` on the identity list, and `bind_records` stores `len(sequence)` beside the digest, so a well-formed index does not fail either guard. The guards are for an inconsistent array. P0 did not need them because both sides were parsed sequences and the position map was built from those identities.

A certifying run is a maximal half-open interval \([u,v)\) of new indices such that every index is retained, the length guard passes, and \(p_{i+1}=p_i+1\). Internal separators of the run are therefore separators between records that exist, in the same order, in the old release.

Let \(a=s(u)\) and \(b=t(v-1)\), measured in the new stream. Because the lengths match, the old run \([p_u,p_u+(v-u))\) has the same relative coordinates. \(i\in[u,v)\) is interior when

\[
s(i)-B\ge a \qquad\text{and}\qquad t(i)+A\le b.
\]

\(F\) is the retained indices that are not interior. Length breaks are in \(F\). \(\Delta\) is not in \(F\).

The inequalities are the ones in P0, including equality. \(s(i)-B=a\) means the first before-position is the first residue of the run. \(t(i)+A=b\) means the last after-position is the last residue of the run, not the separator after the run and not a file-edge position.

## Why an interior signature matches

Fix an interior \(i\) in a certifying run \([u,v)\), with \(j=p_i\).

The before interval \([s(i)-B,s(i))\) lies inside \([a,b)=[s(u),t(v-1))\). Its leftmost position is at or to the right of \(s(u)\), so the walk does not enter record \(u-1\), does not emit the separator before \(u\), and does not emit `E`. Its positions belong to records \(u,\ldots,i-1\) and to the separators between them.

The after interval \([t(i),t(i)+A)\) lies inside \([a,b)\). Its rightmost position is strictly left of \(b=t(v-1)\), so the walk does not emit the separator after record \(v-1\), does not enter record \(v\), and does not emit `E`. Its positions belong to records \(i+1,\ldots,v-1\) and to the separators between them.

Each of those records \(k\) has \(p_k=p_u+(k-u)\), the same digest as the aligned old record, and the same positive length. `sigma` is a function of the ordered identities and lengths it visits, the radii, and whether it hits a file edge. Both walks visit the same relative records, take the same slice widths, emit the same separators, and emit no edge marker. The focal record's own identity is not in the signature; retention already says the digests are equal, and the length guard says the stored lengths are equal. Therefore

\[
\sigma_{\mathrm{old}}(j)=\sigma_{\mathrm{new}}(i).
\]

The same argument applies at radii \((0,0)\): both intervals are empty, every length-matched retained entry is interior, and both signatures are `B:;A:`.

A moved block is the same fact. The run is consecutive old positions, not a fixed file offset. The interior window never leaves the block, so a change of what sits outside the block is invisible to `sigma`. Entries whose window does leave the block fail the inequality and stay in \(F\).

## Equality of the sets

Define \(N_{\mathrm{rec}}^{F}=\{i\in F:\sigma_{\mathrm{old}}(p_i)\ne\sigma_{\mathrm{new}}(i)\}\) with the same `nrec.sigma` calls and the same byte comparison as `select_sets`.

If \(i\in N_{\mathrm{rec}}^{\mathrm{full}}\), then \(p_i\neq\bot\) and the signatures differ, so the implication forbids \(i\notin F\). Hence \(N_{\mathrm{rec}}^{\mathrm{full}}\subseteq F\).

On \(F\) the two procedures perform the same comparison. An interior retained index is in neither set. An index in \(\Delta\) is in neither set. Therefore the sets are equal. \(R\) is one scan of the old digests against one `set` of the new digests, built outside that scan, as in `select_sets`.

If a proof step is uncertain for an index, that index is left in \(F\). Extra comparisons are the conservative case. A length mismatch or a `pos` entry whose stored identity is not the new digest is that case. A duplicate digest is not re-checked here; `bind_records` and `load_index` already refuse duplicates before either selector runs. Called anyway, both selectors map both copies through `old.pos` and do not treat a repeated position as \(p+1\).

## Complexity

After the arrays exist:

- positions, runs, and \(R\): one pass over the new release and one pass over the old identities, with one hash set of the new digests;
- signatures: \(2|F|\) calls of the frozen `sigma`. Each call walks \(O(B+A)\) stream positions.

\(|F|\) is at most the retained count. Guard failures are all in \(F\) and are not members of a certifying run, so a bound in \(r\) does not include them. With \(r\) certifying runs and positive lengths, each run contributes at most

\[
\left\lfloor\frac{B-1}{2}\right\rfloor+\left\lfloor\frac{A-1}{2}\right\rfloor+2
\]

frontier records, because a length-1 record advances the start by 2 and the two bands meet or overlap on a short run. The looser \(r(B+A+2)\) bound also holds. Both are false as soon as they are read as \(o(n)\). High churn is \(|F|=n_{\mathrm{retained}}\).

Index load, the live old-file hash, the new-release scan, and the next-index write are outside this function and remain linear in the bytes they touch. No end-to-end sublinear claim.

`frontier_build_s` and `signature_s` split the selector. Their sum is not the `selection` stage wall. The stage includes the call. Neither number is a speedup.

## P0 counts are a kill threshold, not a result

On the development pair, P0's `frontier()` reported \(|\hat F|=16{,}865\), \(8{,}657\) runs, \(548{,}644\) interior, and \(565{,}509\) retained, with \(N_{\mathrm{rec}}\subseteq\hat F\). This partition is that predicate on certifying runs. Where every matched digest has equal stored lengths, the runs and the interior set are the same object. The protocol therefore requires `length_breaks = 0` and those three counts before any search. This preparation did not recompute them.

The ten retained frontier entries outside \(N_{\mathrm{rec}}\) (\(16{,}865-16{,}855\)) are comparisons whose signatures match. They are supposed to be signed. Skipping them would be a different rule.

## Worked checks the tests encode

These are arguments, not measured outcomes, until the test file runs on CARC.

- Twenty-five length-1 records. \(s(k)=2k\), \(t(k)=2k+1\), \(b=49\). Interior iff \(k=8\). Editing record 0 pulls index 8 onto the frontier and into \(N_{\mathrm{rec}}\), because the before window of index 8 reaches record 0.
- Two length-5 records, radius \((6,0)\). Index 1's before window is exactly record 0 plus the separator: segments `R`, `S`, no `E`, interior. Radius \((7,0)\) adds `E1`. The signatures still match on an identical pair, so set equality would not catch a skip. The test records the new-side indices passed to `sigma`.
- A length-50 record followed by the same twenty-five length-1 records, with the block moved in front. Index 8 of the moved block stays interior and out of \(N_{\mathrm{rec}}\). The block edges and the moved length-50 record are in \(N_{\mathrm{rec}}\) and in \(F\).
- A stored old length that disagrees at record 0. That record is a length break. The first records whose before window reaches it are signed and fall in \(N_{\mathrm{rec}}\). A later record whose window starts at the next matched record stays interior.

## Integration

`halo/frontier.py` owns the partition and the restricted signature loop. `halo/ri_format.py` `select_sets` is not modified. `halo/ri_update.py` takes `selection="full"` by default and does not add frontier fields to that status. `selection="frontier"` passes radii 16 and 32 and records `frontier_entries`, `interior_entries`, `runs`, `n_retained`, `length_breaks`, `frontier_build_s`, and `signature_s`. The frontier and interior sets are not stored in the status dict.

`halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, and `engineering/fast_update.py` are not modified. Neither are the frozen runners or the P0 and release-index results.
