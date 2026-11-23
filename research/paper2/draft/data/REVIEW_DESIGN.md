# R2 design review

Re-opened local sources only. No FASTA was downloaded. No job was submitted. Shard-controls result files were not read. Development-data EXACT is not O1.

Blocking count: **0**.

I agree. No sentence in the four notes contradicts a source opened for this review, and the S2b kill does not treat an explained difference as unexplained.

## What was checked

`engineering/fast_update.py` `halo` walks letters. From each seed it includes the next file-order record while the running sum is still below the radius, then adds `len(sequence) + 1`. The radii in `halo/update.py` are `(B, A) = (16, 32)`. The return is `out - keep`. `S2B_DESIGN.md` says that, and it does not say 16 records or 32 records.

`halo/contract.py` `THETA_NR` is the only DIAMOND command `EXECUTOR_DESIGN.md` admits. A request that is not `THETA_NR` is `partition-unsafe command`. `publish` returns kept per-query buffers in increasing query index. The order `group` returned is not that order. `check_preconditions` admits `0 < db_letters <= 2000000000`, `0 < query_letters < 2000000000`, and `db_letters < 268435456`.

The S2b kill names a carried row printed under \(L(E_0)\) when the stock command uses \(L(E_1)\). Naming that mechanism keeps the difference off the kill and leaves the cell unequal to stock. It is not a pass.

`carc/sizing/memory_probe.sbatch` does not call `sbatch`. The probe is not submitted. `int(0.25 × 1e9) = 250000000` is above the pinned \(L = 209017843\), so the rungs 0.25, 0.5, 1.0, 2.0, and 4.0 do not change the reference-block count. Both uncompressed UniRef sizes are unknown, and the 2026_03 UniRef50 compressed size was not observed, so the download inequality is not satisfied. The release-note cluster counts are not \(L\) and not \(|\Delta|\).

`WORKLOADS.md` draws no index list. The three accessions are `GCF_000001405.40`, `GCF_000001635.27`, and `GCF_000002035.6`. They are not `GCF_002853805.1` or `GCF_023657995.1`. The edge rule is the dependency cut in `carc/shard/PROTOCOL.md` (18 boundaries, \(k_{\mathrm{dep}} = 19\), \(|M| = \chi_{\mathrm{cut}} = 11\) on Swiss-Prot 2026_03). That rule is not applied to \(P_1\), \(P_2\), or \(P_3\). The enumeration rules match `parse_fasta` in `carc/ablation/construct_tq.py`. That function is the one in the file. Its docstring states the same rules as `read_fasta_fast`.

O1 stays open. O8 stays open. The global-dependency part of O6 stays open. Paper 3 may compose discovery of \(\Delta^+\), grouping under the one-run rule, and one replay per group. It does not re-claim ghost cells, the database-length pin, GeStore, Yi et al. top-k maintenance, TARE pin-and-replay, or iSeqSearch concordance as this two-input byte claim.

## Sentence I would refuse

Naming the carried row printed under \(L(E_0)\), when the stock uses \(L(E_1)\), makes that cell a pass.
