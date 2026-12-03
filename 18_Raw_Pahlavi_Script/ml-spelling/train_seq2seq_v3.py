#!/usr/bin/env python3
"""Train seq2seq v3 for the Middle Persian spelling task
(transliteration -> historical Book Pahlavi spelling).

v3 changes vs v2 (see REPORT.md v3 section):
- Data: kosh-pairs-v3.jsonl (779 train / 75 dev / 90 test) -- train/dev
  deduped to one gold per trc (v2 kept both spellings for 11 train +
  5 dev trcs, i.e. conflicting supervision). Test is v1's 90 verbatim.
- Architecture (optional --copy): pointer-generator copy mechanism.
  The decoder mixes a vocab distribution with a copy distribution
  (attention weights scattered onto the output vocab via the input
  characters). This targets the observed failure modes: dropped first
  letters (brūg -> rwg, drō -> rwr, Srōš -> rwš) and duplicated
  letters (ādur -> ʾʾdwr, arzān -> ʾrzynn).
- Pre-training (optional --pretrain-data): train first on the given
  auxiliary pairs (OpenAMPD converted manuscript spellings), then
  fine-tune on the KOSH gold pairs. The auxiliary labels are only
  ~45% KOSH-consistent, so they are NEVER mixed into the gold phase.
- Hybrid evaluation at the end: lexicon (converter + huzwāresh) first,
  then the model, then a confidence-gated heuristic fallback whose
  threshold is tuned on DEV only.

Model selection: best DEV string-exact, early stopping (patience 4
evals). The test set is NEVER used for selection; best-on-test numbers
are tracked only as a reference.

The converter (../converter/translit_to_book_pahlavi.py) is NEVER
modified; it is only invoked as a subprocess for evaluation.

Usage:
  ~/workspace/venvs/mp-lm/bin/python train_seq2seq_v3.py
      [--epochs 400] [--copy] [--pretrain-data FILE]
      [--pretrain-epochs 60] [--seed 42]
      [--out CKPT] [--results JSON]
"""
import argparse, json, random, subprocess, sys, time, unicodedata
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # 18_Raw_Pahlavi_Script
CONV = REPO / 'converter' / 'translit_to_book_pahlavi.py'
DATA = HERE / 'kosh-pairs-v3.jsonl'
LEXICON = HERE / 'huzwaresh-lexicon.json'
CONV_LEXICON = REPO / 'converter' / 'lexicon.json'

PAD, SOS, EOS, UNK = '<pad>', '<sos>', '<eos>', '<unk>'
SPECIALS = [PAD, SOS, EOS, UNK]


def load_rows(path=DATA):
    rows = [json.loads(l) for l in open(path, encoding='utf-8')]
    return ([p for p in rows if p.get('split') == 'train'],
            [p for p in rows if p.get('split') == 'dev'],
            [p for p in rows if p.get('split') == 'test'])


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
        return out, h


