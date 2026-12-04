# arXiv metadata

Title: Halo Replay: Byte-Identical Incremental Updates for DIAMOND Search Results

Authors: Joshua Terranova and Jiapeng Zhang

## Abstract

A laboratory keeps a DIAMOND search of a protein reference and needs the same hit file after the reference changes. Halo Replay prints an update identical to a full re-search, byte for byte and in order, and it leaves the DIAMOND binary unmodified. The check covers every repetition of a UniRef50 sample whose published output has 37,040,045 lines. Keeping the old results moves 11,948,798 lines. Using the release's own database size moves 73,677,316 lines. Dropping records that touch only the changed region moves no lines on Swiss-Prot and 1,337 lines on the sample. On Swiss-Prot the ratio of median re-search CPU time to median update CPU time is 2.19 on one query set and 2.28 on the other. On the sample the update uses 25.0 percent less CPU time than the re-search, one minus 1633.756 divided by 2178.629. On the sample, that run has no wall-clock gain, a higher peak memory, and a ratio below the 1.5 set in advance. The user accepts one fixed database size, one order that keeps old records in place and appends new ones, and one keep-order insert. The evaluation was registered before the runs.

Character count: 1106.

## Categories

- Primary: `q-bio.GN`. The result is an exact update of a protein-database search, and the earlier paper in this line is already in that category.
- Cross-list: `cs.DB`. The controls are maintenance rules for a stored query result.
- Cross-list: `cs.PF`. The CPU ratio, the wall ratio, and the memory peak are performance measurements of one command.

## Comments

11 pages, 11 tables, 6 figures. TeX Live 2025.

## Licence

Choose CC BY 4.0. The intended proceedings are ACM Open, which publishes under a CC BY licence, and the preprint should not add a narrower restriction.

The other arXiv choices are the arXiv non-exclusive licence, CC BY-SA 4.0, CC BY-NC-SA 4.0, and CC0. CC BY-NC-SA would block the ACM Open terms. CC0 drops attribution the venue still expects.
