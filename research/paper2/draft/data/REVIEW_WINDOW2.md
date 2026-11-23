# Window2

R3 blocking review of `carc/window2/`. Opened `PREDICTION.md`, `PROTOCOL.md`, `window2.sbatch`, and `driver.py`. Opened `engineering/fast_update.py` `halo` and `carc/window/driver.py` `embed_window`, `partial_fisher`, and `load_target_pairs`. Re-ran `python3 -I carc/window2/driver.py --self-check`. It exited 0 and printed `self-check ok plan=1062 phase_a=2 phase_b=510 phase_c=550`. No job was submitted.

## Letter window

`halo` is the walk at `engineering/fast_update.py:75–84`. From the seed it steps to neighboring records. The running sum starts at 0 and adds `len(sequence) + 1` while the sum is below the radius. The return is `out - keep`.

```python
def halo(entries, keep: set[int], before: int, after: int) -> set[int]:
    n, out = len(entries), set()
    for i in keep:
        got, j = 0, i - 1
        while got < before and j >= 0:
            out.add(j); got += len(entries[j][2]) + 1; j -= 1
        got, j = 0, i + 1
        while got < after and j < n:
            out.add(j); got += len(entries[j][2]) + 1; j += 1
    return out - keep
```

`w_bar` (`carc/window2/driver.py:342–359`) calls that function with `{index}` and the two integers, then returns `sorted(outside | {index})`. Phases (a) and (b) pass 16 and 32 (`FULL_BEFORE`, `FULL_AFTER` at `:61–62`, used at `:877` and `:782–783`). Those integers are the letter radii `halo` accumulates. The self-check requires `w_bar` of a 500-letter protein at index 40 to be `(39, 40, 41)`, and requires that tuple to differ from `range(40 - 16, 40 + 32 + 1)`. The driver source of `w_bar` contains no `while` and no `len(entries[j][2])`. It does not call `window_indices`.

## Embedding width

200 outside records is the width the code uses. `EMBED_OTHERS` is 200 (`:41`). `embed_window` (`carc/window/driver.py:381–388`) draws that many indices with `randrange` on the remaining pool, then inserts the window at `randrange(others + 1)`, which is `randrange(201)`. Phase (a) passes the TE letter window of `WP_001026276.1` through `place_phase_a` (`:371–373`, called at `:878`). The reference file of that search is the saved context path, passed to `makedb` as `--in` (`:889–896`). Phase (a) does not draw a reference window. `iter_phase_b` (`:376–388`) embeds both axes with the same 200.

## Phase (a)

`require_saved_context` (`:268–274`) reads

`/scratch1/jjt_373/halo-carc/exploratory/window-14385119/embed/TE_WP_001026276.1_sp_A9BCC5_CH10_PROM4/c0/context.faa`

and requires SHA-256 `d2a5d9660bafb8f8c449a81ab69bb3ee73e171ff69253a2227de5efd7c2c32ee`. `run_phase_a` calls that check before `run_replicates` (`:875`, `:896`). The driver does not write that path. Each replicate's snapshot is the saved bytes plus the query bytes (`:891–895`). The query is `W_bar` of `WP_001026276.1` in the TE file, radii 16 and 32, inside 200 other TE records, from its own `random.Random(20261121)`. The search runs twice.

`decide_phase_a` (`:517–525`) is the scoring rule:

```python
def decide_phase_a(verdict: dict, relation: dict | None) -> dict:
    if verdict["nondeterminism"]:
        if relation is not None:
            raise Stop("REPLICATE", "nondeterminism was scored against stock")
        return {"continue_b": False, "prediction_holds": None, "compared_to_stock": False}
    if relation is None:
        raise Stop("REPLICATE", "a stable replicate was not scored")
    holds = bool(relation["equal"] and relation["relation"] == "twelve_fields")
    return {"continue_b": True, "prediction_holds": holds, "compared_to_stock": True}
```

A byte difference calls this with `relation=None` (`:915–926`). `continue_b` is false, and `execute` returns before `prepare_letter_windows` (`:1138–1140`). When the replicates agree, `run_phase_a` builds `line_relation` on `verdict["body"]` against `pair["stock_lines"]` and passes that relation in (`:927–928`). `compared_to_stock` is then true. `prediction_holds` is true only for relation `twelve_fields`. `require_predicted_stock` (`:766–772`, called at `:1114`) has already required that stock line to carry evalue `4.32e-15`, bitscore `67.8`, query `WP_001026276.1`, and subject `sp|A9BCC5|CH10_PROM4`.

A hit and a miss both return `continue_b` true, including `present_versus_absent` and `absent_both`. A miss leaves the document `outcome` at `partial` and leaves `p_win2_holds` unset. `COUNTEREXAMPLE.json` and the label `p_win2_counterexample` are written only from `finish_phase_b` (`:974–1004`).

`PROTOCOL.md` says "The two outputs are not scored against stock." Read against `decide_phase_a`, the differing replicates are not scored. The agreed replicate is scored against the stock line. That sentence is not a blocking item.

## Phase (b)

