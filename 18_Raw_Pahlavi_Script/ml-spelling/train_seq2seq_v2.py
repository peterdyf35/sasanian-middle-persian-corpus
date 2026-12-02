#!/usr/bin/env python3
"""Train seq2seq v2 for the Middle Persian spelling task
(transliteration -> historical Book Pahlavi spelling).

Data: ml-spelling/kosh-pairs-v2.jsonl (790 train / 80 dev / 90 test).
v2 adds the 45 parenthesised pairs and the variant-mismatch pairs v1
dropped (see build_dataset_v2.py), and carves a separate dev split.
The test set is v1's verbatim, so v2 is directly comparable to v1
(50.0% sign-exact, test-selected -- an upper estimate).

Model: same architecture as v1 -- char-level GRU encoder-decoder +
Bahdanau attention, trained from scratch (no pretrained model, no
external data). Script: no numpy; CPU-only.

Model selection (the v2 fix): the best checkpoint is selected on DEV
string-exact match, with early stopping (patience 4 evals = 100
epochs without dev improvement). The test set is NEVER used for
selection. Best-on-test numbers are tracked only as a reference, so
the data effect can be compared with v1 under v1's own (test-selected)
methodology -- they are labelled as such and are NOT the headline.

Decoding: greedy is the headline; beam search (width 5) is evaluated
at the end on dev and test with the dev-selected checkpoint, for
comparison.

Evaluation metric (same as v1 and the REPORT.md baselines):
sign-sequence exact match via the user's converter
(../converter/translit_to_book_pahlavi.py, --mode translit --target
signs --format jsonl). The converter is NEVER modified; it is only
invoked as a subprocess.

Usage:
  ~/workspace/venvs/mp-lm/bin/python train_seq2seq_v2.py [--epochs 400]
      [--lr 0.003] [--hidden 128] [--emb 64] [--batch 32] [--seed 42]
      [--beam 5]
"""
import argparse, json, math, random, subprocess, sys, time, unicodedata
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # 18_Raw_Pahlavi_Script
CONV = REPO / 'converter' / 'translit_to_book_pahlavi.py'
DATA = HERE / 'kosh-pairs-v2.jsonl'
CKPT = HERE / 'seq2seq_v2_checkpoint.pt'
RESULTS = HERE / 'seq2seq_v2_results.json'

PAD, SOS, EOS, UNK = '<pad>', '<sos>', '<eos>', '<unk>'
SPECIALS = [PAD, SOS, EOS, UNK]


def load_rows():
    rows = [json.loads(l) for l in open(DATA, encoding='utf-8')]
    return ([p for p in rows if p['split'] == 'train'],
            [p for p in rows if p['split'] == 'dev'],
            [p for p in rows if p['split'] == 'test'])


def build_vocab(pairs, key):
    chars = sorted({ch for p in pairs for ch in p[key]})
    stoi = {s: i for i, s in enumerate(SPECIALS)}
    for ch in chars:
        if ch not in stoi:
            stoi[ch] = len(stoi)
    return stoi, [s for s in SPECIALS] + [c for c in chars if c not in SPECIALS]


def encode(s, stoi, add_eos=False):
    ids = [stoi.get(ch, stoi[UNK]) for ch in unicodedata.normalize('NFC', s)]
    if add_eos:
        ids.append(stoi[EOS])
    return ids


def pad_batch(seqs, pad_id):
    mx = max(len(s) for s in seqs)
    return torch.tensor([s + [pad_id] * (mx - len(s)) for s in seqs],
                        dtype=torch.long)


class Encoder(nn.Module):
    def __init__(self, vocab, emb, hidden, dropout):
        super().__init__()
        self.emb = nn.Embedding(vocab, emb, padding_idx=0)
        self.drop = nn.Dropout(dropout)
        self.gru = nn.GRU(emb, hidden, batch_first=True)

    def forward(self, x):
        e = self.drop(self.emb(x))
        out, h = self.gru(e)
        return out, h  # out: (B, T, H), h: (1, B, H)


class Decoder(nn.Module):
    def __init__(self, vocab, emb, hidden, dropout):
        super().__init__()
        self.emb = nn.Embedding(vocab, emb, padding_idx=0)
        self.drop = nn.Dropout(dropout)
        self.attn = nn.Linear(hidden * 2, hidden)
        self.v = nn.Linear(hidden, 1, bias=False)
        self.gru = nn.GRU(emb + hidden, hidden, batch_first=True)
        self.out = nn.Linear(hidden * 2, vocab)

    def forward(self, y, h, enc_out, mask):
        e = self.drop(self.emb(y))                    # (B, 1, E)
        score = self.v(torch.tanh(
            self.attn(torch.cat([h.transpose(0, 1).expand(-1, enc_out.size(1), -1),
                                 enc_out], dim=-1))))  # (B, T, 1)
        score = score.squeeze(-1).masked_fill(~mask, -1e9)
        alpha = F.softmax(score, dim=1)               # (B, T)
        ctx = torch.bmm(alpha.unsqueeze(1), enc_out)  # (B, 1, H)
        out, h = self.gru(torch.cat([e, ctx], dim=-1), h)
        logits = self.out(torch.cat([out, ctx], dim=-1))
        return logits, h


