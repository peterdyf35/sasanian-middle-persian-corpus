#!/usr/bin/env python3
"""Character n-gram language model over transliteration strings.

Trained on TRAIN pairs' Transcription words ONLY (token-weighted, linguistic
words only), rebuilt from 19_Parsig_Database/extracted/ with the committed
80/20 line split, seed 42 — see build_lexicon.py. Two models, mirroring the
word LM in ../lm/:

  * train_sub pairs (dev lines excluded) -> char_counts_trainsub.json,
    used for DEV tuning of the fallback;
  * all train pairs -> char_counts.json, used for the final TEST eval.

Test words' Transcriptions are NEVER used to train this model.

Model: character n-gram (default order 5) with interpolated Kneser-Ney
backoff, absolute discount D (default 0.5, fixed — not tuned; DEV is small
and the word LM already uses D=0.5). Same backoff structure as
lm/ngram_lm.py, at character level: P_k(c | history) discounts the k-gram
count and backs off to the (k-1)-gram distribution; the order-1 base is the
continuation distribution N1+(*, c) / N1+(*, *). A character never seen in
training gets the floor LOG_FLOOR.

Why a character LM at all: the fallback decoder needs a prior over
transliteration strings that (a) is defined for words NEVER seen in
training (a word unigram prior cannot score an OOV word at all), and
(b) knows Middle Persian spelling patterns (which consonant clusters,
vowel lengths and suffixes like -īh / -ān are plausible). A character
n-gram trained on train-side transliterations is the smallest such prior.

Usage:
    python3 char_lm.py --build --train-sub   # counts on train_sub pairs
    python3 char_lm.py --build               # counts on all train pairs
    python3 char_lm.py --check                # sanity: logp of a few words
"""
import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_lexicon as B

HERE = Path(__file__).resolve().parent
BOS = "^"   # word-start sentinel (not in the linguistic alphabet)
EOS = "$"   # word-end sentinel
LOG_FLOOR = math.log(1e-7)

LING = set("aābcdčeēfghiījǰklmnoōpqrstuūvwxyzžγδθβʾəš")
ALPHABET = sorted(LING)


