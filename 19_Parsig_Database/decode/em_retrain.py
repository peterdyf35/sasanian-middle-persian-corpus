#!/usr/bin/env python3
"""EM retraining for the Pārsīg font-mapped decode (step 5 of the roadmap).

Parameterized version of decode_em4.py (v2 recipe), with multi-start
initializations and a soft-EM (forward-backward) variant.

The v2 failure mode: hard (Viterbi) EM from short-word-only init falls into a
local optimum where some sign keys never learn their true first char, because
the init row for a key came from a few short words and the abundant
delta=0 evidence at longer lengths (e.g. 143x abāg -> ج[I]=a, 125x ohrmazd ->
غ[I]=o) was discarded by the backoff rule (only used when a key had NO
short-word evidence at all). Once the Viterbi alignment prefers the wrong
match, the M-step reinforces it forever.

Initializations (--init):
  short   : v2 recipe — short words only (len<=3, delta=0), positional; backoff
            to all-delta=0 counts only for keys with no short-word evidence.
  all0    : positional counts from ALL delta=0 pairs, any length.
  blendA  : short-word counts + A * all-delta=0 counts (A = --blend).
  v2      : warm start from the frozen v2 map's emit probs (smoothed).
  uniform : flat rows (all chars equal).
  randS   : short-word init + Dirichlet noise (seed S).

EM (--em):
  viterbi : hard Viterbi EM, as in decode_em4.py (damped M-step).
  soft    : forward-backward EM (expected match counts), same transition
            structure and fixed skip probs, damped M-step.

Skip probs (fixed, same as v2 unless overridden):
  short vowel 0.35, long vowel 0.08, ʾ 0.10, consonant 0.02;
  extra-sign skip 0.10, word-final aleph 0.50.
  --q-first overrides the skip prob of the FIRST sign only (penalty on
  skipping the first sign); --q overrides the global extra-sign skip prob.

Train data: TRAIN pairs only, from the repo's committed splits_decoder.json.
Test data is never touched here. Dev is used only by the separate eval
script (eval_candidates.py), never for training or init.

Output: model JSON (same schema as decode_em4.py: sign_keys, chars,
emit_probs, emit_counts_last, p_null, q_null, logograms) + run meta.
"""
import argparse
import json
import math
import random
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode")
WORK = Path("/home/hatch/workspace/parsig-recon/em_v3_work")
MAIN_CHARS = set("aābcdčeēfghiījǰklmn oōpqrstuūvwxyzžγδθβʾəš".replace(" ", ""))
SHORT_VOW, LONG_VOW = set("aeiou"), set("āēīōū")
ALPHA = 0.5


def posclass(i, L):
    if L == 1:
        return "S"
    if i == 0:
        return "I"
    if i == L - 1:
        return "F"
    return "M"


def sign_keys(word):
    L = len(word)
    return [(ch, posclass(i, L)) for i, ch in enumerate(word)]


def p0(c):
    if c in SHORT_VOW:
        return 0.35
    if c in LONG_VOW:
        return 0.08
    if c == "ʾ":
        return 0.10
    return 0.02


def q0(s, q=0.10, q_first=None):
    if s == ("ا", "F"):
        return 0.50
    if q_first is not None and s[1] == "I":
        return q_first
    return q


def load_train():
    splits = json.load(open(REPO / "splits_decoder.json", encoding="utf-8"))
    return [tuple(p) for p in splits["train_pairs"]]


def build_pairs(train_pairs):
    """Split train pairs into logograms and EM pairs (same rule as decode_em4)."""
    logograms = Counter()
    em_pairs = []
    for a, b in train_pairs:
        if any(c not in MAIN_CHARS for c in b):
            continue
        if len(a) == 1:
            if len(b) >= 2:
                logograms[(a, b)] += 1
            else:
                em_pairs.append((sign_keys(a), list(b)))
        else:
            em_pairs.append((sign_keys(a), list(b)))
    return em_pairs, logograms


