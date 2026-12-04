#!/usr/bin/env python3
"""Lexicon-constrained decoder for Pārsīg font-mapped Book Pahlavi Text words.

Given one raw Text word (a codepoint sequence, as stored in the Pārsīg
extraction), return the most likely transliteration word(s) from a candidate
lexicon.

Scoring: for each candidate word, the score is the max over monotonic
alignments of the pair-HMM score from the decode step (emission probs from
``codepoint_map_v3.json`` (frozen main map; v2 kept in ``codepoint_map.json``)
+ fixed skip probs), plus a unigram prior::

    score(word) = max_align [ sum log P(signs | word) ] + lam * log P(word)

The max-alignment search is a beam search over a trie of the lexicon, so all
candidates are scored in one pass (no per-candidate Viterbi).

Emission table: built from the committed ``codepoint_map_v3.json`` (frozen
main map since 2026-12-05; v2 kept in ``codepoint_map.json`` as fallback)
(top-5 chars per (codepoint, position) key). Characters outside a key's top-5 get a
Dirichlet-style floor 0.5 / (n_alignments + 0.5 * A), A = alphabet size, and
each row is renormalised. Keys never seen in training fall back to another
position of the same codepoint, then to uniform.

Skip probs (same fixed values as the EM step): short vowel 0.35, long vowel
0.08, consonant 0.02; extra-sign skip 0.10, word-final aleph 0.50. A match
also carries the (1-q)(1-p) factors of the pair-HMM scoring.

One-sign words are special: the char-alignment model was never trained on
logograms (a single sign writing a whole word), so they are decoded from the
recorded single-sign posterior P(word | sign) — the logogram table plus the
EM's single-sign 1-char alignments — instead of the trie search.

Usage:
    python3 decoder.py --lexicon lexicon_train.json --word فلاا
    python3 decoder.py --lexicon lexicon_train.json --line "فلاا فقثم : ..."
    python3 decoder.py --lexicon lexicon_train.json --word فلاا --topn 10 --lam 1.0
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MAP = HERE / "codepoint_map_v3.json"  # frozen main map (2026-12-05); v2 kept in codepoint_map.json
DEFAULT_LEXICON = HERE / "lexicon_train.json"

SHORT_VOW = set("aeiouə")
LONG_VOW = set("āēīōū")


def p_skip(c):
    """Probability that transliteration char c is unwritten (skipped)."""
    if c in SHORT_VOW:
        return 0.35
    if c in LONG_VOW:
        return 0.08
    if c == "ʾ":
        return 0.10
    return 0.02


def q_skip(cp, pos):
    """Probability that a sign is extra (skipped)."""
    if cp == "ا" and pos == "F":
        return 0.50
    return 0.10


def posclass(i, L):
    if L == 1:
        return "S"
    if i == 0:
        return "I"
    if i == L - 1:
        return "F"
    return "M"


def clean_signs(s):
    """Strip ZWNJ / tatweel shaping noise from a raw Text word."""
    return s.replace("\u200c", "").replace("\u0640", "")


class Emissions:
    """Position-aware emission table built from codepoint_map.json."""

    def __init__(self, map_path):
        data = json.load(open(map_path, encoding="utf-8"))
        self.alphabet = set()
        for cp, poss in data["map"].items():
            for pos, entry in poss.items():
                for ch, _p, _c in entry["top"]:
                    self.alphabet.add(ch)
        # keep the alphabet to the transliteration inventory that actually
        # occurs in the map (37 chars after the š fix)
        self.alphabet = sorted(self.alphabet)
        self.A = len(self.alphabet)
        self.log_emit = {}   # (cp, pos) -> {char: log prob}
        self.top1 = {}       # (cp, pos) -> (char, prob)
        self.by_codepoint = {}
        for cp, poss in data["map"].items():
            for pos, entry in poss.items():
                n = max(entry["n_alignments"], 1)
                floor = 0.5 / (n + 0.5 * self.A)
                row = {}
                listed = {}
                for ch, p, _c in entry["top"]:
                    # map probs are rounded to 3 decimals; a true 0.0004
                    # rounds to 0.0 — clamp so log() never sees zero.
                    listed[ch] = max(p, 1e-6)
                total = sum(listed.values()) + floor * (self.A - len(listed))
                for ch in self.alphabet:
                    row[ch] = math.log(max(listed.get(ch, floor), 1e-9) / total)
                self.log_emit[(cp, pos)] = row
                best = max(entry["top"], key=lambda t: t[1])
                self.top1[(cp, pos)] = (best[0], best[1])
                self.by_codepoint.setdefault(cp, {})[pos] = row
        # fallback rows
        self.uniform = {ch: math.log(1.0 / self.A) for ch in self.alphabet}
        self.fallback_used = 0
        # Single-sign posterior P(word | sign), used for one-sign words.
        # The char-alignment model was never trained on logograms (single sign
        # writing a whole multi-char word — they were excluded from the EM),
        # so for one-sign words the recorded readings are the correct model:
        #   mass(word) = logogram-table count + EM single-sign 1-char counts
        #   P(word | sign) = mass(word) / sum(mass)
        # This is built from TRAIN data only (the logogram table and the EM
        # counts both come from train pairs).
        mass = {}
        for key, cnt in data.get("logograms", {}).items():
            sign, word = key.split(" -> ")
            mass.setdefault(sign, Counter())[word] += cnt
        for cp, poss in data["map"].items():
            if "S" in poss:
                for ch, _p, c in poss["S"]["top"]:
                    if c > 0:
                        mass.setdefault(cp, Counter())[ch] += c
        self.single_posterior = {}
        for sign, counts in mass.items():
            total = sum(counts.values())
            self.single_posterior[sign] = sorted(
                ((math.log(c / total), w) for w, c in counts.items()),
                reverse=True)

    def row_for(self, cp, pos):
        row = self.log_emit.get((cp, pos))
        if row is not None:
            return row
        self.fallback_used += 1
        alt = self.by_codepoint.get(cp)
        if alt:
            # same codepoint, another position: prefer the most frequent one
            for p in ("M", "I", "F", "S"):
                if p in alt:
                    return alt[p]
        return self.uniform

    def greedy(self, signs):
        """Greedy top-1 decode (the previous step's baseline rule)."""
        L = len(signs)
        out = []
        for i, cp in enumerate(signs):
            row = self.row_for(cp, posclass(i, L))
            out.append(max(row.items(), key=lambda kv: kv[1])[0])
        return "".join(out)


class Trie:
    """Lexicon trie. nodes: children dict, word (terminal), count."""

    def __init__(self, lexicon):
        self.children = [{}]
        self.word = [None]
        self.count = [0]
        self.depth = [0]
        self.max_depth = 0
        self.total = sum(lexicon.values())
        for w, c in lexicon.items():
            node = 0
            for ch in w:
                nxt = self.children[node].get(ch)
                if nxt is None:
                    nxt = len(self.children)
                    self.children[node][ch] = nxt
                    self.children.append({})
                    self.word.append(None)
                    self.count.append(0)
                    self.depth.append(self.depth[node] + 1)
                node = nxt
            self.word[node] = w
            self.count[node] = c
            if self.depth[node] > self.max_depth:
                self.max_depth = self.depth[node]

    def log_prior(self, word, node):
        return math.log(self.count[node] / self.total)


class Decoder:
    def __init__(self, emissions, trie, lam=1.0, beam=300, margin=14.0):
        self.em = emissions
        self.trie = trie
        self.lam = lam
        self.beam = beam
        self.margin = margin
        self._log_skip = {c: math.log(p_skip(c)) for c in emissions.alphabet}
        self._log_1mp = {c: math.log(1.0 - p_skip(c)) for c in emissions.alphabet}

    def decode(self, signs, topn=5, topm=50):
        """Return [(word, align_score, final_score)] top-`topn` by final score.

        `topm` bounds how many distinct terminal words are kept for ranking.
        """
        signs = [clean_signs(s) for s in signs]
        signs = [s for s in signs if s != ""]
        L = len(signs)
        if L == 0:
            return []
        # One-sign words: the char-alignment model was never trained on
        # logograms, so use the recorded single-sign posterior P(word | sign)
        # (logogram table + EM single-sign 1-char counts). The posterior
        # already encodes frequency, so no extra prior term is added.
        if L == 1 and signs[0] in self.em.single_posterior:
            post = self.em.single_posterior[signs[0]]
            return [(w, lp, lp) for lp, w in post[:topn]]
        # precompute per-sign match scores: match_log[i][char], skip-sign log
        match_log = []
        log_q = []
        log_1mq = []
        for i, cp in enumerate(signs):
            pos = posclass(i, L)
            row = self.em.row_for(cp, pos)
            q = q_skip(cp, pos)
            log_q.append(math.log(q))
            log_1mq.append(math.log(1.0 - q))
            match_log.append({c: log_1mq[-1] + self._log_1mp[c] + row[c]
                              for c in self.em.alphabet})
        children = self.trie.children
        # layer states: dict node -> best align score
        cur = {0: 0.0}
        cur = self._closure(cur, 0)
        cur = self._prune(cur)
        for i in range(L):
            nxt = {}
            ml = match_log[i]
            lq = log_q[i]
            for node, sc in cur.items():
                # skip this sign (stay at node)
                v = sc + lq
                if v > nxt.get(node, -1e18):
                    nxt[node] = v
                # match this sign with a child char
                for ch, child in children[node].items():
                    v = sc + ml.get(ch, -1e18)
                    if v > nxt.get(child, -1e18):
                        nxt[child] = v
            cur = self._closure(nxt, i + 1)
            cur = self._prune(cur)
            if not cur:
                break
        # terminals at the final layer (words that ended at or before L signs)
        cands = []
        for node, sc in cur.items():
            w = self.trie.word[node]
            if w is not None:
                final = sc + self.lam * self.trie.log_prior(w, node)
                cands.append((w, sc, final))
        cands.sort(key=lambda t: -t[2])
        return cands[:topn]

    def _closure(self, states, layer):
        """Skip-char closure within one layer.

        Process nodes in increasing trie-depth order: a node's score is final
        once all shallower nodes have been processed, because skip-char edges
        always go to a strictly deeper node. Newly reached nodes join the
        iteration at their own depth level.
        """
        if not states:
            return states
        children = self.trie.children
        depth = self.trie.depth
        best = max(states.values())
        # bucket states by depth once (avoid rescanning the dict per level);
        # nodes added at level d-1 join bucket d before it is processed.
        buckets = [[] for _ in range(self.trie.max_depth + 1)]
        for n in states:
            buckets[depth[n]].append(n)
        for d in range(len(buckets)):
            for node in buckets[d]:
                sc = states.get(node)
                if sc is None or sc < best - self.margin:
                    continue
                for ch, child in children[node].items():
                    v = sc + self._log_skip.get(ch, math.log(0.02))
                    if v > states.get(child, -1e18) and v > best - self.margin:
                        if child not in states:
                            buckets[depth[child]].append(child)
                        states[child] = v
        return states

    def _prune(self, states):
        if len(states) <= self.beam:
            return states
        top = sorted(states.items(), key=lambda kv: -kv[1])[: self.beam]
        return dict(top)


def load_lexicon(path):
    return {w: int(c) for w, c in json.load(open(path, encoding="utf-8")).items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lexicon-constrained Pahlavi decoder")
    ap.add_argument("--map", default=str(DEFAULT_MAP))
    ap.add_argument("--lexicon", default=str(DEFAULT_LEXICON))
    ap.add_argument("--word", help="one raw Text word, e.g. فلاا")
    ap.add_argument("--line", help="a full raw Text line (words split on spaces)")
    ap.add_argument("--topn", type=int, default=5)
    ap.add_argument("--lam", type=float, default=1.0)
    ap.add_argument("--beam", type=int, default=300)
    args = ap.parse_args(argv)

    em = Emissions(args.map)
    trie = Trie(load_lexicon(args.lexicon))
    dec = Decoder(em, trie, lam=args.lam, beam=args.beam)

    def show(signs_word):
        signs = list(clean_signs(signs_word))
        res = dec.decode(signs, topn=args.topn)
        print(f"{signs_word}  (signs: {' '.join(signs)})")
        if not res:
            print("  no candidates")
            return
        for w, asc, fin in res:
            print(f"  {w:<16} align={asc:8.2f}  final={fin:8.2f}")
        print(f"  greedy top-1: {em.greedy(signs)}")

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
