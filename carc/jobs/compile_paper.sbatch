#!/bin/bash
# Compile the manuscript on a compute node into a fresh directory; summarize errors and warnings.
#SBATCH --job-name=halo_paper
#SBATCH --account=biyik_1165
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:15:00
#SBATCH --output=/scratch1/jjt_373/halo-carc/logs/paper-%j.out
#SBATCH --error=/scratch1/jjt_373/halo-carc/logs/paper-%j.err
set -eo pipefail
source /etc/profile.d/modules.sh; module purge >/dev/null 2>&1 || true; module load texlive/2026
OUT=/scratch1/jjt_373/halo-carc/experiments/paper-$SLURM_JOB_ID; mkdir -p "$OUT"
cd /scratch1/jjt_373/halo-carc/checkout/paper
echo "commit $(git rev-parse HEAD)"; pdflatex --version | head -1
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$OUT" main.tex > "$OUT/latexmk.out" 2>&1 || echo "LATEXMK_EXIT=$?"
L="$OUT/main.log"
echo "errors: $(grep -c '^!' "$L" || true)"
echo "undefined refs/cites: $(grep -cE 'undefined|Citation .* undefined' "$L" || true)"
grep -E "^(Overfull|Underfull)|LaTeX Warning|Package .* Warning|Class .* Warning" "$L" | sort | uniq -c || true
grep "Output written" "$L" || true
