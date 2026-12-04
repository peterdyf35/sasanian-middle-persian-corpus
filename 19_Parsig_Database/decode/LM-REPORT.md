# Pārsīg Database — sentence-level LM rescoring

**Status: built, tuned on DEV, evaluated once on held-out TEST.
Headline: 41.0% → 44.0% exact word match (+3.0 points, +205 words).
Branch: `parsig-extract`. Code: `19_Parsig_Database/decode/lm/`.
Date: 2026-12-04. Nothing committed, nothing pushed; main untouched.**

## 0. Headline numbers

| Item | Number |
|---|---|
| Frozen decoder, no LM (re-run, §1) | **exact@1 41.0% (2,803/6,838)**, top-5 55.6% |
| + sentence LM rescoring (§3) | **exact@1 44.0% (3,008/6,838)**, top-5 55.6% (unchanged) |
| LM net effect | **+3.0 points** (+387 picks fixed, −182 broken, of 2,358 changed) |
| Seen words (n=6,324) | 44.3% → **47.6%** |
| Unseen / OOV words (n=514) | 0.0% → 0.0% (by construction) |
| Greedy baseline, same 6,838 words (re-run, §1) | exact@1 9.9% (678) / 12.1% minus short vowels |
| Best LM config (tuned on DEV only) | trigram Kneser-Ney, D=0.5, **contextual-residual** weight β=0.5 |
| Dev (n=2,761): base → LM | 42.4% → 45.1% (+2.7 points) |
| Oracle ceiling (true word in top-10, dev) | 63.1% |

**Bottom line:** the goal is met — a documented crossing of 41%, +3.0 points
attributable to the LM alone, tuned on DEV and evaluated once on TEST.
The key finding (§2.2) is that the *naive* combination (adding log P_LM)
hurts at every weight on DEV, because it double-counts the unigram prior
the decoder already carries; only the *contextual residual*
(log P_LM − log P_uni) helps. The gain comes mostly from frequent
function-word confusions (tan←tō, kē←ka, uš←az), not from the
vowel-length cases alone (§3.3).

## 1. Benchmark re-run (Step 2 — frozen baseline, verified first)

### 1.1 Map version check
`codepoint_map.json` in the repo is v2: **57 codepoints, 125 sign keys,
š present** in the top-5 rows, 112 logogram entries. One correction to the
record: the top-5 rows cover **35 distinct characters**, not 37 — the
"37-char alphabet" in DECODER-REPORT.md §1 is the EM charset, while the
linguistic filter set in `build_lexicon.py` is 41 chars; 6 of those
(j, o, q, ʾ, β, δ) never appear in any key's top-5. Nothing in the
decoder depends on this; it is a bookkeeping correction only.

### 1.2 Greedy baseline re-run (v2 map, exact same 6,838 test words)
Re-ran the greedy top-1 rule (no lexicon) on the linguistic test pairs from
the committed `splits_decoder.json`. **Recorded figures confirmed exactly:**

| | re-run | recorded (DECODER-REPORT.md) |
|---|---|---|
| greedy exact@1 (full) | **9.92% (678/6,838)** | 9.9% |
| greedy exact@1 (minus short vowels) | **12.12% (829/6,838)** | 12.1% |
| decoder exact@1 (λ=0.5, train lexicon) | **40.99% (2,803/6,838)** | 41.0% |
| decoder top-5 / in-top-50 | 55.59% / 71.09% | 55.6% / 71.1% |

Decoder top-1 agreement with the committed `decoder_eval_recs.json`:
**6,838/6,838** — the re-run reproduces the frozen baseline bit-for-bit.

### 1.3 Seen vs unseen words (the two metrics must not be conflated)
Test words split by whether their transliteration appears in the train
lexicon (seen = in-lexicon type; unseen = truly OOV word, not just an
unseen line). Accuracy is reported separately for each group, for both the
decoder and the greedy baseline:

| | n | decoder exact@1 | decoder top-5 | greedy exact@1 | greedy nv |
|---|---|---|---|---|---|
| **Seen** (in train lexicon) | 6,324 | **44.32%** (2,803) | 60.10% | 10.72% (678) | 12.97% |
| **Unseen** (OOV) | 514 | **0.00%** | 0.00% | 0.00% (0) | 1.75% (9) |
| All | 6,838 | 40.99% | 55.59% | 9.92% | 12.12% |

Notes:
- The decoder's 41.0% headline is entirely a seen-word number: all 2,803
  correct decodes are seen words. An OOV word cannot be returned by a
  lexicon-constrained decoder, so unseen accuracy is 0 by construction.
