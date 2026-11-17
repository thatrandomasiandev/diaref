# shellcheck shell=bash
# CARC configuration for Halo experiments. Sourced by every job script; no computation here.
# Values come from ~/.ssh/config (host "discovery") and the existing project convention
# (/project2/biyik_1165/jjt_373/csci270-star/carc/env.sh: account biyik_1165, partition main).
export HALO_ROOT="${HALO_ROOT:-/scratch1/jjt_373/halo-carc}"   # /project2 quota is ~full (14.94/15 TiB)
export HALO_CHECKOUT="$HALO_ROOT/checkout"
export HALO_INPUTS="$HALO_ROOT/inputs"
export HALO_XFER="$HALO_ROOT/transfer_20261116/files"
export HALO_DIAMOND_SRC="$HALO_ROOT/diamond-src"
export HALO_ACCOUNT="biyik_1165"
export HALO_PARTITION="main"
export HALO_CONSTRAINT="epyc-7513"          # one CPU model for every build and run
export DIAMOND_COMMIT="6dc57174369ba131d35a21db9735a48ac01e6610"   # v2.2.5
export DIAMOND_TREE="0315bcd4b43ec180d45f8a6ed680558d55607420"

halo_modules() {
  if [[ -f /etc/profile.d/modules.sh ]]; then source /etc/profile.d/modules.sh; fi
  module purge >/dev/null 2>&1 || true
  module load gcc/13.3.0 cmake/3.29.4 python/3.11.9 sqlite/3.43.2   # sqlite3.h: src/data/blastdb
}

# Record the node and the scheduler allocation for a job (append-only).
halo_node_facts() {
  echo "host=$(hostname) job=${SLURM_JOB_ID:-none} cpus_per_task=${SLURM_CPUS_PER_TASK:-?} mem_per_node=${SLURM_MEM_PER_NODE:-?} constraint=${SLURM_JOB_CONSTRAINTS:-?}"
  lscpu | grep -E "^(Model name|Architecture|CPU\(s\)|Thread|Core|Socket|NUMA node\(s\)|L3)"
  grep -m1 '^flags' /proc/cpuinfo | tr ' ' '\n' | grep -E '^(sse4_1|sse4_2|ssse3|popcnt|avx|avx2|fma|avx512f|avx512bw|bmi2)$' | sort | tr '\n' ' '; echo
}
