#!/usr/bin/env python3
"""Sentence-level rescoring of the frozen Pārsīg decoder with a word n-gram LM.

For each line, take the frozen decoder's top-K candidates per word (K=10,
λ=0.5, train lexicon for test / train_sub lexicon for dev) and pick the best
word sequence with Viterbi over the candidate lattice:

    total = sum_i [ base_i(w_i) + beta * log P_LM(w_i | w_{i-2}, w_{i-1}) ]

where base_i is the decoder's final score (alignment + λ·unigram prior, or
the single-sign posterior log-prob for one-sign words). beta, the LM order
and the KN discount D are tuned on DEV lines only, never on test.

The decoder, map, lexicons and split are FROZEN (commit c8f5cfc48); this
script only reads them. Test lines' true Transcriptions are used ONLY for
scoring, never for training or tuning.

Usage:
    python3 rescore.py --decode-dev --decode-test   # decode + cache candidates
    python3 rescore.py --tune                      # grid-search beta/D/order on dev
    python3 rescore.py --eval --beta 1.0 --order 3 --discount 0.75
    python3 rescore.py --line "فلاا فقثم : ..."   # CLI: rescored reading
    python3 rescore.py --line "..." --beta 1.0 --show-lattice
"""
import argparse
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import decoder as D
import build_lexicon as B
from ngram_lm import NGramLM, get_splits, line_sequences, BOS, LOG_FLOOR

HERE = Path(__file__).resolve().parent
DECODE_DIR = HERE.parent
TOPK = 10

LING = set("aābcdčeēfghiījǰklmn oōpqrstuūvwxyzžγδθβʾəš".replace(" ", ""))
SHORT_VOW = set("aeiou")


def strip_short_vowels(s):
    return "".join(c for c in s if c not in SHORT_VOW)


def is_ling(b):
    return all(c in LING for c in b)


def line_pairs(ln):
    """(signs, true) pairs for one line, in order.

    Replicates build_lexicon.pairs_of exactly: pairs whose Text word is
    empty or carries editorial marks (# % { } [ ] \\ ^ ( )) are dropped, so
    the rebuilt line pairs are byte-identical to splits_decoder.json.
    """
    tw = B.text_words(ln["text"])
    cw = B.clean_trc(ln["trc"])
    if len(tw) != len(cw):
        return None
    return [(a, b) for a, b in zip(tw, cw)
            if a != "" and b != "" and not B.is_editorial_tw(a)]


def decode_lines(lines, lex_path, lam=0.5, topk=TOPK, label=""):
    """Decode every word of every line; return cached candidate records."""
    em = D.Emissions(DECODE_DIR / "codepoint_map.json")
    dec = D.Decoder(em, D.Trie(D.load_lexicon(lex_path)), lam=lam)
    out = []
    n_empty = 0
    t0 = time.time()
    for li, ln in enumerate(lines):
        pairs = line_pairs(ln)
        if pairs is None:
            continue
        rec = {"line_idx": li, "pairs": []}
        for signs_str, true in pairs:
            signs = list(D.clean_signs(signs_str))
            res = dec.decode(signs, topn=topk)
            cands = [[w, asc, fin] for w, asc, fin in res]
            if not cands:
                n_empty += 1
                g = em.greedy(signs)
                cands = [[g, -25.0, -25.0]]  # fallback: greedy only
            rec["pairs"].append({"signs": signs_str, "true": true, "cands": cands})
        out.append(rec)
    print(f"decoded {label}: {len(out)} lines, {sum(len(r['pairs']) for r in out)} "
          f"words, {n_empty} empty-candidate fallbacks, {time.time()-t0:.0f}s")
    return out


def viterbi(cands_per_word, lm, beta, order=3, residual=False):
    """Best word sequence through the candidate lattice. Returns (words, score).

    Backpointer DP: state at position i is (w_{i-1}, w_i);
    bp[i][(w_{i-1}, w_i)] = w_{i-2}. If residual=True, the LM term is
    log P_LM(w|context) - log P_uni(w): the decoder's base score already
    carries the unigram prior (lambda term), so only the *contextual* part
    of the LM should be added — otherwise the unigram prior is
    double-counted and frequent words are systematically over-promoted.
    """
    n = len(cands_per_word)
    if n == 0:
        return [], 0.0
    uni_total = max(lm.n_tokens, 1)

    def lm_term(w, u, v):
        lp = lm.logp(w, u, v, order=order)
        if residual:
            pu = lm.uni.get(w, 0) / uni_total
            # Unseen word: logp is LOG_FLOOR and log(pu) is LOG_FLOOR too,
            # so the residual is ~0 — no LM signal either way (safe default).
            lp -= math.log(pu) if pu > 0 else LOG_FLOOR
        return lp

    dp = {}
    for w, _a, fin in cands_per_word[0]:
        dp[(BOS, w)] = fin + beta * lm_term(w, BOS, BOS)
    bps = []  # bps[i] maps state (w_i, w_{i+1}) -> w_{i-1}, for i = 0..n-2
    for i in range(1, n):
        ndp = {}
        bp = {}
        for (u, v), sc in dp.items():
            for w, _a, fin in cands_per_word[i]:
                ns = sc + fin + beta * lm_term(w, u, v)
                key = (v, w)
                if key not in ndp or ns > ndp[key]:
                    ndp[key] = ns
                    bp[key] = u
        dp = ndp
        bps.append(bp)
    (u, v), best = max(dp.items(), key=lambda kv: kv[1])
    # reconstruct: state (u, v) = (w_{n-2}, w_{n-1}); walk back
    seq = [v, u]
    cu, cv = u, v
    for bp in reversed(bps):
        prev = bp[(cu, cv)]
        seq.append(prev)
        cu, cv = prev, cu
    seq = [w for w in reversed(seq) if w != BOS]
    return seq, best


