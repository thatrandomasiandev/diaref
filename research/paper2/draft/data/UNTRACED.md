# Untraced for this draft

These were requested as key facts and are not in a file under `data/`.
The paper uses `\todo{verify}` or `\todo{fetch}` instead of a number.

| Item | Why |
|---|---|
| Qualify cell count 42/42 | `MODEL.md` records `cutinv-qualify: PASS` for job 14455567 and does not record a cell count. The result body is not in the checkout. |
| Real-release cause split of W (20 / 1375 / 2825 / 2493 / 332 / 8184) | Not in `MODEL.md`, `real_release_REVIEW.md`, or `real_release_PROTOCOL.md`. |
| Letters in W union H(W), and the 4.12 percent share | Not in those files. `SWISSPROT_FALLBACK.md` has L(E1) but not the window letter total. |
| Break-even point |A|/|Q| = 869/1000 on the real release | Ablation `χ_Q = 869` is a different quantity. P3 “queries with candidates: 869” is not in `draft/data/`. Do not substitute. |
| Window-only share 8184/12404 (~66%) | Part of the untraced cause split of W. |
| Executor output equals driver output, byte for byte, on job 14458824 | The driver has a comparison. No result body in the checkout records the outcome. |
| Which of the 1062 planned window runs finished | The plan is in `window2_PROTOCOL.md`. `MODEL.md` records that P_win2 held. `result.json` for 14387477 is not in the checkout. |

`|W|` and `|W union H(W)|` are in `real_release_REVIEW.md` as the clone's pair self-check, not as fields of job 14458824's result body. The paper cites them as that self-check.

Development timings are not extracted.