class EM:
    def __init__(self, em_pairs, q=0.10, q_first=None, damp=0.4):
        self.em_pairs = em_pairs
        sign_ids, char_ids = {}, {}

        def sid(k):
            if k not in sign_ids:
                sign_ids[k] = len(sign_ids)
            return sign_ids[k]

        def cid(c):
            if c not in char_ids:
                char_ids[c] = len(char_ids)
            return char_ids[c]

        self.em_id = [([sid(k) for k in sign_keys(a)], [cid(c) for c in b])
                      for a, b in em_pairs]
        self.NS, self.NC = len(sign_ids), len(char_ids)
        self.id2sign = {v: k for k, v in sign_ids.items()}
        self.id2char = {v: c for c, v in char_ids.items()}
        self.p_null = [p0(self.id2char[j]) for j in range(self.NC)]
        # q_null is per sign KEY (position-aware); the first-sign override is
        # applied per occurrence in the DP, not in this table.
        self.q_null = [q0(self.id2sign[i], q=q) for i in range(self.NS)]
        self.q_first = q_first
        self.q = q
        self.damp = damp
        self._set_q_logs(q)
        self.log_p = [math.log(p) for p in self.p_null]
        self.log_1mp = [math.log(1 - p) for p in self.p_null]
        self.P_emit = None
        self.log_emit = None

    def _set_q_logs(self, q):
        self.log_q = [math.log(q0(self.id2sign[i], q=q)) for i in range(self.NS)]
        self.log_1mq = [math.log(1 - q0(self.id2sign[i], q=q)) for i in range(self.NS)]
        if self.q_first is not None:
            self.log_q_first = math.log(self.q_first)
            self.log_1mq_first = math.log(1 - self.q_first)

    def q_of(self, s_idx, pos_in_word):
        """log q and log(1-q) for skipping the sign at position pos_in_word."""
        if self.q_first is not None and pos_in_word == 0:
            return self.log_q_first, self.log_1mq_first
        return self.log_q[s_idx], self.log_1mq[s_idx]

    # ---- initializations ----
    def init_counts(self, mode, blend=0.5, v2_map=None, seed=0):
        NS, NC = self.NS, self.NC
        short = [[ALPHA] * NC for _ in range(NS)]
        alld = [[ALPHA] * NC for _ in range(NS)]
        n_short = n_all = 0
        for sids, cids in self.em_id:
            if len(sids) == len(cids):
                n_all += 1
                for s, c in zip(sids, cids):
                    alld[s][c] += 1
                if len(sids) <= 3:
                    n_short += 1
                    for s, c in zip(sids, cids):
                        short[s][c] += 1
        if mode == "short":
            cnt = [list(r) for r in short]
            for i in range(NS):
                if sum(cnt[i]) <= ALPHA * NC + 1:
                    cnt[i] = list(alld[i])
            print(f"init short: {n_short} short delta=0 pairs (backoff to all-delta=0 where empty)")
        elif mode == "all0":
            cnt = [list(r) for r in alld]
            print(f"init all0: {n_all} delta=0 pairs, any length")
        elif mode == "blend":
            cnt = [[short[i][j] + blend * (alld[i][j] - ALPHA) for j in range(NC)]
                   for i in range(NS)]
            print(f"init blend: short + {blend} * all-delta=0 (short n={n_short}, all n={n_all})")
        elif mode == "v2":
            assert v2_map is not None
            cnt = [[ALPHA] * NC for _ in range(NS)]
            v2 = json.load(open(v2_map, encoding="utf-8"))["map"]
            n_from_v2 = 0
            for i in range(NS):
                cp, pos = self.id2sign[i]
                entry = v2.get(cp, {}).get(pos)
                if entry:
                    n_from_v2 += 1
                    tot = 0.0
                    for ch, p, _c in entry["top"]:
                        cnt[i][self.char_id(ch)] += p * 100.0
                        tot += p * 100.0
                    # unlisted chars keep the ALPHA floor
            print(f"init v2: warm start from frozen v2 map ({n_from_v2}/{NS} keys covered)")
        elif mode == "uniform":
            cnt = [[ALPHA] * NC for _ in range(NS)]
            print("init uniform: flat rows")
        elif mode.startswith("rand"):
            rng = random.Random(seed)
            cnt = [list(r) for r in short]
            for i in range(NS):
                if sum(cnt[i]) <= ALPHA * NC + 1:
                    cnt[i] = list(alld[i])
                for j in range(NC):
                    cnt[i][j] *= math.exp(rng.gauss(0, 0.7))
            print(f"init rand: short-word init + lognormal noise (seed {seed})")
        else:
            raise ValueError(mode)
        return cnt

    def char_id(self, c):
        # chars are indexed in first-seen order; find by reverse map
        if not hasattr(self, "_c2id"):
            self._c2id = {c: j for j, c in self.id2char.items()}
        return self._c2id[c]

    def probs_from(self, cnt):
        return [[v / sum(row) for v in row] for row in cnt]

    def set_emit(self, cnt):
        self.P_emit = self.probs_from(cnt)
        self.log_emit = [[math.log(max(v, 1e-12)) for v in row] for row in self.P_emit]

    # ---- Viterbi (hard) E-step ----
    def viterbi(self, sids, cids):
        m, n = len(sids), len(cids)
        NEG = -1e18
        dp = [[NEG] * (n + 1) for _ in range(m + 1)]
        bp = [[0] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = 0.0
        for i in range(m + 1):
            for j in range(n + 1):
                if i == 0 and j == 0:
                    continue
                best, arg = NEG, -1
                if i > 0 and j > 0:
                    s, c = sids[i - 1], cids[j - 1]
                    _lq, l1mq = self.q_of(s, i - 1)
                    v = dp[i - 1][j - 1] + l1mq + self.log_1mp[c] + self.log_emit[s][c]
                    if v > best:
                        best, arg = v, 0
                if j > 0:
                    v = dp[i][j - 1] + self.log_p[cids[j - 1]]
                    if v > best:
                        best, arg = v, 1
                if i > 0:
                    lq, _ = self.q_of(sids[i - 1], i - 1)
                    v = dp[i - 1][j] + lq
                    if v > best:
                        best, arg = v, 2
                dp[i][j] = best
                bp[i][j] = arg
        i, j = m, n
        matches = []
        while i > 0 or j > 0:
            a = bp[i][j]
            if a == 0:
                matches.append((i - 1, j - 1))
                i -= 1
                j -= 1
            elif a == 1:
                j -= 1
            else:
                i -= 1
        return dp[m][n], matches

    # ---- forward-backward (soft) E-step ----
    def forward_backward(self, sids, cids):
        """Expected match counts for one pair. Returns (loglik, {(si,ci): post})."""
        m, n = len(sids), len(cids)
        NEG = -1e18
        # forward in log space
        la = [[NEG] * (n + 1) for _ in range(m + 1)]
        la[0][0] = 0.0
        for i in range(m + 1):
            for j in range(n + 1):
                if i == 0 and j == 0:
                    continue
                terms = []
                if i > 0 and j > 0:
                    s, c = sids[i - 1], cids[j - 1]
                    _lq, l1mq = self.q_of(s, i - 1)
                    terms.append(la[i - 1][j - 1] + l1mq + self.log_1mp[c] + self.log_emit[s][c])
                if j > 0:
                    terms.append(la[i][j - 1] + self.log_p[cids[j - 1]])
                if i > 0:
                    lq, _ = self.q_of(sids[i - 1], i - 1)
                    terms.append(la[i - 1][j] + lq)
                mx = max(terms)
                la[i][j] = mx + math.log(sum(math.exp(t - mx) for t in terms)) if mx > NEG / 2 else NEG
        loglik = la[m][n]
        # backward
        lb = [[NEG] * (n + 1) for _ in range(m + 1)]
        lb[m][n] = 0.0
        for i in range(m, -1, -1):
            for j in range(n, -1, -1):
                if i == m and j == n:
                    continue
                terms = []
                if i < m and j < n:
                    s, c = sids[i], cids[j]
                    _lq, l1mq = self.q_of(s, i)
                    terms.append(l1mq + self.log_1mp[c] + self.log_emit[s][c] + lb[i + 1][j + 1])
                if j < n:
                    terms.append(self.log_p[cids[j]] + lb[i][j + 1])
                if i < m:
                    lq, _ = self.q_of(sids[i], i)
                    terms.append(lq + lb[i + 1][j])
                if not terms:
                    continue
                mx = max(terms)
                lb[i][j] = mx + math.log(sum(math.exp(t - mx) for t in terms))
        post = {}
        for i in range(m):
            for j in range(n):
                s, c = sids[i], cids[j]
                _lq, l1mq = self.q_of(s, i)
                lp = (la[i][j] + l1mq + self.log_1mp[c] + self.log_emit[s][c]
                      + lb[i + 1][j + 1] - loglik)
                p = math.exp(lp) if lp > -700 else 0.0
                if p > 1e-9:
                    post[(s, c)] = post.get((s, c), 0.0) + p
        return loglik, post

    def run(self, init_cnt, niter=15, em_mode="viterbi", verbose=True, anneal=False):
        self.set_emit(init_cnt)
        NS, NC = self.NS, self.NC
        history = []
        for it in range(niter):
            # deterministic annealing: start strict (high smoothing, cheap
            # matches forced by low skip prob) and relax to the v2 values,
            # so the model cannot lock into a zero-emission trap early.
            if anneal and niter > 1:
                frac = it / (niter - 1)
                alpha_t = 2.0 * (0.5 / 2.0) ** frac
                self._set_q_logs(0.02 + (self.q - 0.02) * frac)
            else:
                alpha_t = ALPHA
            cnt = [[alpha_t] * NC for _ in range(NS)]
            total_score = 0.0
            nmatch = 0
            t0 = time.time()
            for sids, cids in self.em_id:
                if em_mode == "viterbi":
                    sc, matches = self.viterbi(sids, cids)
                    total_score += sc
                    nmatch += len(matches)
                    for si, ci in matches:
                        cnt[sids[si]][cids[ci]] += 1
                else:  # soft
                    ll, post = self.forward_backward(sids, cids)
                    total_score += ll
                    for (s, c), p in post.items():
                        cnt[s][c] += p
                        nmatch += p
            P_new = self.probs_from(cnt)
            self.P_emit = [[self.damp * self.P_emit[i][j] + (1 - self.damp) * P_new[i][j]
                            for j in range(NC)] for i in range(NS)]
            self.P_emit = [[v / sum(row) for v in row] for row in self.P_emit]
            self.log_emit = [[math.log(max(v, 1e-12)) for v in row] for row in self.P_emit]
            wsum = tot = 0.0
            for i in range(NS):
                row = cnt[i]
                t = sum(row) - alpha_t * NC
                if t < 30:
                    continue
                top = (max(row) - alpha_t) / t if t > 0 else 0
                wsum += top * t
                tot += t
            mean_top1 = wsum / tot if tot else 0.0
            history.append((total_score, mean_top1))
            if verbose:
                print(f"iter {it + 1}: score={total_score:.0f} "
                      f"matches={nmatch:.0f} meanTop1={mean_top1:.3f} ({time.time() - t0:.0f}s)")
        return history


def model_to_map_json(model, out_path, meta_extra=None):
    """Convert a model dict (decode_em4 schema) to a codepoint_map.json."""
    import ast
    chars = model["chars"]
    probs = model["emit_probs"]
    counts = model["emit_counts_last"]
    entries = {}
    for i, k in enumerate(model["sign_keys"]):
        inner, _ = k.rsplit("|", 1)
        cp, pos = ast.literal_eval(inner)
        row = probs[i]
        cnt = counts[i]
        n = sum(cnt) - 0.5 * len(chars)
        top = sorted(((row[j], chars[j], cnt[j] - 0.5) for j in range(len(chars))),
                     reverse=True)[:5]
        entries.setdefault(cp, {})[pos] = {
            "n_alignments": int(round(n)),
            "top": [[ch, round(float(p), 3), int(round(c))] for p, ch, c in top],
        }
    out = {"meta": dict(model.get("meta", {})), "map": entries,
           "logograms": {k.replace("|", " -> ") if " -> " not in k else k: v
                         for k, v in model.get("logograms", {}).items()}}
    if meta_extra:
        out["meta"].update(meta_extra)
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)
    return out


