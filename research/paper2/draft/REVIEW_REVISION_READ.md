# Revision read

Read as a reviewer who has not seen the project. The text under review is the PDF. The claims list was used only to decide whether a result sentence is one the records stand behind. The title and the abstract were not scored.

## Blocking

1. **Release order is given the Section 2 alignment as its cause.** In the evaluation, after the Swiss-Prot controls: "Release order is the same phenomenon as the alignment in Section 2: the neighbour of a subject changed, so the lines are not the append-order lines." The proof appendix says the same thing of the same control: "The bytes differ because the neighbour of a subject differs, which is the introduction's second example at the scale of the whole file." Table 6 records that control as distance 0 and not ordered, on both Swiss-Prot workloads. Distance 0 means the two files contain the same lines as a multiset. The Section 2 pair is a different line, 99.8 bits on query 392–652 against 148 bits on query 40–282, and the paper says those searches are not at the pinned database size. A line change of that kind would raise the distance. Claim C7 records that release order failed ordered equality. It does not record this cause.

2. **The Swiss-Prot stock search is assigned a wall gap the phase clocks do not have.** In the speed subsection: "The stock search is the phase whose CPU time sits well above its wall time." The phase table beside that sentence is CPU seconds. The wall figures the claims list allows for Swiss-Prot are the workload ratios 1.568 and 1.618. Those ratios do not name a phase. The sentence names the stock search.

3. **Fallback and insert wall bounds are stated for sample repetitions whose phase clocks are not in the claim.** "The same bound holds for the fallback and the insert on the other two repetitions." Later: "On each repetition the fallback wall exceeds its CPU, and the insert wall exceeds its CPU, each excess by less than 2 seconds." Claim C9 limits the sample phase table to stock and update on repetition 0. On that repetition the bound holds: fallback and insert each differ from their CPU time by less than 2 seconds, and wall is the larger one. The other two repetitions have no fallback or insert wall in that claim. "Each repetition" covers those two.

revision_read_blocking_total: 3

## Non-blocking

- The section is titled "Model and Theorem 1." The stated result is Theorem 3.1.
- "The distance holds and \(R = 0.43\) does not" does not say what \(R\) fails to do. The recorded wording beside it, exact and not faster, is clear.
- "The CPU ratio is 1.33 because the update total is the lower one." A ratio above 1 is that comparison. The because-clause adds no cause, and it stays inside the two totals.
- "Under release order, 99.3% of the letters lie in the window the updater searches" repeats the reason already given for the first design. "Those lines are DIAMOND's ranking step" is also said twice. Both statements match the claims.
- The conclusion's "The phases whose wall time matches their CPU time are why the two wall-clock totals on the sample meet" repeats the sample subsection. That earlier sentence stays on the printed repetition-0 clocks: the stock search wall is about half its CPU time, and the named phases have wall time about equal to CPU time.
- "A faster design that still prints these bytes would have to shorten the discovery search, the phases whose wall time matches their CPU time, or the repeated database build." The next sentence says the records do not show that an unmodified binary can do that. "Would have to" is an inference from where the time sits.
- "Without the successor, and with the successor deleted, the subject has no block." The witness paragraph then says twice that the kept neighbour matches the uncut file, once as "neighbour" and once as "neighbor."
- Figure 1 draws DIAMOND on the append-order reference, with those hits going into the insert. The update in Section 5 searches the discovery window. The full append-order search is the file the update is judged against. The caption states the judgment; the boxes read as the update itself.
- "The block is present when the successor is in the file and absent when the query is searched alone." The eight-file table also shows the block for shuffled neighbours of the same composition, and shows it absent for the predecessor without the successor. The sentences after the table say the stage is not located and the dependence is not explained.
- "The control for each assumption that ratio could have smuggled in" is hard to parse. The table itself is clear.
- "The reordering is in the release files" does not say which reordering. The two predecessor-change fractions are the numbers just printed.
