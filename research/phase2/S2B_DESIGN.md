# S2b design

This design is a specification of premises, not a new algorithm. The halo, the pin, and one-run concatenation are already assigned. The equality below is a claim under the premises named in this file. It is not a measurement.

The transition is \((Q_0, E_0) \to (Q_1, E_1)\). The bytes of a row from \(\mathrm{Out}(Q_0, E_0)\) were printed under \(L(E_0)\). The stock of \((Q_1, E_1)\) prints under \(L(E_1)\). Copying those bytes into the new body is not the claim. The candidate defined here has no such row: it is only the concatenation of replays that each pass `--dbsize` \(L(E_1)\).

The construction is untested. The patch is untested. The development-data grid 36/36 EXACT at commit `5a31816` is not O1. S2b does not use that grid as a premise. No run of this equality is registered. No cell has been compared.

## Symbols

\(Q_0\) and \(Q_1\) are ordered query files. \(E_0\) and \(E_1\) are ordered reference files. A record is an identity, a header, and a sequence. The record id is the identifier DIAMOND prints in the twelve-column body. \(L(E)\) is the sum of the sequence lengths in \(E\), with no separators.

A record's identity is the pair (accession, SHA-256 of its sequence). The accession is the FASTA header's first whitespace-delimited token, the same token `engineering/fast_update.py` `read_fasta_fast` stores as the identifier. The sequence hash is SHA-256 of the sequence bytes with newline bytes removed, the sequence half of that same parser (`rest.replace("\n", "")`, then the UTF-8 of what remains). This replaces the previous identity, SHA-256 of the header, a newline, and the sequence.

A modified record is one accession present on both sides with two sequence hashes. That accession belongs to both \(\Delta^-\) and \(\Delta^+\): the old identity is a member of \(\Delta^-\), and the new identity is a member of \(\Delta^+\). An accession present on only one side is a pure deletion or a pure addition, not a modified record. A pure deletion is in \(\Delta^-\) only. A pure addition is in \(\Delta^+\) only. An accession with the same sequence hash on both sides is retained, including a header change that leaves the sequence bytes alone. A retained identity is in neither set. This replaces the previous rule that a retained identity is never in \(\Delta^+\).

\(N_{\mathrm{rec}}\) from `nrec.nrec` is a retained identity whose letter-neighborhood signature differs. It is not a member of \(\Delta^+\) unless its (accession, sequence hash) was added or modified. Discovery sees it only when \(H_E(\Delta^+)\) or \(N_{E_1}(\Delta^-)\) returns its index.

\(\Delta^-\) is the set of \(E_0\) indices whose identity is absent from \(E_1\). That set contains every pure deletion and the old identity of every modified record. \(\Delta^+\) is the set of \(E_1\) indices whose identity is absent from \(E_0\). That set contains every pure addition and the new identity of every modified record.

A deletion site is an \(E_0\) index in \(\Delta^-\). Map each deletion site into \(E_1\) as the index of the nearest \(E_1\) record whose accession was the nearest preceding retained accession in \(E_0\); if no retained accession precedes the site, the mapped index is 0. \(N_{E_1}(\Delta^-)\) is the set of \(E_1\) indices \(k\) with \(\mathrm{mapped} - 16 < k \le \mathrm{mapped} + 32\), clipped to the index range of \(E_1\), over every deletion site. The counts are record counts. A record enters this set only by that interval. \(H_E\) does not put a record into \(N_{E_1}\).

\(H_E\) is the letter walk `fast_update.halo` at radii \((16, 32)\), one call on the seed set, returning indices outside the seeds. From each seed the walk steps through preceding indices and adds `len(sequence) + 1` while the running sum is below 16, and it steps through following indices and adds `len(sequence) + 1` while the running sum is below 32. \(N_{E_1}\) is not \(H_E\).

\[
H_E(S) = \texttt{fast\_update.halo}(E_1, S, 16, 32).
\]

\(H_Q\) was that same letter walk on \(Q_1\). It is now the record interval used for \(\Delta Q\). For a seed set \(S\) of indices in \(Q_1\), \(H_Q(S)\) is the set of indices \(k \notin S\) with \(i - 16 < k \le i + 32\) for some \(i \in S\), clipped to the index range of \(Q_1\). The counts are record counts. \(H_Q\) is not `fast_update.halo`.

