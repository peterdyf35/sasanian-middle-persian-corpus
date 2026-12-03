#!/usr/bin/env bash
# v5 rebuild training: 3 seeds of the winning v3 config (E2: GRU + copy,
# NO OpenAMPD pretraining -- pretraining hurt in v3) on the
# lemma-disjoint dataset kosh-pairs-v5.jsonl (train 716 / dev 96 /
# test 144). Checkpoint selection is on DEV only (best DEV
# string-exact); test numbers during training are reference only.
# Sequential, one torch job at a time (RAM is tight).
# Run with nohup:  nohup ./run_v5.sh > run_v5.nohup.log 2>&1 &
set -u
cd "$(dirname "$0")"
PY=~/workspace/venvs/mp-lm/bin/python
LOG=run_v5.log
DATA=kosh-pairs-v5.jsonl

run() {
  local tag="$1"; local seed="$2"; shift 2
  echo "=== $tag seed $seed START $(date -u +%FT%TZ) ===" | tee -a "$LOG"
  $PY train_seq2seq_v3.py --data "$DATA" --epochs 400 --eval-every 25 \
    --patience 4 --copy --seed "$seed" --tag "$tag" \
    --out "seq2seq_v5_${tag}_checkpoint.pt" \
    --results "seq2seq_v5_${tag}_results.json" \
    >> "$LOG" 2>&1
  local rc=$?
  echo "=== $tag seed $seed EXIT $rc $(date -u +%FT%TZ) ===" | tee -a "$LOG"
  if [ -f "seq2seq_v5_${tag}_results.json" ]; then
    python3 - "$tag" <<'EOF' | tee -a "$LOG"
import json, sys
tag = sys.argv[1]
r = json.load(open(f'seq2seq_v5_{tag}_results.json'))
d, t, tr = r['dev'], r['test'], r['train_string_exact_greedy']
print(f"[{tag}] train string {tr['correct']}/{tr['total']} | "
      f"dev beam sign {d['beam']['sign_exact']['correct']}/{d['beam']['sign_exact']['total']} "
      f"hybrid {d['hybrid']['correct']}/{d['hybrid']['total']} (thr {d['hybrid']['threshold_dev_selected']}) | "
      f"test beam sign {t['beam']['sign_exact']['correct']}/{t['beam']['sign_exact']['total']} "
      f"greedy {t['greedy']['sign_exact']['correct']}/{t['greedy']['sign_exact']['total']} "
      f"hybrid {t['hybrid']['correct']}/{t['hybrid']['total']} oracle {t['hybrid']['oracle']}/{t['hybrid']['total']} "
      f"| best epoch {r['config']['best_epoch']}")
EOF
  fi
}

run e2_copy_s42 42
run e2_copy_s7 7
run e2_copy_s123 123

echo "=== ensemble eval START $(date -u +%FT%TZ) ===" | tee -a "$LOG"
$PY ensemble_eval.py --data "$DATA" \
  seq2seq_v5_e2_copy_s42_checkpoint.pt \
  seq2seq_v5_e2_copy_s7_checkpoint.pt \
  seq2seq_v5_e2_copy_s123_checkpoint.pt \
  --out ensemble_v5_results.json >> "$LOG" 2>&1
echo "=== ensemble eval EXIT $? $(date -u +%FT%TZ) ===" | tee -a "$LOG"
tail -20 "$LOG"
echo "=== ALL DONE $(date -u +%FT%TZ) ===" | tee -a "$LOG"
