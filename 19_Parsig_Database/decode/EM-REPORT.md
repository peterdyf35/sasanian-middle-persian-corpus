# Pārsīg EM retraining — fixing the shifted-alignment errors (v3 map)

Step 5 of the roadmap. The v2 map (hard Viterbi EM, short-word init) is frozen
in `codepoint_map.json`; the new map is a **separate file**,
`codepoint_map_v3.json`. Nothing committed or pushed; all work below is in the
working tree on branch `parsig-extract` (HEAD `100a88d34`).

**Headline (held-out test, n = 6,838 words, test used once at the end):**

| | v2 | v3 (this step) |
|---|---|---|
| greedy exact@1 (full / minus short vowels) | 9.92% / 12.12% | 9.96% / 12.23% |
| decoder exact@1, λ=0.5 | 40.99% | **42.44%** |
| decoder exact@1, λ=0.25 (dev-tuned for v3) | — | **43.21%** |
| top-5 | 55.59% | **59.53%** (λ=0.5) / 59.83% (λ=0.25) |
| decoder + frozen LM (β=0.5, residual trigram) | 43.99% | **47.40%** (λ=0.5) / 46.99% (λ=0.25) |
| seen words (6,324) | 44.32% → 47.56% with LM | 45.89% → **51.25%** with LM (λ=0.5) |
| truly unseen words (514, OOV) | 0% | 0% (unchanged — by construction) |

**The honest headline first:** the retraining improves the decoder and the
combined system, but it does **not** fix the eight named shifted-alignment
words at top-1. On test they are 0/188 under both v2 and v3 (see §3 for why,
and what would actually fix them). The +2.2pp decoder gain comes from a
different, larger class of words — the vowel-initial words the soft EM
learned — not from nām/šāh-type words.

**Clarification — what the +2.2pp is (added in the regression check,
`REGRESSION-REPORT.md` §1.6).** The +2.2pp is the *decoder-only* gain at
λ=0.25 on test: v3 43.21% vs v2 40.99% (43.21 − 40.99 = 2.22pp;
`lm_eval_v3.json`, `test_lam0.25.base_exact1` = 0.43214). It is **not** the
headline gain. The headline combined-system gain is **+3.41pp**: v3+LM
47.40% vs v2+LM 43.99% (λ=0.5, β=0.5). Decoder-only at λ=0.5 is +1.45pp
(42.44% vs 40.99%). Note the λ=0.25 comparison pits v3-at-λ=0.25 against
v2-at-λ=0.5 (v2 was never run at λ=0.25 on test); the like-for-like dev
figure is +3.48pp (45.71% vs 42.23%).

## 1. Method and initializations tried

**The v2 failure mode (diagnosed before retraining).** The v2 EM is hard
(Viterbi) EM from a short-word-only init (positional counts from pairs with
len ≤ 3 and delta = 0). Two traps:

1. *Init trap.* A sign key's init row comes from short words only; the
   all-delta=0 counts are used as backoff **only when a key has no short-word
   evidence at all**. So abundant delta=0 evidence is discarded: 143× `abāg`
   (→ `ج[I]=a`) and 125× `ohrmazd` (→ `غ[I]=o`) never contribute to the init
   of their keys. Once the Viterbi alignment prefers the wrong match, the
   M-step reinforces it forever.
2. *Floor-vs-skip trap.* For a word whose first char is a vowel (ēn, āb, ōy,
   ēk, ēdōn, ō, …), the true first-sign emission starts near zero (the model
   has learned that word-initial vowels are usually unwritten), and matching
   with a floor emission (~log 0.0005 ≈ −7.6) is always worse than skipping
   the sign (log 0.10 = −2.3). Hard EM never assigns the vowel, so the count
   never grows. Measured first-char emissions under v2: `ث[I]→ē` 0.0005 (ēn,
   193 train pairs), `س[I]→ā` 0.0005 (āb, 101), `ا[I]→ō` 0.0003 (ōy, 93),
   `خ[I]→ē` 0.0004 (ēk, 93), `غ[I]→ē/ō` 0.0002 (ēdōn 108, ō 89),
   `ج[I]→a` 0.0000 (abāg, 144), `غ[I]→o` 0.0000 (ohrmazd, 140).

**The retraining script** is `em_retrain.py` (parameterized version of the v2
recipe `decode_em4.py`; same pair-HMM, same fixed skip probs — short vowel
0.35, long vowel 0.08, consonant 0.02, extra-sign 0.10, trailing-aleph 0.50 —
same damping 0.4, same train pairs only). New in this step:

