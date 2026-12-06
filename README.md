DiaRef updates DIAMOND search results when a protein reference database releases a new version. It searches the query file against only the records that can matter, keeps the old hits for everything else, and inserts the new hits in DIAMOND's own order. The output is identical, byte for byte and in order, to a full re-search, under three conditions: a reference that keeps old records in place and appends new ones, a fixed database size for E-values, and an order-preserving insert.

On Swiss-Prot a full re-search takes 2.19 to 2.28 times the update's CPU time. On a one-in-eight UniRef50 sample the update uses 25% less CPU time, with no wall-clock gain, which is below the 1.5× target registered in advance.

Paper: arXiv link to be added.
