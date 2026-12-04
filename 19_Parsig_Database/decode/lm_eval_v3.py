#!/usr/bin/env python3
"""Final TEST evaluation of the v3 EM map (candidate c3) + frozen LM rescoring.

Runs ONCE, at the very end, after the candidate was selected on DEV only.
The test set is used here for reporting only — never for training, init, or
tuning (beta and lambda were tuned on DEV).

Steps:
  1. Plain test eval (greedy + decoder) at lam=0.5 (frozen comparison) and
     lam=0.25 (dev-tuned optimum for the v3 map), via eval_candidates.py logic.
  2. LM rescoring with the FROZEN LM (trigram Kneser-Ney, D=0.5, residual):
     decode dev+test LINES with the v3 map, re-tune beta on DEV only
     (the decoder's base scores changed with the new map, so beta is
     re-tuned on dev; the LM counts/order/D/residual stay frozen), then
     evaluate on TEST once with the dev-tuned beta.
  3. Report the four metrics separately: (a) unseen LINES, (b) truly unseen
     WORDS, (c) top-5, (d) OOV coverage.

Usage: python3 lm_eval_v3.py [--map PATH] [--out-dir DIR]
Writes: dev_candidates_v3.json, test_candidates_v3.json, lm_eval_v3.json
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode")
sys.path.insert(0, "/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode/lm")
import decoder as D
import rescore as R

REPO = Path("/home/hatch/workspace/Sasanian_Middle_Persian_Corpus/19_Parsig_Database/decode")
LM_DIR = REPO / "lm"
TOPK = 10


def decode_lines_v3(lines, lex_path, map_path, lam=0.5, topk=TOPK, label=""):
    """Mirror rescore.decode_lines, but with an explicit map path (v3)."""
    em = D.Emissions(map_path)
    dec = D.Decoder(em, D.Trie(D.load_lexicon(lex_path)), lam=lam)
    out = []
    n_empty = 0
    t0 = time.time()
    for li, ln in enumerate(lines):
        pairs = R.line_pairs(ln)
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
                cands = [[g, -25.0, -25.0]]
            rec["pairs"].append({"signs": signs_str, "true": true, "cands": cands})
        out.append(rec)
    print(f"decoded {label}: {len(out)} lines, "
          f"{sum(len(r['pairs']) for r in out)} words, {n_empty} empty, {time.time() - t0:.0f}s")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default=str(REPO / "codepoint_map_v3.json"))
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    map_path = Path(args.map)
    print(f"v3 map: {map_path}")

    train_lines, train_sub_lines, dev_lines, test_lines = R.get_splits()
    lex_sub = set(D.load_lexicon(REPO / "lexicon_train_sub.json"))
    lex_train = set(D.load_lexicon(REPO / "lexicon_train.json"))
    lm_dev = R.load_lm(LM_DIR / "lm_counts_trainsub.json", 0.5)
    lm_test = R.load_lm(LM_DIR / "lm_counts.json", 0.5)

    # --- decode DEV lines at both lambdas; tune beta on DEV (frozen order/D/residual)
    dev_recs_05 = decode_lines_v3(dev_lines, REPO / "lexicon_train_sub.json",
                                  map_path, lam=0.5, label="dev lam=0.5")
    dev_recs_025 = decode_lines_v3(dev_lines, REPO / "lexicon_train_sub.json",
                                   map_path, lam=0.25, label="dev lam=0.25")
    json.dump(dev_recs_05, (out_dir / "dev_candidates_v3_lam05.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    json.dump(dev_recs_025, (out_dir / "dev_candidates_v3_lam025.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    print("--- beta tuning on DEV (residual, order=3, D=0.5; frozen LM) ---")
    best = None
    for lam, recs in ((0.5, dev_recs_05), (0.25, dev_recs_025)):
        for beta in (0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0):
            m = R.evaluate(recs, lm_dev, beta, order=3, lex_set=lex_sub, residual=True)
            print(f"  lam={lam} beta={beta}: dev LM exact1={m['lm_exact1']:.4f} "
                  f"(base {m['base_exact1']:.4f}) changed={m['changed']} "
                  f"+{m['changed_right']}/-{m['changed_wrong']}")
            if best is None or m["lm_exact1"] > best[0]:
                best = (m["lm_exact1"], lam, beta, m)
    best_acc, best_lam, best_beta, _best_m = best
    print(f"BEST on dev: lam={best_lam} beta={best_beta} dev LM exact1={best_acc:.4f}")

    # --- decode TEST lines at both lambdas; evaluate ONCE with dev-tuned beta
    test_recs_05 = decode_lines_v3(test_lines, REPO / "lexicon_train.json",
                                   map_path, lam=0.5, label="test lam=0.5")
    test_recs_025 = decode_lines_v3(test_lines, REPO / "lexicon_train.json",
                                    map_path, lam=0.25, label="test lam=0.25")
    json.dump(test_recs_05, (out_dir / "test_candidates_v3_lam05.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    json.dump(test_recs_025, (out_dir / "test_candidates_v3_lam025.json").open("w", encoding="utf-8"),
              ensure_ascii=False)
    print("--- FINAL TEST (once, dev-tuned beta) ---")
    results = {"best_lam": best_lam, "best_beta": best_beta,
               "dev_best_lm_exact1": best_acc}
    for lam, recs in ((0.5, test_recs_05), (0.25, test_recs_025)):
        m = R.evaluate(recs, lm_test, best_beta, order=3, lex_set=lex_train, residual=True)
        print(f"TEST lam={lam} beta={best_beta}: n={m['n']} base={m['base_exact1']:.4f} "
              f"LM={m['lm_exact1']:.4f} top5={m['top5']:.4f}")
        print(f"  seen n={m['seen_n']}: base={m['seen_base']:.4f} LM={m['seen_lm']:.4f}")
        print(f"  unseen n={m['unseen_n']}: base={m['unseen_base']:.4f} LM={m['unseen_lm']:.4f}")
        print(f"  LM changed {m['changed']} picks: +{m['changed_right']} right, "
              f"-{m['changed_wrong']} wrong")
        results[f"test_lam{lam}"] = {k: v for k, v in m.items() if k != "examples"}
    # frozen-beta reference (beta=0.5, the v2-tuned value) at the best lambda
    recs_best = test_recs_025 if best_lam == 0.25 else test_recs_05
    m05 = R.evaluate(recs_best, lm_test, 0.5, order=3, lex_set=lex_train, residual=True)
    print(f"TEST reference (frozen beta=0.5, lam={best_lam}): LM={m05['lm_exact1']:.4f} "
          f"(base {m05['base_exact1']:.4f})")
    results["test_frozen_beta05"] = {k: v for k, v in m05.items() if k != "examples"}
    json.dump(results, (out_dir / "lm_eval_v3.json").open("w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote lm_eval_v3.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
