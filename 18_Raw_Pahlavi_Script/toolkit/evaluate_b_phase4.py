#!/usr/bin/env python3
"""Phase-4 A/B evaluation: the shipped converter (baseline) vs the
experimental Phase-3 candidate generator (Module B, forward
direction: transliteration -> spelling candidates).

This is a DIFFERENT experiment from toolkit/evaluate_b_ab.py (which
A/B-tests the REVERSE-direction ranking on the same two sets): here
the systems differ in CANDIDATE GENERATION, and the gold is the
attested M spelling, not the reading. Nothing here changes any
default: the generator stays experimental and opt-in.

Systems:
  * baseline — the shipped converter's spelling (subprocess,
    signs -> primary letters), a single candidate per word. It
    collapses every sign to its first letter, so it can never spell
    kār as kʾr; its exact-match rate on KOSH v3 is ~2.6%.
  * experimental — module_b_candidates_exp.generate_many, default
    config (rules R1–R7 + converter/huzwaresh lexicons), plus the
    flag-gated variants reported separately: +haplography (R11),
    +short-maters (R8–R10), both flags.

Sets (leak-aware; see the flags below):
  * main — KOSH v3 (ml-spelling/kosh-pairs-v3.jsonl), 944 pairs,
    gold = M spelling. Subsets: all-944, test-90, and the
    flagged/unflagged split.
  * held-out — OpenAMPD (toolkit/b-eval-heldout.jsonl, rebuilt
    2026-12-03 with the hyphen-normalisation fix), 202 words.
    OpenAMPD has NO M spelling, so exact metrics are NOT measurable
    here: only skeleton metrics (gold skeleton = the transliteration's
    consonants), the false-candidate rate and mean candidates are
    reported, plus an exact-metrics DIAGNOSTIC on the small subset
    of held-out words that happen to have a KOSH v3 M spelling
    (n=12 after the rebuild; leaked by construction, never a
    headline). In the forward direction all 202 words are scored;
    the "186 scored" figure of the reverse-direction eval is
    202 - 10 forward-failed - 6 flagged-excluded and does not
    apply here.

The seven metrics (defined once, used identically for both
systems; a "candidate list" is the emitted, ranked list, cap 16):
  1. Exact Candidate Recall — gold among ALL emitted candidates.
  2. Exact In-list — gold among the FIRST 8 emitted candidates
     (the Module B display cap: what a reader actually sees).
  3. Exact Rank-1 — gold is candidate #1.
  4. Exact Top-3 — gold among the first 3 candidates.
  5. Skeleton Recall — some emitted candidate's consonantal
     skeleton (matres ʾ/y/w stripped) EQUALS the gold's skeleton.
     Equality, not subsequence: a truncated gold (fewer consonants
     than the transliteration) is unreachable by adding matres and
     counts as a miss — the same "truncated-gold" category as the
     Phase-3 breakdown.
  6. MRR — mean reciprocal rank of the gold (exact match) in the
     emitted list; 0 when absent. On the held-out set there is no
     exact gold, so the MRR column is empty there and the extra
     column skMRR (skeleton MRR: reciprocal rank of the first
     skeleton-matching candidate) is the reported rank measure.
     skMRR is reported as an extra column on every set.
  7. False Candidate Rate — share of emitted candidates that are
     NEITHER the gold NOR a documented form: a candidate is VALID
     when it equals the gold, or appears in the attested-spelling
     table (KOSH M + kosh-m.txt + page-35), or in the documented
     lexicon's written forms, or as a converter/huzwaresh lexicon
     spelling. Anything else is "false": an invented, unattested
     form. Unattested is NOT the same as wrong — a correct spelling
     for an unseen word is unattested by definition, and variant
     traditions exist — so FCR measures how much of the list is
     invented vs documented, not how much is wrong.

Two comparison methods, reported separately and never silently
redefined (audit note):
  * letter-compare (Phase-3 method): strip spaces and hyphens,
    compare letters. Baseline as shipped: 25/944 (2.6%).
  * sign-exact (Phase-1 method): map each spelling letter to its
    sign (mapping.json, inverted at runtime) and compare sign
    sequences — letters sharing a sign (d/g/y on TOOTH, w/r/n/ʿ
    on WAW-...) collapse. Phase 1 reported a 149/944 baseline
    (15.8%) with a recipe that is NOT in the repo and could not be
    reproduced exactly (closest reproductions in the Phase-3
    module: 139/944 with lexicon-first, 141/944 ignoring the
    trailing stem hyphen). This script reports its own sign-exact
    baseline and experimental numbers, so the gap to 149 stays
    visible instead of being redefined away.

Leak flags (KOSH v3 rows):
  * lexicon_leak — the transliteration is a converter/huzwaresh
    lexicon key (20 rows: the generator answers those from its
    lexicons, not from rules) OR one of the 17 documented-lexicon
    entries drawn from the seq2seq test split (SCHEMA.md §شکاف‌ها:
    -bed, abrēšom, hištan, hunarāwand, im, kišwar, meh, pahikar,
    piring, uzdēs, winārdan, wisbed, wisāy-, zīstan, ēr-kaš, ōy,
    ōzan-). The documented lexicon is NOT wired into the generator
    (verified: Lexicons() loads converter/lexicon.json +
    huzwaresh-lexicon.json only), so the 17 cannot inflate the
    generator's numbers — but they are flagged anyway, because
    wiring that lexicon in without this flag would make the 57.8%
    hybrid test score meaningless.
  * in_ranker_tables — the gold M spelling is in
    load_attested_spellings() (the REVERSE ranker's table). True
    for all 944 v3 rows: the table is built from the same KOSH M
    spellings. The split is therefore degenerate for the forward
    generator (which never reads that table) and is reported as a
    count only; the flagged/unflagged split below uses
    lexicon_leak, the flag that actually reaches the generator.
    The rules themselves were tuned on KOSH v3 gold (R1–R11
    percentages), so ALL KOSH v3 numbers measure rule-fit, not
    generalisation — the generalisation headline comes from the
    held-out skeleton metrics.

Run: ~/workspace/venvs/v3test/bin/python toolkit/evaluate_b_phase4.py
Writes: toolkit/b-phase4-results.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
KOSH_V3 = BASE / "ml-spelling" / "kosh-pairs-v3.jsonl"
HELDOUT_SET = HERE / "b-eval-heldout.jsonl"
DOC_LEXICON = HERE / "lexicon-documented" / "lexicon.jsonl"
RESULTS = HERE / "b-phase4-results.json"

sys.path.insert(0, str(HERE))
import module_b_candidates_exp as cand
import module_b_reverse as mod_b

VOWELS = set("aāeēiīoōuū")
MATER_LETTERS = set("ʾyw")
TOP8 = 8  # Module B display cap (Exact In-list cutoff)

# The 17 documented-lexicon entries drawn from the seq2seq test
# split (lexicon-documented/SCHEMA.md, §شکاف‌ها 1).
DOC17 = {
    "-bed", "abrēšom", "hištan", "hunarāwand", "im", "kišwar",
    "meh", "pahikar", "piring", "uzdēs", "winārdan", "wisbed",
    "wisāy-", "zīstan", "ēr-kaš", "ōy", "ōzan-",
}
def norm_key(s: str) -> str:
    """Hyphen-insensitive key: lowercase, hyphens stripped."""
    return s.lower().replace("-", "").replace("\u2011", "")


DOC17_NORM = {norm_key(w) for w in DOC17}


def norm(s: str) -> str:
    """Letter-compare normalisation (Phase-3 method): strip spaces,
    hyphens and parentheses, lowercase."""
    return (s.lower().replace(" ", "").replace("-", "")
            .replace("\u2011", "").replace("(", "").replace(")", ""))


def strip_maters(s: str) -> str:
    """Consonantal skeleton of a spelling: matres ʾ/y/w stripped."""
    return "".join(c for c in s if c not in MATER_LETTERS)


def skeleton_of_trc(trc: str) -> str:
    """Consonantal skeleton of a transliteration: vowels stripped,
    consonants canonicalised exactly as the generator canonicalises
    them (č->c, ǰ->j, f->p, γ->g, v->w)."""
    out = []
    for ch in trc.lower():
        if ch in VOWELS or ch in "-() ":
            continue
        out.append(cand.CANON.get(ch, ch))
    return "".join(out)


class Comparer:
    """Both comparison methods over spelling strings."""

    def __init__(self):
        self.tables = mod_b.ReverseTables()

    def letter_equal(self, a: str, b: str) -> bool:
        return norm(a) == norm(b)

    def signs_of(self, spelling: str):
        """Sign sequence of a spelling, or None if any letter is
        unmappable ('?', 'χ', ...). Spaces/hyphens/parens are
        ignored (they are not letters)."""
        seq = self.tables.spelling_to_signs(norm(spelling))
        return seq

    def sign_equal(self, a: str, b: str) -> bool:
        sa, sb = self.signs_of(a), self.signs_of(b)
        return sa is not None and sa == sb


def load_valid_forms() -> set[str]:
    """Spellings that count as documented (FCR validity): the
    attested-spelling table, the documented lexicon's written
    forms, and the converter/huzwaresh lexicon spellings — all
    under the same norm() as the candidates."""
    valid = {norm(s) for s in mod_b.load_attested_spellings()}
    if DOC_LEXICON.is_file():
        for line in DOC_LEXICON.read_text(encoding="utf-8").splitlines():
            if line.strip():
                valid.add(norm(json.loads(line)["written_form"]))
    for path in (mod_b.CONV_LEXICON_PATH, mod_b.HUZ_LEXICON_PATH):
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            for info in raw.get("entries", {}).values():
                if info.get("spelling"):
                    valid.add(norm(info["spelling"]))
    return valid


def load_lexicon_keys() -> set[str]:
    keys: set[str] = set()
    for path in (mod_b.CONV_LEXICON_PATH, mod_b.HUZ_LEXICON_PATH):
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            keys.update(w.lower() for w in raw.get("entries", {}))
    return keys


def lexicon_leak(trc: str, lex_keys: set[str]) -> bool:
    """True when the generator could answer from a lexicon (its own
    converter/huzwaresh lexicons) or the word is one of the 17
    documented-lexicon test-split entries."""
    return trc.lower() in lex_keys or norm_key(trc) in DOC17_NORM


def score_lists(golds: list[str], cand_lists: list[list[str]],
                valid: set[str], comparer: Comparer,
                method: str, gold_skeletons: list[str] | None = None):
    """The seven metrics for one system on one set.

    golds: gold M spellings (or None entries where no gold exists —
    then exact metrics are skipped and only skeleton/FCR are
    reported when gold_skeletons is given). cand_lists: emitted
    candidate spellings per item. method: 'letter' | 'sign'.
    gold_skeletons: per-item gold skeletons for the skeleton
    metrics (defaults to strip_maters(gold))."""
    equal = (comparer.letter_equal if method == "letter"
             else comparer.sign_equal)
    n = len(golds)
    n_exact = sum(1 for g in golds if g is not None)
    recall = rank1 = top3 = in_list = 0
    mrr_num = 0.0
    skel_hits = 0
    skel_mrr_num = 0.0
    n_cand = 0
    n_false = 0
    for i, cands in enumerate(cand_lists):
        n_cand += len(cands)
        gold = golds[i]
        gnorm = norm(gold) if gold is not None else None
        skel_gold = (gold_skeletons[i] if gold_skeletons is not None
                     else (strip_maters(norm(gold))
                           if gold is not None else None))
        # False candidates: neither gold nor a documented form.
        for c in cands:
            if (gnorm is not None and norm(c) == gnorm) or \
                    norm(c) in valid:
                continue
            n_false += 1
        if skel_gold is not None:
            for j, c in enumerate(cands, 1):
                if strip_maters(norm(c)) == skel_gold:
                    skel_hits += 1
                    skel_mrr_num += 1 / j
                    break
        if gold is None:
            continue
        rank = None
        for j, c in enumerate(cands, 1):
            if equal(c, gold):
                rank = j
                break
        if rank is not None:
            recall += 1
            mrr_num += 1 / rank
            if rank == 1:
                rank1 += 1
            if rank <= 3:
                top3 += 1
            if rank <= TOP8:
                in_list += 1
    out = {
        "n": n,
        "n_exact_scored": n_exact,
        "exact_candidate_recall": round(recall / n_exact, 4)
        if n_exact else None,
        "exact_candidate_recall_n": recall,
        "exact_in_list_top8": round(in_list / n_exact, 4)
        if n_exact else None,
        "exact_in_list_top8_n": in_list,
        "exact_rank1": round(rank1 / n_exact, 4) if n_exact else None,
        "exact_rank1_n": rank1,
        "exact_top3": round(top3 / n_exact, 4) if n_exact else None,
        "exact_top3_n": top3,
        "skeleton_recall": round(skel_hits / n, 4),
        "skeleton_recall_n": skel_hits,
        "mrr_skeleton": round(skel_mrr_num / n, 4),
        "mrr_exact": round(mrr_num / n_exact, 4) if n_exact else None,
        "false_candidate_rate": round(n_false / n_cand, 4)
        if n_cand else None,
        "false_candidates_n": n_false,
        "total_candidates_n": n_cand,
        "mean_candidates": round(n_cand / n, 2) if n else 0,
    }
    return out


CONFIGS = {
    "baseline": None,  # single converter spelling, not a generator
    "default (R1-R7 + lexicon)": {},
    "+haplography (R11)": {"haplography": True},
    "+short-maters (R8-R10)": {"short_maters": True},
    "both flags": {"haplography": True, "short_maters": True},
}


def evaluate_main(rows, comparer, valid, lex_keys):
    """KOSH v3: all-944 + test-90 (+/- doc-17) + leak split, both
    comparison methods, all five systems."""
    words = [r["trc"] for r in rows]
    golds = [r["m"] for r in rows]
    baselines = cand.baseline_spellings(words)
    gen_lists = {}
    for name, kwargs in CONFIGS.items():
        if kwargs is None:
            continue
        recs = cand.generate_many(words, **kwargs)
        gen_lists[name] = [[c["spelling"] for c in rec["candidates"]]
                           for rec in recs]
    systems = {"baseline": [[b] for b in baselines]}
    systems.update(gen_lists)
    leaks = [lexicon_leak(r["trc"], lex_keys) for r in rows]
    attested = mod_b.load_attested_spellings()
    n_in_tables = sum(
        1 for r in rows
        if r["m"].lower().replace("(", "").replace(")", "") in attested)
    test_idx = [i for i, r in enumerate(rows) if r["split"] == "test"]
    doc17_idx = [i for i, r in enumerate(rows)
                 if norm_key(r["trc"]) in DOC17_NORM]
    subsets = {
        "all-944": list(range(len(rows))),
        "test-90": test_idx,
        "test-90-excl-doc17": [i for i in test_idx if i not in doc17_idx],
        "flagged-lexicon-leak": [i for i, f in enumerate(leaks) if f],
        "unflagged": [i for i, f in enumerate(leaks) if not f],
    }
    report: dict = {
        "n_rows": len(rows),
        "n_lexicon_leak": sum(leaks),
        "n_doc17_in_v3": len(doc17_idx),
        "n_in_ranker_tables": n_in_tables,
        "subsets": {k: len(v) for k, v in subsets.items()},
    }
    for method in ("letter", "sign"):
        report[method] = {}
        for subset, idx in subsets.items():
            report[method][subset] = {}
            for sys_name, lists in systems.items():
                report[method][subset][sys_name] = score_lists(
                    [golds[i] for i in idx],
                    [lists[i] for i in idx], valid, comparer, method)
    return report


def evaluate_heldout(items, comparer, valid, lex_keys, v3_gold):
    """OpenAMPD held-out: skeleton metrics + FCR on all 202 words
    (gold skeleton from the transliteration); exact metrics only on
    the diagnostic subset with a KOSH v3 M spelling."""
    words = [it["input_transliteration"] for it in items]
    gold_skel = [skeleton_of_trc(w) for w in words]
    baselines = cand.baseline_spellings(words)
    systems = {"baseline": [[b] for b in baselines]}
    for name, kwargs in CONFIGS.items():
        if kwargs is None:
            continue
        recs = cand.generate_many(words, **kwargs)
        systems[name] = [[c["spelling"] for c in rec["candidates"]]
                         for rec in recs]
    # Diagnostic exact subset: words with a KOSH v3 M spelling
    # (hyphen-normalised trc match). Leaked by construction.
    diag_idx = [i for i, w in enumerate(words)
                if norm_key(w) in v3_gold]
    diag_golds = [v3_gold[norm_key(words[i])] for i in diag_idx]
    report: dict = {
        "n_items": len(items),
        "n_forward_failed_reverse_direction": sum(
            1 for w in words if any(c in w for c in "čǰõ")),
        "n_diagnostic_exact_subset": len(diag_idx),
        "diagnostic_words": [words[i] for i in diag_idx],
        "n_in_ranker_tables": sum(
            1 for it in items if it.get("in_ranker_tables", False)),
    }
    for method in ("letter", "sign"):
        report[method] = {}
        for sys_name, lists in systems.items():
            # Skeleton + FCR on all 202 (golds None, skeletons given).
            report[method]["all-202-skeleton"] = report[method].get(
                "all-202-skeleton", {})
            report[method]["all-202-skeleton"][sys_name] = score_lists(
                [None] * len(words), lists, valid, comparer, method,
                gold_skeletons=gold_skel)
        # Exact diagnostic on the small subset (both methods).
        report[method]["diagnostic-exact"] = {}
        for sys_name, lists in systems.items():
            report[method]["diagnostic-exact"][sys_name] = score_lists(
                diag_golds, [lists[i] for i in diag_idx],
                valid, comparer, method)
    return report


def print_table(report, label):
    print(f"\n== {label} ==")
    for method in ("letter", "sign"):
        print(f"  -- comparison: {method} "
              f"({'letters' if method == 'letter' else 'sign sequences'}) --")
        for subset, systems in report[method].items():
            print(f"  [{subset}]")
            print("    system                       recall  inlist8 "
                  "rank1   top3   skelRc  skMRR    MRR    FCR    meanC")
            for name, m in systems.items():
                def f(v):
                    return f"{v:>6.1%}" if isinstance(v, float) else "     —"
                print(f"    {name:<28}"
                      f"{f(m['exact_candidate_recall'])}"
                      f"{f(m['exact_in_list_top8'])}"
                      f"{f(m['exact_rank1'])}"
                      f"{f(m['exact_top3'])}"
                      f"{f(m['skeleton_recall'])}"
                      f"{m['mrr_skeleton']:>7.3f}"
                      f"{f(m['mrr_exact'])}"
                      f"{f(m['false_candidate_rate'])}"
                      f"{m['mean_candidates']:>7.2f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None, help="JSON report file")
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    comparer = Comparer()
    valid = load_valid_forms()
    lex_keys = load_lexicon_keys()
    print(f"valid documented forms for FCR: {len(valid)}")
    print(f"converter/huzwaresh lexicon keys: {len(lex_keys)}")

    rows = [json.loads(l) for l in
            KOSH_V3.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    print(f"\nKOSH v3 main set: {len(rows)} rows ...", flush=True)
    main_report = evaluate_main(rows, comparer, valid, lex_keys)
    print(f"  lexicon-leak flagged: {main_report['n_lexicon_leak']} "
          f"(doc-17: {main_report['n_doc17_in_v3']}); "
          f"in_ranker_tables: {main_report['n_in_ranker_tables']}/"
          f"{len(rows)} (degenerate split — see docstring)")
    print_table(main_report, "KOSH v3 main set (gold = M spelling)")

    items = [json.loads(l) for l in
             HELDOUT_SET.read_text(encoding="utf-8").splitlines()
             if l.strip()]
    v3_gold = {}
    for r in rows:
        v3_gold.setdefault(norm_key(r["trc"]), r["m"])
    print(f"\nHeld-out OpenAMPD set: {len(items)} words ...", flush=True)
    held_report = evaluate_heldout(items, comparer, valid, lex_keys,
                                   v3_gold)
    print(f"  diagnostic exact subset (KOSH M spelling exists): "
          f"{held_report['n_diagnostic_exact_subset']} words: "
          f"{held_report['diagnostic_words']}")
    print(f"  words with č/ǰ/õ (baseline '?' in reverse direction): "
          f"{held_report['n_forward_failed_reverse_direction']}")
    print_table(held_report, "Held-out OpenAMPD (skeleton + FCR; "
                             "exact only on the diagnostic subset)")

    report = {"main_kosh_v3": main_report, "heldout_openampd": held_report}
    out = Path(a.out) if a.out else RESULTS
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"\nreport written: {out}")
    print("No default changed by this run: the generator stays "
          "experimental and opt-in; the converter is untouched.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
