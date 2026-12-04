#!/usr/bin/env python3
"""Character-level fallback decoder for Pārsīg font-mapped Book Pahlavi.

The lexicon-constrained decoder (../decoder.py) can only return words it has
seen in training, so truly unseen (OOV) words score 0% by construction. This
module decodes a raw Text word into transliteration strings directly, with
no lexicon: a beam search over character sequences scored by

    total(word) = align(word) + gamma * logP_char(word)

where align(word) is the SAME pair-HMM max-alignment score the lexicon
decoder uses (v3 map emissions + the same fixed skip probs), and
logP_char(word) is the character n-gram prior from char_lm.py (trained on
TRAIN transliterations only, BOS...EOS inclusive). gamma is tuned on DEV.

Search mirrors decoder.py's trie beam search, with the lexicon trie replaced
by the open alphabet: states are (sign layer, string); transitions are
match-sign-with-char / skip-sign / skip-char (closure within a layer,
strings processed in increasing length order — a string's score is final
once all shorter strings are processed, because skip-char edges always add
exactly one character). States are merged by string (two alignments of the
same string keep the better alignment score; the char prior depends only on
the string, so the merge is exact). Beam width and margin prune per layer.

Single-sign words are NOT decoded here: the main decoder's logogram
posterior owns them (98.3% correct; the char model was never trained on
logograms either). The fallback is invoked for multi-sign words only, and
its candidates are merged into the sentence lattice by eval_fallback.py.

Usage:
    python3 char_decoder.py --word فلاا
    python3 char_decoder.py --word فلاا --topn 10 --gamma 1.5
    python3 char_decoder.py --line "فلاا فقثم ..."
"""
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import decoder as D
from char_lm import CharLM, ALPHABET, BOS, EOS

HERE = Path(__file__).resolve().parent
DEFAULT_MAP = HERE.parent / "codepoint_map_v3.json"
DEFAULT_COUNTS = HERE / "char_counts.json"
EOS_IDX = len(ALPHABET)  # index of EOS in a logp_dist vector