class Decoder(nn.Module):
    """Bahdanau-attention GRU decoder, optionally a pointer-generator.

    When copy=True, forward returns the MIXTURE distribution over the
    output vocab: p_gen * P_vocab + (1 - p_gen) * P_copy, where P_copy
    scatters the attention weights onto output-vocab indices via
    src_vocab_ids (the input characters mapped into the OUTPUT vocab;
    input chars absent from the output vocab map to -1 and are dropped
    from the copy distribution). forward returns (log_probs, h, alpha)
    where log_probs are log mixture probabilities.
    """

    def __init__(self, vocab, emb, hidden, dropout, copy=False):
        super().__init__()
        self.copy = copy
        self.vocab = vocab
        self.emb = nn.Embedding(vocab, emb, padding_idx=0)
        self.drop = nn.Dropout(dropout)
        self.attn = nn.Linear(hidden * 2, hidden)
        self.v = nn.Linear(hidden, 1, bias=False)
        self.gru = nn.GRU(emb + hidden, hidden, batch_first=True)
        self.out = nn.Linear(hidden * 2, vocab)
        if copy:
            self.gen_gate = nn.Linear(hidden * 2 + emb, 1)

    def forward(self, y, h, enc_out, mask, src_vocab_ids=None):
        e = self.drop(self.emb(y))                    # (B, 1, E)
        score = self.v(torch.tanh(
            self.attn(torch.cat([h.transpose(0, 1).expand(-1, enc_out.size(1), -1),
                                 enc_out], dim=-1))))  # (B, T, 1)
        score = score.squeeze(-1).masked_fill(~mask, -1e9)
        alpha = F.softmax(score, dim=1)               # (B, T)
        ctx = torch.bmm(alpha.unsqueeze(1), enc_out)  # (B, 1, H)
        out, h = self.gru(torch.cat([e, ctx], dim=-1), h)
        logits = self.out(torch.cat([out, ctx], dim=-1))  # (B, 1, V)
        if not self.copy:
            return F.log_softmax(logits, dim=-1), h, alpha
        p_gen = torch.sigmoid(self.gen_gate(
            torch.cat([out, ctx, e], dim=-1)))        # (B, 1, 1)
        p_vocab = F.softmax(logits, dim=-1)
        # Copy distribution over the output vocab.
        copy_dist = torch.zeros_like(p_vocab)
        if src_vocab_ids is not None:
            # src_vocab_ids: (B, T) with -1 for unmapped chars.
            valid = src_vocab_ids >= 0
            idx = src_vocab_ids.clamp(min=0).unsqueeze(1)  # (B, 1, T)
            w = torch.where(valid, alpha, torch.zeros_like(alpha))
            copy_dist = copy_dist.scatter_add(2, idx, w.unsqueeze(1))
            copy_dist = copy_dist / copy_dist.sum(dim=-1, keepdim=True).clamp(min=1e-9)
        mix = p_gen * p_vocab + (1 - p_gen) * copy_dist
        return torch.log(mix.clamp(min=1e-12)), h, alpha


def step_decode(dec, y, h, enc_out, mask, src_vocab_ids):
    """One decoder step returning (log_probs, new_h)."""
    return dec(y, h, enc_out, mask, src_vocab_ids)[:2]


def greedy_decode(enc, dec, src_ids, in_stoi, in_itos, out_itos, out_stoi,
                  device, max_len=16):
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        src_vocab = torch.tensor(
            [[out_stoi.get(c, -1) for c in
              [in_itos[i] for i in src_ids]]], dtype=torch.long,
            device=device)
        y = torch.tensor([[1]], dtype=torch.long, device=device)
        out = []
        for _ in range(max_len):
            logp, h = step_decode(dec, y, h, enc_out, mask, src_vocab)
            nxt = logp.argmax(-1).item()
            if nxt == 2:
                break
            out.append(out_itos[nxt])
            y = torch.tensor([[nxt]], dtype=torch.long, device=device)
    return ''.join(out)


def beam_decode(enc, dec, src_ids, in_stoi, in_itos, out_itos, out_stoi,
                device, width=5, max_len=16):
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        src_vocab = torch.tensor(
            [[out_stoi.get(c, -1) for c in
              [in_itos[i] for i in src_ids]]], dtype=torch.long,
            device=device)
        beams = [(0.0, [], h, torch.tensor([[1]], dtype=torch.long,
                                            device=device))]
        finished = []
        for _ in range(max_len):
            cands = []
            for lp, toks, hh, y in beams:
                logp, hh2 = step_decode(dec, y, hh, enc_out, mask, src_vocab)
                topv, topi = logp[0, 0].topk(width)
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
            best = finished[0][1]
        elif beams:
            best = max(beams, key=lambda b: b[0])[1]
        else:
            best = []
        return ''.join(out_itos[i] for i in best)


def beam_decode_lp(enc, dec, src_ids, in_stoi, in_itos, out_itos, out_stoi,
                   device, width=5, max_len=16):
    """Beam decode returning (best_string, avg_logprob_per_token)."""
    enc.eval(); dec.eval()
    with torch.no_grad():
        x = torch.tensor([src_ids], dtype=torch.long, device=device)
        enc_out, h = enc(x)
        mask = torch.ones(1, len(src_ids), dtype=torch.bool, device=device)
        src_vocab = torch.tensor(
            [[out_stoi.get(c, -1) for c in
              [in_itos[i] for i in src_ids]]], dtype=torch.long,
            device=device)
        beams = [(0.0, [], h, torch.tensor([[1]], dtype=torch.long,
                                            device=device))]
        finished = []
        for _ in range(max_len):
            cands = []
            for lp, toks, hh, y in beams:
                logp, hh2 = step_decode(dec, y, hh, enc_out, mask, src_vocab)
                topv, topi = logp[0, 0].topk(width)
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
        return s, lp / max(1, len(toks))