def greedy_decode(enc, dec, src_ids, in_stoi, out_itos, device, max_len=16):
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        y = torch.tensor([[1]], dtype=torch.long, device=device)  # SOS
        out = []
        for _ in range(max_len):
            logits, h = dec(y, h, enc_out, mask)
            nxt = logits.argmax(-1).item()
            if nxt == 2:  # EOS
                break
            out.append(out_itos[nxt])
            y = torch.tensor([[nxt]], dtype=torch.long, device=device)
    return ''.join(out)


def beam_decode(enc, dec, src_ids, in_stoi, out_itos, device, width=5,
                max_len=16):
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        # beam: (logprob, tokens, hidden, last_token_tensor)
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
                    if i == 2:  # EOS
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
            best = finished[0][1]
        elif beams:
            best = max(beams, key=lambda b: b[0])[1]
        else:
            best = []
        return ''.join(out_itos[i] for i in best)


def signs_batched(texts, mode='translit'):
    """One converter subprocess call for a list of lines.
    Returns list of sign strings (or None per line on failure/empty)."""
    if not texts:
        return []
    inp = '\n'.join(t if t else ' ' for t in texts) + '\n'
    r = subprocess.run(
        [sys.executable, str(CONV), '--mode', mode, '--target', 'signs',
         '--format', 'jsonl', '-'],
        input=inp, capture_output=True, text=True)
    if r.returncode != 0:
        return [None] * len(texts)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if len(lines) != len(texts):
        return [None] * len(texts)
    out = []
    for t, l in zip(texts, lines):
        try:
            out.append(None if not t.strip() else json.loads(l)['signs'])
        except Exception:
            out.append(None)
    return out


