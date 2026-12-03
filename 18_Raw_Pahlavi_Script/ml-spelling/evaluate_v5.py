#!/usr/bin/env python3
"""Full evaluation for the v5 lemma-disjoint rebuild.

Computes, for the final ensemble (3 seeds, beam vote) and the single
seed-42 model (greedy + beam), on train / dev / test / historical-90:
  - Exact Match (string-exact on the Latin spelling)
  - Sign-level Accuracy (sign-exact via the converter, translit mode)
  - CER, character-level (Levenshtein over Latin chars / len(gold))
  - CER, sign-level (Levenshtein over converter sign tokens /
    len(gold signs))
  - WER: each sample is ONE word, so WER = 1 - Exact Match by
    definition; reported as such, not as an independent signal.
  - Overfitting: train vs test gaps (same model, same metrics).
  - Generalisation by unseen lemma: test breakdowns by
    lemma_group_size (singleton vs multi-form lemma), by trc length,
    and flagged (in_documented_lexicon / doc_lexicon_leakage) vs
    unflagged. ALL test lemmas are unseen by construction.
Baselines on the SAME new test (fair comparison): heuristic
(converter auto mode), converter+huzwaresh lexicon lookup,
documented-lexicon lookup (leakage analysis), and the v3-style
hybrid (lexicon -> ensemble beam -> heuristic, threshold tuned on
DEV only).
Historical-90 re-score is labelled NON-INDEPENDENT: 59/90 of those
words are in the new train set (see dataset-v5.json notes).

Usage:
  ~/workspace/venvs/mp-lm/bin/python evaluate_v5.py \
      [--checkpoints CK1 CK2 CK3] [--beam 5] [--out FILE]
Checkpoints default to the three v5 e2_copy seeds. Train-set
ensemble predictions use a greedy vote (beam on 716 train words x 3
models is slow and adds nothing: the train/test gap is measured on
the single model with beam, identically to v3).
"""
import argparse, json, sys
from collections import Counter, defaultdict
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from train_seq2seq_v3 import (Encoder, Decoder, encode, greedy_decode,
                              beam_decode, beam_decode_lp, signs_batched,
                              load_lexicon)

DATA = HERE / 'kosh-pairs-v5.jsonl'
HIST = HERE / 'kosh-pairs-v1-test-historical.jsonl'
DOC_LEX = json.load(open(HERE / 'doc-lexicon-trcs.json',
                         encoding='utf-8'))


def load_rows():
    rows = [json.loads(l) for l in open(DATA, encoding='utf-8')]
    hist = [json.loads(l) for l in open(HIST, encoding='utf-8')]
    return ([r for r in rows if r['split'] == 'train'],
            [r for r in rows if r['split'] == 'dev'],
            [r for r in rows if r['split'] == 'test'], hist)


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


def lev(a, b):
    """Levenshtein distance over two sequences (str or list)."""
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def signs_list(s):
    return [] if s is None else s.split('+')