A changed query index is the index in \(Q_1\) of an added query or a modified query, under the same identity. \(\Delta Q\) is the added queries, the modified queries, and the unchanged queries whose indices lie in that record interval of any changed query index. An unchanged query is an accession with the same sequence hash on both sides. Record counts decide the interval. The letter walk does not.

\(\theta_{nr}\) is `THETA_NR` only: `--min-score 40`, `-k 0`, `--motif-masking 0`, `-b 2.0`, `--comp-based-stats 1`, `--threads 2`, the twelve-column `--outfmt 6` (`qseqid`, `sseqid`, `pident`, `length`, `mismatch`, `gapopen`, `qstart`, `qend`, `sstart`, `send`, `evalue`, `bitscore`), and `--no-ranking`. This is the thesis restriction. A different command is not this claim. \(\theta_{nr}\) has no finite `-k`. The assigned reading is one reference block, global ranking off, and the first load at EOF. The single-block fence is \(\mathrm{db\_letters} < 268435456\).

The stock of a pair is Halo's stock. `halo/update.py` `stock` is one `makedb` and one `blastp` under \(\theta\), and the `blastp` carries no `--dbsize`.

\(\mathrm{Out}(Q_1, E_1)\) is that stock on \((Q_1, E_1)\) under \(\theta_{nr}\). The command carries no `--dbsize`. The \(E_1\) database's own length is \(L(E_1)\), so the body is printed under \(L(E_1)\).

\(\mathrm{Out}(Q_0, E_0)\) is the stock of the old pair under the same rule. Its database length is \(L(E_0)\). The claim reads target ids from it. No output row is copied from it.

\(\mathrm{targets}_q(B)\) is the set of subject ids on the rows of body \(B\) whose query id is \(q\). It is a set of targets. It is not a set of bytes. In the intersection below, \(E_1\) is the set of record ids in \(E_1\).

\(\mathrm{Disc}(q, R)\) is the printed body of one \(\theta_{nr}\) search, projected to the rows of \(q\). The search is one search of the whole discovery query file, not one search per query. For \(R = \Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\), the query file is \(Q_1 \setminus \Delta Q\), written in increasing index in \(Q_1\), and the reference file is \(R\), written in increasing index in \(E_1\). That search passes `--dbsize` \(L(E_1)\). For the queries in \(\Delta Q\), the query file is \(\Delta Q\), written in increasing index in \(Q_1\), the reference is \(E_1\), and the search also passes `--dbsize` \(L(E_1)\). An empty query file or an empty reference is an empty body and does not call DIAMOND.

Under `--min-score 40`, admission is the bit-score test in `ScoreMatrix::report_cutoff`. At commit `6dc57174369ba131d35a21db9735a48ac01e6610` of `pilots/pilot1_halo/inputs/diamond-src`, `src/stats/score_matrix.cpp:239-240` is `if (config.min_bit_score != 0) return bitscore(score) >= config.min_bit_score`. `bitscore` (`score_matrix.cpp:254-258`) uses \(\lambda\), \(\ln K\), and the scale. That branch does not read the e-value argument, `db_letters_`, or `--dbsize`. The e-value branch at lines 241–242 is the other arm. `ScoreMatrix::evalue` (`score_matrix.cpp:218-223`) does read `db_letters_`, and that value is what the tabular `evalue` column and the sort key `filter_evalue` use. It is not the admission predicate while `min_bit_score != 0`. The ungapped cutoff table is built through `bitscore_norm` (`src/stats/score_matrix.h:149-151`), which divides by \(10^9\), not by `db_letters_`. No admission step on this command reads \(L\) or `--dbsize`. The claim does not add a set of old targets whose admission would flip from \(L(E_0)\) to \(L(E_1)\).

\(U_q\) is a set of target ids, not a set of bytes. For \(q \in Q_1 \setminus \Delta Q\),