def evaluate(records, lm, beta, order=3, lex_set=None, residual=False):
    """Word exact@1 with and without LM on linguistic positions only."""
    n = d1 = l1 = top5 = 0
    n_seen = d1_seen = l1_seen = 0
    n_unseen = d1_unseen = l1_unseen = 0
    changed = changed_right = changed_wrong = 0
    examples = []  # (signs, true, base_pick, lm_pick) where LM changed the pick
    for rec in records:
        pairs = rec["pairs"]
        cands = [p["cands"] for p in pairs]
        lm_words, _ = viterbi(cands, lm, beta, order=order, residual=residual)
        for p, lw in zip(pairs, lm_words):
            true = p["true"]
            if not is_ling(true):
                continue
            base_pick = p["cands"][0][0]
            top5_words = [c[0] for c in p["cands"][:5]]
            n += 1
            seen = lex_set is not None and true in lex_set
            if seen:
                n_seen += 1
            else:
                n_unseen += 1
            if base_pick == true:
                d1 += 1
                if seen:
                    d1_seen += 1
                else:
                    d1_unseen += 1
            if lw == true:
                l1 += 1
                if seen:
                    l1_seen += 1
                else:
                    l1_unseen += 1
            if true in top5_words:
                top5 += 1
            if lw != base_pick:
                changed += 1
                if lw == true:
                    changed_right += 1
                elif base_pick == true:
                    changed_wrong += 1
                if len(examples) < 400:
                    examples.append((p["signs"], true, base_pick, lw))
    return {
        "n": n, "base_exact1": d1 / n, "lm_exact1": l1 / n,
        "top5": top5 / n,
        "seen_n": n_seen, "seen_base": (d1_seen / n_seen if n_seen else None),
        "seen_lm": (l1_seen / n_seen if n_seen else None),
        "unseen_n": n_unseen, "unseen_base": (d1_unseen / n_unseen if n_unseen else None),
        "unseen_lm": (l1_unseen / n_unseen if n_unseen else None),
        "changed": changed, "changed_right": changed_right,
        "changed_wrong": changed_wrong,
        "examples": examples,
    }


