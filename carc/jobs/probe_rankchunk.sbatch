#!/bin/bash
# Production-binary probe of ranking_chunk_size (extend.cpp:116-129): returned values under θ and θ+--no-ranking.
# Usage: sbatch carc/jobs/probe_rankchunk.sbatch <build_job_id>
#SBATCH --job-name=halo_probe_rank
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --constraint=epyc-7513
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/probe-rank-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/probe-rank-%j.err
set -eo pipefail
source /scratch1/jjt_373/halo-carc/checkout/carc/env.sh
halo_modules
BIN="$HALO_ROOT/build/diamond-$1/diamond/build/diamond"
OUT="$HALO_ROOT/experiments/probe-rank-$SLURM_JOB_ID"; mkdir -p "$OUT"; cd "$OUT"
python3 -I - <<'PY'
import sys; sys.path.insert(0, "/scratch1/jjt_373/halo-carc/checkout/engineering")
import fast_update as F
from pathlib import Path
E = F.read_fasta_fast(Path("/scratch1/jjt_373/halo-carc/inputs/uniprot_sprot_2026_03.fasta.gz"))
F.write_fasta(E[:20000], Path("E.faa"))
F.write_fasta(E[20000:20020], Path("Q.faa"))
PY
THETA=(--min-score 40 -k 0 --motif-masking 0 -b 2.0 --comp-based-stats 1 --threads 2 --outfmt 6 qseqid sseqid pident length mismatch gapopen qstart qend sstart send evalue bitscore)
"$BIN" makedb --in E.faa --db E > /dev/null 2>&1
{ echo "== binary $(sha256sum "$BIN" | cut -d' ' -f1)"; echo "== symbol"; nm -C "$BIN" | grep -E "ranking_chunk_size" || echo "no symbol"; } > PROBE.txt
for cfg in theta nr; do
  extra=""; [ "$cfg" = nr ] && extra="--no-ranking"
  cat > gdb_$cfg.cmd <<G
set pagination off
set confirm off
set breakpoint pending on
break Extension::ranking_chunk_size
commands 1
silent
printf "ARGS target_count=%ld ref_letters=%ld max_target_seqs=%ld\n", \$rdi, \$rsi, \$rdx
tbreak *(*(long*)\$rsp)
continue
end
run blastp --db E --query Q.faa --out o_$cfg.m8 --tmpdir . ${THETA[*]} $extra
printf "RET %ld\n", \$rax
G
  gdb -q -batch -x gdb_$cfg.cmd "$BIN" > gdb_$cfg.out 2>&1 || true
  { echo "== $cfg: first call arguments and returned value (rax at the return address)"
    { grep -E "^(ARGS|RET)" gdb_$cfg.out || true; } | head -4; } >> PROBE.txt
done
{ echo "== disassembly of Extension::ranking_chunk_size (production)"
  gdb -q -batch -ex "disassemble 'Extension::ranking_chunk_size(long, long, long)'" "$BIN" 2>&1 | head -80 || true; } >> PROBE.txt
echo PROBE_DONE >> PROBE.txt
cat PROBE.txt
