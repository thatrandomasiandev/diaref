# S2 runtime

This commit is the runtime. The measurement jobs clone it. They are not submitted by this record.

| Item | Value |
|---|---|
| Drivers | `35ddd6d62a8d002ea34ff79d9b9466ba70b6a90e` |
| Registration | `553934f38d487195f4d27db6402d884094867f07` |
| Branch parent | `6cb8996cf5991e5a6f5f4ebe3f6d476351960f3d` |
| R1 blocking count | 0 |
| Cut job | `14373791`, COMPLETED, exit 0, elapsed `00:00:14`, host `b04-18.hpc.usc.edu` |
| Cut clone | `/scratch1/jjt_373/halo-carc/exploratory/clone-s2-35ddd6d` |
| `n` | 575748 |
| `L` | 209017843 |
| Targeted `sum_h` | k=2: 6; k=4: 16; k=8: 37 |
| Shared checkout | `054358295926d25abcc8b1da680a65a32298d805` |

`carc/shard/cuts.json` is the cut-job body. Its SHA-256 is `65593b4b33cca063b8ccfb6b8befd4ad73932c70756f05de71370acdfee69848`. The registered driver hashes are the `sha256` object in `REGISTERED.json` at the registration commit. This file is not one of those hashes.

The workloads are development data. EXACT on them is not O1. O1, O8, and the global-dependency part of O6 stay open. This record is not a speed claim.
