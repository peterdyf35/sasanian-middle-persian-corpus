#!/usr/bin/env python3
"""Live-test predictions for a seq2seq v3 checkpoint.

Usage:
  ~/workspace/venvs/mp-lm/bin/python predict_v3.py [--ckpt CKPT] <word> ...
  ~/workspace/venvs/mp-lm/bin/python predict_v3.py --ckpt seq2seq_v3_e4_copy_pretrain_checkpoint.pt dād kār ud

Words come from argv, or from stdin (one per line) if no argv words.
Prints, per word: greedy + beam spellings with their sign sequences
(via the converter), and the heuristic auto-mode signs for comparison.
Unknown characters map to UNK. The converter is only invoked as a
subprocess for evaluation, never modified.
"""
import argparse, sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from train_seq2seq_v3 import (Encoder, Decoder, encode, greedy_decode,
                              beam_decode, signs_batched, load_lexicon)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ckpt',
                    default=str(HERE / 'seq2seq_v3_checkpoint.pt'))
    ap.add_argument('--beam', type=int, default=5)
    ap.add_argument('words', nargs='*')
    args = ap.parse_args()

    words = args.words or [l.strip() for l in sys.stdin if l.strip()]
    if not words:
        print('no words given', file=sys.stderr)
        return 1
    ck = torch.load(args.ckpt, map_location='cpu', weights_only=False)
    device = torch.device('cpu')
    torch.set_num_threads(4)
    enc = Encoder(len(ck['in_stoi']), ck['config']['embedding'],
                  ck['config']['hidden'], ck['config']['dropout'])
    dec = Decoder(len(ck['out_stoi']), ck['config']['embedding'],
                  ck['config']['hidden'], ck['config']['dropout'],
                  copy=ck['config']['copy'])
    enc.load_state_dict(ck['enc'])
    dec.load_state_dict(ck['dec'])
    enc.eval(); dec.eval()
    lexicon = load_lexicon()
    in_stoi, in_itos = ck['in_stoi'], ck['in_itos']
    out_itos, out_stoi = ck['out_itos'], ck['out_stoi']

    preds_g, preds_b = [], []
    for w in words:
        ids = encode(w, in_stoi)
        preds_g.append(greedy_decode(enc, dec, ids, in_stoi, in_itos,
                                     out_itos, out_stoi, device))
        preds_b.append(beam_decode(enc, dec, ids, in_stoi, in_itos,
                                   out_itos, out_stoi, device,
                                   width=args.beam))
    sg_g = signs_batched(preds_g, 'translit')
    sg_b = signs_batched(preds_b, 'translit')
    sg_h = signs_batched(words, 'auto')
    for w, pg, pb, sgg, sgb, sh in zip(words, preds_g, preds_b,
                                       sg_g, sg_b, sg_h):
        lex = lexicon.get(w)
        print(f'{w}:')
        print(f'  greedy: {pg}  signs={sgg}')
        print(f'  beam:   {pb}  signs={sgb}')
        print(f'  heuristic signs={sh}')
        if lex:
            print(f'  lexicon: {lex}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
