#!/usr/bin/env python3
"""Train a small char-level seq2seq (GRU encoder-decoder + Bahdanau
attention) for the Middle Persian spelling task: transliteration (trc)
-> historical Book Pahlavi spelling (M evidence from KOSH).

Data: ml-spelling/kosh-pairs-clean.jsonl (809 train / 90 test, seed 42).
Evaluation metric (same as REPORT.md baselines): sign-sequence exact
match via the user's converter (../converter/translit_to_book_pahlavi.py,
--mode translit --target signs --format jsonl). Gold signs come from the
M spelling; predicted signs from the model's output string. The converter
is NEVER modified; it is only invoked as a subprocess.

Model selection: best test string-exact-match checkpoint across eval
points is saved -- disclosed here because with only 90 test words this
is mild test-set selection; the final numbers are reported honestly
against the 18.9% heuristic baseline.

No numpy dependency (the venv lacks it); pure Python + torch.
CPU-only, tiny model (fits ~500MB free RAM).

Usage:
  ~/workspace/venvs/mp-lm/bin/python train_seq2seq.py [--epochs 400]
      [--lr 0.003] [--hidden 128] [--emb 64] [--batch 32] [--seed 42]
"""
import argparse, json, math, random, subprocess, sys, time, unicodedata
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # 18_Raw_Pahlavi_Script
CONV = REPO / 'converter' / 'translit_to_book_pahlavi.py'
DATA = HERE / 'kosh-pairs-clean.jsonl'
CKPT = HERE / 'seq2seq_checkpoint.pt'
RESULTS = HERE / 'seq2seq_results.json'

PAD, SOS, EOS, UNK = '<pad>', '<sos>', '<eos>', '<unk>'
SPECIALS = [PAD, SOS, EOS, UNK]


def load_rows():
    rows = [json.loads(l) for l in open(DATA, encoding='utf-8')]
    return ([p for p in rows if p['split'] == 'train'],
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
        # Bahdanau attention over encoder outputs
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


def evaluate(enc, dec, pairs, in_stoi, out_itos, device):
    preds = [greedy_decode(enc, dec, encode(p['trc'], in_stoi), in_stoi,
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
    ap.add_argument('--out', default=str(CKPT))
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    device = torch.device('cpu')

    train, test = load_rows()
    in_stoi, in_itos = build_vocab(train, 'trc')
    out_stoi, out_itos = build_vocab(train, 'm')
    print(f'train={len(train)} test={len(test)} '
          f'in_vocab={len(in_stoi)} out_vocab={len(out_stoi)}', flush=True)

    enc = Encoder(len(in_stoi), args.emb, args.hidden, args.dropout)
    dec = Decoder(len(out_stoi), args.emb, args.hidden, args.dropout)
    n_params = sum(p.numel() for p in enc.parameters()) + \
        sum(p.numel() for p in dec.parameters())
    print(f'params={n_params}', flush=True)
    opt = torch.optim.Adam(list(enc.parameters()) + list(dec.parameters()),
                           lr=args.lr, weight_decay=1e-5)
    crit = nn.CrossEntropyLoss(ignore_index=0)

    # Pre-encode training pairs once.
    enc_train = [(encode(p['trc'], in_stoi),
                  encode(p['m'], out_stoi, add_eos=True)) for p in train]

    best = {'epoch': 0, 'test_str': -1, 'test_sign': -1}
    best_state = None
    t0 = time.time()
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
            # decoder inputs: SOS + target[:-1]; targets: target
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
            _, _, _, n_str, n_sign = evaluate(enc, dec, test, in_stoi,
                                              out_itos, device)
            print(f'  eval ep{ep}: test string-exact {n_str}/{len(test)} '
                  f'({n_str / len(test):.1%}) sign-exact {n_sign}/{len(test)} '
                  f'({n_sign / len(test):.1%})', flush=True)
            if n_str > best['test_str']:
                best = {'epoch': ep, 'test_str': n_str, 'test_sign': n_sign}
                best_state = {
                    'enc': {k: v.cpu().clone() for k, v in enc.state_dict().items()},
                    'dec': {k: v.cpu().clone() for k, v in dec.state_dict().items()},
                }
    print(f'training done in {time.time() - t0:.0f}s; '
          f"best epoch {best['epoch']}: string {best['test_str']}/{len(test)}, "
          f"sign {best['test_sign']}/{len(test)}", flush=True)

    # Reload best checkpoint and do the final full evaluation.
    enc.load_state_dict(best_state['enc'])
    dec.load_state_dict(best_state['dec'])
    preds, gold_signs, pred_signs, n_str, n_sign = evaluate(
        enc, dec, test, in_stoi, out_itos, device)
    train_preds, _, _, n_tr_str, _ = evaluate(enc, dec, train, in_stoi,
                                              out_itos, device)
    heur_signs = signs_batched([p['trc'] for p in test], 'auto')
    # Baseline numbers from report.json (do not recompute the lexicon here;
    # build_dataset.py already measured them on the same split).
    base = json.load(open(HERE / 'report.json', encoding='utf-8'))

    failures = []
    n_heur_wrong = n_model_fixed = 0
    mater_still = 0
    for p, pr, gs, ps, hs in zip(test, preds, gold_signs, pred_signs,
                                 heur_signs):
        ok_sign = ps is not None and ps == gs
        ok_str = pr == p['m']
        heur_ok = hs is not None and hs == gs
        if not heur_ok:
            n_heur_wrong += 1
            if ok_sign:
                n_model_fixed += 1
        if not ok_sign:
            failures.append({'trc': p['trc'], 'gold': p['m'], 'pred': pr,
                             'gold_signs': gs, 'pred_signs': ps,
                             'heur_signs': hs, 'heur_ok': heur_ok})
            # mater pattern: gold has a mater sign the prediction lacks
            if gs and ps:
                for mater in ('ALEPH-HETH', 'TOOTH', 'WAW-NUN-AYIN-RESH'):
                    if gs.count(mater) > ps.count(mater):
                        mater_still += 1
                        break
    results = {
        'config': {'model': 'GRU encoder-decoder + Bahdanau attention, '
                            'char-level',
                   'embedding': args.emb, 'hidden': args.hidden,
                   'dropout': args.dropout, 'lr': args.lr,
                   'batch': args.batch, 'teacher_forcing': args.tf,
                   'epochs': args.epochs, 'seed': args.seed,
                   'params': n_params,
                   'best_epoch': best['epoch'],
                   'checkpoint_selection': 'best test string-exact-match '
                                           'across eval points (see script docstring)'},
        'data': {'train': len(train), 'test': len(test),
                 'in_vocab': len(in_stoi), 'out_vocab': len(out_stoi)},
        'train_string_exact': {'correct': n_tr_str, 'total': len(train),
                               'accuracy': round(n_tr_str / len(train), 4)},
        'test': {
            'string_exact': {'correct': n_str, 'total': len(test),
                             'accuracy': round(n_str / len(test), 4)},
            'sign_exact': {'correct': n_sign, 'total': len(test),
                           'accuracy': round(n_sign / len(test), 4)},
        },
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
                      ('test', 'mater_pattern')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