- The greedy baseline is *not* lexicon-constrained, so it can occasionally
  spell an OOV word right by luck: 0 full-word, 9 skeleton-right (nv).
  Its seen-word accuracy (10.7%) is barely above its overall figure —
  the greedy rule fails almost everywhere, not just on OOV.
- The 7.5% OOV rate therefore caps the frozen decoder at 92.5% even in
  principle; the LM (a rescorer over the same candidate lists) cannot
  touch unseen words either (§3).

## 2. LM method + tuning (Step 3)

### 2.1 Design
- **Model:** word trigram with interpolated Kneser-Ney backoff to bigram
  (also KN), backing off to the unigram continuation distribution.
  Absolute discount D, tuned on DEV. Chosen over add-k because the corpus
  is small (~30k tokens, ~4k types): most test trigrams are unseen, and
  KN's continuation counts give unseen-but-plausible words a sane
  probability instead of zero, while the backoff chain degrades gracefully.
  Trigram perplexity on DEV is 239 (bigram 321; test 283/355) — high, as
  expected for this corpus size; the LM is a weak model, which is why its
  weight needs care (§2.2).
- **Training data:** TRAIN lines' Transcription word sequences ONLY,
  rebuilt from `19_Parsig_Database/extracted/` with the committed split
  (byte-identical to `splits_decoder.json` — verified: rebuilt train/test/
  dev pairs match the committed files exactly). Two LMs: one on train_sub
  lines (1,807 lines, 27,232 tokens) for DEV tuning, one on all train
  lines (2,007 lines, 29,994 tokens) for the final TEST eval. Test lines'
  Transcriptions were never used for training or tuning.
  - Sequences use the same pair filter as `build_lexicon.pairs_of`:
    positions whose Text word carries editorial marks (`# % ^ [ ]` …)
    are dropped from both the lattice and the LM (2,255/36,835 tokens,
    ~6%), so LM context matches the evaluated positions exactly.
- **Rescoring:** for each line, the frozen decoder's top-10 candidates per
  word (λ=0.5; train lexicon for test, train_sub lexicon for dev), then
  exact Viterbi over the candidate lattice (backpointer DP, states are
  (prev, cur) word pairs; K=10, lines ~14 words — trivial cost).
  Total score per word = decoder final score (alignment + λ·unigram prior,
  or the single-sign posterior log-prob) + β · LM term.
- **Runtime:** decoding dominates (~40 ms/word in this run to produce
  top-10 lists); Viterbi rescoring adds ~6 ms/word (~15% overhead).
  CLI: ~1.6 s for a 4-word line including interpreter and data load.

### 2.2 The naive combination hurts — the residual fixes it
Grid on DEV (n=2,761): orders 2/3 × D ∈ {0.1, 0.5, 0.75} ×
β ∈ {0, 0.05, …, 1.0}, raw LM term first.

- **Raw log P_LM: worse than no LM at every β > 0, both orders.**
  Best raw point is β=0 itself (42.41%). At β=0.5 (trigram, D=0.1) dev
  falls to 41.51% (1,152 picks changed, +123/−148); at β=1.0 it falls to
  35.42%. The LM flips ~40% of words and is net negative throughout.
- **Diagnosis:** the decoder's base score already contains λ·log P_uni(w).
  Adding β·log P_LM(w|context) counts the unigram prior a second time,
  systematically over-promoting frequent words. The LM's *contextual*
  information is what we want, not its marginal.
- **Fix — contextual residual:** LM term = log P_LM(w|context) − log P_uni(w).
  This is the context-only signal (a pointwise-mutual-information-style
  term); a word the LM likes only because it is frequent contributes ~0.
  With the residual, **every** tested β in 0.1–1.0 beats the base on DEV,
  peaking at β=0.5.

### 2.3 Tuning result (DEV only)
| Config | dev exact@1 | changed | +/− |
|---|---|---|---|
| base (β=0) | 42.41% | 0 | — |
| **residual, trigram, D=0.5, β=0.5** | **45.06%** | 846 | **+141/−68** |
| residual, trigram, D=0.1, β=0.3 | 44.55% | 702 | +113/−54 |
| residual, trigram, D=0.5, β=0.3 | 44.48% | 558 | +96/−39 |
| residual, bigram, D=0.5, β=0.5 | 44.33% | 815 | +116/−63 |
| residual, trigram, D=0.5, β=1.0 | 43.28% | 1,262 | +178/−154 |
| residual, trigram, D=0.5, β=2.0 | 34.99% | 1,658 | +170/−375 |

The peak is broad (β=0.3–0.5 all give +2.1 to +2.7 on DEV), so the tuned
β=0.5 is not a knife-edge. Trigram beats bigram at the same β, as expected:
the extra context word carries signal. Full grid in `tune_dev.json`.
Oracle ceiling on DEV (true word in the top-10 list): **63.1%** — the
rescorer captures about a seventh of the available headroom.

