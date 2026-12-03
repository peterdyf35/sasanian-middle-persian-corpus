#!/usr/bin/env python3
"""Hybrid evaluation for the Middle Persian spelling model.

Precedence (per word):
  1. lexicon (converter lexicon.json + huzwaresh-lexicon.json) -- exact
     trc match, sourced spellings only.
  2. seq2seq model (greedy or beam) -- unless its confidence is low.
  3. heuristic (converter --mode auto) -- fallback when the model's
     beam top-1 average logprob is below a threshold tuned on DEV.

Also reports the ORACLE hybrid (perfect fallback choice) as the ceiling.

Usage:
  ~/workspace/venvs/mp-lm/bin/python hybrid_eval.py [--ckpt FILE]
      [--beam 5] [--thresholds 0,-0.5,-1.0,-1.5,-2.0,-3.0]
"""
import argparse, json, subprocess, sys, unicodedata
from pathlib import Path

import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
CONV = REPO / 'converter' / 'translit_to_book_pahlavi.py'
sys.path.insert(0, str(HERE))
# Reuse the model classes + decode helpers from the v2 training script.
import importlib.util
_spec = importlib.util.spec_from_file_location(
    'train_seq2seq_v2', HERE / 'train_seq2seq_v2.py')
_v2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v2)


def load_lexicon():
    entries = {}
    conv_lex = json.load(open(REPO / 'converter' / 'lexicon.json',
                              encoding='utf-8'))['entries']
    for trc, e in conv_lex.items():
        entries[trc] = e['spelling']
    huz = json.load(open(HERE / 'huzwaresh-lexicon.json',
                         encoding='utf-8'))['entries']
    for trc, e in huz.items():
        entries.setdefault(trc, e['spelling'])
    return entries


def signs_batched(texts, mode='translit'):
    return _v2.signs_batched(texts, mode)


