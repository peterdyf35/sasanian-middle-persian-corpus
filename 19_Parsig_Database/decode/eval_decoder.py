#!/usr/bin/env python3
"""Evaluate the lexicon-constrained decoder (headline + secondaries).

Headline: lexicon from TRAIN lines only, λ tuned on DEV (train lines only),
evaluated once on TEST (same 80/20 line split as the decode step).
Metrics: exact@1 (full word), exact@1 minus short vowels (comparable with the
greedy 14.8% baseline), top-5 accuracy, OOV rate, accuracy given in-lexicon,
filter recall (true word in top-50), greedy baseline on the same set.

Secondaries (reported separately): full-corpus lexicon; train+KOSH lexicon.
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode")))
import decoder as D

REPO = Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode")
WORK = Path("/home/hatch/workspace/parsig-recon/decode_work")

LING = set("aābcdčeēfghiījǰklmn oōpqrstuūvwxyzžγδθβʾəš".replace(" ", ""))
OLD_MAIN = set("aābcdčeēfghiījǰklmn oōpqrstuūvwxyzžγδθβʾə".replace(" ", ""))
SHORT_VOW = set("aeiou")


def strip_short_vowels(s):
    return "".join(c for c in s if c not in SHORT_VOW)


def is_ling(b):
    return all(c in LING for c in b)


def is_old_subset(a, b):
    # the previous step's eval subset: no š, no junk, no logograms
    if any(c not in OLD_MAIN for c in b):
        return False
    if len(a) == 1 and len(b) >= 2:
        return False
    return True


def evaluate(dec, pairs, topn=50):
    """pairs: list of (signs_str, true_word). Returns metrics dict + records."""
    n = exact1 = exact1_nv = top5 = in50 = 0
    oov = inlex_correct = inlex_n = 0
    greedy_exact1 = greedy_exact1_nv = 0
    recs = []
    t0 = time.time()
    for a, b in pairs:
        signs = list(D.clean_signs(a))
        res = dec.decode(signs, topn=topn)
        words = [w for w, _, _ in res]
        top1 = words[0] if words else None
        n += 1
        if top1 == b:
            exact1 += 1
        if top1 is not None and strip_short_vowels(top1) == strip_short_vowels(b):
            exact1_nv += 1
        if b in words[:5]:
            top5 += 1
        if b in words:
            in50 += 1
        g = dec.em.greedy(signs)
        if g == b:
            greedy_exact1 += 1
        if strip_short_vowels(g) == strip_short_vowels(b):
            greedy_exact1_nv += 1
        recs.append((a, b, top1, res[:5] if res else []))
    return {
        "n": n,
        "exact1": exact1 / n,
        "exact1_nv": exact1_nv / n,
        "top5": top5 / n,
        "in_top50": in50 / n,
        "greedy_exact1": greedy_exact1 / n,
        "greedy_exact1_nv": greedy_exact1_nv / n,
        "seconds": time.time() - t0,
    }, recs


def main():
    splits = json.load(open(WORK / "splits_decoder.json", encoding="utf-8"))
    train_pairs = [tuple(p) for p in splits["train_pairs"]]
    test_pairs = [tuple(p) for p in splits["test_pairs"]]
    dev_pairs = [tuple(p) for p in splits["dev_pairs"]]
    train_sub_pairs = [tuple(p) for p in splits["train_sub_pairs"]]
    lex_train = D.load_lexicon(REPO / "lexicon_train.json")
    lex_train_sub = D.load_lexicon(REPO / "lexicon_train_sub.json")
    lex_full = D.load_lexicon(REPO / "lexicon_full.json")
    lex_kosh = D.load_lexicon(REPO / "lexicon_train_kosh.json")

    em = D.Emissions(REPO / "codepoint_map.json")
    print("alphabet:", "".join(em.alphabet), "size:", em.A)

    # --- sanity: greedy on the OLD subset should reproduce ~14.8% (minus vowels)
    old_test = [(a, b) for a, b in test_pairs if is_old_subset(a, b)]
    print("old-subset test pairs:", len(old_test))
    dec0 = D.Decoder(em, D.Trie(lex_train), lam=0.0)
    m_old, _ = evaluate(dec0, old_test)
    print("OLD SUBSET greedy: exact1=%.4f exact1_nv=%.4f (prev step: 14.8%% nv)"
          % (m_old["greedy_exact1"], m_old["greedy_exact1_nv"]))

    # --- λ tuning on DEV with the train_sub lexicon
    dev_ling = [(a, b) for a, b in dev_pairs if is_ling(b)]
    print("dev linguistic pairs:", len(dev_ling))
    trie_sub = D.Trie(lex_train_sub)
    best = None
    for lam in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
        dec = D.Decoder(em, trie_sub, lam=lam)
        m, _ = evaluate(dec, dev_ling)
        print(f"  lam={lam}: dev exact1={m['exact1']:.4f} nv={m['exact1_nv']:.4f} "
              f"top5={m['top5']:.4f} ({m['seconds']:.0f}s)")
        if best is None or m["exact1"] > best[1]["exact1"]:
            best = (lam, m)
    lam_best = best[0]
    print("BEST lam on dev:", lam_best, " dev exact1=%.4f" % best[1]["exact1"])

    # --- headline: TEST with the full train lexicon
    test_ling = [(a, b) for a, b in test_pairs if is_ling(b)]
    lex_train_set = set(lex_train)
    oov = sum(1 for a, b in test_ling if b not in lex_train_set)
    print("test linguistic pairs:", len(test_ling), " OOV:", oov,
          "(%.1f%%)" % (100.0 * oov / len(test_ling)))
    trie_train = D.Trie(lex_train)
    dec = D.Decoder(em, trie_train, lam=lam_best)
    m_test, recs_test = evaluate(dec, test_ling)
    inlex = [(a, b) for a, b in test_ling if b in lex_train_set]
    m_inlex, _ = evaluate(dec, inlex)
    print("HEADLINE test (train lexicon, lam=%.2f):" % lam_best)
    print("  exact1=%.4f exact1_nv=%.4f top5=%.4f in_top50=%.4f" %
          (m_test["exact1"], m_test["exact1_nv"], m_test["top5"], m_test["in_top50"]))
    print("  greedy on same set: exact1=%.4f exact1_nv=%.4f" %
          (m_test["greedy_exact1"], m_test["greedy_exact1_nv"]))
    print("  in-lexicon only (n=%d): exact1=%.4f top5=%.4f" %
          (len(inlex), m_inlex["exact1"], m_inlex["top5"]))
    print("  eval time: %.0fs, fallback uses: %d" % (m_test["seconds"], em.fallback_used))

    # --- secondary 1: full-corpus lexicon (contains test words — say so)
    dec_full = D.Decoder(em, D.Trie(lex_full), lam=lam_best)
    m_full, recs_full = evaluate(dec_full, test_ling)
    print("SECONDARY full lexicon: exact1=%.4f nv=%.4f top5=%.4f in_top50=%.4f" %
          (m_full["exact1"], m_full["exact1_nv"], m_full["top5"], m_full["in_top50"]))

    # --- secondary 2: train + KOSH lexicon
    dec_kosh = D.Decoder(em, D.Trie(lex_kosh), lam=lam_best)
    m_kosh, recs_kosh = evaluate(dec_kosh, test_ling)
    print("SECONDARY train+KOSH lexicon: exact1=%.4f nv=%.4f top5=%.4f in_top50=%.4f" %
          (m_kosh["exact1"], m_kosh["exact1_nv"], m_kosh["top5"], m_kosh["in_top50"]))

    json.dump({
        "lam_best": lam_best, "dev_best": best[1],
        "old_subset_greedy": {"n": len(old_test), **{k: v for k, v in m_old.items() if k != "seconds"}},
        "headline_test": {"n": len(test_ling), "oov": oov, **m_test},
        "inlex": {"n": len(inlex), **m_inlex},
        "secondary_full": {"n": len(test_ling), **m_full},
        "secondary_kosh": {"n": len(test_ling), **m_kosh},
    }, (WORK / "decoder_eval.json").open("w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # save records for error analysis
    json.dump({"test": recs_test, "full": recs_full, "kosh": recs_kosh},
              (WORK / "decoder_eval_recs.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    print("wrote decoder_eval.json + decoder_eval_recs.json")


if __name__ == "__main__":
    main()