## 3. Impact on TEST (Step 4 — evaluated once, at the DEV-tuned config)

Config: residual trigram, D=0.5, β=0.5, LM trained on all train lines.

| | n | without LM | with LM | Δ |
|---|---|---|---|---|
| **exact@1 (all)** | 6,838 | 40.99% (2,803) | **43.99% (3,008)** | **+3.00 pts (+205 words)** |
| top-5 | 6,838 | 55.59% | 55.59% | 0 (reranking only) |
| **seen words** | 6,324 | 44.32% | **47.56%** | +3.24 pts |
| unseen words | 514 | 0.00% | 0.00% | 0 (cannot change) |

Changed picks: **2,358** (34% of words) — **+387 fixed, −182 broken**.
Dev→test agreement: DEV +2.65 pts, TEST +3.00 pts at the same config, so
there is no sign of overfitting to DEV.

Sensitivity (not tuning — same config family, reported for robustness):
- β=0.3 → 43.29%; β=0.4 → 43.77% (smooth curve, peak at tuned β=0.5).
- Same config but LM trained on train_sub only (the tuning LM): 44.03% —
  retraining on all train lines is immaterial (+0.04).
- Raw-LM contrast (trigram D=0.1, β=0.1, its least-bad DEV point): 40.96%,
  i.e. no gain on TEST either — the residual is what makes the LM work.

### 3.1 Good examples (LM fixed the pick; true word in context)
| Signs | True | Base pick | LM pick | Line (LM reading vs true) |
|---|---|---|---|---|
| فقفقث | šāh | wēš | **šāh** | `pad hēm ī dēn ud ī šāh wahrām ī` / true `pad nām ī yazdān madan ī šāh wahrām ī` — the famous §5.2 shifted-alignment case, fixed once by context |
| ئئفلصتغمقثآ | spitāmān | daštān | **spitāmān** | — |
| خلفقث | aziš | az | **aziš** | — |
| اضتخقثآ | wistāx | stāyišn | **wistāx** | — |
| ئجغآ | garān | ān | **garān** | — |
| باا | bun | be | **bun** | — |
| (in-line) | dānāg | gyāg | **dānāg** | `pad dānāg mēnōg ī xrad` / true `pursīd dānāg mēnōg ī xrad` |
| (in-line) | awiš | nē | **awiš** | `ud pad nēkīh awiš māh spāsdārīh har` / true `… awiš madārīh spāsdārīh weh` |
| (in-line) | kirbag | kaš | **kirbag** | `ud pad kirbag ud bazag mār hēnd` / true `ud pad kirbag ud bazag āmār bawēd` |
| (in-line) | wišōbēd | wēnēd | **wišōbēd** | `čē ān ī pad dād ud nē wišōbēd` / true `čē ān ī frašgirdīg pattāyēd ud nē wišōbēd` |

Most frequent fixes (all 6,838 words): tan←tō (23), kē←ka (20),
uš←az (19), dānāg←gyāg (16), rāy←nē (15), be←bē (15), ka←ud (14),
guft←gōšt (11), har←kē (10), ast←ī (10).

