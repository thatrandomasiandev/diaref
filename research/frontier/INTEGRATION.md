# Integration and later execution

**Tests have not been executed. Qualification has not occurred. No job is authorized by this file.**

## Where the code sits

| Piece | Role |
|---|---|
| `halo/frontier.py` | `partition_frontier` classifies runs. `select_sets_frontier` calls frozen `nrec.sigma` on \(F\) only. |
| `halo/ri_format.py` `select_sets` | Unmodified full-signature oracle and ablation. |
| `halo/ri_update.py` `update(..., selection="full")` | Default. Same status keys as the qualified update. |
| `halo/ri_update.py` `update(..., selection="frontier")` | Same search, guards, schema, and publication. Adds the frontier counters and the two selector clocks. |
| `halo/release_index.py` | Re-exports both selectors. Does not change which one the default update calls. |
| `halo/test_frontier.py` | Written differential tests. Not run. |
| `carc/frontier/PROTOCOL.md` | Draft kill rules. Not a registered runner and not an sbatch file. |
| `research/frontier/ARGUMENT.md` | The certificate. |

`halo/update.py`, `halo/contract.py`, `nrec/nrec.py`, `engineering/fast_update.py`, and the frozen runners and results are untouched.

An unknown `selection` value raises `ContractError` before load and returns `REFUSED`. It does not publish.

## What the frontier update must not start doing

No parser change, no index-format change, no query grouping, no fillers, no multi-block replay, no short hash in place of `sigma`, no skip of a frontier comparison, no removal of the length guard, and no change to \(\theta_{nr}\).

## Later execution, only after the coordinator authorizes it

1. Reconcile this branch with the result of P3 job 14328870. Do not assume the remote checkout is this branch. Do not touch `/scratch1/jjt_373/halo-carc/checkout` while that job or any successor is using it.
2. In a new commit, add a runner that implements `carc/frontier/PROTOCOL.md` without changing the kill counts, the seed `20261117`, or the trial count `500`. Hash the runner and the protocol into a new `REGISTERED.json`. That commit is the registration. This preparation commit is not.
3. Clone `frontier-invalidation` to a new directory under `/scratch1/jjt_373/halo-carc/exploratory/`. Submit one non-exclusive EPYC 7513 job from that clone. Phase A first. Phase B only if Phase A passes.
4. Keep a failed directory. Do not resubmit to repair a correctness failure inside the same protocol.

The Mac remains edit-only. The command `python3 -I halo/test_frontier.py` is a Phase A step on a compute node, not a local check.