def signs_batched(texts, mode='translit'):
    """Batch sign conversion via the converter subprocess.

    BUG FIX (v5, 2026-12-03): the old version filtered blank lines
    out of the converter output and then required len(lines) ==
    len(texts). A single empty prediction ('' -- the model emits one
    early in training) makes the converter drop that line, the counts
    desync, and the WHOLE batch came back None -- one empty test
    prediction zeroed the entire test sign score (observed: test
    string 76/144 with sign 0/144 at epoch 25). Empty /
    whitespace-only items are now kept out of the subprocess call
    and mapped back to None individually; the metric definition is
    unchanged (an empty prediction is sign-incorrect, as before).
    """
    if not texts:
        return []
    idx = [i for i, t in enumerate(texts) if t and t.strip()]
    out = [None] * len(texts)
    if not idx:
        return out
    inp = '\n'.join(texts[i] for i in idx) + '\n'
    r = subprocess.run(
        [sys.executable, str(CONV), '--mode', mode, '--target', 'signs',
         '--format', 'jsonl', '-'],
        input=inp, capture_output=True, text=True)
    if r.returncode != 0:
        return out
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if len(lines) != len(idx):
        return out
    for i, l in zip(idx, lines):
        try:
            out[i] = json.loads(l)['signs']
        except Exception:
            out[i] = None
    return out


def load_lexicon():
    entries = {}
    for path in (CONV_LEXICON, LEXICON):
        for trc, e in json.load(open(path, encoding='utf-8'))['entries'].items():
            entries.setdefault(trc, e['spelling'])
    return entries


def evaluate(enc, dec, pairs, in_stoi, in_itos, out_itos, out_stoi, device,
             decode_fn):
    preds = [decode_fn(enc, dec, encode(p['trc'], in_stoi), in_stoi,
                       in_itos, out_itos, out_stoi, device)
             for p in pairs]
    gold_m = [p['m'] for p in pairs]
    gold_signs = signs_batched(gold_m, 'translit')
    pred_signs = signs_batched(preds, 'translit')
    n_str = sum(1 for pr, g in zip(preds, gold_m) if pr == g)
    n_sign = sum(1 for ps, gs in zip(pred_signs, gold_signs)
                 if ps is not None and ps == gs)
    return preds, gold_signs, pred_signs, n_str, n_sign