### 3.2 Bad examples (LM broke a correct pick)
| Signs | True (= base) | LM pick |
|---|---|---|
| (frequent) | bē | bar (12× — the LM's worst habit: bar is frequent after many contexts) |
| (frequent) | ham | az (6×) |
| (frequent) | mad | ud (5×) |
| (frequent) | paydāg | ētāg (4×) |
| غآغضتی | xwāstag | anāst |
| بئفقث | bēš | bē |
| ئئجافقث | srōš | rāh |
| اخقثجغم | wahrām | xwāhēm |
| سغآ | mān | ān |
| نلم | razm | raz |

### 3.3 What the LM actually fixes
- **Vowel-length confusions are only a minority of the gain:** of the 387
  fixes, just **57** have the same consonant skeleton as the base pick
  (be←bē, kē←ka, rōšnīh←rašnīh…), vs 8 such breaks. The LM does help
  there (57–8 = +49 net), but the bulk of the +205 net comes from
  frequent-function-word confusions where the base pick is a *different*
  word the decoder over-promotes (tō for tan, nē for rāy, az for uš,
  ud for ka) — the residual term demotes the over-frequent impostor
  when the context does not support it.
- **Single-sign (logogram) words are essentially untouched:** 1,307
  positions, LM changed **1** — and that one was wrong
  (sign `ب`, true ī, base ī → LM be). The posterior gaps are far larger
  than any LM term, so the §4 logogram fix is protected by construction.
- **Wrong→wrong churn dominates the changed picks:** of 2,358 changed
  picks, 1,789 move from one wrong word to another (the true word is in
  neither). The net +205 is the balance of a large churn, not a surgical
  correction — expect the gain to be fragile to LM changes (see §4).
- **Shifted-alignment errors (§5.2 of DECODER-REPORT.md) are mostly NOT
  fixed:** šāh←wēš happened once; nām, yazdān, madan, abāg-type words
  remain wrong. The LM can only pick among the decoder's top-10, and in
  most shifted cases the true word's alignment score is so far behind
  that context cannot rescue it — that still needs a better emission
  model, not a better rescorer.

## 4. Limitations and what is still uncertain
1. **The LM is weak and small.** 30k training tokens, test perplexity 283.
    Trigram hits are rare; most of the model's mass sits in the bigram /
    unigram backoff. A bigger in-domain corpus (or the full Pārsīg
    extraction, groups beyond 1+3) is the obvious way to strengthen it —
    but that changes the training data, not just the rescorer, and needs
    a decision.
2. **The gain is a balance of churn, not precision.** +387/−182 over 2,358
    changed picks. A slightly different LM (different smoothing, different
    β) moves the balance; the β curve is smooth and the DEV→TEST transfer
    held, but the +3.0 should be read as "about +3", not an exact constant.
3. **OOV is untouched by design.** 514 test words (7.5%) stay at 0%.
    Only a bigger lexicon (full-corpus or KOSH — both measured before at
    +2.0 / +0.0 on the word decoder) or a character-level fallback can
    move those, and the LM cannot help there.
4. **Residual β was tuned on DEV (n=2,761).** The peak is broad and TEST
    confirms it, but DEV is small; a different DEV slice could shift the
    peak between β=0.3 and β=0.5 (±0.7 pts on TEST). The reported headline
    uses the single DEV-best config with no TEST-side selection.
5. **Two bugs found and fixed during this work** (both in the new code,
    neither in the frozen files): (a) the first line-reconstruction
    omitted `build_lexicon.pairs_of`'s editorial-mark filter, so rebuilt
    pairs did not match the committed split — fixed, now byte-identical;
    (b) `LOG_FLOOR` was referenced in `rescore.py` but defined only in
    `ngram_lm.py` — it only fired for LM-unseen words (residual ≈ 0 by
    design), found by the sensitivity run, fixed by import.
6. **No Pārsīg data entered any spelling-model split.** The LM is trained
    on Pārsīg Transcriptions, same as the decoder's lexicon — it is a
    reading aid, same as the map. The print-vs-M contract question does
    not affect this work.

## 5. Files (all new, uncommitted, under `19_Parsig_Database/decode/lm/`)
- `ngram_lm.py` — KN trigram LM (train/save/load); rebuilds counts from
  the committed data: `python3 ngram_lm.py --build [--train-sub]`.
- `rescore.py` — candidate decoding + Viterbi rescoring + eval/tune CLI:
  `--decode-dev/--decode-test`, `--tune`, `--eval --beta 0.5 --order 3
  --discount 0.5 --residual`, `--line "<raw Text>"`.
- `lm_counts.json` (all train lines, 29,994 tokens) and
  `lm_counts_trainsub.json` (train_sub, 27,232 tokens) — trained counts.
- `candidates_dev.json` / `candidates_test.json` — frozen decoder top-10
  per word (cached so eval/tune re-runs need no re-decoding).
- `tune_dev.json` — full DEV grid; `eval_test.json` — headline TEST
  numbers; `eval_test_examples.json` — first 400 changed picks on TEST.
- `LM-REPORT.md` — this file.
- Scratch (not in the repo): `~/workspace/parsig-recon/decode_work/
  step2_benchmark.py`, `step2_benchmark.json`.

## 6. Suggested next steps (for the user's decision, not started)
1. **Commit this step** (`decode/lm/` + `LM-REPORT.md`) to `parsig-extract`
    — currently all uncommitted in the working tree.
2. **EM re-init for the shifted-alignment problem** (DECODER-REPORT.md
    §5.2/§7.2) — still the only route to nām/šāh-type words at scale; the
    LM fixed šāh once but cannot fix the class.
3. **Bigger LM training data** — e.g. train the LM on all Pārsīg groups'
    Transcriptions (not just groups 1+3 lines with Text), or on the
    TITUS/OpenAMPD transliteration text; needs a decision on what counts
    as in-domain, and it would no longer be "the same corpus only".
4. **Character-level OOV fallback** for the 514 unseen words (currently 0%
    by construction) — separate task, needs design.