def metrics(pairs, preds, gold_signs=None, pred_signs=None):
    """preds: list of Latin strings ('' allowed). Returns dict."""
    gold_m = [p['m'] for p in pairs]
    if gold_signs is None:
        gold_signs = signs_batched(gold_m, 'translit')
    if pred_signs is None:
        pred_signs = signs_batched(preds, 'translit')
    n = len(pairs)
    n_str = sum(1 for pr, g in zip(preds, gold_m) if pr == g)
    n_sign = sum(1 for ps, gs in zip(pred_signs, gold_signs)
                 if ps is not None and ps == gs)
    cer_num = sum(lev(pr, g) for pr, g in zip(preds, gold_m))
    cer_den = sum(len(g) for g in gold_m)
    cer_sign_num, cer_sign_den = 0, 0
    for ps, gs in zip(pred_signs, gold_signs):
        if ps is None or gs is None:
            continue
        cer_sign_num += lev(signs_list(ps), signs_list(gs))
        cer_sign_den += len(signs_list(gs))
    return {
        'n': n,
        'exact_match': {'correct': n_str,
                        'accuracy': round(n_str / n, 4) if n else None},
        'sign_accuracy': {'correct': n_sign,
                          'accuracy': round(n_sign / n, 4) if n else None},
        'cer_char': {'edits': cer_num, 'chars': cer_den,
                     'rate': round(cer_num / cer_den, 4) if cer_den else None},
        'cer_sign': {'edits': cer_sign_num, 'signs': cer_sign_den,
                     'rate': round(cer_sign_num / cer_sign_den, 4)
                     if cer_sign_den else None},
        # one word per sample: WER is 1 - exact match, by definition
        'wer_word': {'errors': n - n_str,
                     'rate': round((n - n_str) / n, 4) if n else None},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--checkpoints', nargs='+',
                    default=[str(HERE / f'seq2seq_v5_e2_copy_s{s}_checkpoint.pt')
                             for s in (42, 7, 123)])
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('--out', default=str(HERE / 'evaluate_v5_results.json'))
    args = ap.parse_args()
    device = torch.device('cpu')
    torch.set_num_threads(4)

    train, dev, test, hist = load_rows()
    models = [load_model(p, device) for p in args.checkpoints]
    print(f'loaded {len(models)} checkpoints', flush=True)
    lexicon = load_lexicon()
    doc_trcs = set(DOC_LEX['transliterations'])
    # NOTE on the documented lexicon: its full file lives on the
    # matres-lexicon-exp branch, not this one, so no lookup baseline
    # is scored against it here -- only COVERAGE is reported (how
    # many test words it contains). A lookup there would return the
    # KOSH M spelling by construction, i.e. the gold itself, so
    # scoring it would be circular; coverage + the flag are the
    # honest statement.
    print(f'train={len(train)} dev={len(dev)} test={len(test)} '
          f'hist={len(hist)}', flush=True)

    def single_preds(pairs, mode):
        ck, enc, dec = models[0]  # seed 42
        out = []
        for p in pairs:
            ids = encode(p['trc'], ck['in_stoi'])
            if mode == 'greedy':
                out.append(greedy_decode(enc, dec, ids, ck['in_stoi'],
                                         ck['in_itos'], ck['out_itos'],
                                         ck['out_stoi'], device))
            else:
                out.append(beam_decode(enc, dec, ids, ck['in_stoi'],
                                       ck['in_itos'], ck['out_itos'],
                                       ck['out_stoi'], device,
                                       width=args.beam))
        return out

    def ensemble_preds(pairs, mode='beam'):
        """Majority vote; tie-break by summed per-token beam logprob
        (beam mode) or by seed-42's prediction (greedy mode)."""
        out, lps = [], []
        s42_greedy = None
        if mode == 'greedy':
            s42_greedy = single_preds(pairs, 'greedy')
        for pi, p in enumerate(pairs):
            votes = {}
            for mi, (ck, enc, dec) in enumerate(models):
                ids = encode(p['trc'], ck['in_stoi'])
                if mode == 'beam':
                    pred, lp = beam_decode_lp(
                        enc, dec, ids, ck['in_stoi'], ck['in_itos'],
                        ck['out_itos'], ck['out_stoi'], device,
                        width=args.beam)
                else:
                    pred = greedy_decode(enc, dec, ids, ck['in_stoi'],
                                         ck['in_itos'], ck['out_itos'],
                                         ck['out_stoi'], device)
                    lp = 0.0
                votes.setdefault(pred, {'count': 0, 'lp_sum': 0.0})
                votes[pred]['count'] += 1
                votes[pred]['lp_sum'] += lp
            if mode == 'beam':
                best = max(votes.items(),
                           key=lambda kv: (kv[1]['count'], kv[1]['lp_sum']))
                out.append(best[0])
                lps.append(best[1]['lp_sum'] / max(1, best[1]['count']))
            else:
                # greedy vote: most votes; tie -> seed-42's prediction
                s42 = s42_greedy[pi]
                best = max(votes.items(),
                           key=lambda kv: (kv[1]['count'],
                                           1 if kv[0] == s42 else 0))
                out.append(best[0])
                lps.append(0.0)
        return out, lps

    def baseline_preds(pairs):
        """heuristic signs + lexicon strings, per pair."""
        heur_signs = signs_batched([p['trc'] for p in pairs], 'auto')
        gold_signs = signs_batched([p['m'] for p in pairs], 'translit')
        lex_preds = [lexicon.get(p['trc']) for p in pairs]
        return heur_signs, gold_signs, lex_preds

    results = {'checkpoints': args.checkpoints, 'beam_width': args.beam,
               'splits': {}}
    # ---- per-split model + baseline metrics -------------------------
    for name, pairs in (('train', train), ('dev', dev), ('test', test),
                        ('historical_90', hist)):
        print(f'== {name} ({len(pairs)}) ==', flush=True)
        entry = {}
        gold_signs = signs_batched([p['m'] for p in pairs], 'translit')
        heur_signs, _, lex_preds = baseline_preds(pairs)
        # heuristic: sign accuracy + sign CER only (no Latin output)
        n_sign = sum(1 for hs, gs in zip(heur_signs, gold_signs)
                     if hs is not None and hs == gs)
        cer_s_num = sum(lev(signs_list(hs), signs_list(gs))
                        for hs, gs in zip(heur_signs, gold_signs)
                        if hs is not None and gs is not None)
        cer_s_den = sum(len(signs_list(gs)) for gs in gold_signs
                        if gs is not None)
        entry['heuristic'] = {
            'n': len(pairs),
            'sign_accuracy': {'correct': n_sign,
                              'accuracy': round(n_sign / len(pairs), 4)},
            'cer_sign': {'edits': cer_s_num, 'signs': cer_s_den,
                         'rate': round(cer_s_num / cer_s_den, 4)
                         if cer_s_den else None},
            'note': 'converter auto mode; no Latin output, so no '
                    'exact-match / CER-char / WER'}
        # lexicon lookup (converter + huzwaresh)
        lex_hit = [i for i, lp in enumerate(lex_preds) if lp is not None]
        lex_ok_str = sum(1 for i in lex_hit
                         if lex_preds[i] == pairs[i]['m'])
        lex_pred_signs = signs_batched(
            [lex_preds[i] for i in lex_hit], 'translit') if lex_hit else []
        lex_ok_sign = sum(
            1 for k, i in enumerate(lex_hit)
            if lex_pred_signs[k] is not None
            and lex_pred_signs[k] == gold_signs[i])
        entry['lexicon_lookup'] = {
            'coverage': {'in_lexicon': len(lex_hit), 'total': len(pairs)},
            'exact_match_on_covered': {'correct': lex_ok_str,
                                       'total': len(lex_hit)},
            'sign_accuracy_on_covered': {'correct': lex_ok_sign,
                                         'total': len(lex_hit)},
            'exact_match_overall': {'correct': lex_ok_str,
                                    'accuracy': round(
                                        lex_ok_str / len(pairs), 4)},
            'sign_accuracy_overall': {'correct': lex_ok_sign,
                                      'accuracy': round(
                                          lex_ok_sign / len(pairs), 4)}}
        # documented-lexicon coverage (leakage analysis)
        in_doc = [i for i, p in enumerate(pairs)
                  if p['trc'] in doc_trcs]
        leak = [i for i, p in enumerate(pairs)
                if p.get('doc_lexicon_leakage')]
        entry['documented_lexicon_coverage'] = {
            'in_documented_lexicon': len(in_doc),
            'of_which_old_test_leakage_19': len(leak),
            'note': 'a lookup in the documented lexicon returns the '
                    'KOSH M spelling by construction (its entries ARE '
                    'KOSH M spellings); coverage, not a baseline score'}
        # single model (seed 42)
        for mode in ('greedy', 'beam'):
            preds = single_preds(pairs, mode)
            entry[f'single_s42_{mode}'] = metrics(
                pairs, preds, gold_signs=gold_signs)
            print(f'  single {mode}: EM '
                  f"{entry[f'single_s42_{mode}']['exact_match']['correct']}/"
                  f"{len(pairs)} sign "
                  f"{entry[f'single_s42_{mode}']['sign_accuracy']['correct']}/"
                  f"{len(pairs)} CER-char "
                  f"{entry[f'single_s42_{mode}']['cer_char']['rate']}",
                  flush=True)
        # ensemble
        emode = 'greedy' if name == 'train' else 'beam'
        preds, lps = ensemble_preds(pairs, emode)
        entry[f'ensemble_{emode}'] = metrics(pairs, preds,
                                             gold_signs=gold_signs)
        entry[f'ensemble_{emode}']['per_word'] = [
            {'trc': p['trc'], 'gold': p['m'], 'pred': pr,
             'lemma': p.get('lemma'), 'lemma_group_size':
             p.get('lemma_group_size'),
             'in_documented_lexicon': p.get('in_documented_lexicon'),
             'doc_lexicon_leakage': p.get('doc_lexicon_leakage')}
            for p, pr in zip(pairs, preds)]
        entry[f'ensemble_{emode}']['beam_lp'] = lps
        print(f"  ensemble {emode}: EM "
              f"{entry[f'ensemble_{emode}']['exact_match']['correct']}/"
              f"{len(pairs)} sign "
              f"{entry[f'ensemble_{emode}']['sign_accuracy']['correct']}/"
              f"{len(pairs)} CER-char "
              f"{entry[f'ensemble_{emode}']['cer_char']['rate']}",
              flush=True)
        results['splits'][name] = entry

    # ---- hybrid (dev-tuned threshold, v3 recipe) --------------------
    def hybrid_rows(pairs, ens_preds, ens_lps):
        gold_s = signs_batched([p['m'] for p in pairs], 'translit')
        heur_s = signs_batched([p['trc'] for p in pairs], 'auto')
        pred_s = signs_batched(ens_preds, 'translit')
        lex_idx = [i for i, p in enumerate(pairs) if p['trc'] in lexicon]
        lex_ok = {}
        if lex_idx:
            sp = signs_batched([lexicon[pairs[i]['trc']] for i in lex_idx],
                               'translit')
            for i, ps in zip(lex_idx, sp):
                lex_ok[i] = (ps is not None and ps == gold_s[i])
        rows = []
        for i, p in enumerate(pairs):
            rows.append({
                'trc': p['trc'], 'gold': p['m'], 'pred': ens_preds[i],
                'beam_ok': pred_s[i] is not None
                and pred_s[i] == gold_s[i],
                'beam_lp': ens_lps[i],
                'heur_ok': heur_s[i] is not None
                and heur_s[i] == gold_s[i],
                'in_lexicon': p['trc'] in lexicon,
                'lex_ok': lex_ok.get(i, False),
                'in_documented_lexicon': p.get('in_documented_lexicon'),
                'doc_lexicon_leakage': p.get('doc_lexicon_leakage')})
        return rows

    def hybrid_n(rows, thr, subset=None):
        rs = rows if subset is None else [r for r in rows if subset(r)]
        return sum(1 for r in rs
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] if r['beam_lp'] >= thr
                             else r['heur_ok'])))

    def oracle_n(rows, subset=None):
        rs = rows if subset is None else [r for r in rows if subset(r)]
        return sum(1 for r in rs
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] or r['heur_ok'])))

    dev_e = results['splits']['dev']['ensemble_beam']
    test_e = results['splits']['test']['ensemble_beam']
    dev_rows = hybrid_rows(
        dev, [w['pred'] for w in dev_e['per_word']], dev_e['beam_lp'])
    test_rows = hybrid_rows(
        test, [w['pred'] for w in test_e['per_word']], test_e['beam_lp'])
    thresholds = [-99.0, -3.0, -2.0, -1.5, -1.0, -0.7, -0.5, -0.3]
    dev_scores = {th: hybrid_n(dev_rows, th) for th in thresholds}
    best_thr = max(thresholds, key=lambda th: (dev_scores[th], th))
    unflagged = lambda r: not r['in_documented_lexicon']
    results['hybrid'] = {
        'threshold_dev_selected': best_thr,
        'dev_scores_by_threshold': dev_scores,
        'dev': {'correct': dev_scores[best_thr], 'total': len(dev),
                'oracle': oracle_n(dev_rows)},
        'test': {'correct': hybrid_n(test_rows, best_thr),
                 'total': len(test),
                 'oracle': oracle_n(test_rows)},
        'test_unflagged': {
            'correct': hybrid_n(test_rows, best_thr, unflagged),
            'total': sum(1 for r in test_rows if unflagged(r)),
            'oracle': oracle_n(test_rows, unflagged)},
        'test_flagged_only': {
            'correct': hybrid_n(test_rows, best_thr,
                                lambda r: not unflagged(r)),
            'total': sum(1 for r in test_rows if not unflagged(r)),
            'oracle': oracle_n(test_rows, lambda r: not unflagged(r))},
    }

    # ---- test breakdowns (generalisation by unseen lemma) -----------
    test_rows_full = test_e['per_word']
    gold_s_test = signs_batched([p['m'] for p in test], 'translit')
    pred_s_test = signs_batched([w['pred'] for w in test_rows_full],
                                'translit')
    em_by = defaultdict(lambda: [0, 0])  # key -> [correct, total]

    def bucket_len(n):
        return '1-4' if n <= 4 else ('5-7' if n <= 7 else '8+')

    for i, w in enumerate(test_rows_full):
        ok_str = w['pred'] == w['gold']
        ok_sign = (pred_s_test[i] is not None
                   and pred_s_test[i] == gold_s_test[i])
        for key, val in (
                ('lemma_group_size_1', w['lemma_group_size'] == 1),
                ('lemma_group_size_2', w['lemma_group_size'] == 2),
                ('trc_len_' + bucket_len(len(w['trc'])), True),
                ('in_documented_lexicon', bool(w['in_documented_lexicon'])),
                ('unflagged', not w['in_documented_lexicon']),
                ('doc_lexicon_leakage', bool(w['doc_lexicon_leakage']))):
            if val:
                em_by[key][0] += int(ok_str)
                em_by[key][1] += 1
    results['test_breakdown_ensemble_beam'] = {
        k: {'exact_match_correct': v[0], 'total': v[1],
            'accuracy': round(v[0] / v[1], 4) if v[1] else None}
        for k, v in sorted(em_by.items())}
    # overfitting: train vs test gap (single model, beam; ensemble greedy
    # on train is not beam-comparable, so use single-model beam)
    tr = results['splits']['train']['single_s42_beam']
    te = results['splits']['test']['single_s42_beam']
    results['overfitting_single_s42_beam'] = {
        'exact_match_gap_train_minus_test': round(
            tr['exact_match']['accuracy'] - te['exact_match']['accuracy'], 4),
        'cer_char_gap_test_minus_train': round(
            te['cer_char']['rate'] - tr['cer_char']['rate'], 4),
        'train_exact_match': tr['exact_match'],
        'test_exact_match': te['exact_match'],
        'train_cer_char': tr['cer_char'],
        'test_cer_char': te['cer_char'],
    }
    json.dump(results, open(args.out, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('saved', args.out)
    print(json.dumps({'hybrid': results['hybrid'],
                      'test_breakdown': results['test_breakdown_ensemble_beam'],
                      'overfitting': results['overfitting_single_s42_beam']},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
