#!/usr/bin/env bash
# v3 experiment sequence (sequential, one torch job at a time -- RAM is tight).
# Run from ml-spelling/ with nohup. Logs to run_v3.log.
#   E1 baseline (no copy, no pretrain)
#   E2 + copy
#   E3 + pretrain (60 ep)
#   E4 + copy + pretrain
set -u
cd "$(dirname "$0")"
PY=~/workspace/venvs/mp-lm/bin/python
LOG=run_v3.log

run() {
  local tag="$1"; shift
  echo "=== $tag START $(date -u +%FT%TZ) ===" | tee -a "$LOG"
  $PY train_seq2seq_v3.py --epochs 400 --eval-every 25 --patience 4 \
    --seed 42 --tag "$tag" \
    --out "seq2seq_v3_${tag}_checkpoint.pt" \
    --results "seq2seq_v3_${tag}_results.json" "$@" \
    >> "$LOG" 2>&1
  local rc=$?
  echo "=== $tag EXIT $rc $(date -u +%FT%TZ) ===" | tee -a "$LOG"
  if [ -f "seq2seq_v3_${tag}_results.json" ]; then
    python3 - "$tag" <<'EOF' | tee -a "$LOG"
import json, sys
tag = sys.argv[1]
r = json.load(open(f'seq2seq_v3_{tag}_results.json'))
d, t = r['dev'], r['test']
print(f"[{tag}] dev beam sign {d['beam']['sign_exact']['correct']}/75 "
      f"hybrid {d['hybrid']['correct']}/75 (thr {d['hybrid']['threshold_dev_selected']}) | "
      f"test beam sign {t['beam']['sign_exact']['correct']}/90 "
      f"greedy {t['greedy']['sign_exact']['correct']}/90 "
      f"hybrid {t['hybrid']['correct']}/90 oracle {t['hybrid']['oracle']}/90 "
      f"| best epoch {r['config']['best_epoch']}")
EOF
  fi
}

run e1_baseline
run e2_copy --copy
run e3_pretrain --pretrain-data openampd-pretrain.jsonl --pretrain-epochs 60
run e4_copy_pretrain --copy --pretrain-data openampd-pretrain.jsonl --pretrain-epochs 60

echo "=== ALL DONE $(date -u +%FT%TZ) ===" | tee -a "$LOG"