def main():
    ap = argparse.ArgumentParser(description="Retrain the Pārsīg EM with multi-start inits")
    ap.add_argument("--init", default="short",
                    choices=["short", "all0", "blend", "v2", "uniform", "rand"])
    ap.add_argument("--blend", type=float, default=0.5)
    ap.add_argument("--em", default="viterbi", choices=["viterbi", "soft"])
    ap.add_argument("--q", type=float, default=0.10)
    ap.add_argument("--q-first", type=float, default=None)
    ap.add_argument("--iters", type=int, default=15)
    ap.add_argument("--damp", type=float, default=0.4)
    ap.add_argument("--anneal", action="store_true",
                    help="deterministic annealing: alpha 2.0->0.5, q 0.02->q over iterations")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True, help="model JSON output path")
    ap.add_argument("--map-out", default=None, help="optional codepoint_map JSON output")
    args = ap.parse_args()

    t0 = time.time()
    train_pairs = load_train()
    em_pairs, logograms = build_pairs(train_pairs)
    print(f"train pairs={len(train_pairs)} EM pairs={len(em_pairs)} "
          f"logograms={len(logograms)}")
    em = EM(em_pairs, q=args.q, q_first=args.q_first, damp=args.damp)
    init_cnt = em.init_counts(args.init, blend=args.blend,
                              v2_map=str(REPO / "codepoint_map.json")
                              if args.init == "v2" else None,
                              seed=args.seed)
    history = em.run(init_cnt, niter=args.iters, em_mode=args.em, anneal=args.anneal)
    # final counts = one more E-step's counts (for the map's n_alignments)
    cnt = [[ALPHA] * em.NC for _ in range(em.NS)]
    for sids, cids in em.em_id:
        if args.em == "viterbi":
            _sc, matches = em.viterbi(sids, cids)
            for si, ci in matches:
                cnt[sids[si]][cids[ci]] += 1
        else:
            _ll, post = em.forward_backward(sids, cids)
            for (s, c), p in post.items():
                cnt[s][c] += p
    model = {
        "sign_keys": ["%s|%s" % (k[0], k[1]) for k in [em.id2sign[i] for i in range(em.NS)]],
        "chars": [em.id2char[j] for j in range(em.NC)],
        "emit_probs": em.P_emit,
        "emit_counts_last": cnt,
        "p_null": em.p_null,
        "q_null": em.q_null,
        "logograms": {f"{s} -> {w}": n for (s, w), n in logograms.items()},
        "meta": {"init": args.init, "blend": args.blend, "em": args.em,
                 "q": args.q, "q_first": args.q_first, "iters": args.iters,
                 "damp": args.damp, "seed": args.seed, "anneal": args.anneal,
                 "score_first": history[0][0], "score_last": history[-1][0],
                 "mean_top1_last": history[-1][1],
                 "history": [[round(s, 1), round(t, 3)] for s, t in history]},
    }
    json.dump(model, open(args.out, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"saved model {args.out} ({time.time() - t0:.0f}s total)")
    if args.map_out:
        model_to_map_json(model, args.map_out,
                          meta_extra={"candidate": Path(args.out).stem})
        print(f"saved map {args.map_out}")
    print("=== learned map (top-1 >= 0.3 or n>=30 keys, first-char-relevant) ===")
    for i in range(em.NS):
        k = em.id2sign[i]
        row = em.P_emit[i]
        n = sum(cnt[i]) - ALPHA * em.NC
        if n < 30:
            continue
        top = sorted(((row[j], em.id2char[j]) for j in range(em.NC)), reverse=True)[:3]
        if top[0][0] >= 0.3:
            print(f"  {k[0]!r} [{k[1]}] n={int(n)}: " +
                  ", ".join(f"{c}={p:.2f}" for p, c in top))


if __name__ == "__main__":
    main()
