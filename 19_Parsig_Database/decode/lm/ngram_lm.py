#!/usr/bin/env python3
"""Word n-gram language model for rescoring Pārsīg decoder output.

Trained on TRAIN lines' Transcription word sequences ONLY (rebuilt from
19_Parsig_Database/extracted/ with the committed 80/20 line split, seed 42 —
see build_lexicon.py; the split is reproduced byte-identically here).
Test lines' Transcriptions are NEVER used to train the LM.

Model: trigram with Kneser-Ney backoff to bigram (also Kneser-Ney), which
backs off to a unigram continuation distribution. Absolute discounting with
a single discount D (tuned on DEV). Choice justification: the corpus is
small (~30k tokens, ~4k types), so most test trigrams are unseen — KN's
continuation counts give unseen-but-plausible words a sane probability
instead of zero, and the backoff chain degrades gracefully to bigram /
unigram. Add-k was rejected: with this sparsity it over-allocates mass to
unseen n-grams and under-weights the attested bigrams that carry the
vowel-length signal (be vs bē, kē vs ka) we actually need.

Counts are stored as plain JSON (small: ~30k tokens) so the model can be
rebuilt from the committed data with `python3 ngram_lm.py --build`.

Usage:
    python3 ngram_lm.py --build --train-sub   # LM on train_sub lines (dev tuning)
    python3 ngram_lm.py --build               # LM on all train lines (final)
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
BOS = "<s>"
EOS = "</s>"
LOG_FLOOR = math.log(1e-7)  # floor for a word wholly unseen by the LM


def line_sequences(lines):
    """Transcription word sequences, one per matched line (train lines only).

    Uses build_lexicon's cleaning exactly (clean_trc) AND the same pair
    filter as pairs_of (drop positions whose Text word is empty or carries
    editorial marks), so the LM is trained on exactly the token sequences
    the rescoring lattice will contain. Words whose Text side was dropped
    are absent from both lattice and LM (2,255/36,835 tokens, ~6%).
    """
    seqs = []
    for ln in lines:
        tw = B.text_words(ln["text"])
        cw = B.clean_trc(ln["trc"])
        if len(tw) != len(cw):
            continue
        seq = [b for a, b in zip(tw, cw)
               if a != "" and b != "" and not B.is_editorial_tw(a)]
        if seq:
            seqs.append(seq)
    return seqs


def get_splits():
    lines = B.load_lines()
    train_lines, test_lines = B.split_lines(lines)
    rng = __import__("random").Random(123)
    idx = list(range(len(train_lines)))
    rng.shuffle(idx)
    ndev = len(idx) // 10
    dev_idx = set(idx[:ndev])
    dev_lines = [ln for i, ln in enumerate(train_lines) if i in dev_idx]
    train_sub_lines = [ln for i, ln in enumerate(train_lines) if i not in dev_idx]
    return train_lines, train_sub_lines, dev_lines, test_lines


class NGramLM:
    def __init__(self, discount=0.75):
        self.D = discount
        self.uni = Counter()       # c(w)
        self.bi = Counter()        # c(u, w)
        self.tri = Counter()       # c(u, v, w)
        self.bi_cont = Counter()   # N1+(*, w): distinct predecessors of w
        self.tri_cont = Counter()  # N1+(*, v, w): distinct (u,v) before w
        self.bi_left = Counter()   # N1+(u, *): distinct successors of u
        self.tri_left = Counter()  # N1+(u, v, *): distinct successors of (u,v)
        self.n_tokens = 0
        self.vocab = set()

    def train(self, seqs):
        for s in seqs:
            toks = [BOS, BOS] + list(s) + [EOS]
            self.n_tokens += len(s)
            for w in s:
                self.vocab.add(w)
                self.uni[w] += 1
            for a, b in zip(toks, toks[1:]):
                self.bi[(a, b)] += 1
            for a, b, c in zip(toks, toks[1:], toks[2:]):
                self.tri[(a, b, c)] += 1
        # continuation counts (computed once, from the count tables)
        seen_pred = defaultdict(set)
        for (u, w) in self.bi:
            seen_pred[w].add(u)
        for w, preds in seen_pred.items():
            self.bi_cont[w] = len(preds)
        seen_ctx = defaultdict(set)
        for (u, v, w) in self.tri:
            seen_ctx[(v, w)].add(u)
        for (v, w), ctxs in seen_ctx.items():
            self.tri_cont[(v, w)] = len(ctxs)
        for (u, w) in self.bi:
            self.bi_left[u] += 1
        for (u, v, w) in self.tri:
            self.tri_left[(u, v)] += 1
        self._n_bi_types = sum(self.bi_cont.values())
        self._n_tri_types = sum(self.tri_cont.values())

    # --- Kneser-Ney probabilities ---
    def p_cont_uni(self, w):
        # unigram continuation distribution P_cont(w)
        return self.bi_cont.get(w, 0) / max(self._n_bi_types, 1)

    def p_bi(self, w, u):
        """P_KN(w | u)."""
        c_uw = self.bi.get((u, w), 0)
        if u == BOS:
            # BOS is not a unigram: its predecessor count is the number of
            # bigrams starting with BOS (2 per line: BOS->BOS, BOS->w1)
            c_u = sum(v for (a, _b), v in self.bi.items() if a == BOS)
        else:
            c_u = self.uni.get(u, 0)
        if c_u == 0:
            return self.p_cont_uni(w)
        n1 = self.bi_left.get(u, 0)
        lam = self.D * n1 / c_u if c_u else 0.0
        return max(c_uw - self.D, 0.0) / c_u + lam * self.p_cont_uni(w)

    def p_tri(self, w, u, v):
        """P_KN(w | u, v), backing off to the bigram KN distribution.

        Interpolated Kneser-Ney: discounted trigram mass plus the
        backoff weight times the lower-order (bigram KN) distribution.
        """
        c_uvw = self.tri.get((u, v, w), 0)
        c_uv = self.bi.get((u, v), 0)
        if c_uv == 0:
            return self.p_bi(w, v)
        n1 = self.tri_left.get((u, v), 0)
        lam = self.D * n1 / c_uv
        return max(c_uvw - self.D, 0.0) / c_uv + lam * self.p_bi(w, v)

    def logp(self, w, u, v, order=3):
        if order >= 3:
            p = self.p_tri(w, u, v)
        elif order == 2:
            p = self.p_bi(w, v)
        else:
            p = self.p_cont_uni(w)
        if p <= 0:
            return LOG_FLOOR
        return math.log(p)

    # --- persistence ---
    def to_json(self):
        return {
            "discount": self.D,
            "n_tokens": self.n_tokens,
            "vocab_size": len(self.vocab),
            "uni": dict(self.uni),
            "bi": {" ".join(k): v for k, v in self.bi.items()},
            "tri": {" ".join(k): v for k, v in self.tri.items()},
        }

    @classmethod
    def from_json(cls, data):
        lm = cls(discount=data["discount"])
        lm.n_tokens = data["n_tokens"]
        lm.uni = Counter(data["uni"])
        lm.vocab = set(lm.uni)
        lm.bi = Counter({tuple(k.split(" ")): v for k, v in data["bi"].items()})
        lm.tri = Counter({tuple(k.split(" ")): v for k, v in data["tri"].items()})
        seen_pred = defaultdict(set)
        for (u, w) in lm.bi:
            seen_pred[w].add(u)
        for w, preds in seen_pred.items():
            lm.bi_cont[w] = len(preds)
        seen_ctx = defaultdict(set)
        for (u, v, w) in lm.tri:
            seen_ctx[(v, w)].add(u)
        for (v, w), ctxs in seen_ctx.items():
            lm.tri_cont[(v, w)] = len(ctxs)
        for (u, w) in lm.bi:
            lm.bi_left[u] += 1
        for (u, v, w) in lm.tri:
            lm.tri_left[(u, v)] += 1
        lm._n_bi_types = sum(lm.bi_cont.values())
        lm._n_tri_types = sum(lm.tri_cont.values())
        return lm


def build(train_sub=False, discount=0.75):
    train_lines, train_sub_lines, _dev, _test = get_splits()
    src = train_sub_lines if train_sub else train_lines
    seqs = line_sequences(src)
    lm = NGramLM(discount=discount)
    lm.train(seqs)
    name = "lm_counts_trainsub.json" if train_sub else "lm_counts.json"
    json.dump(lm.to_json(), (HERE / name).open("w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"{name}: {len(seqs)} lines, {lm.n_tokens} tokens, "
          f"vocab {len(lm.vocab)}, bigrams {len(lm.bi)}, trigrams {len(lm.tri)}")
    return lm


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Pārsīg n-gram LM counts")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--train-sub", action="store_true",
                    help="train on train_sub lines (dev tuning) instead of all train lines")
    ap.add_argument("--discount", type=float, default=0.75)
    args = ap.parse_args(argv)
    if args.build:
        build(train_sub=args.train_sub, discount=args.discount)
    else:
        ap.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