def train_words(train_sub=False):
    """Token-weighted linguistic transliteration words from train pairs."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lm"))
    from ngram_lm import get_splits
    train_lines, train_sub_lines, _dev, _test = get_splits()
    src = train_sub_lines if train_sub else train_lines
    pairs = B.pairs_of(src)
    words = [b for _a, b in pairs if B.is_linguistic(b)]
    return words


class CharLM:
    def __init__(self, order=5, discount=0.5):
        self.order = order
        self.D = discount
        self.counts = [Counter() for _ in range(order + 1)]  # counts[k]: k-grams
        self.left = [Counter() for _ in range(order + 1)]    # left[k]: N1+(ctx,*)
        self.cont = Counter()   # N1+(*, c): distinct predecessors of c
        self.n_tokens = 0
        self.n_types = 0
        self._dist_cache = {}
        self._p_cache = {}

    def train(self, words):
        n = self.order
        for w in words:
            seq = [BOS] + list(w) + [EOS]
            self.n_tokens += 1
            for k in range(1, n + 1):
                for i in range(len(seq) - k + 1):
                    self.counts[k][tuple(seq[i:i + k])] += 1
        # continuation counts: distinct predecessors of each char (bigrams)
        seen_pred = defaultdict(set)
        for (u, c) in self.counts[2]:
            seen_pred[c].add(u)
        for c, preds in seen_pred.items():
            self.cont[c] = len(preds)
        self._n_bi_types = sum(self.cont.values())
        # left counts: distinct successors of each (k-1)-gram context
        for k in range(1, n + 1):
            seen_succ = defaultdict(set)
            for gram in self.counts[k]:
                seen_succ[gram[:-1]].add(gram[-1])
            for ctx, succs in seen_succ.items():
                self.left[k][ctx] = len(succs)
        self.n_types = len({w for w in words})
        self._dist_cache = {}
        self._p_cache = {}

    # --- Kneser-Ney probabilities ---
    def p0(self, c):
        # base distribution: unigram continuation distribution
        return self.cont.get(c, 0) / max(self._n_bi_types, 1)

    def _p(self, c, hist):
        """P(c | hist), hist a tuple of <= order-1 chars (most recent last).

        Memoised on (hist, c): the recursion re-uses the same suffix
        distributions across many histories, and the beam decoder asks for
        the same histories repeatedly.
        """
        key = (hist, c)
        got = self._p_cache.get(key)
        if got is not None:
            return got
        k = len(hist) + 1
        if k == 1:
            p = self.p0(c)
        else:
            if k > self.order:
                hist = hist[-(self.order - 1):]
                k = self.order
            gram = hist + (c,)
            counts_k = self.counts[k]
            c_gram = counts_k.get(gram, 0)
            c_hist = self.counts[k - 1].get(hist, 0)
            if c_hist == 0:
                p = self._p(c, hist[1:])
            else:
                n1 = self.left[k].get(hist, 0)
                lam = self.D * n1 / c_hist
                p = max(c_gram - self.D, 0.0) / c_hist + lam * self._p(c, hist[1:])
        self._p_cache[key] = p
        return p

    def logp(self, c, hist):
        """log P(c | hist); hist = tuple of preceding chars (most recent last)."""
        p = self._p(c, hist)
        return math.log(p) if p > 0 else LOG_FLOOR

    def logp_word(self, w):
        """log P(BOS w EOS) under the model (the full-string prior)."""
        seq = [BOS] + list(w) + [EOS]
        total = 0.0
        for i in range(1, len(seq)):
            hist = tuple(seq[max(0, i - (self.order - 1)):i])
            total += self.logp(seq[i], hist)
        return total

    def logp_dist(self, hist):
        """log-probs of every alphabet char (+ EOS) given history.

        Cached by history string: the beam decoder calls this once per
        distinct history instead of once per (state, char).
        """
        key = "".join(hist)
        got = self._dist_cache.get(key)
        if got is not None:
            return got
        dist = [self.logp(c, hist) for c in ALPHABET] + [self.logp(EOS, hist)]
        self._dist_cache[key] = dist
        return dist

    # --- persistence ---
    def to_json(self):
        return {
            "order": self.order,
            "discount": self.D,
            "n_tokens": self.n_tokens,
            "n_types": self.n_types,
            "counts": [{"/".join(k): v for k, v in self.counts[i].items()}
                       for i in range(self.order + 1)],
        }

    @classmethod
    def from_json(cls, data):
        lm = cls(order=data["order"], discount=data["discount"])
        lm.n_tokens = data["n_tokens"]
        lm.n_types = data["n_types"]
        for i in range(lm.order + 1):
            lm.counts[i] = Counter({(() if k == "" else tuple(k.split("/"))): v
                                    for k, v in data["counts"][i].items()})
        seen_pred = defaultdict(set)
        for (u, c) in lm.counts[2]:
            seen_pred[c].add(u)
        for c, preds in seen_pred.items():
            lm.cont[c] = len(preds)
        lm._n_bi_types = sum(lm.cont.values())
        for k in range(1, lm.order + 1):
            seen_succ = defaultdict(set)
            for gram in lm.counts[k]:
                seen_succ[gram[:-1]].add(gram[-1])
            for ctx, succs in seen_succ.items():
                lm.left[k][ctx] = len(succs)
        return lm


def build(train_sub=False, order=5, discount=0.5):
    words = train_words(train_sub=train_sub)
    lm = CharLM(order=order, discount=discount)
    lm.train(words)
    name = "char_counts_trainsub.json" if train_sub else "char_counts.json"
    json.dump(lm.to_json(), (HERE / name).open("w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"{name}: {lm.n_tokens} word tokens, {lm.n_types} types, "
          f"order {order}, D={discount}")
    # quick sanity: logp of a frequent and a rare word
    for w in ("pad", "ud", "xēšmēn", "zzzz"):
        print(f"  logp({w}) = {lm.logp_word(w):.2f}")
    return lm


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the fallback character LM counts")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--train-sub", action="store_true",
                    help="train on train_sub pairs (dev tuning) instead of all train pairs")
    ap.add_argument("--order", type=int, default=5)
    ap.add_argument("--discount", type=float, default=0.5)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    if args.build:
        build(train_sub=args.train_sub, order=args.order, discount=args.discount)
    elif args.check:
        for name in ("char_counts_trainsub.json", "char_counts.json"):
            p = HERE / name
            if not p.exists():
                print(f"missing {name} — run --build first")
                continue
            lm = CharLM.from_json(json.load(open(p, encoding="utf-8")))
            print(f"{name}: order {lm.order}, tokens {lm.n_tokens}, types {lm.n_types}")
            for w in ("pad", "ud", "nām", "xēšmēn", "zzzzq"):
                print(f"  logp({w}) = {lm.logp_word(w):.2f}")
    else:
        ap.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