def load_lm(counts_path, discount):
    lm = NGramLM.from_json(json.load(open(counts_path, encoding="utf-8")))
    lm.D = discount
    return lm


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rescore the Pārsīg decoder with an n-gram LM")
    ap.add_argument("--decode-dev", action="store_true")
    ap.add_argument("--decode-test", action="store_true")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--eval", action="store_true")
    ap.add_argument("--beta", type=float, default=1.0)
    ap.add_argument("--order", type=int, default=3, choices=(1, 2, 3))
    ap.add_argument("--discount", type=float, default=0.75)
    ap.add_argument("--residual", action="store_true",
                    help="use contextual-residual LM term (logP_LM - logP_uni)")
    ap.add_argument("--line", help="raw Text line to decode + rescore")
    ap.add_argument("--show-lattice", action="store_true")
    args = ap.parse_args(argv)

    train_lines, train_sub_lines, dev_lines, test_lines = get_splits()

    if args.decode_dev:
        recs = decode_lines(dev_lines, DECODE_DIR / "lexicon_train_sub.json",
                            label="dev")
        json.dump(recs, (HERE / "candidates_dev.json").open("w", encoding="utf-8"),
                  ensure_ascii=False)
    if args.decode_test:
        recs = decode_lines(test_lines, DECODE_DIR / "lexicon_train.json",
                            label="test")
        json.dump(recs, (HERE / "candidates_test.json").open("w", encoding="utf-8"),
                  ensure_ascii=False)
    if args.decode_dev or args.decode_test:
        return 0

    if args.line:
        lm = load_lm(HERE / "lm_counts.json", args.discount)
        em = D.Emissions(DECODE_DIR / "codepoint_map.json")
        dec = D.Decoder(em, D.Trie(D.load_lexicon(DECODE_DIR / "lexicon_train.json")),
                        lam=0.5)
        cands = []
        for w in args.line.split():
            signs = list(D.clean_signs(w))
            res = dec.decode(signs, topn=TOPK)
            cands.append([[cw, asc, fin] for cw, asc, fin in res] or
                         [[em.greedy(signs), -25.0, -25.0]])
            if args.show_lattice:
                print(f"{w}: " + ", ".join(f"{cw}({fin:.1f})" for cw, _, fin in cands[-1][:5]))
        words, score = viterbi(cands, lm, args.beta, order=args.order,
                               residual=args.residual)
        print("base : " + " ".join(c[0][0] for c in cands))
        print("LM   : " + " ".join(words))
        return 0

    if args.tune:
        dev_recs = json.load(open(HERE / "candidates_dev.json", encoding="utf-8"))
        lex_sub = set(D.load_lexicon(DECODE_DIR / "lexicon_train_sub.json"))
        lm = load_lm(HERE / "lm_counts_trainsub.json", 0.75)
        n_dev = sum(1 for r in dev_recs for p in r["pairs"] if is_ling(p["true"]))
        print(f"DEV tuning (n={n_dev} linguistic words; base exact@1 is beta=0)")
        # oracle ceiling: true word in the top-10 candidate list
        oracle = sum(1 for r in dev_recs for p in r["pairs"]
                     if is_ling(p["true"]) and
                     p["true"] in [c[0] for c in p["cands"]])
        print(f"oracle ceiling (true word in top-10): {oracle}/{n_dev} = "
              f"{oracle / n_dev:.4f}")
        results = []
        for order in (2, 3):
            for disc in (0.1, 0.5, 0.75):
                lm.D = disc
                for beta in (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0):
                    m = evaluate(dev_recs, lm, beta, order=order, lex_set=lex_sub)
                    print(f"  raw order={order} D={disc} beta={beta}: "
                          f"dev lm_exact1={m['lm_exact1']:.4f} "
                          f"(base {m['base_exact1']:.4f}) "
                          f"changed={m['changed']} +{m['changed_right']}/-{m['changed_wrong']}")
                    results.append((m["lm_exact1"], order, disc, beta, False, m))
        for order in (2, 3):
            for disc in (0.1, 0.5):
                lm.D = disc
                for beta in (0.1, 0.2, 0.3, 0.5, 1.0, 2.0):
                    m = evaluate(dev_recs, lm, beta, order=order, lex_set=lex_sub,
                                 residual=True)
                    print(f"  RES order={order} D={disc} beta={beta}: "
                          f"dev lm_exact1={m['lm_exact1']:.4f} "
                          f"(base {m['base_exact1']:.4f}) "
                          f"changed={m['changed']} +{m['changed_right']}/-{m['changed_wrong']}")
                    results.append((m["lm_exact1"], order, disc, beta, True, m))
        results.sort(key=lambda t: -t[0])
        best_acc, order, disc, beta, residual, m = results[0]
        print(f"BEST on dev: {'residual' if residual else 'raw'} order={order} "
              f"D={disc} beta={beta} dev exact@1={best_acc:.4f} "
              f"(base {m['base_exact1']:.4f})")
        json.dump({"best": {"order": order, "discount": disc, "beta": beta,
                            "residual": residual,
                            "dev_lm_exact1": m["lm_exact1"],
                            "dev_base_exact1": m["base_exact1"],
                            "oracle_top10": oracle / n_dev},
                   "grid": [{"acc": a, "order": o, "discount": d, "beta": b,
                             "residual": r} for a, o, d, b, r, _ in results]},
                  (HERE / "tune_dev.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        return 0

    if args.eval:
        test_recs = json.load(open(HERE / "candidates_test.json", encoding="utf-8"))
        lex_train = set(D.load_lexicon(DECODE_DIR / "lexicon_train.json"))
        lm = load_lm(HERE / "lm_counts.json", args.discount)
        m = evaluate(test_recs, lm, args.beta, order=args.order, lex_set=lex_train,
                     residual=args.residual)
        print(f"TEST ({'residual' if args.residual else 'raw'} order={args.order} "
              f"D={args.discount} beta={args.beta}):")
        print(f"  n={m['n']}  base exact@1={m['base_exact1']:.4f}  "
              f"LM exact@1={m['lm_exact1']:.4f}  top5={m['top5']:.4f}")
        print(f"  seen n={m['seen_n']}: base={m['seen_base']:.4f} LM={m['seen_lm']:.4f}")
        print(f"  unseen n={m['unseen_n']}: base={m['unseen_base']:.4f} LM={m['unseen_lm']:.4f}")
        print(f"  LM changed {m['changed']} picks: +{m['changed_right']} right, "
              f"-{m['changed_wrong']} wrong")
        json.dump({k: v for k, v in m.items() if k != "examples"},
                  (HERE / "eval_test.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump(m["examples"], (HERE / "eval_test_examples.json").open("w", encoding="utf-8"),
                  ensure_ascii=False)
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
