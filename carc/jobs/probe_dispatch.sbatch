#!/bin/bash
# Runtime dispatch probe of the UNMODIFIED production binary (no instrumentation build).
# Usage: sbatch carc/jobs/probe_dispatch.sbatch <build_job_id>
#   1. symbols: which run_stage1 variants (fingerprint loads, stage1_2.cpp:54-62) exist in the executable;
#   2. DIAMOND's own --log line "CPU features detected" (config.cpp:866) on this node;
#   3. gdb breakpoints on Search::ARCH_{GENERIC,SSE4_1,AVX2}::run_stage1: hit counts during a θ search;
#   4. disassembly of the executed variant: AVX2 (ymm) loads/ands, i.e. FingerPrint::load AVX2 branch
#      (finger_print.h:69-78) rather than the SSE branch (:110-118).
#SBATCH --job-name=halo_probe
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/probe-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/probe-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
BIN="$HALO_ROOT/build/diamond-$1/diamond/build/diamond"
OUT="$HALO_ROOT/experiments/probe-$SLURM_JOB_ID"; mkdir -p "$OUT"; cd "$OUT"
{
echo "== probe job $SLURM_JOB_ID $(date -Is)"; halo_node_facts
echo "== binary"; sha256sum "$BIN"; file "$BIN"
echo "== symbols (run_stage1 variants)"; nm -C "$BIN" | grep -E " [Tt] Search::ARCH_[A-Z0-9_]+::(run_stage1|search_shape)" || true
} > PROBE.txt
python3 -I - <<'EOF'
import sys; sys.path.insert(0, "/scratch1/jjt_373/halo-carc/checkout/engineering")
import fast_update as F
from pathlib import Path
E = F.read_fasta_fast(Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz"))[:3000]
Q = F.read_fasta_fast(Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa"))[:50]
F.write_fasta(E, Path("E.faa")); F.write_fasta(Q, Path("Q.faa"))
EOF
THETA=(--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2 --outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore)
"$BIN" makedb --in E.faa --db E > makedb.log 2>&1
"$BIN" blastp --db E --query Q.faa --out o.m8 --tmpdir . "${THETA[@]}" --log > log_run.err 2>&1
{ echo "== diamond --log (cwd diamond.log present: $(test -f diamond.log && echo yes || echo no))"
  { grep -h "CPU features detected" log_run.err diamond.log 2>/dev/null || true; } | head -2
  echo "== complete arguments"; echo "$BIN blastp --db E --query Q.faa --out o.m8 --tmpdir . ${THETA[*]}"; } >> PROBE.txt
cat > gdb.cmd <<EOF
set pagination off
set breakpoint pending on
set confirm off
break Search::ARCH_GENERIC::run_stage1
break Search::ARCH_SSE4_1::run_stage1
break Search::ARCH_AVX2::run_stage1
break Search::ARCH_GENERIC::search_shape
break Search::ARCH_SSE4_1::search_shape
break Search::ARCH_AVX2::search_shape
commands 1-6
silent
continue
end
run blastp --db E --query Q.faa --out o_gdb.m8 --tmpdir . ${THETA[*]}
info breakpoints
EOF
gdb -q -batch -x gdb.cmd "$BIN" > gdb.out 2>&1 || true
{ echo "== gdb breakpoint hit counts"; { grep -E "^[0-9]+ +breakpoint|already hit|run_stage1|search_shape" gdb.out || true; } | head -40
  echo "== output with and without gdb identical: $(cmp -s o.m8 o_gdb.m8 && echo yes || echo no)"; } >> PROBE.txt
{ echo "== disassembly summary per variant (vector registers used; and-with-0x1f constants)"
  nm -S -C "$BIN" | grep -E " [Tt] Search::ARCH_[A-Z0-9_]+::(run_stage1|search_shape)" | while read -r addr size t name; do
    start=$((16#$addr)); stop=$((start + 16#$size))
    d=$(objdump -d --no-show-raw-insn --start-address=$start --stop-address=$stop "$BIN")
    echo "$name size=$((16#$size)) ymm=$(grep -c ymm <<<"$d") xmm=$(grep -c xmm <<<"$d") vpand=$(grep -c vpand <<<"$d") pand=$(grep -cE '\spand\s' <<<"$d")"
  done; } >> PROBE.txt
{ echo "== callees of the executed variant: AVX2-namespace functions on the stage-1 path (load_fps/FingerPrint)"
  nm -S -C "$BIN" | grep -E " [Tt] Search::ARCH_AVX2::" | grep -Ei "stage1|tile|hamming|load_fps|FingerPrint|search_tile|all_vs_all" | head -20
  echo "-- per function: ymm vpand count, and 0x1f masks (vpbroadcastb/vmovdqa of 31) as evidence of AVX2 letter_mask"
  nm -S -C "$BIN" | grep -E " [Tt] Search::ARCH_(AVX2|SSE4_1)::" | grep -Ei "stage1|tile|load_fps|FingerPrint" | while read -r addr size t name; do
    start=$((16#$addr)); stop=$((start + 16#$size))
    d=$(objdump -d --no-show-raw-insn -C --start-address=$start --stop-address=$stop "$BIN")
    echo "${name:0:150} size=$((16#$size)) ymm_vpand=$(grep -cE 'vpand +.*ymm' <<<"$d") xmm_pand=$(grep -cE '(v)?pand +.*xmm' <<<"$d") vmovdqu_ymm=$(grep -cE 'vmovdqu +.*ymm' <<<"$d")"
  done; } >> PROBE.txt
echo "PROBE_DONE" >> PROBE.txt
cat PROBE.txt