\[
U_q = \bigl(\mathrm{targets}_q(\mathrm{Out}(Q_0, E_0)) \cap E_1\bigr) \cup \mathrm{targets}_q\bigl(\mathrm{Disc}(q, \Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-))\bigr).
\]

A query in \(\Delta Q\) does not use that formula. Its \(U_q\) is the target set from full discovery against \(E_1\), the search that passes `--dbsize` \(L(E_1)\):

\[
U_q = \mathrm{targets}_q(\mathrm{Disc}(q, E_1)).
\]

For a group \(G\),

\[
U_G = \bigcup_{q \in G} U_q.
\]

The groups are the registered contiguous rule, `group_ranges` in `carc/shard/split.py`. For a positive integer \(g\) and \(n = |Q_1|\), let \(q = \lfloor n / g \rfloor\) and \(r = n \bmod g\). The first \(r\) groups have length \(q + 1\) and the remaining groups have length \(q\). Groups are contiguous, cover the index range of \(Q_1\), and earlier groups are the larger ones. Sizes differ by at most one. The claim does not choose a value of \(g\).

\(\mathrm{Out}_{\theta_{nr}}(Q', R; L(E_1))\) is one `blastp` of \(Q'\) against a database built from \(R\), under \(\theta_{nr}\), with `--dbsize` \(L(E_1)\). The flag is the letter total of \(E_1\). It is not the letter total of the replay FASTA. Every discovery passes this flag, including full discovery of \(\Delta Q\) against \(E_1\). Every replay passes this flag. An empty \(R\) is an empty body and does not call DIAMOND. The stock \(\mathrm{Out}(Q_1, E_1)\) is the command that does not pass `--dbsize`.

\(\rho_G(B)\) keeps the rows of \(B\) whose query is in \(G\), in the order \(B\) printed them. It also keeps a row only when the subject is in \(U_G\). A context subject in \(H_E(U_G) \setminus U_G\), and a context query in \(H_Q(G) \setminus G\), are not rows of the candidate. A query with no kept row contributes no bytes.

\(\tau_G\) counts the rows \(\rho_G\) kept whose subject is not in that query's own \(U_q\). \(\tau = \sum_G \tau_G\). The counted rows stay in the body \(\tau\) sees.

Inside one replay the rows of one query are one buffer ordered by

\[
\kappa = (\texttt{filter\_evalue},\; -\texttt{filter\_score},\; \texttt{target\_block\_id}),
\]

and the run concatenates those buffers in the query-index order of the replay file. That is the assigned one-run rule. It is how the replay body is read.

## Claim

For every \(q \in Q_1 \setminus \Delta Q\),

\[
U_q = \bigl(\mathrm{targets}_q(\mathrm{Out}(Q_0, E_0)) \cap E_1\bigr) \cup \mathrm{targets}_q\bigl(\mathrm{Disc}(q, \Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-))\bigr).
\]

\(\Delta Q\) is the added queries, the modified queries, and the unchanged queries within the record interval \((i - 16, i + 32]\) of any changed query index. Those queries take \(U_q\) from full discovery against \(E_1\).

\[
\mathrm{Out}(Q_1, E_1) \;\stackrel{?}{=}\; \operatorname*{concat}_{G} \rho_G\!\left(\mathrm{Out}_{\theta_{nr}}\!\left(G \cup H_Q(G),\; U_G \cup H_E(U_G);\; L(E_1)\right)\right).
\]

The concatenation is over the groups of one partition, in increasing index order. Each term is one replay. The replay query file is \(G \cup H_Q(G)\), written in increasing index in \(Q_1\). \(H_Q\) is the record interval above. The replay reference file is \(U_G \cup H_E(U_G)\), written in increasing index in \(E_1\). \(H_E\) is the letter walk. \(\rho_G\) is applied to that replay alone. The bodies are concatenated. They are not merged by sorting printed columns.

The right-hand side is the candidate. Every replay on that side passes `--dbsize` \(L(E_1)\). No output row is copied from \(\mathrm{Out}(Q_0, E_0)\). A row printed under \(L(E_0)\) cannot appear in the candidate. \(U_q\) entered the replay only as a set of target ids.

