#!/usr/bin/env python3
"""Evaluate / tune the character-level OOV fallback (roadmap step 4).

Pipeline (the user's proposal): run the main (lexicon-constrained, v3 map)
decoder first; merge the character-level fallback's candidates into the
sentence lattice at every multi-sign position; let the frozen residual
word-trigram LM Viterbi pick the final sequence.

Ranking / backoff decision (see FALLBACK-REPORT.md §2 for the full
reasoning): the word trigram has no entry for an OOV word, so its
Kneser-Ney backoff gives an OOV word a residual LM term of exactly ~0
(logP_LM and logP_uni are both the floor). The word LM therefore neither
helps nor hurts fallback candidates; ranking among them comes from
align + gamma*logP_char, and ranking fallback-vs-lexicon comes from the
calibrated common scale (gamma, delta), both tuned on DEV only. No
pseudo-probability is invented for OOV words inside the word LM — that
would double-count the char prior already in the fallback's base score.

Single-sign words are excluded from the fallback (the main decoder's
logogram posterior owns them).

Modes:
    --gen-dev / --gen-test : generate + cache fallback candidates
        (gamma_gen affects beam pruning only; align and charlp are stored
        separately so gamma/delta/K_fb can be re-tuned from the cache).
    --verify-baseline     : reproduce the frozen v3+LM numbers from the
        lexicon candidate caches (no fallback) — must match lm_eval_v3.json.
    --tune                : grid over (gamma, delta, K_fb) on DEV.
    --eval-test           : FINAL test eval, once, at the dev-tuned config.
    --profile N           : time fallback decoding on N dev words.

Candidate caches (new files, under fallback/):
    dev_fallback_candidates.json / test_fallback_candidates.json
Lexicon candidate caches are the v3 step's files in scratch
(~/workspace/parsig-recon/em_v3_work/*_candidates_v3_lam05.json);
if missing they are regenerated with the v3 map (see --regen-lexicon).
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lm"))
import decoder as D
import rescore as R
from char_lm import CharLM
from char_decoder import CharDecoder, load_char_lm

HERE = Path(__file__).resolve().parent
DECODE_DIR = HERE.parent
LM_DIR = DECODE_DIR / "lm"
SCRATCH = Path("/home/hatch/workspace/parsig-recon/em_v3_work")
LING = set("aābcdčeēfghiījǰklmnoōpqrstuūvwxyzžγδθβʾəš")


def is_ling(w):
    return all(c in LING for c in w)


def lex_cands_path(split):
    p = SCRATCH / f"{split}_candidates_v3_lam05.json"
    return p if p.exists() else None


def load_lex_cands(split):
    """Lexicon candidate records (v3 map, lam=0.5, top-10). Regenerate if absent."""
    p = lex_cands_path(split)
    if p is not None:
        print(f"lexicon candidates ({split}): using {p}")
        return json.load(open(p, encoding="utf-8"))
    print(f"lexicon candidates ({split}): cache missing, regenerating with v3 map ...")
    sys.path.insert(0, str(DECODE_DIR))
    import lm_eval_v3 as E
    _tr, _ts, dev_lines, test_lines = R.get_splits()
    lines = dev_lines if split == "dev" else test_lines
    lex = "lexicon_train_sub.json" if split == "dev" else "lexicon_train.json"
    recs = E.decode_lines_v3(lines, DECODE_DIR / lex, DECODE_DIR / "codepoint_map_v3.json",
                             lam=0.5, label=f"{split} lam=0.5 (regen)")
    return recs


def split_lines_for(split):
    _tr, _ts, dev_lines, test_lines = R.get_splits()
    return dev_lines if split == "dev" else test_lines


def gen_fallback(split, gamma_gen=0.5, beam=200, topk=20, limit=None,
                counts_name=None, line_range=None):
    """Decode every multi-sign word of every line with the char decoder.

    Uses the matching char LM (train_sub for dev, full train for test).
    `counts_name` overrides the counts file (used for the order-4 check).
    `line_range` is a (start, end) slice of the split's line list, for
    chunked generation: each chunk writes its own file, so a runtime
    restart loses at most one chunk instead of the whole run. Records
    keep their original line_idx, so chunks merge by concatenation.
    Returns records aligned with the lexicon candidate records.
    """
    counts = counts_name or ("char_counts_trainsub.json" if split == "dev"
                             else "char_counts.json")
    clm = load_char_lm(HERE / counts)
    em = D.Emissions(DECODE_DIR / "codepoint_map_v3.json")
    dec = CharDecoder(em, clm, gamma=gamma_gen, beam=beam)
    lines = split_lines_for(split)
    if line_range is not None:
        lo, hi = line_range
        lines = lines[lo:hi]
        start_idx = lo
    else:
        start_idx = 0
    out = []
    n_words = n_fb = 0
    t0 = time.time()
    for li, ln in enumerate(lines, start=start_idx):
        pairs = R.line_pairs(ln)
        if pairs is None:
            continue
        rec = {"line_idx": li, "pairs": []}
        for signs_str, true in pairs:
            signs = list(D.clean_signs(signs_str))
            fb = []
            if len(signs) >= 2:
                fb = [[w, al, cl] for w, al, cl in dec.decode(signs, topn=topk)]
                n_fb += 1
            n_words += 1
            rec["pairs"].append({"signs": signs_str, "true": true, "fb": fb})
            if limit and n_words >= limit:
                break
        out.append(rec)
        if limit and n_words >= limit:
            break
    dt = time.time() - t0
    print(f"generated fallback ({split}): {len(out)} lines, {n_words} words, "
          f"{n_fb} with fallback candidates, {dt:.0f}s "
          f"({1000.0 * dt / max(n_words, 1):.0f} ms/word)")
    return out


def merge_cands(lex_pair, fb_pair, gamma, delta, k_fb):
    """Merged candidate list for one position: [[word, align, final]].

    Lexicon candidates keep their stored final score; fallback candidates
    get final = align + gamma*charlp + delta. A word present in both keeps
    the lexicon score (the lexicon prior is the better-calibrated score
    for seen words). Sorted by final, truncated to 10 (the frozen TOPK).
    """
    merged = {}
    for w, asc, fin in lex_pair["cands"]:
        merged[w] = [w, asc, fin]
    if fb_pair is not None and len(fb_pair["signs"]) >= 2:
        for w, al, cl in fb_pair["fb"][:k_fb]:
            if w not in merged:
                merged[w] = [w, al, al + gamma * cl + delta]
    out = sorted(merged.values(), key=lambda t: -t[2])
    return out[:10]


def evaluate_merged(lex_recs, fb_recs, lm, gamma, delta, k_fb, lex_set,
                    beta=0.5):
    """The four metrics, with and without the fallback, on one split.

    Returns dict with: overall / seen / unseen exact@1 for the lexicon base,
    the merged base (no LM), and the merged+LM Viterbi; top-5 (merged and
    lexicon); fallback-only OOV top-1/top-5/coverage.
    """
    fb_by_line = {r["line_idx"]: r for r in fb_recs} if fb_recs else {}
    n = d_lex = d_mrg = d_lm = top5_lex = top5_mrg = 0
    n_seen = s_lex = s_mrg = s_lm = 0
    n_un = u_lex = u_mrg = u_lm = 0
    # fallback-only OOV stats
    oov_n = oov_top1 = oov_top5 = oov_cov = 0
    examples = {"oov_fixed": [], "oov_still_wrong": [], "seen_hurt": []}
    for rec in lex_recs:
        pairs = rec["pairs"]
        fb_rec = fb_by_line.get(rec["line_idx"])
        mrg = []
        for j, p in enumerate(pairs):
            fb_pair = fb_rec["pairs"][j] if fb_rec else None
            # alignment check: fallback records must mirror lexicon records
            if fb_pair is not None and fb_pair["signs"] != p["signs"]:
                raise ValueError(f"record misalignment line {rec['line_idx']} pos {j}")
            mrg.append(merge_cands(p, fb_pair, gamma, delta, k_fb))
        lm_words, _ = R.viterbi(mrg, lm, beta, order=3, residual=True)
        for j, (p, mc, lw) in enumerate(zip(pairs, mrg, lm_words)):
            true = p["true"]
            if not is_ling(true):
                continue
            n += 1
            seen = true in lex_set
            lex_top1 = p["cands"][0][0]
            mrg_top1 = mc[0][0]
            top5_l = [c[0] for c in p["cands"][:5]]
            top5_m = [c[0] for c in mc[:5]]
            if seen:
                n_seen += 1
            else:
                n_un += 1
            if lex_top1 == true:
                d_lex += 1
                if seen:
                    s_lex += 1
                else:
                    u_lex += 1
            if mrg_top1 == true:
                d_mrg += 1
                if seen:
                    s_mrg += 1
                else:
                    u_mrg += 1
            if lw == true:
                d_lm += 1
                if seen:
                    s_lm += 1
                else:
                    u_lm += 1
            if true in top5_l:
                top5_lex += 1
            if true in top5_m:
                top5_mrg += 1
            if not seen:
                oov_n += 1
                fb_pair = fb_rec["pairs"][j] if fb_rec else None
                fb_list = [c[0] for c in (fb_pair["fb"] if fb_pair else [])]
                # rank fallback candidates by the tuned gamma (not gamma_gen)
                if fb_pair and fb_pair["fb"]:
                    oov_cov += 1
                    ranked = sorted(fb_pair["fb"],
                                    key=lambda t: -(t[1] + gamma * t[2]))
                    if ranked[0][0] == true:
                        oov_top1 += 1
                    if true in [c[0] for c in ranked[:5]]:
                        oov_top5 += 1
                if lw == true and lex_top1 != true:
                    if len(examples["oov_fixed"]) < 30:
                        examples["oov_fixed"].append(
                            (p["signs"], true, lex_top1, lw))
                elif lw != true and len(examples["oov_still_wrong"]) < 30:
                    examples["oov_still_wrong"].append(
                        (p["signs"], true, lex_top1, lw))
            if seen and lex_top1 == true and lw != true:
                if len(examples["seen_hurt"]) < 20:
                    examples["seen_hurt"].append((p["signs"], true, lex_top1, lw))
    return {
        "n": n,
        "lex_base": d_lex / n, "merged_base": d_mrg / n, "merged_lm": d_lm / n,
        "top5_lex": top5_lex / n, "top5_merged": top5_mrg / n,
        "seen_n": n_seen, "seen_lex": s_lex / n_seen, "seen_merged": s_mrg / n_seen,
        "seen_lm": s_lm / n_seen,
        "unseen_n": n_un, "unseen_lex": u_lex / n_un, "unseen_merged": u_mrg / n_un,
        "unseen_lm": u_lm / n_un,
        "oov_top1": oov_top1 / oov_n if oov_n else None,
        "oov_top5": oov_top5 / oov_n if oov_n else None,
        "oov_coverage": oov_cov / oov_n if oov_n else None,
        "examples": examples,
    }


def paired_analysis(lex_recs, fb_recs, lm, gamma, delta, k_fb, lex_set, beta=0.5):
    """Paired baseline-vs-merged comparison (McNemar + breakage mechanism).

    Baseline system: lexicon candidates + frozen LM Viterbi.
    Merged system: lexicon + fallback candidates + frozen LM Viterbi.
    Returns the 2x2 table (baseline right/wrong x merged right/wrong),
    McNemar chi2 (continuity-corrected) and p-value (chi2, 1 df), the
    difference with a 95% CI, and the breakage list: words the baseline
    got right that the merged system gets wrong, each classified by
    mechanism — 'fallback-pick' (the merged pick is a fallback candidate)
    or 'context-shift' (the merged pick is a lexicon word, chosen because
    a neighbouring fallback pick changed the LM context).
    """
    fb_by_line = {r["line_idx"]: r for r in fb_recs} if fb_recs else {}
    both_right = base_only = mrg_only = both_wrong = 0
    fixed_oov = fixed_seen = 0
    broken = []   # (signs, true, base_pick, merged_pick, mechanism)
    fixed = []    # (signs, true, base_pick, merged_pick)
    n = 0
    for rec in lex_recs:
        pairs = rec["pairs"]
        fb_rec = fb_by_line.get(rec["line_idx"])
        lex_cands = [p["cands"] for p in pairs]
        mrg = []
        for j, p in enumerate(pairs):
            fb_pair = fb_rec["pairs"][j] if fb_rec else None
            mrg.append(merge_cands(p, fb_pair, gamma, delta, k_fb))
        base_words, _ = R.viterbi(lex_cands, lm, beta, order=3, residual=True)
        mrg_words, _ = R.viterbi(mrg, lm, beta, order=3, residual=True)
        for j, p in enumerate(pairs):
            true = p["true"]
            if not is_ling(true):
                continue
            n += 1
            b_ok = base_words[j] == true
            m_ok = mrg_words[j] == true
            if b_ok and m_ok:
                both_right += 1
            elif b_ok and not m_ok:
                base_only += 1
                fb_pair = fb_rec["pairs"][j] if fb_rec else None
                fb_set = {c[0] for c in (fb_pair["fb"] if fb_pair else [])}
                # a word present in both lists keeps the lexicon score, so
                # it counts as a lexicon pick, not a fallback pick
                lex_set_pos = {c[0] for c in p["cands"]}
                fb_only = fb_set - lex_set_pos
                mech = ("fallback-pick" if mrg_words[j] in fb_only
                        else "context-shift")
                broken.append((p["signs"], true, base_words[j], mrg_words[j], mech))
            elif m_ok and not b_ok:
                mrg_only += 1
                if true in lex_set:
                    fixed_seen += 1
                else:
                    fixed_oov += 1
                fixed.append((p["signs"], true, base_words[j], mrg_words[j]))
            else:
                both_wrong += 1
    b, c = mrg_only, base_only
    diff = (b - c) / n
    se = math.sqrt(b + c) / n if (b + c) > 0 else 0.0
    if b + c > 0:
        chi2 = (abs(b - c) - 1.0) ** 2 / (b + c)
        # chi2(1df) survival function via the normal approximation:
        # p = 2 * (1 - Phi(sqrt(chi2)))
        z = math.sqrt(chi2)
        p = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    else:
        chi2, p = 0.0, 1.0
    return {
        "n": n, "both_right": both_right, "base_only": base_only,
        "mrg_only": mrg_only, "both_wrong": both_wrong,
        "fixed_oov": fixed_oov, "fixed_seen": fixed_seen,
        "diff": diff, "diff_ci95": (diff - 1.96 * se, diff + 1.96 * se),
        "mcnemar_chi2": chi2, "mcnemar_p": p,
        "broken": broken, "fixed": fixed,
    }
    """Fallback-only OOV accuracy (no sentence context), from cached lists."""
    oov_n = top1 = top5 = cov = 0
    for rec in fb_recs:
        for p in rec["pairs"]:
            true = p["true"]
            if not is_ling(true) or true in lex_set:
                continue
            oov_n += 1
            if p["fb"]:
                cov += 1
                ranked = sorted(p["fb"], key=lambda t: -(t[1] + gamma * t[2]))
                if ranked[0][0] == true:
                    top1 += 1
                if true in [c[0] for c in ranked[:5]]:
                    top5 += 1
    return {"n": oov_n, "top1": top1 / oov_n, "top5": top5 / oov_n,
            "coverage": cov / oov_n}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tune/evaluate the OOV fallback")
    ap.add_argument("--gen-dev", action="store_true")
    ap.add_argument("--gen-test", action="store_true")
    ap.add_argument("--verify-baseline", action="store_true")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--eval-test", action="store_true")
    ap.add_argument("--profile", type=int, default=0)
    ap.add_argument("--gamma-gen", type=float, default=0.5)
    ap.add_argument("--counts-name", default=None,
                    help="override char-LM counts file (e.g. order-4 check)")
    ap.add_argument("--out-name", default=None,
                    help="override output cache file for --gen-dev/--gen-test")
    ap.add_argument("--gamma", type=float, default=0.5)
    ap.add_argument("--delta", type=float, default=0.0)
    ap.add_argument("--k-fb", type=int, default=5)
    ap.add_argument("--beam", type=int, default=200)
    ap.add_argument("--fb-file", default=None,
                    help="fallback candidate cache to use for --tune/--eval-test "
                         "(default dev/test_fallback_candidates.json)")
    ap.add_argument("--paired", action="store_true",
                    help="paired McNemar + breakage analysis (dev or test, "
                         "needs --split)")
    ap.add_argument("--split", choices=("dev", "test"), default="dev")
    ap.add_argument("--lines", default=None,
                    help="line range START:END for chunked generation "
                         "(e.g. 0:50); records keep original line_idx")
    args = ap.parse_args(argv)

    if args.profile:
        t0 = time.time()
        recs = gen_fallback("dev", gamma_gen=args.gamma_gen, beam=args.beam,
                            topk=20, limit=args.profile)
        print(f"profile: {args.profile} words in {time.time()-t0:.1f}s")
        return 0

    line_range = None
    if args.lines:
        lo, hi = args.lines.split(":")
        line_range = (int(lo), int(hi))

    if args.gen_dev:
        recs = gen_fallback("dev", gamma_gen=args.gamma_gen, beam=args.beam, topk=20,
                            counts_name=args.counts_name, line_range=line_range)
        out_name = args.out_name or "dev_fallback_candidates.json"
        json.dump(recs, (HERE / out_name).open("w", encoding="utf-8"),
                  ensure_ascii=False)
        print(f"wrote {out_name}")
        return 0
    if args.gen_test:
        recs = gen_fallback("test", gamma_gen=args.gamma_gen, beam=args.beam, topk=20,
                            counts_name=args.counts_name, line_range=line_range)
        out_name = args.out_name or "test_fallback_candidates.json"
        json.dump(recs, (HERE / out_name).open("w", encoding="utf-8"),
                  ensure_ascii=False)
        print(f"wrote {out_name}")
        return 0

    if args.verify_baseline:
        for split, lexfile, lmfile in (
                ("dev", "lexicon_train_sub.json", "lm_counts_trainsub.json"),
                ("test", "lexicon_train.json", "lm_counts.json")):
            recs = load_lex_cands(split)
            lex_set = set(D.load_lexicon(DECODE_DIR / lexfile))
            lm = R.load_lm(LM_DIR / lmfile, 0.5)
            m = R.evaluate(recs, lm, 0.5, order=3, lex_set=lex_set, residual=True)
            print(f"{split}: n={m['n']} base={m['base_exact1']:.4f} "
                  f"LM={m['lm_exact1']:.4f} top5={m['top5']:.4f} "
                  f"seen={m['seen_lm']:.4f} unseen={m['unseen_lm']:.4f}")
        return 0

    if args.tune:
        lex_recs = load_lex_cands("dev")
        fb_file = args.fb_file or "dev_fallback_candidates.json"
        fb_recs = json.load(open(HERE / fb_file, encoding="utf-8"))
        lex_set = set(D.load_lexicon(DECODE_DIR / "lexicon_train_sub.json"))
        lm = R.load_lm(LM_DIR / "lm_counts_trainsub.json", 0.5)
        print("DEV tuning: phase 1 grid gamma x delta at K_fb=5, "
              "phase 2 K_fb at the best (gamma, delta). "
              "Selection: combined dev exact@1 (merged_lm).")
        results = []
        for gamma in (0.25, 0.5, 0.75, 1.0, 1.5):
            fb = fb_only_eval(fb_recs, lex_set, gamma)
            print(f"  gamma={gamma}: fallback-only dev OOV "
                  f"top1={fb['top1']:.4f} top5={fb['top5']:.4f} cov={fb['coverage']:.4f}")
            for delta in (-4.0, -2.0, -1.0, 0.0, 1.0):
                m = evaluate_merged(lex_recs, fb_recs, lm, gamma, delta, 5,
                                    lex_set, beta=0.5)
                print(f"    gamma={gamma} delta={delta} K=5: "
                      f"combined={m['merged_lm']:.4f} "
                      f"(merged_base={m['merged_base']:.4f} "
                      f"lex_base={m['lex_base']:.4f}) "
                      f"seen_lm={m['seen_lm']:.4f} "
                      f"unseen_lm={m['unseen_lm']:.4f} "
                      f"top5={m['top5_merged']:.4f}")
                results.append((m["merged_lm"], gamma, delta, 5, m))
        results.sort(key=lambda t: -t[0])
        _acc, bg, bd, _k, _m = results[0]
        print(f"  phase-1 best: gamma={bg} delta={bd} combined={_acc:.4f}")
        for k_fb in (3, 10):
            m = evaluate_merged(lex_recs, fb_recs, lm, bg, bd, k_fb,
                                lex_set, beta=0.5)
            print(f"    gamma={bg} delta={bd} K={k_fb}: "
                  f"combined={m['merged_lm']:.4f} "
                  f"seen_lm={m['seen_lm']:.4f} unseen_lm={m['unseen_lm']:.4f} "
                  f"top5={m['top5_merged']:.4f}")
            results.append((m["merged_lm"], bg, bd, k_fb, m))
        results.sort(key=lambda t: -t[0])
        best = results[0]
        print(f"BEST on dev: gamma={best[1]} delta={best[2]} K_fb={best[3]} "
              f"combined={best[0]:.4f}")
        json.dump({"best": {"gamma": best[1], "delta": best[2], "k_fb": best[3],
                            "dev_merged_lm": best[0]},
                   "grid": [{"acc": a, "gamma": g, "delta": d, "k_fb": k}
                            for a, g, d, k, _ in results]},
                  (HERE / "tune_dev.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        return 0

    if args.paired:
        split = args.split
        lex_recs = load_lex_cands(split)
        fb_file = args.fb_file or (f"{split}_fallback_candidates.json")
        fb_recs = json.load(open(HERE / fb_file, encoding="utf-8"))
        lexfile = "lexicon_train_sub.json" if split == "dev" else "lexicon_train.json"
        lmfile = "lm_counts_trainsub.json" if split == "dev" else "lm_counts.json"
        lex_set = set(D.load_lexicon(DECODE_DIR / lexfile))
        lm = R.load_lm(LM_DIR / lmfile, 0.5)
        pa = paired_analysis(lex_recs, fb_recs, lm, args.gamma, args.delta,
                             args.k_fb, lex_set, beta=0.5)
        print(f"PAIRED {split} gamma={args.gamma} delta={args.delta} K={args.k_fb}:")
        print(f"  n={pa['n']} both_right={pa['both_right']} "
              f"base_only={pa['base_only']} mrg_only={pa['mrg_only']} "
              f"both_wrong={pa['both_wrong']}")
        print(f"  diff={pa['diff']:+.4f} 95% CI "
              f"[{pa['diff_ci95'][0]:+.4f}, {pa['diff_ci95'][1]:+.4f}]")
        print(f"  McNemar chi2={pa['mcnemar_chi2']:.2f} p={pa['mcnemar_p']:.4f}")
        from collections import Counter as _C
        print(f"  broken by mechanism: {_C(m for *_r, m in pa['broken'])}")
        print(f"  broken (base right -> merged wrong): {len(pa['broken'])}")
        for row in pa["broken"][:20]:
            print(f"    {row[0]} true={row[1]} base={row[2]} merged={row[3]} ({row[4]})")
        print(f"  fixed (base wrong -> merged right): {len(pa['fixed'])} "
              f"(OOV {pa['fixed_oov']}, seen {pa['fixed_seen']})")
        for row in pa["fixed"][:20]:
            print(f"    {row[0]} true={row[1]} base={row[2]} merged={row[3]}")
        json.dump({k: v for k, v in pa.items() if k not in ("broken", "fixed")},
                  (HERE / f"paired_{split}.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump({"broken": pa["broken"], "fixed": pa["fixed"]},
                  (HERE / f"paired_{split}_examples.json").open("w", encoding="utf-8"),
                  ensure_ascii=False)
        return 0

    if args.eval_test:
        lex_recs = load_lex_cands("test")
        fb_file = args.fb_file or "test_fallback_candidates.json"
        fb_recs = json.load(open(HERE / fb_file, encoding="utf-8"))
        lex_set = set(D.load_lexicon(DECODE_DIR / "lexicon_train.json"))
        lm = R.load_lm(LM_DIR / "lm_counts.json", 0.5)
        m = evaluate_merged(lex_recs, fb_recs, lm, args.gamma, args.delta,
                            args.k_fb, lex_set, beta=0.5)
        print(f"FINAL TEST gamma={args.gamma} delta={args.delta} K_fb={args.k_fb}:")
        print(f"  (a) unseen LINES: lex_base={m['lex_base']:.4f} "
              f"merged_base={m['merged_base']:.4f} merged+LM={m['merged_lm']:.4f}")
        print(f"  (c) top-5: lex={m['top5_lex']:.4f} merged={m['top5_merged']:.4f}")
        print(f"  seen n={m['seen_n']}: lex={m['seen_lex']:.4f} "
              f"merged={m['seen_merged']:.4f} +LM={m['seen_lm']:.4f}")
        print(f"  (b) unseen WORDS n={m['unseen_n']}: lex={m['unseen_lex']:.4f} "
              f"merged_base={m['unseen_merged']:.4f} +LM={m['unseen_lm']:.4f}")
        print(f"  (b) fallback-only OOV: top1={m['oov_top1']:.4f} "
              f"top5={m['oov_top5']:.4f}")
        print(f"  (d) OOV coverage: {m['oov_coverage']:.4f}")
        out = {k: v for k, v in m.items() if k != "examples"}
        out.update({"gamma": args.gamma, "delta": args.delta, "k_fb": args.k_fb})
        json.dump(out, (HERE / "test_eval_fallback.json").open("w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        json.dump(m["examples"], (HERE / "test_eval_fallback_examples.json").open("w", encoding="utf-8"),
                  ensure_ascii=False)
        print("wrote test_eval_fallback.json")
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
