#!/usr/bin/env bash
# Ensemble: train 2 more seeds of the winning v3 config, then majority-vote.
# Usage: ./run_v3_ensemble.sh <extra flags for train_seq2seq_v3.py...>
#   e.g. ./run_v3_ensemble.sh --copy --pretrain-data openampd-pretrain.jsonl --pretrain-epochs 60
# Seeds 7 and 123 join the seed-42 checkpoint from run_v3_experiments.sh.
# The ensemble script itself takes the three checkpoints as arguments.
set -u
cd "$(dirname "$0")"
PY=~/workspace/venvs/mp-lm/bin/python
LOG=run_v3_ensemble.log

if [ $# -eq 0 ]; then
  echo "usage: $0 <train flags...>" >&2
  exit 1
fi

for seed in 7 123; do
  echo "=== ensemble seed $seed START $(date -u +%FT%TZ) ===" | tee -a "$LOG"
  $PY train_seq2seq_v3.py --epochs 400 --eval-every 25 --patience 4 \
    --seed "$seed" --tag "ens_s${seed}" \
    --out "seq2seq_v3_ens_s${seed}_checkpoint.pt" \
    --results "seq2seq_v3_ens_s${seed}_results.json" "$@" \
    >> "$LOG" 2>&1
  echo "=== ensemble seed $seed EXIT $? $(date -u +%FT%TZ) ===" | tee -a "$LOG"
done

echo "=== ensemble eval START $(date -u +%FT%TZ) ===" | tee -a "$LOG"
# The seed-42 checkpoint name depends on which config won; the caller
# passes it as the first checkpoint via ENSEMBLE_BASE (default: e4).
BASE="${ENSEMBLE_BASE:-seq2seq_v3_e4_copy_pretrain_checkpoint.pt}"
$PY ensemble_eval.py "$BASE" seq2seq_v3_ens_s7_checkpoint.pt \
  seq2seq_v3_ens_s123_checkpoint.pt \
  --out ensemble_v3_results.json >> "$LOG" 2>&1
echo "=== ensemble eval EXIT $? $(date -u +%FT%TZ) ===" | tee -a "$LOG"
tail -30 "$LOG"
