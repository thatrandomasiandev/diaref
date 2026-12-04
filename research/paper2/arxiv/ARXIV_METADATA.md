# arXiv metadata

Title: DiaRef: exact and incremental DIAMOND searches across reference releases

Authors: Joshua Terranova and Jiapeng Zhang

## Abstract

Laboratories keep DIAMOND search results against protein reference databases and must refresh them at every release. Updating the old results is cheaper than searching again, but the obvious shortcuts give silently different output: on a one-in-eight sample of UniRef50, keeping the old results changes 11,948,798 of 37,040,045 output lines, and using the new release's own database size changes 73,677,316. We present DiaRef, an incremental update whose output is identical, byte for byte and in order, to a full re-search, using the unmodified DIAMOND binary. It rests on three conditions the user accepts: a reference that keeps old records in place and appends new ones, a fixed database size for E-values, and an order-preserving insert of new hits. Every repetition at both scales was byte-identical. On Swiss-Prot a full re-search takes 2.19 to 2.28 times the update's CPU time. On the UniRef50 sample the update uses 25% less CPU time, with no wall-clock gain and higher peak memory, below the 1.5× target set in advance. Hypotheses, pass rules and controls were registered before the runs, and every amendment and shortfall is reported.

Character count: 1145.

## Categories

- Primary: `q-bio.GN`. The result is an exact update of a protein-database search, and the earlier paper in this line is already in that category.
- Cross-list: `cs.DB`. The controls are maintenance rules for a stored query result.
- Cross-list: `cs.PF`. The CPU ratio, the wall ratio, and the memory peak are performance measurements of one command.

## Comments

11 pages, 11 tables, 6 figures. TeX Live 2025.

## Licence

Choose CC BY 4.0. The intended proceedings are ACM Open, which publishes under a CC BY licence, and the preprint should not add a narrower restriction.

The other arXiv choices are the arXiv non-exclusive licence, CC BY-SA 4.0, CC BY-NC-SA 4.0, and CC0. CC BY-NC-SA would block the ACM Open terms. CC0 drops attribution the venue still expects.