- **Soft EM** (`--em soft`): forward–backward expected match counts instead
  of Viterbi hard counts. Fractional mass lets a rare reading accumulate over
  many pairs instead of needing to win a single Viterbi alignment outright.
- **Multi-start inits** (`--init`): `short` (v2 recipe), `all0` (positional
  counts from ALL delta=0 pairs, any length), `blend` (short + α·all-delta=0),
  `v2` (warm start from the frozen v2 probs), `uniform` (flat rows),
  `rand` (short init + lognormal noise).
- **First-sign skip penalty** (`--q-first`): a cheaper/more expensive skip
  for the first sign only.
- **Deterministic annealing** (`--anneal`): smoothing α 2.0 → 0.5 and skip
  q 0.02 → 0.10 across iterations (start strict, relax to v2 values).
- **Model averaging** (`interp.py`, scratch): linear interpolation of two
  models' full emission tables, evaluated like any other candidate.

**Candidates run** (all on TRAIN pairs only, 26,422 EM pairs; 15 iterations
unless noted). The c0 reproduction is exact: final score −256,702, mean
top-1 0.621, top-1 agreement with the v2 model 125/125 — the harness
reproduces v2 bit-for-bit, so the differences below are real.

| id | init | EM | iters | note |
|---|---|---|---|---|
| c0 | short | viterbi | 15 | v2 reproduction (sanity check) |
| c1 | all0 | viterbi | 15 | all delta=0 pairs as init |
| c2 | blend 0.5 | viterbi | 15 | short + 0.5·all-delta=0 |
| c3 | short | **soft** | 15 | **selected as v3** |
| c4 | all0 | soft | 15 | |
| c5 | uniform | soft | 15 | |
| c6 | uniform | viterbi | 15 | control: uniform + hard EM |
| c7 | short | viterbi | 15 | q_first = 0.02 |
| c8 | short | soft + anneal | 15 | |
| c9 | uniform | soft + anneal | 15 | |
| c10 | short | soft | 30 | longer run of c3 |
| c11 | short | soft + anneal | 30 | longer run of c8 |
| c12 | uniform | soft | 30 | longer run of c5 |
| i_v2c3_50/25/75 | — | interpolation | — | w·v2 + (1−w)·c3, w = 0.5/0.25/0.75 |
| i_c1c3_50, i_c10c1_50 | — | interpolation | — | 50/50 mixes |

**Seeds:** all 13 candidates used deterministic initializations (short / all-delta=0 / blend / uniform); no seeded random restart (`rand` mode in `em_retrain.py`, `--seed`, default 0) was run in this experiment, so there is no seed value to record for any candidate. The mechanism is available for future multi-start runs.

**Selection rule (stated before running):** best dev decoder exact@1
(train_sub lexicon, λ=0.5), with the problem-word diagnostics as a
secondary check. Test was touched only once, at the end, for §4.

## 2. Dev comparison (selection set: 2,761 linguistic dev pairs)

| candidate | greedy full / nv | decoder exact@1 | top-5 | seen exact@1 |
|---|---|---|---|---|
| v2 (frozen) | 10.61% / 12.21% | 42.41% | 57.33% | 46.16% |
| c0 (v2 repro) | 10.61% / 12.21% | 42.41% | 57.33% | 46.16% |
| c1 all0/vit | 11.01% / 12.79% | 43.35% | 62.15% | 47.18% |
| c2 blend/vit | 10.68% / 12.35% | 43.32% | 61.17% | 47.14% |
| **c3 short/soft** | 10.65% / 12.28% | **44.84%** | 62.26% | 48.80% |
| c4 all0/soft | 10.58% / 11.84% | 43.72% | 61.79% | 47.58% |
| c5 uniform/soft | 10.58% / 11.84% | 44.48% | 62.37% | 48.40% |
| c6 uniform/vit | 10.58% / 11.55% | 32.42% | 43.61% | 35.28% |
| c7 q_first=0.02 | 10.68% / 12.42% | 41.87% | 57.62% | 45.57% |
| c8 short/soft/anneal | 10.65% / 11.88% | 44.84% | 62.51% | 48.80% |
| c9 uniform/soft/anneal | 10.58% / 11.84% | 44.37% | 62.04% | 48.29% |
| c10 short/soft 30it | 10.58% / 11.81% | 44.66% | **63.53%** | 48.60% |
| c11 short/soft/ann 30it | 10.58% / 11.84% | 44.62% | 62.55% | 48.56% |
| c12 uniform/soft 30it | 10.58% / 11.84% | 44.40% | 62.12% | 48.32% |
| i_v2c3_50 | 10.58% / 12.24% | 43.86% | 61.68% | — |
| i_v2c3_25 | 10.58% / 12.24% | 44.15% | 62.98% | — |
| i_v2c3_75 | 10.61% / 12.21% | 43.75% | 58.89% | — |
| i_c1c3_50 | 10.58% / 15.72% | 44.33% | 63.20% | 48.25% |
| i_c10c1_50 | 10.58% / 15.72% | 44.37% | 63.09% | 48.29% |