def beam_decode_lp(enc, dec, src_ids, out_itos, device, width=5,
                   max_len=16):
    """Beam decode returning (best_string, avg_logprob_per_token)."""
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        beams = [(0.0, [], h, torch.tensor([[1]], dtype=torch.long,
                                            device=device))]
        finished = []
        for _ in range(max_len):
            cands = []
            for lp, toks, hh, y in beams:
                logits, hh2 = dec(y, hh, enc_out, mask)
                logp = F.log_softmax(logits[0, 0], dim=-1)
                topv, topi = logp.topk(width)
                for v, i in zip(topv.tolist(), topi.tolist()):
                    if i == 2:
                        finished.append((lp + v, toks))
                    else:
                        cands.append((lp + v, toks + [i], hh2,
                                      torch.tensor([[i]], dtype=torch.long,
                                                   device=device)))
            if not cands:
                break
            cands.sort(key=lambda c: c[0], reverse=True)
            beams = cands[:width]
        if finished:
            finished.sort(key=lambda f: f[0], reverse=True)
            lp, toks = finished[0]
        elif beams:
            lp, toks = max(beams, key=lambda b: b[0])[:2]
        else:
            return '', -99.0
        s = ''.join(out_itos[i] for i in toks)
        avg = lp / max(1, len(toks))
        return s, avg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ckpt', default=str(HERE / 'seq2seq_v2_checkpoint.pt'))
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('--thresholds', default='-99,-3,-2,-1.5,-1,-0.7,-0.5,-0.3')
    ap.add_argument('--out', default=str(HERE / 'hybrid_v2_results.json'))
    args = ap.parse_args()
    device = torch.device('cpu')
    torch.set_num_threads(4)

    ckpt = torch.load(args.ckpt, map_location='cpu', weights_only=False)
    in_stoi, out_stoi = ckpt['in_stoi'], ckpt['out_stoi']
    in_itos, out_itos = ckpt['in_itos'], ckpt['out_itos']
    cfg = ckpt['config']
    enc = _v2.Encoder(len(in_stoi), cfg['embedding'], cfg['hidden'],
                      cfg['dropout'])
    dec = _v2.Decoder(len(out_stoi), cfg['embedding'], cfg['hidden'],
                      cfg['dropout'])
    enc.load_state_dict(ckpt['enc'])
    dec.load_state_dict(ckpt['dec'])

    rows = [json.loads(l) for l in open(HERE / 'kosh-pairs-v3.jsonl',
                                        encoding='utf-8')]
    dev = [p for p in rows if p['split'] == 'dev']
    test = [p for p in rows if p['split'] == 'test']
    lexicon = load_lexicon()
    print(f'lexicon entries: {len(lexicon)}')

    def run(pairs):
        res = []
        for p in pairs:
            src = _v2.encode(p['trc'], in_stoi)
            greedy = _v2.greedy_decode(enc, dec, src, in_stoi, out_itos,
                                       device)
            beam_s, beam_lp = beam_decode_lp(enc, dec, src, out_itos,
                                             device, width=args.beam)
            res.append({'trc': p['trc'], 'gold': p['m'], 'greedy': greedy,
                        'beam': beam_s, 'beam_lp': beam_lp,
                        'in_lexicon': p['trc'] in lexicon,
                        'lex_spelling': lexicon.get(p['trc'])})
        # sign-exact for each candidate. NOTE: the lexicon is evaluated
        # ONLY on in-lexicon words (batching placeholder ' ' lines would
        # break the converter's line count and void the whole batch).
        for mode, key in (('greedy', 'greedy'), ('beam', 'beam')):
            texts = [r[key] if r[key] else ' ' for r in res]
            sg = signs_batched([r['gold'] for r in res], 'translit')
            sp = signs_batched(texts, 'translit')
            for r, gs, ps in zip(res, sg, sp):
                r[f'{mode}_sign_ok'] = (ps is not None and ps == gs)
        sg = signs_batched([r['gold'] for r in res], 'translit')
        lex_idx = [i for i, r in enumerate(res) if r['in_lexicon']]
        if lex_idx:
            sp = signs_batched([res[i]['lex_spelling'] for i in lex_idx],
                               'translit')
            for i, ps in zip(lex_idx, sp):
                res[i]['lex_sign_ok'] = (ps is not None and
                                         ps == sg[i])
        for r in res:
            r.setdefault('lex_sign_ok', False)
        heur = signs_batched([r['trc'] for r in res], 'auto')
        gold_s = signs_batched([r['gold'] for r in res], 'translit')
        for r, hs, gs in zip(res, heur, gold_s):
            r['heur_sign_ok'] = (hs is not None and hs == gs)
        return res

    dev_res = run(dev)
    test_res = run(test)

    def hybrid_score(res, threshold):
        n = 0
        for r in res:
            if r['in_lexicon']:
                ok = r['lex_sign_ok']
            elif r['beam_lp'] >= threshold:
                ok = r['beam_sign_ok']
            else:
                ok = r['heur_sign_ok']
            n += int(ok)
        return n

    def oracle_score(res):
        return sum(1 for r in res
                   if (r['lex_sign_ok'] if r['in_lexicon']
                       else (r['beam_sign_ok'] or r['heur_sign_ok'])))

    thresholds = [float(t) for t in args.thresholds.split(',')]
    print(f"\n{'threshold':>10} {'dev':>6} {'test':>6}")
    best_thr, best_dev = None, -1
    for th in thresholds:
        d = hybrid_score(dev_res, th)
        t = hybrid_score(test_res, th)
        print(f'{th:>10} {d:>6}/{len(dev_res)} {t:>6}/{len(test_res)}')
        if d > best_dev:
            best_dev, best_thr = d, th
    print(f'\nbest threshold on DEV: {best_thr} -> dev {best_dev}/{len(dev_res)}')
    print(f"dev: model-beam {sum(r['beam_sign_ok'] for r in dev_res)}/{len(dev_res)}, "
          f"heuristic {sum(r['heur_sign_ok'] for r in dev_res)}/{len(dev_res)}, "
          f"lexicon-in-dev {sum(r['in_lexicon'] for r in dev_res)}, "
          f"oracle hybrid {oracle_score(dev_res)}/{len(dev_res)}")
    print(f"test: model-beam {sum(r['beam_sign_ok'] for r in test_res)}/{len(test_res)}, "
          f"heuristic {sum(r['heur_sign_ok'] for r in test_res)}/{len(test_res)}, "
          f"lexicon-in-test {sum(r['in_lexicon'] for r in test_res)}, "
          f"oracle hybrid {oracle_score(test_res)}/{len(test_res)}")
    print(f"test hybrid @ best-dev-threshold ({best_thr}): "
          f"{hybrid_score(test_res, best_thr)}/{len(test_res)}")
    # Which test words does the hybrid fix vs model beam?
    fixed = [r['trc'] for r in test_res
             if not r['beam_sign_ok'] and
             (r['lex_sign_ok'] if r['in_lexicon']
              else (r['beam_lp'] < best_thr and r['heur_sign_ok']))]
    print('test words fixed by hybrid:', fixed)
    still = [r['trc'] for r in test_res
             if not (r['lex_sign_ok'] if r['in_lexicon']
                     else (r['beam_sign_ok'] or r['heur_sign_ok']))]
    print('test words NOBODY gets (model+lexicon+heuristic all wrong):',
          len(still), still)
    json.dump({'ckpt': args.ckpt, 'beam': args.beam,
               'best_threshold_dev': best_thr,
               'dev_hybrid': hybrid_score(dev_res, best_thr),
               'dev_n': len(dev_res),
               'test_hybrid': hybrid_score(test_res, best_thr),
               'test_n': len(test_res),
               'test_model_beam': sum(r['beam_sign_ok'] for r in test_res),
               'test_heuristic': sum(r['heur_sign_ok'] for r in test_res),
               'test_oracle': oracle_score(test_res),
               'fixed_by_hybrid': fixed,
               'nobody_gets': still,
               'dev': dev_res, 'test': test_res},
              open(args.out, 'w', encoding='utf-8'), ensure_ascii=False,
              indent=1)
    print('saved', args.out)


if __name__ == '__main__':
    main()
