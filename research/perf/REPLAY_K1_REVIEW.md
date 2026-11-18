# Replay k=1 review

Verdict: **not blocking**.

Read only. `halo/replay_strategy.py`, the replay block in `halo/ri_update.py`, `halo/test_replay_k1.py`, and `research/perf/AB_INTERFACE.md` were compared with the previous inline construction in `halo/ri_update.py` at HEAD. Tests were not run. Nothing here is a test result. Registration was not started.

The uncommitted change to `ri_update.py` is the `replay_strategy` import, removal of the `pos` map from the first `select` stage, and replacement of the replay index lines with one `k1` call. `k1` is that previous construction.

## Previous lines and the seam

HEAD built the sets as follows. `pos` was `{e[0]: i for i, e in enumerate(new)}`. Then, after `cand` was filled:

```python
used = {pos[s] for ss in cand.values() for s in ss}
used_names = {new[i][0] for i in used}
qnames = [r[0] for r in qrecs]
keep_q = {i for i, q in enumerate(qnames) if cand.get(q)}
```

inside the second `select` stage, and in the following stages:

```python
qh = F.halo(qrecs, keep_q, B, A)
rep_idx = sorted(used | F.halo(new, used, B, A))
rq_idx = sorted(keep_q | qh)
```

`k1` is the same walk. `pos` is `{record[0]: index for index, record in enumerate(new)}`. `used` iterates `cand.values()`. `keep_q` is `{index for index, record in enumerate(qrecs) if cand.get(record[0])}`. `qnames` is still `[r[0] for r in qrecs]`, so those ids are the same positions. `rep_idx` and `rq_idx` are the sorted unions with `fast_update.halo` on the original `new` and `qrecs` lists. The update calls it as `k1(new, qrecs, cand, before=B, after=A, k=1)` with the module radii `B, A = 16, 32`. `replay_strategy` imports the same `engineering/fast_update.py` that `ri_update` binds as `F`. There is no `halo/fast_update.py`.

`new` is not rewritten between the old `pos` site and this call, so the id-to-index map is the same map. A repeated id still keeps the last index, as the old comprehension did.

## Checks

`used` includes every subject of every `cand` key. The walk is `cand.values()`, so a key absent from the query file still contributes its subjects. `k1` does not delete keys. `test_orphan_key_keeps_its_subject` passes `{"orphan": {"s0"}}` through and expects that subject index.

A missing subject is `pos[subject]`. That raises `KeyError`. No branch drops the subject. `test_missing_subject_raises_keyerror` expects `KeyError` and expects the same `cand` afterward.

`KeyError` leaving `update()` is the previous behavior. The old comprehension sat in the second `select` stage, inside the one `try` that begins before load. That `except` is still `(C.ContractError, RuntimeError, OSError, ValueError)`. `KeyError` is not in it. The new lookup is inside `k1`, called from the `halo` stage of that same `try`. `Stages.__exit__` records elapsed time and does not swallow the exception. On `KeyError` the function still raises before `stages_s` is attached.

Empty `cand` produces empty `used` and empty `keep_q`. `halo` on an empty keep returns an empty set (`out - keep` with no walk). Both sorted unions are `[]`. `test_empty_cand` expects `(set(), set(), [], [])`.

A nonempty `rep_idx` with zero query letters still reaches `check_preconditions`. That `if rep_idx:` call is outside the diff. It still sums `new` letters over `rep_idx` and `qrecs` letters over `rq_idx`, with tag `"replay"`. An orphan key with a resolvable subject leaves `keep_q` empty, so `rq_idx` is empty and the query sum is 0. `check_preconditions` requires `0 < query_letters`. The `ContractError` is raised before replay `makedb`, replay `blastp`, and publication. `durable` is still false. `test_orphan_zero_query_letters_refuse` applies `check_preconditions` to those sums itself; the update path that reaches the check was not edited.

FASTA order is sorted original indexes. `rep_idx` and `rq_idx` are `sorted` of index sets. `write_fasta` is still `[qrecs[i] for i in rq_idx]` and `[new[i] for i in rep_idx]` on the original lists. For the six length-50 records and `cand = {"q0": {"s0"}, "q2": {"s5"}}` at radii 16 and 32, one neighbor step is enough: reference indexes `[0, 1, 4, 5]`, query indexes `[0, 1, 2]`. Radii 1000 pull the remaining reference indexes. That is the `halo` walk. It is also what `test_two_queries_match_recomputed_file_order` names. The test was not run. Its `recomputed` helper is a second copy of these comprehensions; the comparison above is against HEAD and against `halo`, not against that copy.

Discovery, `cand` construction, theta, the filter, the tripwire, and publication are the lines outside this diff. The cache loop and the discovery loop still fill `cand` before `k1`. Both searches still pass `*theta` and `--dbsize` of the full new-release letter sum. The replay filter is still `cq` from `keep_q` and `used_names` from `used`, and the tripwire still counts a subject absent from `cand[query]`. Publication, the marker, and `load_completed` are untouched. `selection: str = "full"` is untouched, and the full branch still calls `select_sets`. The only `k1` call in `update` passes the integer `k=1`.

Any other `k` raises `contract.ContractError` before `cand` is read: `type(k) is not int or k != 1`. That rejects `2`, `True`, and `1.0`. `True` is rejected because its type is `bool`. The update has no other call and no other `k`.

`qh` recovered as `set(rq_idx) - keep_q` is the neighbor set `halo` returns. `halo` returns `out - keep`, which is disjoint from `keep_q`. `rq_idx` is the sorted union of `keep_q` with that return. Removing `keep_q` leaves `out - keep`. HEAD stored that return directly. `len(qh)` in `sizes["query_halo"]` is that cardinality. On the six-record fixture the neighbor set is `{1}`.

## Stage time

Building `pos`, `used`, `keep_q`, `used_names`, and `rq_idx` now happens inside the `halo` stage. HEAD built `used`, `used_names`, and `keep_q` in `select`, and sorted `rq_idx` in `write`. The sets are the same sets. That move is non-blocking.

## Tests, as written

`halo/test_replay_k1.py` states that it has not been executed. This review did not execute it. The cases pass `cand` through as built. None drops a key that is absent from the query file, and none drops a subject that is absent from `new`. The orphan case keeps the orphan key. The missing-subject case expects `KeyError` and the original map. The non-integer and non-1 cases expect `ContractError` on a map that still contains `missing-subject`, so a lookup ahead of the `k` check would be a different exception. The signature check expects the default `"full"`.

## Not started

Registration was not started.
