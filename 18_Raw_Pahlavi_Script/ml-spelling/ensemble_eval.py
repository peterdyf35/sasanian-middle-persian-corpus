#!/usr/bin/env python3
"""Ensemble evaluation for seq2seq v3 checkpoints.

Majority vote over the beam predictions of N checkpoints (same data
splits, different seeds/configs). Tie-break: the prediction with the
highest summed per-token beam log-probability. Then a hybrid on top:
lexicon (converter + huzwāresh) first, then the voted model
prediction, then a confidence-gated heuristic fallback whose
threshold is tuned on DEV only.

Usage:
  ~/workspace/venvs/mp-lm/bin/python ensemble_eval.py \
      seq2seq_v3_e4_s42.pt seq2seq_v3_e4_s7.pt seq2seq_v3_e4_s123.pt \
      --out ensemble_e4_results.json
"""
import argparse, json, sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from train_seq2seq_v3 import (Encoder, Decoder, load_rows, encode,
                              beam_decode, beam_decode_lp, signs_batched,
                              load_lexicon)


def load_model(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    enc = Encoder(len(ck['in_stoi']), ck['config']['embedding'],
                  ck['config']['hidden'], ck['config']['dropout'])
    dec = Decoder(len(ck['out_stoi']), ck['config']['embedding'],
                  ck['config']['hidden'], ck['config']['dropout'],
                  copy=ck['config']['copy'])
    enc.load_state_dict(ck['enc'])
    dec.load_state_dict(ck['dec'])
    enc.eval(); dec.eval()
    return ck, enc, dec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('checkpoints', nargs='+')
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('--data', default=None,
                    help='dataset jsonl (default: kosh-pairs-v3.jsonl)')
    ap.add_argument('--out', default=str(HERE / 'ensemble_results.json'))
    args = ap.parse_args()
    device = torch.device('cpu')
    torch.set_num_threads(4)

    models = [load_model(p, device) for p in args.checkpoints]
    print(f'loaded {len(models)} checkpoints', flush=True)
    _, dev, test = load_rows(args.data) if args.data else load_rows()
    lexicon = load_lexicon()

    def ensemble_predict(pairs):
        """Return list of (voted_pred, voted_lp, per-model preds)."""
        out = []
        for p in pairs:
            votes = {}
            for ck, enc, dec in models:
                pred, lp = beam_decode_lp(
                    enc, dec, encode(p['trc'], ck['in_stoi']),
                    ck['in_stoi'], ck['in_itos'], ck['out_itos'],
                    ck['out_stoi'], device, width=args.beam)
                votes.setdefault(pred, {'count': 0, 'lp_sum': 0.0,
                                        'lp_max': -99.0})
                votes[pred]['count'] += 1
                votes[pred]['lp_sum'] += lp
                votes[pred]['lp_max'] = max(votes[pred]['lp_max'], lp)
            best = max(votes.items(),
                       key=lambda kv: (kv[1]['count'], kv[1]['lp_sum']))
            # voted logprob: mean lp of the winning prediction
            out.append((best[0],
                        best[1]['lp_sum'] / max(1, best[1]['count']),
                        {k: v['count'] for k, v in votes.items()}))
        return out

    def score(pairs, preds):
        gold_s = signs_batched([p['m'] for p in pairs], 'translit')
        pred_s = signs_batched([pr for pr, _, _ in preds], 'translit')
        n_str = sum(1 for (pr, _, _), p in zip(preds, pairs)
                    if pr == p['m'])
        n_sign = sum(1 for ps, gs in zip(pred_s, gold_s)
                     if ps is not None and ps == gs)
        return n_str, n_sign, gold_s, pred_s

    def hybrid(pairs, preds, gold_s):
        heur_s = signs_batched([p['trc'] for p in pairs], 'auto')
        lex_idx = [i for i, p in enumerate(pairs) if p['trc'] in lexicon]
        lex_ok = {}
        if lex_idx:
            sp = signs_batched([lexicon[pairs[i]['trc']] for i in lex_idx],
                               'translit')
            for i, ps in zip(lex_idx, sp):
                lex_ok[i] = (ps is not None and ps == gold_s[i])
        pred_s = signs_batched([pr for pr, _, _ in preds], 'translit')
        rows = []
        for i, p in enumerate(pairs):
            beam_ok = pred_s[i] is not None and pred_s[i] == gold_s[i]
            rows.append({'trc': p['trc'], 'gold': p['m'],
                         'pred': preds[i][0], 'beam_ok': beam_ok,
                         'beam_lp': preds[i][1],
                         'heur_ok': heur_s[i] is not None and
                         heur_s[i] == gold_s[i],
                         'in_lexicon': p['trc'] in lexicon,
                         'lex_ok': lex_ok.get(i, False)})
        return rows

    def hybrid_n(rows, threshold):
        return sum(1 for r in rows
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] if r['beam_lp'] >= threshold
                             else r['heur_ok'])))

    def oracle_n(rows):
        return sum(1 for r in rows
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] or r['heur_ok'])))

    dev_preds = ensemble_predict(dev)
    test_preds = ensemble_predict(test)
    d_str, d_sign, d_gold_s, _ = score(dev, dev_preds)
    t_str, t_sign, t_gold_s, _ = score(test, test_preds)
    dev_rows = hybrid(dev, dev_preds, d_gold_s)
    test_rows = hybrid(test, test_preds, t_gold_s)
    thresholds = [-99.0, -3.0, -2.0, -1.5, -1.0, -0.7, -0.5, -0.3]
    dev_scores = {th: hybrid_n(dev_rows, th) for th in thresholds}
    best_thr = max(thresholds, key=lambda th: (dev_scores[th], th))
    results = {
        'checkpoints': args.checkpoints,
        'data': args.data or 'kosh-pairs-v3.jsonl (default)',
        'beam_width': args.beam,
        'dev': {'string_exact': {'correct': d_str, 'total': len(dev)},
                'sign_exact': {'correct': d_sign, 'total': len(dev)},
                'hybrid': {'threshold_dev_selected': best_thr,
                           'scores_by_threshold': dev_scores,
                           'correct': dev_scores[best_thr],
                           'total': len(dev),
                           'oracle': oracle_n(dev_rows)}},
        'test': {'string_exact': {'correct': t_str, 'total': len(test)},
                 'sign_exact': {'correct': t_sign, 'total': len(test)},
                 'hybrid': {'threshold': best_thr,
                            'correct': hybrid_n(test_rows, best_thr),
                            'total': len(test),
                            'oracle': oracle_n(test_rows)}},
        'test_rows': test_rows,
        'dev_rows': dev_rows,
    }
    json.dump(results, open(args.out, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps({k: results[k] for k in ('dev', 'test')},
                     ensure_ascii=False, indent=1))
    print('saved', args.out)


if __name__ == '__main__':
    main()