class CharDecoder:
    def __init__(self, emissions, char_lm, gamma=1.0, beam=200, margin=14.0,
                 max_extra=6):
        self.em = emissions
        self.clm = char_lm
        self.gamma = gamma
        self.beam = beam
        self.margin = margin
        self.max_extra = max_extra
        self.order = char_lm.order
        self._log_skip = [math.log(D.p_skip(c)) for c in ALPHABET]
        self._log_1mp = [math.log(1.0 - D.p_skip(c)) for c in ALPHABET]

    def _hist(self, s):
        # last (order-1) chars of BOS + s, as a tuple (the char LM's key)
        return tuple((BOS + s)[-(self.order - 1):])

    def _closure(self, states, max_len):
        """Skip-char closure within one layer.

        states: dict string -> [align, charlp]. Extends each string by one
        skipped char (any alphabet char, at its skip prob + char-LM cost),
        processing strings in increasing length order so a string's score is
        final before it is extended. States more than `margin` below the
        layer best are not extended.
        """
        if not states:
            return states
        best = max(al + self.gamma * cl for al, cl in states.values())
        # bucket states by length; newly reached strings join their bucket.
        # Unlike the lexicon trie (bounded branching), the open alphabet can
        # grow the closure combinatorially when gamma is small (the char-LM
        # term is then too weak to push implausible extensions below the
        # margin), so the closure itself is beam-capped after each length
        # round: keep the top 2*beam states by total score.
        buckets = {}
        for s in states:
            buckets.setdefault(len(s), []).append(s)
        d = min(buckets)
        while d <= max_len:
            for s in list(buckets.get(d, [])):
                cur = states.get(s)
                if cur is None:
                    continue
                al, cl = cur
                if al + self.gamma * cl < best - self.margin:
                    continue
                if d >= max_len:
                    continue
                dist = self.clm.logp_dist(self._hist(s))
                # Per-state extension pruning: only chars within EXT_MARGIN
                # of this state's best skip-char extension are materialised.
                # (A char 10+ log units behind the state's best extension
                # cannot survive the layer prune; this is a search
                # approximation, not a model change.)
                ext = [self._log_skip[ci] + self.gamma * dist[ci]
                       for ci in range(len(ALPHABET))]
                best_ext = max(ext)
                for ci, c in enumerate(ALPHABET):
                    if ext[ci] < best_ext - 10.0:
                        continue
                    ns = s + c
                    nal = al + self._log_skip[ci]
                    ncl = cl + dist[ci]
                    old = states.get(ns)
                    if old is None or nal > old[0]:
                        if old is None:
                            buckets.setdefault(d + 1, []).append(ns)
                        states[ns] = [nal, ncl]
            if len(states) > 2 * self.beam:
                # dropped strings stay in their bucket lists but are skipped
                # on processing (states.get returns None) — no list surgery.
                keep = sorted(states.items(),
                              key=lambda kv: -(kv[1][0] + self.gamma * kv[1][1])
                              )[:2 * self.beam]
                states = dict(keep)
            d += 1
        return states

    def _prune(self, states):
        if len(states) <= self.beam:
            return states
        top = sorted(states.items(),
                     key=lambda kv: -(kv[1][0] + self.gamma * kv[1][1]))[:self.beam]
        return dict(top)

    def decode(self, signs, topn=5):
        """Return [(word, align, char_logp)] top-`topn` by align + gamma*charlp.

        align is the pair-HMM score (no char-LM term); char_logp is
        log P_char(BOS word EOS). The caller combines them with its own
        gamma (the stored pair lets gamma be re-tuned without re-decoding).
        """
        signs = [D.clean_signs(s) for s in signs]
        signs = [s for s in signs if s != ""]
        L = len(signs)
        if L == 0:
            return []
        max_len = L + self.max_extra
        # per-position match scores: log(1-q) + log(1-p) + log emit
        match_add = []
        log_q = []
        for i, cp in enumerate(signs):
            pos = D.posclass(i, L)
            row = self.em.row_for(cp, pos)
            # The map's alphabet (36 chars in v3) is smaller than the
            # linguistic alphabet (41): chars the map never lists (e.g. q,
            # j, o) get the row's floor value — the minimum log-prob in the
            # row, which is what the Dirichlet floor assigns to unlisted
            # chars. This keeps every alphabet char a legal match.
            row_floor = min(row.values())
            q = D.q_skip(cp, pos)
            log_q.append(math.log(q))
            l1mq = math.log(1.0 - q)
            match_add.append([l1mq + self._log_1mp[ci] + row.get(c, row_floor)
                              for ci, c in enumerate(ALPHABET)])
        cur = {"": [0.0, 0.0]}
        cur = self._closure(cur, max_len)
        cur = self._prune(cur)
        for i in range(L):
            nxt = {}
            ma = match_add[i]
            lq = log_q[i]
            for s, (al, cl) in cur.items():
                # skip this sign (string unchanged)
                old = nxt.get(s)
                if old is None or al + lq > old[0]:
                    nxt[s] = [al + lq, cl]
                # match this sign with a char
                if len(s) >= max_len:
                    continue
                dist = self.clm.logp_dist(self._hist(s))
                # Per-state match pruning (same idea as the closure: only
                # chars within 12 log units of this state's best match are
                # materialised).
                mvals = [ma[ci] + self.gamma * dist[ci]
                         for ci in range(len(ALPHABET))]
                best_m = max(mvals)
                for ci, c in enumerate(ALPHABET):
                    if mvals[ci] < best_m - 12.0:
                        continue
                    ns = s + c
                    nal = al + ma[ci]
                    ncl = cl + dist[ci]
                    old = nxt.get(ns)
                    if old is None or nal > old[0]:
                        nxt[ns] = [nal, ncl]
            cur = self._closure(nxt, max_len)
            cur = self._prune(cur)
            if not cur:
                break
        out = []
        for s, (al, cl) in cur.items():
            if not s:
                continue
            dist = self.clm.logp_dist(self._hist(s))
            out.append((s, al, cl + dist[EOS_IDX]))
        out.sort(key=lambda t: -(t[1] + self.gamma * t[2]))
        return out[:topn]


def load_char_lm(path):
    return CharLM.from_json(json.load(open(path, encoding="utf-8")))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Character-level Pahlavi fallback decoder")
    ap.add_argument("--map", default=str(DEFAULT_MAP))
    ap.add_argument("--counts", default=str(DEFAULT_COUNTS))
    ap.add_argument("--word", help="one raw Text word, e.g. فلاا")
    ap.add_argument("--line", help="a full raw Text line (words split on spaces)")
    ap.add_argument("--topn", type=int, default=5)
    ap.add_argument("--gamma", type=float, default=1.0)
    ap.add_argument("--beam", type=int, default=200)
    args = ap.parse_args(argv)

    em = D.Emissions(args.map)
    clm = load_char_lm(args.counts)
    dec = CharDecoder(em, clm, gamma=args.gamma, beam=args.beam)

    def show(signs_word):
        signs = list(D.clean_signs(signs_word))
        res = dec.decode(signs, topn=args.topn)
        print(f"{signs_word}  (signs: {' '.join(signs)})")
        if not res:
            print("  no candidates")
            return
        for w, al, cl in res:
            print(f"  {w:<16} align={al:8.2f}  charlp={cl:8.2f}  "
                  f"final={al + args.gamma * cl:8.2f}")

    if args.word:
        show(args.word)
    elif args.line:
        for w in args.line.split():
            show(w)
    else:
        ap.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