Both sides are printed twelve-column bodies. The claim does not identify the printed set with the admitted set. The tabular writer writes no header and writes nothing between query buffers. Each kept line in the candidate is terminated by a newline. An empty group adds nothing.

The one-run pass does not supply this equality. \(K_{Q2}\) one-run \(=\) PASS withholds byte equality with an unpartitioned stock run. The equality displayed here is the claim under test.

## Premises

**Identity.** The identity is (accession, SHA-256 of the sequence bytes with newline bytes removed). A modified accession is in both \(\Delta^-\) and \(\Delta^+\). A pure addition is in \(\Delta^+\) only. A pure deletion is in \(\Delta^-\) only.

**\(\theta_{nr}\) only.** The thesis restriction is the command above. A different command is not this claim.

**Admission.** Under `--min-score 40` the admitting predicate is `score_matrix.cpp:239-240`. It does not read \(L\). The claim adds no \(L\)-flip target set.

**Stock carries no `--dbsize`.** The stock of \((Q_1, E_1)\) is DIAMOND under \(\theta_{nr}\) with no `--dbsize`, because the \(E_1\) database's own length is \(L(E_1)\). The stock of \((Q_0, E_0)\) is the same form. Its length is \(L(E_0)\).

**Every discovery and every replay passes `--dbsize` \(L(E_1)\).** Subset discovery passes it. Full discovery of \(\Delta Q\) against \(E_1\) passes it. Every group replay passes it.

**No copied row.** No output row is copied from \(\mathrm{Out}(Q_0, E_0)\). That body contributes subject ids through \(\mathrm{targets}_q\), and only for \(q \in Q_1 \setminus \Delta Q\), and only where the id still occurs in \(E_1\).

**\(U_q\) is targets.** \(U_q\) and \(U_G\) are sets of target ids. They are not bytes, and they are not rows.

**One replay per group.** The merge of per-query searches is already \(K_{Q2}\) merge \(=\) KILL from S1. Each group is one search. Rows from separate runs are not merged. A halo query may be written into more than one group's query FASTA and contributes no primary row there. Its primary rows are the rows of the unique group that contains its index.

**Grouping.** The groups are the registered contiguous rule. Sizes differ by at most one. Earlier groups are the larger ones.

**\(\rho_G\).** \(\rho_G\) keeps the rows whose query is in \(G\), and whose subject is in \(U_G\), in printed order.

**Two neighborhoods.** \(H_E\) is the letter walk. \(H_Q\) and \(N_{E_1}\) and the unchanged part of \(\Delta Q\) are the record interval \((i - 16, i + 32]\).

**Pins of the printed body.** The equality is about the printed bodies under the command above. Under `-k 0` the printed set is the set after the second cutoff. The second swipe can fail `report_cutoff`. A target that fails stays admitted and is absent from the printed body. The equality does not assume that `-k 0` makes the printed set equal the admitted set. \(K_{Q1}\) direct \(= K_{Q1}\) relaxed-P (two-pass) \(= K_{Q1}\) k0 \(=\) KILL.

**One block.** A second reference block is outside this command. Passing the fence leaves the global-dependency part of O6 undischarged. Automatic algorithm selection reads the database letter count and does not read `--dbsize`.

**\(K_{S4} =\) PASS.** No opened text claims byte-identical unmodified DIAMOND under a database partition. This is a source label. It is not a measurement. The label does not say that a partition matches stock.

## Open

**(L) local dependence.** A row depends on the reference through the subject, the pinned globals, and a bounded neighborhood. The letter neighborhood this claim uses is \(H_E\), radii \((16, 32)\). The record neighborhood is \(N_{E_1}\) on deletions and \(H_Q\) on queries. (L) is not proved for every command. Window equality, and therefore score equality on a subset, is O1. (L) stays open. S2b does not discharge it. Sufficiency of \(\Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\) for \(q \in Q_1 \setminus \Delta Q\), and sufficiency of \(U_G \cup H_E(U_G)\) for the group replay, are (L) applied to this transition. Neither is discharged.

**Query file of a discovery.** Full discovery against \(E_1\) searches \(\Delta Q\), not the rest of \(Q_1\). Subset discovery searches \(Q_1 \setminus \Delta Q\). Equality of either target set with the targets of the full-file stock is not discharged.