Unseen-word exact@1 is 0.00% for every candidate (by construction — the
decoder can only return lexicon words). Dev OOV rate 8.1% (224/2,761).

**What the table says:**

- **Softness is the ingredient that matters, not the init.** Every soft-EM
  run lands at 43.7–44.8% regardless of init (short / all0 / uniform), and
  all three converge to nearly the same expected log-likelihood (~−219,000;
  c3 −219,096, c5 −219,118, c12 −218,892). Uniform + hard EM collapses to
  32.42% (c6); uniform + soft EM reaches 44.48% (c5). The init only matters
  for hard EM.
- **The first-sign skip penalty hurts** (c7: 41.87% < v2's 42.41%). The
  diagnosis in §1 was right: the mechanism is missing emissions, not
  first-sign skipping.
- **The all-delta=0 init helps hard EM** (c1: 43.35% vs 42.41%) — it fixes
  `abāg`'s first char (`ج[I]→a`: 0.000 → 0.171) — but soft EM from the plain
  short init does better overall, and c1 does not fix abāg at top-1 anyway
  (§3).
- **Longer training does not help exact@1.** 30-iteration soft runs
  (c10–c12) match or slightly trail their 15-iteration versions on exact@1;
  c10's only edge is top-5 (63.53%).
- **Interpolation does not beat the best single candidate.** The best mix
  (i_v2c3_25, 44.15%) trails c3 (44.84%). (The mixes do show a curiously
  high greedy-nv, 15.72% for the c1/c3 mixes vs ~12% for the parents —
  reported as measured; it is not the selection metric and was not pursued.)
- **λ re-tunes for the new map.** On dev, c3 at λ=0.25 gives 45.71% vs
  44.84% at λ=0.5; v2 at λ=0.25 gives 42.23% vs 42.41% at λ=0.5. The optimum
  shift is map-specific, so λ=0.25 is the dev-tuned value for v3 (test
  confirms it: 43.21% vs 42.44%, §4). For the LM-rescored metric the dev
  optimum stays λ=0.5 (see §4).

**Selection: c3** (short-word init + soft EM, 15 iters, damped 0.4) is v3:
tied-best dev exact@1 (44.84%, with c8), simplest recipe, fully converged
at 15 iterations. c8 ties on exact@1 with a slightly better top-5 (62.51%
vs 62.26%) but needs annealing; c10 has the best top-5 (63.53%) at a
slightly lower exact@1 (44.66%). None of the three fixes the §3 words.

## 3. Problem-word diagnostics: before / after

Diagnostic set (the shifted-alignment class): nām, šāh, yazdān, madan,
abāg, čiyōn, ohrmazd, bawēd. Dev counts: nām 7, abāg 8, čiyōn 8, ohrmazd
15, bawēd 17 (šāh, yazdān, madan have 0 dev occurrences — their dev row is
empty, so train accuracy is reported as a diagnostic only, never as a
selection criterion).

**Dev top-1 accuracy on the diagnostic set: 0/55 under v2 and under every
candidate, including v3.** Test top-1: 0/188 under both v2 and v3. The EM
retraining did not fix these words. What changed is their *reachability*:
test top-10 coverage 89/188 (v2) → 90/188 (v3), and LM-rescued words
8/188 (v2+LM) → 20/188 (v3+LM: šāh 2, čiyōn 9, bawēd 9).

**Why they resist — the true-alignment paths (Viterbi under each map).**
For each word, the true word's best alignment pays 2–3 sign skips while a
competitor pays 1 skip with strong emissions; the gap is 5–8 log points,
and no emission re-estimation inside this model class closes it, because
the true reading is a rare minority of a highly ambiguous sign:

| word (signs) | true-align score v2 → v3 | competitor | gap | blocker |
|---|---|---|---|---|
| nām (فقثم, 4 signs / 3 chars) | −10.62 → −9.77 | hēm −4.70 | ~5 | `ف[I]→n`: 0.047 (v2) → 0.000 (v3); n is ~1 of ~4,000 word-initial ف occurrences. True path skips ق, ث and ā. |
| šāh (فقفقث, 5 / 3) | −8.45 → −8.07 | wēš −8.98 (align) | ~0 align, loses on prior | `ف[I]→š`: 0.307 → 0.033. Alignment now beats wēš; the λ·prior still ranks wēš first (šāh is rank 2). |
| yazdān (صقثآ, 4 / 6) | −13.23 → −13.20 | dēn −4.50 | ~9 | `ص[I]→y`: 0.095 → 0.128. True path skips ص, a, z and ā. |
| madan (ستاا, 4 / 5) | −5.59 → −5.65 | mad −5.10 | 0.5 | Not an EM problem: the true path is fine; it loses to its own prefix `mad` on the prior. A smaller λ helps (dev λ=0.25). |
| abāg (جاته, 4 / 4) | −14.79 → −11.30 | rad −5.18 | ~6 | Medial, not initial: `ا[M]→b` ≈ 0 in every map (b written with the aleph-codepoint sign is a rare reading; medial ا is overwhelmingly a vowel). c1 learns `ج[I]→a` (0.171) and still scores 0/8. |
| čiyōn (چصقآا, 5 / 5) | −8.94 → −8.99 | čē −6.60 | ~2.4 | Medial vowels: `ص[M]→i` and `آ[M]→ō` ≈ 0 (the model treats medial vowels as unwritten). Loses to its prefix `čē`. |
| ohrmazd (غآغآسغ, 6 / 7) | −16.24 → −15.95 | nām −8.07 | ~8 | `غ[I]→o`: 0.000 in every map. True path skips o and matches غ→h instead. 6 signs / 7 chars, so the alignment is a shifted one by construction. |
| bawēd (صقثآااصت, 8 / 5) | −15.38 → −13.85 | hēnd −12.40 | ~1.5 | Closest to fixed: v3 moves it into the top-3 (c1/c3: dānēd, dārēd, bawēd). True path skips ق, ث, آ; competitor uses strong `ص[I]→d`. |

**Where the +2.4pp dev gain actually came from** (per-word dev deltas,
v2 → c3, words with dev_n ≥ 2). Gains: kard +14 (2→16/16), wināh +11
(0→11), frāz +7, ēdōn +5, abāyēd +5, čašm +4, gēhān +4, dānāg +4,
spitāmān +3, panǰom +3, homānāg +3, gōspand +3, abārōn +3, čand +2,
pašēmānīh +2, hēnd +2, garān +2, dānāgīh +2, dastwar +2, azarmān +2.
Losses (words v2 got right that v3 breaks completely): tan −11 (11→0),
gyāg −7 (7→0), būd −6 (6→0), dāštan −4, šāyēd −4, gētīg −3, kēn −3,
ēwēnag −2, zrēh −2, syā −2, ristāxēz −2, spēd −1. Net on these words ≈
+40, plus smaller effects elsewhere = +67 words on dev. The gain is real
but churny: soft EM fixes one set of words completely and breaks another
set completely. Any future EM change should report per-word deltas, not
just the headline.

**Emissions the soft EM did learn** (first-char P(true char), v2 → v3):
ēn `ث[I]→ē` 0.000 → 0.161; ēk `خ[I]→ē` 0.000 → 0.025 (c1: 0.131);
ōy `ا[I]→ō` 0.000 → 0.057; yazdān `ص[I]→y` 0.095 → 0.128; bawēd
`ص[I]→b` 0.262 → 0.267 (unchanged). Emissions it did **not** learn: nām
`ف[I]→n` 0.047 → 0.000 (worse), šāh `ف[I]→š` 0.307 → 0.033 (worse),
abāg `ج[I]→a` 0.000 → 0.000 (c1 only: 0.171), ohrmazd/ēdōn/ō
`غ[I]→o/ē/ō` 0.000 → 0.000, āb `س[I]→ā` 0.000 → 0.001.

## 4. Final test numbers (test used once, at the end)

Test set: the same 6,838 linguistic test words as all previous steps
(6,841 test pairs minus non-linguistic). Lexicon: train lexicon
(3,916 words). λ and β were tuned on DEV only; β re-tuned on dev for the
v3 map (best: λ=0.5, β=0.5, dev LM exact@1 49.15%; the frozen β=0.5 needed
no change). The LM (trigram Kneser-Ney, D=0.5, residual) is frozen.

| metric | v2 (frozen) | v3 λ=0.5 | v3 λ=0.25 (dev-tuned) |
|---|---|---|---|
| (a) word exact@1, unseen LINES | 40.99% (2,803) | 42.44% (2,902) | **43.21% (2,955)** |
| (a) + frozen LM | 43.99% (3,008) | **47.40% (3,242)** | 46.99% (3,213) |
| top-5 (c) | 55.59% | 59.53% | 59.83% |
| greedy exact@1 (full / nv) | 9.92% / 12.12% | 9.96% / 12.23% | 9.96% / 12.23% |
| (b) truly unseen WORDS (514) | 0% | 0% | 0% |
| (b) unseen words, +LM | 0% | 0% | 0% |
| seen words (6,324), decoder | 44.32% | 45.89% | 46.73% |
| seen words, +LM | 47.56% | **51.25%** | 50.81% |
| (d) OOV coverage | 92.5% in lexicon (7.5% OOV) | same | same |
| LM changed picks (+right / −wrong) | +387 / −182 (v2) | +548 / −209 | +463 / −205 |

Recorded results: `lm_eval_v3.json`, `test_eval_v3_lam05.json`,
`test_eval_v3_lam025.json` (in this directory). Reproduction:
`em_retrain.py --init short --em soft --iters 15` (train pairs only),
then `eval_candidates.py --map codepoint_map_v3.json --split test` and
`lm_eval_v3.py --map codepoint_map_v3.json`.

Notes: (i) λ=0.25 wins for the plain decoder but λ=0.5 wins once the LM
rescoring is applied — the LM benefits from the stronger prior in the base
scores. Both are reported; the headline combined number uses the dev-tuned
(λ=0.5, β=0.5) configuration. (ii) The v3 alphabet has 36 chars vs v2's
37: `ž` never appears in any v3 top-5 row. It occurs in 1 train word and
0 dev/test words — no effect on any reported number. (iii) Dev-to-test
transfer, best-vs-best (each map at its own dev-tuned λ): dev +3.48pp at
λ=0.25 (45.71% vs v2-at-λ=0.25 42.23%) → test +2.22pp (43.21% vs
v2-at-λ=0.5 40.99%); at fixed λ=0.5: dev +2.43pp → test +1.45pp. No
collapse; the gain is real but smaller on test.

## 5. What is still broken, and what the next experiment needs

1. **The eight named words (0/188 top-1 on test).** Within this model
   class they are unfixable: their true first-sign reading is a rare
   minority of a highly ambiguous sign, and their true alignment pays 2–3
   skips against a 1-skip competitor. What would fix them:
   - *A whole-word frequent-form cache.* The sign string as a whole is
     nearly unambiguous: فقثم→nām is 52/52 in train, جاته→abāg 144/144,
     غآغآسغ→ohrmazd 125/125. A lookup from frequent sign strings to words
     (train data only, with a frequency threshold) would fix exactly this
     class — it is memorization of attested forms, not generalization, and
     must be reported as such, separate from the char-level decoder.
   - *Or a scoring model that is not per-sign independent* (e.g. a
     discriminative reranker over the top-10 list using whole-word
     features). The LM already rescues 20/188 of them; a stronger
     whole-word signal would rescue more.
2. **Truly unseen words: 0% (514 test words).** The decoder can only return
   lexicon words. The next experiment (character-level OOV fallback) needs:
   a char-level generator (the seq2seq spelling model, or greedy + a
   character n-gram prior) that proposes words NOT in the lexicon, scored by
   the same pair-HMM; it must be gated to OOV positions only, so it cannot
   hurt the 47.40% on seen words; and seen/unseen accuracy must stay
   reported separately — a gain that comes only from seen words is not an
   OOV fix.
3. **Churn.** Soft EM breaks tan/gyāg/būd outright. Future EM changes
   should ship per-word dev deltas alongside the headline, and any
   candidate that breaks frequent words v2 got right needs an explicit
   reason to accept.
4. **Top-5 is now 59.5–59.8% (was 55.6%)** — the LM's oracle ceiling rose
   with it. A better LM (more training lines, or a neural LM) has more
   headroom now than it did on v2.
5. **No test data was used for training, init, or tuning in this step.**
   Test was decoded twice for reporting (λ=0.5 and λ=0.25, both decided on
   dev) plus the LM evaluation — all numbers above come from those runs
   only. The next dataset version (labelled Madan print / Pārsīg pairs
   under the print-vs-M contract decision) is still the only route to a
   bigger test set.