`PHASE_B_RUNS` is `51 * 5 * 2 = 510` (`:44–48`). The pair list is the 11 registered targets followed by the 40 drawn pairs (`:1128`). `iter_phase_b` constructs one `random.Random(20261121)` and, for each pair, walks contexts 0, 1, 2, 3, 4 on that same generator. Inside a context it embeds the reference window, then the query window. `place_phase_a` and `partial_fisher` each construct a separate `random.Random(20261121)`. The self-check requires the phase (b) generator to reproduce a fresh seed's first embedding, and requires a later `partial_fisher` call to return the same 40 ids.

`run_phase_b` calls `windows_matched` before `evaluate`. `appears_once` (`:399–409`) requires the letter window to occur once as a contiguous block on each axis. A failure stops as `embed` with `start_c` false. `finish_phase_b` records `falsifies_p_win2` false (`:959–972`).

`evaluate` writes both context FASTA files, then runs the two searches. On a byte difference it returns with `compared_to_stock` false before `line_relation` (`:1164–1172`). `run_phase_b` then returns `start_c` false, so the next context is not consumed. When both windows matched and the agreed lines are unequal, the stop is `counterexample` and `start_c` is false. `COUNTEREXAMPLE.json` records both FASTA paths, both hashes, and `phase_c_started` false. `execute` returns at `:1202–1204` before `run_phase_c_grid`.

## Phase (c)

`run_phase_c_grid` is called only after `start_c` is true and `len(phase_b)` is `51 * 5` (`:1201–1209`). `CELLS` (`:64–65`) is the product of `{(0, 0), (1, 1), (4, 8), (8, 16), (16, 32)}` with itself: reference radius outer, query radius inner, 25 cells. The grid runs the 11 targets, twice, `25 * 11 * 2 = 550`. `phase_c_windows` (`:391–396`) passes each radius to `w_bar`. The search writes those index tuples (`:1016–1022`). Phase (c) does not call `embed_window`.

## Command, draw, and job

Every `blastp` is `THETA_NR` plus `--dbsize 209017843` (`blast_argv`, `:224–246`). `THETA_NR` is the JSON list in `carc/mp/PROTOCOL.md`, including `--threads 2`, and `load_mp_theta` refuses a drift. `--threads` occurs once. `run_counted_blastp` (`:680–686`) calls `prepare_tmpdir` before `run_proc`. Each replicate uses its own `tmp1` or `tmp2`. `makedb_argv` (`:249–254`) is `--in`, `--db`, `--threads 2`. The argv check rejects `--dbsize` and `-b`. `makedb` does not take a budget count.

The 40 pairs go through `partial_fisher` (`carc/window/driver.py:557–580`): sort the single-line W1 population by `(q, e)`, draw with a fresh `random.Random(20261121).randrange` and `pop`, sort the chosen pairs by `(q, e)` again. `require_full_draw` stops a shortfall before DIAMOND. That is the rule in `carc/window/PROTOCOL.md`. The 11 pairs are the `REGISTERED` tuple in `carc/window/driver.py:98–110`. `load_target_pairs` (`:293–331`) takes each `i` from `carc/shard/cuts.json` `dependency.sides`. `CH10_PROM4` there is 64097. A stated `EXPLAIN.md` integer that differs raises `Disagreement` and selects neither index. The self-check's index map matches those sides.

`window2.sbatch` exits 2 when `realpath` of `HALO_WINDOW2` or of `HALO_CHECKOUT` is `/scratch1/jjt_373/halo-carc/checkout` (`:32–52`). No `#SBATCH` directive contains `--exclusive`. The script's search command is `python3 -I carc/window2/driver.py`. `refuse_fresh` rejects a path containing `workloads-20261120` and a `GCF_*protein.faa` name (`:217–221`). The result document sets `exact_is_not_O1` true, `O1` to `open`, and `speed_claim` false (`:790–798`). It has no speed field. `PREDICTION.md` and `PROTOCOL.md` say the same.

## Blocking

No listed check fails.

`run_phase_b` decides whether phase (c) starts. `execute` calls `run_phase_c_grid` only when that return has `start_c` true.

```python
def run_phase_b(steps, evaluate) -> dict:
    completed = []
    for step in steps:
        if not windows_matched(step):
            return {
                "stop": "embed",
                "step": step,
                "completed": completed,
                "outcome": {"both_matched": False, "searched": False, "nondeterminism": False},
                "start_c": False,
            }
        outcome = evaluate(step)
        if outcome.get("nondeterminism"):
            return {"stop": "nondeterminism", "step": step, "completed": completed, "outcome": outcome, "start_c": False}
        if not outcome.get("both_matched"):
            return {"stop": "embed", "step": step, "completed": completed, "outcome": outcome, "start_c": False}
        if not outcome.get("equal"):
            return {
                "stop": "counterexample",
                "step": step,
                "completed": completed,
                "outcome": outcome,
                "start_c": False,
            }
        completed.append(outcome)
    return {"stop": None, "step": None, "completed": completed, "outcome": None, "start_c": True}
```

window2_blocking_total: 0