**O1.** Window equality and score equality on a subset stay open. The development-data 36/36 EXACT at commit `5a31816` is not O1. S2b does not discharge O1.

**O8.** Thread and cross-run determinism, beyond the tests already run, stay open. S2b does not discharge O8. A pair of identical stock bodies in an earlier test is not this discharge.

**O6, global-dependency part.** The pin, the single-block fence, and `--dbsize` \(L(E_1)\) do not discharge it. S2b does not discharge the global-dependency part of O6.

**The patch.** The construction of the candidate from these sets is untested. The patch is untested. An untested equality is not a pass.

## Kill

The candidate is the concatenation in the claim. Each term is a replay that passed `--dbsize` \(L(E_1)\). A row printed under \(L(E_0)\) cannot appear in that candidate. The construction copies no byte from \(\mathrm{Out}(Q_0, E_0)\).

KILL_S2b holds when the ordered bytes of that concatenation differ from the ordered bytes of the stock \(\mathrm{Out}_{\theta_{nr}}(Q_1, E_1)\), including the trailing newline of each kept line. The equality in the claim is the statement under test. A difference is the kill. A pair inside a halo is not excused. \(H_Q\) in that sentence is the record window, and \(H_E\) is the letter walk.

The following are KILL_S2b:

- a missing or extra pair, including one the named neighborhoods do not explain
- a value change under the pin
- \(\tau > 0\)
- a command other than \(\theta_{nr}\)
- any byte carried from \(\mathrm{Out}(Q_0, E_0)\), if an implementation still emits one

A pair is a printed query id together with a printed subject id. The named neighborhoods are \(H_Q\), \(H_E\), and \(N_{E_1}\). For the group \(G\) that contains the query, the search that can print the pair is the replay of \(G \cup H_Q(G)\) against \(U_G \cup H_E(U_G)\). A missing or extra pair is a kill whether or not the query and subject lie in that region. A pair inside the region is not explained away. A value change under the pin is a pair present on both sides whose twelve-column line differs. The stock side was printed by the database length \(L(E_1)\). The candidate side was printed by a replay that passed `--dbsize` \(L(E_1)\).

\(\tau > 0\) is a kill on a cell whose bytes happen to match. It is not a pass. A command other than \(\theta_{nr}\) is not this claim, and a run of it is not a pass of this claim.

A byte carried from \(\mathrm{Out}(Q_0, E_0)\) is the last item. An implementation that emits one is outside the claim. The claim does not call that output a pass. The item is not a mechanism that explains a difference and removes the cell from the kill. A row printed under \(L(E_0)\) is already absent from the candidate the claim defines.

There is no residual class, no tolerance, and no development-data exception. The 36/36 EXACT grid is not a pass of KILL_S2b.

## Paper 3 boundary

Paper 3 may compose discovery of \(\Delta^+ \cup H_E(\Delta^+) \cup N_{E_1}(\Delta^-)\), grouping under the one-run rule, and one replay per group. The equality in this file is the per-stage byte claim that composition would have to inherit, premises included. Paper 3 does not inherit a discharge of (L), O1, O8, or the global-dependency part of O6. The patch is untested.

Paper 3 must not re-claim ghost cells (Kjolstad and Snir 2010; Ding and He), the database-length pin (mpiBLAST, Darling, Carey, and Feng 2003; iBLAST, Dash et al., PLoS ONE 2021, which is growth-only and matches hits and E-values), GeStore's input-only incremental update (Pedersen and Bongo), Yi et al. top-k view maintenance, or the pin-and-replay result of Terranova and Zhang (arXiv 2611.02182). iSeqSearch (Yoo et al., PeerJ 2025) reports concordance and extra hits. S4 assigned \(K_{S4} =\) PASS: no opened text claims byte-identical unmodified DIAMOND under a database partition.

## What S2b does not close

(L) stays open. O1 stays open. O8 stays open. The global-dependency part of O6 stays open. S2b does not discharge them. The patch is untested. The development-data 36/36 EXACT at commit `5a31816` is not O1.