def evaluate(enc, dec, pairs, in_stoi, out_itos, device, decode_fn):
    preds = [decode_fn(enc, dec, encode(p['trc'], in_stoi), in_stoi,
                       out_itos, device) for p in pairs]
    gold_m = [p['m'] for p in pairs]
    gold_signs = signs_batched(gold_m, 'translit')
    pred_signs = signs_batched(preds, 'translit')
    n_str = sum(1 for pr, g in zip(preds, gold_m) if pr == g)
    n_sign = sum(1 for ps, gs in zip(pred_signs, gold_signs)
                 if ps is not None and ps == gs)
    return preds, gold_signs, pred_signs, n_str, n_sign


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=400)
    ap.add_argument('--lr', type=float, default=0.003)
    ap.add_argument('--hidden', type=int, default=128)
    ap.add_argument('--emb', type=int, default=64)
    ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--dropout', type=float, default=0.2)
    ap.add_argument('--tf', type=float, default=0.5, help='teacher forcing ratio')
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--eval-every', type=int, default=25)
    ap.add_argument('--patience', type=int, default=4,
                    help='eval points without dev improvement before stop')
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('--out', default=str(CKPT))
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    device = torch.device('cpu')

    train, dev, test = load_rows()
    in_stoi, in_itos = build_vocab(train, 'trc')
    out_stoi, out_itos = build_vocab(train, 'm')
    print(f'train={len(train)} dev={len(dev)} test={len(test)} '
          f'in_vocab={len(in_stoi)} out_vocab={len(out_stoi)}', flush=True)

    enc = Encoder(len(in_stoi), args.emb, args.hidden, args.dropout)
    dec = Decoder(len(out_stoi), args.emb, args.hidden, args.dropout)
    n_params = sum(p.numel() for p in enc.parameters()) + \
        sum(p.numel() for p in dec.parameters())
    print(f'params={n_params}', flush=True)
    opt = torch.optim.Adam(list(enc.parameters()) + list(dec.parameters()),
                           lr=args.lr, weight_decay=1e-5)
    crit = nn.CrossEntropyLoss(ignore_index=0)

    enc_train = [(encode(p['trc'], in_stoi),
                  encode(p['m'], out_stoi, add_eos=True)) for p in train]

    # Dev-selected best; test numbers tracked for reference only.
    best = {'epoch': 0, 'dev_str': -1, 'dev_sign': -1,
            'test_str_at_best_dev': -1, 'test_sign_at_best_dev': -1}
    best_state = None
    best_test_ref = {'epoch': 0, 'test_str': -1, 'test_sign': -1}
    no_improve = 0
    t0 = time.time()
    stop_epoch = args.epochs
    for ep in range(1, args.epochs + 1):
        enc.train(); dec.train()
        random.shuffle(enc_train)
        tot_loss, nb = 0.0, 0
        for i in range(0, len(enc_train), args.batch):
            chunk = enc_train[i:i + args.batch]
            xs = pad_batch([c[0] for c in chunk], 0).to(device)
            ys = pad_batch([c[1] for c in chunk], 0).to(device)
            mask = (xs != 0)
            enc_out, h = enc(xs)
            dec_in = torch.cat([torch.full((len(chunk), 1), 1, dtype=torch.long),
                                ys[:, :-1]], dim=1).to(device)
            logits_all = []
            hh = h
            for t in range(dec_in.size(1)):
                use_tf = random.random() < args.tf
                y_t = dec_in[:, t:t + 1] if (t == 0 or use_tf) else \
                    logits_all[-1].argmax(dim=-1)
                lg, hh = dec(y_t, hh, enc_out, mask)
                logits_all.append(lg)
            logits = torch.cat(logits_all, dim=1)
            loss = crit(logits.reshape(-1, logits.size(-1)),
                        ys.reshape(-1))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(
                list(enc.parameters()) + list(dec.parameters()), 1.0)
            opt.step()
            tot_loss += loss.item()
            nb += 1
        if ep % 25 == 0 or ep == 1:
            print(f'epoch {ep}/{args.epochs} loss={tot_loss / nb:.4f} '
                  f'({time.time() - t0:.0f}s)', flush=True)
        if ep % args.eval_every == 0 or ep == args.epochs:
            _, _, _, d_str, d_sign = evaluate(enc, dec, dev, in_stoi,
                                              out_itos, device, greedy_decode)
            _, _, _, t_str, t_sign = evaluate(enc, dec, test, in_stoi,
                                              out_itos, device, greedy_decode)
            print(f'  eval ep{ep}: dev string {d_str}/{len(dev)} '
                  f'({d_str / len(dev):.1%}) sign {d_sign}/{len(dev)} | '
                  f'test(ref) string {t_str}/{len(test)} '
                  f'sign {t_sign}/{len(test)}', flush=True)
            if t_str > best_test_ref['test_str']:
                best_test_ref = {'epoch': ep, 'test_str': t_str,
                                 'test_sign': t_sign}
            if d_str > best['dev_str']:
                best = {'epoch': ep, 'dev_str': d_str, 'dev_sign': d_sign,
                        'test_str_at_best_dev': t_str,
                        'test_sign_at_best_dev': t_sign}
                best_state = {
                    'enc': {k: v.cpu().clone() for k, v in enc.state_dict().items()},
                    'dec': {k: v.cpu().clone() for k, v in dec.state_dict().items()},
                }
                no_improve = 0
            else:
                no_improve += 1
                if no_improve >= args.patience:
                    print(f'early stop at epoch {ep} '
                          f'(no dev improvement for {args.patience} evals)',
                          flush=True)
                    stop_epoch = ep
                    break
    print(f'training done in {time.time() - t0:.0f}s (stopped at epoch '
          f'{stop_epoch}); best dev epoch {best["epoch"]}: dev string '
          f'{best["dev_str"]}/{len(dev)}, sign {best["dev_sign"]}/{len(dev)}; '
          f'test at that epoch: string {best["test_str_at_best_dev"]}/'
          f'{len(test)}, sign {best["test_sign_at_best_dev"]}/{len(test)}',
          flush=True)

    # Reload best-dev checkpoint and do the final full evaluation.
    enc.load_state_dict(best_state['enc'])
    dec.load_state_dict(best_state['dec'])
    greedy = greedy_decode
    beam = (lambda e, d, s, i, o, dv: beam_decode(
        e, d, s, i, o, dv, width=args.beam))

    preds, gold_signs, pred_signs, n_str, n_sign = evaluate(
        enc, dec, test, in_stoi, out_itos, device, greedy)
    preds_b, _, pred_signs_b, n_str_b, n_sign_b = evaluate(
        enc, dec, test, in_stoi, out_itos, device, beam)
    d_preds, d_gold_signs, d_pred_signs, d_str, d_sign = evaluate(
        enc, dec, dev, in_stoi, out_itos, device, greedy)
    d_preds_b, _, d_pred_signs_b, d_str_b, d_sign_b = evaluate(
        enc, dec, dev, in_stoi, out_itos, device, beam)
    _, _, _, n_tr_str, _ = evaluate(enc, dec, train, in_stoi, out_itos,
                                    device, greedy)
    heur_signs = signs_batched([p['trc'] for p in test], 'auto')
    base = json.load(open(HERE / 'report.json', encoding='utf-8'))

    failures = []
    n_heur_wrong = n_model_fixed = 0
    mater_still = 0
    for p, pr, gs, ps, hs in zip(test, preds, gold_signs, pred_signs,
                                 heur_signs):
        ok_sign = ps is not None and ps == gs
        heur_ok = hs is not None and hs == gs
        if not heur_ok:
            n_heur_wrong += 1
            if ok_sign:
                n_model_fixed += 1
        if not ok_sign:
            failures.append({'trc': p['trc'], 'gold': p['m'], 'pred': pr,
                             'gold_signs': gs, 'pred_signs': ps,
                             'heur_signs': hs, 'heur_ok': heur_ok})
            if gs and ps:
                for mater in ('ALEPH-HETH', 'TOOTH', 'WAW-NUN-AYIN-RESH'):
                    if gs.count(mater) > ps.count(mater):
                        mater_still += 1
                        break
    dev_failures = []
    for p, pr, gs, ps in zip(dev, d_preds, d_gold_signs, d_pred_signs):
        if not (ps is not None and ps == gs):
            dev_failures.append({'trc': p['trc'], 'gold': p['m'],
                                 'pred': pr, 'gold_signs': gs,
                                 'pred_signs': ps})
    results = {
        'config': {'model': 'GRU encoder-decoder + Bahdanau attention, '
                            'char-level',
                   'embedding': args.emb, 'hidden': args.hidden,
                   'dropout': args.dropout, 'lr': args.lr,
                   'batch': args.batch, 'teacher_forcing': args.tf,
                   'epochs_run': stop_epoch, 'epochs_max': args.epochs,
                   'eval_every': args.eval_every,
                   'patience_evals': args.patience, 'seed': args.seed,
                   'beam_width': args.beam, 'params': n_params,
                   'best_epoch': best['epoch'],
                   'checkpoint_selection': 'best DEV string-exact-match; '
                                           'test never used for selection'},
        'data': {'train': len(train), 'dev': len(dev), 'test': len(test),
                 'in_vocab': len(in_stoi), 'out_vocab': len(out_stoi)},
        'train_string_exact_greedy': {
            'correct': n_tr_str, 'total': len(train),
            'accuracy': round(n_tr_str / len(train), 4)},
        'dev': {
            'greedy': {
                'string_exact': {'correct': d_str, 'total': len(dev),
                                 'accuracy': round(d_str / len(dev), 4)},
                'sign_exact': {'correct': d_sign, 'total': len(dev),
                               'accuracy': round(d_sign / len(dev), 4)}},
            'beam': {
                'string_exact': {'correct': d_str_b, 'total': len(dev),
                                 'accuracy': round(d_str_b / len(dev), 4)},
                'sign_exact': {'correct': d_sign_b, 'total': len(dev),
                               'accuracy': round(d_sign_b / len(dev), 4)}},
        },
        'test': {
            'greedy': {
                'string_exact': {'correct': n_str, 'total': len(test),
                                 'accuracy': round(n_str / len(test), 4)},
                'sign_exact': {'correct': n_sign, 'total': len(test),
                               'accuracy': round(n_sign / len(test), 4)}},
            'beam': {
                'string_exact': {'correct': n_str_b, 'total': len(test),
                                 'accuracy': round(n_str_b / len(test), 4)},
                'sign_exact': {'correct': n_sign_b, 'total': len(test),
                               'accuracy': round(n_sign_b / len(test), 4)}},
        },
        'best_on_test_reference_only': {
            'note': 'test-selected, same methodology as v1; NOT the '
                    'headline -- shown only to compare the data effect '
                    'against v1 (50.0% sign-exact)',
            **best_test_ref},
        'baselines_same_test_set': {
            'lexicon_sign_exact': base['lexicon'],
            'heuristic_auto_sign_exact': base['heuristic_auto'],
        },
        'mater_pattern': {
            'heuristic_failures': n_heur_wrong,
            'of_those_model_fixed_sign_exact': n_model_fixed,
            'model_failures_still_missing_a_mater': mater_still,
            'model_failures_total': len(failures),
        },
        'failures': failures,
        'dev_failures': dev_failures,
    }
    json.dump(results, open(RESULTS, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    torch.save({'config': results['config'], 'in_stoi': in_stoi,
                'out_stoi': out_stoi, 'in_itos': in_itos,
                'out_itos': out_itos,
                'enc': best_state['enc'], 'dec': best_state['dec']},
               args.out)
    print('saved', args.out, 'and', RESULTS, flush=True)
    print(json.dumps({k: results[k] for k in
                      ('dev', 'test', 'mater_pattern')},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