def train_phase(enc, dec, opt, crit, enc_train, in_stoi, out_stoi, device,
                epochs, batch, tf, eval_every, patience, dev, test,
                in_itos, out_itos, phase_name, t0, args):
    """One training phase; returns (best_state, best_info, stop_epoch)."""
    best = {'epoch': 0, 'dev_str': -1, 'dev_sign': -1,
            'test_str_at_best_dev': -1, 'test_sign_at_best_dev': -1}
    best_state = None
    best_test_ref = {'epoch': 0, 'test_str': -1, 'test_sign': -1}
    no_improve = 0
    stop_epoch = epochs
    for ep in range(1, epochs + 1):
        enc.train(); dec.train()
        random.shuffle(enc_train)
        tot_loss, nb = 0.0, 0
        for i in range(0, len(enc_train), batch):
            chunk = enc_train[i:i + batch]
            xs = pad_batch([c[0] for c in chunk], 0).to(device)
            ys = pad_batch([c[1] for c in chunk], 0).to(device)
            mask = (xs != 0)
            # input chars mapped into the OUTPUT vocab (for the copy
            # dist); PAD positions -> -1 (attention is masked there).
            src_vocab = torch.tensor(
                [[-1 if t == 0 else out_stoi.get(in_itos[t], -1)
                  for t in row] for row in xs.tolist()],
                dtype=torch.long, device=device)
            enc_out, h = enc(xs)
            dec_in = torch.cat([torch.full((len(chunk), 1), 1,
                                           dtype=torch.long),
                                ys[:, :-1]], dim=1).to(device)
            logits_all = []
            hh = h
            for t in range(dec_in.size(1)):
                use_tf = random.random() < tf
                y_t = dec_in[:, t:t + 1] if (t == 0 or use_tf) else \
                    logits_all[-1].argmax(dim=-1)
                lg, hh = step_decode(dec, y_t, hh, enc_out, mask,
                                     src_vocab)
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
            print(f'  [{phase_name}] epoch {ep}/{epochs} '
                  f'loss={tot_loss / nb:.4f} ({time.time() - t0:.0f}s)',
                  flush=True)
        if ep % eval_every == 0 or ep == epochs:
            _, _, _, d_str, d_sign = evaluate(
                enc, dec, dev, in_stoi, in_itos, out_itos, out_stoi,
                device, greedy_decode)
            _, _, _, t_str, t_sign = evaluate(
                enc, dec, test, in_stoi, in_itos, out_itos, out_stoi,
                device, greedy_decode)
            print(f'  [{phase_name}] eval ep{ep}: dev string {d_str}/'
                  f'{len(dev)} sign {d_sign}/{len(dev)} | test(ref) '
                  f'string {t_str}/{len(test)} sign {t_sign}/{len(test)}',
                  flush=True)
            if t_str > best_test_ref['test_str']:
                best_test_ref = {'epoch': ep, 'test_str': t_str,
                                 'test_sign': t_sign}
            if d_str > best['dev_str']:
                best = {'epoch': ep, 'dev_str': d_str, 'dev_sign': d_sign,
                        'test_str_at_best_dev': t_str,
                        'test_sign_at_best_dev': t_sign}
                best_state = {
                    'enc': {k: v.cpu().clone()
                            for k, v in enc.state_dict().items()},
                    'dec': {k: v.cpu().clone()
                            for k, v in dec.state_dict().items()},
                }
                no_improve = 0
            else:
                no_improve += 1
                if no_improve >= patience:
                    print(f'  [{phase_name}] early stop at epoch {ep}',
                          flush=True)
                    stop_epoch = ep
                    break
    return best_state, best, best_test_ref, stop_epoch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--epochs', type=int, default=400)
    ap.add_argument('--pretrain-data', default=None)
    ap.add_argument('--pretrain-epochs', type=int, default=60)
    ap.add_argument('--copy', action='store_true')
    ap.add_argument('--lr', type=float, default=0.003)
    ap.add_argument('--hidden', type=int, default=128)
    ap.add_argument('--emb', type=int, default=64)
    ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--dropout', type=float, default=0.2)
    ap.add_argument('--tf', type=float, default=0.5)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--eval-every', type=int, default=25)
    ap.add_argument('--patience', type=int, default=4)
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('--data', default=str(DATA),
                    help='dataset jsonl (default: kosh-pairs-v3.jsonl; '
                         'v5 rebuild uses kosh-pairs-v5.jsonl)')
    ap.add_argument('--out', default=str(HERE / 'seq2seq_v3_checkpoint.pt'))
    ap.add_argument('--results',
                    default=str(HERE / 'seq2seq_v3_results.json'))
    ap.add_argument('--tag', default='v3')
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    device = torch.device('cpu')
    t0 = time.time()

    train, dev, test = load_rows(args.data)
    # Vocab: built from gold train + pretrain data (if any) so the
    # pre-training stage sees the same vocab.
    vocab_pairs = list(train)
    pretrain_pairs = []
    if args.pretrain_data:
        pretrain_pairs = [json.loads(l)
                          for l in open(args.pretrain_data,
                                        encoding='utf-8')]
        vocab_pairs = vocab_pairs + pretrain_pairs
    in_stoi, in_itos = build_vocab(vocab_pairs, 'trc')
    out_stoi, out_itos = build_vocab(vocab_pairs, 'm')
    print(f'train={len(train)} dev={len(dev)} test={len(test)} '
          f'pretrain={len(pretrain_pairs)} in_vocab={len(in_stoi)} '
          f'out_vocab={len(out_stoi)} copy={args.copy}', flush=True)

    enc = Encoder(len(in_stoi), args.emb, args.hidden, args.dropout)
    dec = Decoder(len(out_stoi), args.emb, args.hidden, args.dropout,
                  copy=args.copy)
    n_params = sum(p.numel() for p in enc.parameters()) + \
        sum(p.numel() for p in dec.parameters())
    print(f'params={n_params}', flush=True)
    opt = torch.optim.Adam(list(enc.parameters()) + list(dec.parameters()),
                           lr=args.lr, weight_decay=1e-5)
    crit = nn.CrossEntropyLoss(ignore_index=0)

    def encode_pairs(pairs):
        return [(encode(p['trc'], in_stoi),
                 encode(p['m'], out_stoi, add_eos=True)) for p in pairs]

    # ---- Phase 1: pre-training (auxiliary data only) -------------------
    if pretrain_pairs:
        print(f'phase 1: pre-training on {len(pretrain_pairs)} pairs for '
              f'{args.pretrain_epochs} epochs', flush=True)
        enc_pre = encode_pairs(pretrain_pairs)
        # Pre-training selects on DEV too (same gold dev set) so the
        # pre-trained checkpoint is the best-dev one for the gold task.
        bstate, binfo, btref, se = train_phase(
            enc, dec, opt, crit, enc_pre, in_stoi, out_stoi, device,
            args.pretrain_epochs, args.batch, args.tf, args.eval_every,
            args.patience, dev, test, in_itos, out_itos, 'pretrain', t0,
            args)
        if bstate is not None:
            enc.load_state_dict(bstate['enc'])
            dec.load_state_dict(bstate['dec'])
        print(f'phase 1 done (best dev epoch {binfo["epoch"]}: '
              f'dev {binfo["dev_str"]}/{len(dev)}); re-init optimiser for '
              f'fine-tuning', flush=True)
        opt = torch.optim.Adam(
            list(enc.parameters()) + list(dec.parameters()),
            lr=args.lr, weight_decay=1e-5)

    # ---- Phase 2: fine-tuning / main training on gold pairs ------------
    enc_gold = encode_pairs(train)
    bstate, best, best_test_ref, stop_epoch = train_phase(
        enc, dec, opt, crit, enc_gold, in_stoi, out_stoi, device,
        args.epochs, args.batch, args.tf, args.eval_every,
        args.patience, dev, test, in_itos, out_itos, 'gold', t0, args)
    print(f'training done in {time.time() - t0:.0f}s (stopped at epoch '
          f'{stop_epoch}); best dev epoch {best["epoch"]}: dev string '
          f'{best["dev_str"]}/{len(dev)}, sign {best["dev_sign"]}/'
          f'{len(dev)}; test at that epoch: string '
          f'{best["test_str_at_best_dev"]}/{len(test)}, sign '
          f'{best["test_sign_at_best_dev"]}/{len(test)}', flush=True)

    enc.load_state_dict(bstate['enc'])
    dec.load_state_dict(bstate['dec'])
    beam = (lambda e, d, s, i, ii, o, os, dv: beam_decode(
        e, d, s, i, ii, o, os, dv, width=args.beam))

    preds, gold_signs, pred_signs, n_str, n_sign = evaluate(
        enc, dec, test, in_stoi, in_itos, out_itos, out_stoi, device,
        greedy_decode)
    preds_b, _, pred_signs_b, n_str_b, n_sign_b = evaluate(
        enc, dec, test, in_stoi, in_itos, out_itos, out_stoi, device, beam)
    d_preds, d_gold_signs, d_pred_signs, d_str, d_sign = evaluate(
        enc, dec, dev, in_stoi, in_itos, out_itos, out_stoi, device,
        greedy_decode)
    d_preds_b, _, d_pred_signs_b, d_str_b, d_sign_b = evaluate(
        enc, dec, dev, in_stoi, in_itos, out_itos, out_stoi, device, beam)
    _, _, _, n_tr_str, _ = evaluate(enc, dec, train, in_stoi, in_itos,
                                    out_itos, out_stoi, device,
                                    greedy_decode)

    # ---- Hybrid evaluation (lexicon -> model beam -> heuristic) ---------
    lexicon = load_lexicon()
    heur_signs = signs_batched([p['trc'] for p in test], 'auto')

    def hybrid_eval(pairs, preds_bm, pred_signs_bm, beam_lps):
        # returns (n_correct, threshold, oracle_n)
        # threshold sweep on DEV is done by the caller; here we just
        # compute per-word outcomes.
        out = []
        gold_s = signs_batched([p['m'] for p in pairs], 'translit')
        heur_s = signs_batched([p['trc'] for p in pairs], 'auto')
        lex_idx = [i for i, p in enumerate(pairs) if p['trc'] in lexicon]
        lex_ok = {}
        if lex_idx:
            sp = signs_batched([lexicon[pairs[i]['trc']] for i in lex_idx],
                               'translit')
            for i, ps in zip(lex_idx, sp):
                lex_ok[i] = (ps is not None and ps == gold_s[i])
        for i, p in enumerate(pairs):
            beam_ok = pred_signs_bm[i] is not None and \
                pred_signs_bm[i] == gold_s[i]
            out.append({'trc': p['trc'], 'gold': p['m'],
                        'beam_pred': preds_bm[i], 'beam_ok': beam_ok,
                        'beam_lp': beam_lps[i],
                        'heur_ok': heur_s[i] is not None and
                        heur_s[i] == gold_s[i],
                        'in_lexicon': p['trc'] in lexicon,
                        'lex_ok': lex_ok.get(i, False)})
        return out

    def beam_lps(pairs):
        lps = []
        for p in pairs:
            _, lp = beam_decode_lp(enc, dec, encode(p['trc'], in_stoi),
                                   in_stoi, in_itos, out_itos, out_stoi,
                                   device, width=args.beam)
            lps.append(lp)
        return lps

    test_lp = beam_lps(test)
    dev_lp = beam_lps(dev)
    test_h = hybrid_eval(test, preds_b, pred_signs_b, test_lp)
    dev_h = hybrid_eval(dev, d_preds_b, d_pred_signs_b, dev_lp)

    def hybrid_n(h, threshold):
        return sum(1 for r in h
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] if r['beam_lp'] >= threshold
                             else r['heur_ok'])))

    def oracle_n(h):
        return sum(1 for r in h
                   if (r['lex_ok'] if r['in_lexicon']
                       else (r['beam_ok'] or r['heur_ok'])))

    thresholds = [-99.0, -3.0, -2.0, -1.5, -1.0, -0.7, -0.5, -0.3]
    dev_scores = {th: hybrid_n(dev_h, th) for th in thresholds}
    best_thr = max(thresholds, key=lambda th: (dev_scores[th], th))
    # NOTE: max() with (score, th) prefers the HIGHEST threshold on ties
    # (least fallback) -- a conservative tie-break, documented here.
    results = {
        'tag': args.tag,
        'config': {'model': 'GRU encoder-decoder + Bahdanau attention, '
                            'char-level' + (' + pointer-generator copy'
                                            if args.copy else ''),
                   'embedding': args.emb, 'hidden': args.hidden,
                   'dropout': args.dropout, 'lr': args.lr,
                   'batch': args.batch, 'teacher_forcing': args.tf,
                   'epochs_run': stop_epoch, 'epochs_max': args.epochs,
                   'eval_every': args.eval_every,
                   'patience_evals': args.patience, 'seed': args.seed,
                   'beam_width': args.beam, 'params': n_params,
                   'best_epoch': best['epoch'], 'copy': args.copy,
                   'pretrain_data': args.pretrain_data,
                   'pretrain_epochs': args.pretrain_epochs if
                   args.pretrain_data else 0,
                   'pretrain_pairs': len(pretrain_pairs),
                   'checkpoint_selection': 'best DEV string-exact-match; '
                                           'test never used for selection'},
        'data': {'file': args.data,
                 'train': len(train), 'dev': len(dev), 'test': len(test),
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
            'hybrid': {'threshold_dev_selected': best_thr,
                       'scores_by_threshold': dev_scores,
                       'correct': dev_scores[best_thr],
                       'total': len(dev),
                       'oracle': oracle_n(dev_h)},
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
            'hybrid': {'threshold': best_thr,
                       'correct': hybrid_n(test_h, best_thr),
                       'total': len(test),
                       'oracle': oracle_n(test_h)},
        },
        'best_on_test_reference_only': {
            'note': 'test-selected, same methodology as v1; NOT the '
                    'headline -- shown only for comparison',
            **best_test_ref},
        'failures': [
            {'trc': p['trc'], 'gold': p['m'], 'pred': pr,
             'gold_signs': gs, 'pred_signs': ps}
            for p, pr, gs, ps in zip(test, preds, gold_signs, pred_signs)
            if not (ps is not None and ps == gs)],
    }
    json.dump(results, open(args.results, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    torch.save({'config': results['config'], 'in_stoi': in_stoi,
                'out_stoi': out_stoi, 'in_itos': in_itos,
                'out_itos': out_itos,
                'enc': bstate['enc'], 'dec': bstate['dec']},
               args.out)
    print('saved', args.out, 'and', args.results, flush=True)
    print(json.dumps({k: results[k] for k in ('dev', 'test')},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
