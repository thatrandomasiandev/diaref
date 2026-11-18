# Release-index qualification

Registered protocol for one indexed update. A time is not a pass. Nothing here is a speedup claim, a \(3\times\) claim, or a \(1.5\,\mathrm{s}\) metadata budget.

The implementation under test is `halo/release_index.py`, `halo/ri_format.py`, and `halo/ri_update.py`. Frozen, and checked by hash before any case: `halo/contract.py`, `halo/update.py`, `nrec/nrec.py`, `engineering/fast_update.py`. Those hashes, and the hashes of this protocol, `carc/ri/qualify.py`, and `carc/jobs/ri_qualify.sbatch`, are in `carc/ri/REGISTERED.json`. The job refuses to run systematic cases when any listed hash differs. A run that starts without that match is not this protocol.

## What is inside the update timer

\(T_U\) is `total_s` of one indexed `update` call. It includes index load and validation, the live old-file hash, new-release capture and the one entry-hash pass, the query capture and `check_records`, full selection, provenance checks, both searches, output publication, and next-index publication through `load_completed`. Initial construction of \(I(E_0)\) is \(T_{\mathrm{index0}}\) and is not part of \(T_U\). Rebuilding \(I(E_1)\) to compare bytes is not part of \(T_U\). `stock` is not part of \(T_U\). The maintained `halo.update` wall is the oracle, not a denominator.

Stage times are the `Stages` buckets the indexed update records: `load`, `scan`, `query`, `selection`, `select`, `halo`, `write`, `build`, `search`, `filter`, `publish`. `halo`, `write`, `build`, `search`, and `filter` each sum discovery and replay. The remaining bottleneck is the largest of those buckets on the W1 run, named with its seconds. That sentence is descriptive.

## Pass condition

Against `halo.update` on the same files, cache, binary, and \(\theta_{nr}\):

- set equality of \(\Delta\), \(R\), and \(N_{\mathrm{rec}}\) (not cardinalities alone);
- set equality of the candidate pairs \(C_q\);
- byte equality of `P_disc.faa`, `P_q.faa`, and `P_rep.faa`, in the order written;
- byte equality of the final m8;
- tripwire 0 and `PUBLISHED` only together with a completion marker that `load_completed` accepts;
- the written next index byte-equal to `build_index` of the new release.

On W1 the maintained sets must also be \(|\Delta|=10239\), \(|R|=9118\), \(|N_{\mathrm{rec}}|=16855\), and both m8 files must equal `experiments/bench-14309142/W1_dev/pair_0/F/out.m8` (`4a2dc9c159dc3ea800c444f1fcf5b3026b25f247227c2990240a13612f227857`). Those counts are the identity of this pair. They are not a new measurement of selection.

Before any W1 search: build \(I(E_0)\), then `sigma` from the loaded identities and lengths equals `sigma` from `hashes` of `read_fasta_fast` on that same file, at every index, radii 16 and 32. A failure there does not start `stock` or either W1 update.

`sigma_calls` must equal \(2(n_1-|\Delta|)\). Query records are not entry-hashed. `read_fasta_fast` is not called on the old release during the indexed update.

## Cases

Pure, before DIAMOND: capture digest and records equal a direct `read_fasta_fast` on an immutable file; the snapshot bytes are the hashed bytes; `.gz` versus the same bytes with a non-`.gz` suffix; uppercase `.GZ` is not the gzip branch; fixture set equality for an identical release, insertion, deletion, move, swap, short records, file edges (including the length-2 edge signature), a masking edit outside the raw window, a far-side length change, and a header-only edit. The masking and header cases must show the focal id in \(N_{\mathrm{rec}}\) and not in \(N_{\mathrm{raw}}\) on the oracle, and in the indexed \(N_{\mathrm{rec}}\). Duplicate-hash refusal is forced by patching `entry_hash` to a constant, because parser-valid unique ids do not share a digest without a SHA-256 collision; `check_records(..., hashes=True)` and `bind_records` must both raise on that pair, and `hashes=False` must not.

With the binary, on a 3,000-entry slice plus the stable tail from `carc/qualify.py`, \(\theta_{nr}\): the differential above; source replacement; a failed index load that does not call `read_fasta_fast` on the old path; duplicate ids; a duplicate query id with no discovery FASTA and no marker; empty sequence; a `\x01` header; empty-header `IndexError`; malformed cache metadata; wrong `reference_n`; a body-byte flip, truncation, bad magic, schema, radii, and a source-pin edit; an interrupted marker rename (`INCOMPLETE`, m8 bytes may exist, `load_completed` rejects, status is not `PUBLISHED`); a deleted marker after a completed run; a deleted stable cache row (tripwire, no durable m8, no marker).

W1 then runs the same differential on Swiss-Prot 2026_01 (`md5 5245b19456d9a063b13c46602269bc5f`) to 2026_03 (`md5 bc9d398533e6df582b563c6c03093bd0`) with `q1000.faa` (`md5 73885735a402007a416ddcc7ef8b694a`).

## Resources

One non-exclusive EPYC 7513, 8 CPUs, 16 GB, 45 minutes, account `biyik_1165`, partition `main`. Output under `/scratch1/jjt_373/halo-carc/exploratory/`. This does not replace job 14309142 and does not write into `experiments/`.

## Not this stage

Frontier skipping, grouped replay, a new evaluation draw, and any edit under `carc/bench`, `carc/nr`, `carc/batch`, or `carc/osuite`.
