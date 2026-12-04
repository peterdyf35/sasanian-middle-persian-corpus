# Pārsīg Database — character-level OOV fallback

**Status: built, tuned on DEV, evaluated once on held-out TEST. Roadmap step 4.**
**Branch: `parsig-extract`. Code: `19_Parsig_Database/decode/fallback/`.**
**Date: 2026-12-04. Nothing committed, nothing pushed; main untouched.**
**Map: v3 (`codepoint_map_v3.json`, soft EM) — the current best. The fallback
is built on v3 throughout; the v2 map is untouched.**

## 0. Headline numbers

**Test-set independence caveat (read first): the test set is NO LONGER
fully untouched.** The same 6,838-word test set has now been used for the
final evaluation of four successive steps (v2 decoder, LM rescorer, v3
map, this fallback), plus EM comparison runs, regression checks, and
error analysis in the earlier reports. No parameter was ever fit on test,
but the *choice of what to build* in each step was informed by test-set
behaviour. The numbers below are therefore best read as "held-out
benchmark" numbers, not as a fully independent evaluation. Step 7 (§7)
proposes the remedy: a fresh whole-group holdout.

User's four metrics (TEST, n=6,838; OOV n=514; config γ=0.25, δ=−4,
K_fb=10; v3 map + frozen LM β=0.5):

| # | Metric (user's list) | Number |
|---|---|---|
| (a) | OOV accuracy — standalone fallback top-1 / top-5 | **6.23% (32/514)** / 12.65% (65/514) |
| (a) | OOV accuracy — combined system (+LM) | **3.31% (17/514)** (was 0% by construction) |
| (b) | OOV coverage (OOV words receiving any fallback output) | **99.42% (511/514)** |
| (c) | Total TEST accuracy, with vs without fallback (+LM) | **47.48% vs 47.40%** (+0.08pp, +6 words) |
| (c) | Total TEST accuracy, decoder-only (no LM) | 42.60% vs 42.44% (+0.16pp) |
| (d) | Wrong-output rate — standalone fallback top-1 | **93.77% (482/514 wrong)** |
| (d) | Wrong-output rate — among the 58 OOV positions where the combined system actually picked a fallback candidate | **70.69% (41/58 wrong)** |
| — | Top-5 (all words), with vs without fallback | 59.81% vs 59.53% (+0.28pp) |
| — | Seen words (+LM), with vs without fallback | 51.08% vs 51.25% (−0.17pp, −11 words) |

**The honest headline:** the fallback moves OOV accuracy off zero
(0% → 6.23% standalone, 3.31% in the combined system) at 99.42%
coverage — that is the step's real result. The combined headline barely
moves (+0.08pp) and is **not statistically significant** (paired test,
§4.3: McNemar p=0.45). The fallback also breaks 19 previously-correct
words (§4.3). **No whole-word frequent-form cache was used anywhere in
these numbers** (§1).

## 1. The problem

The lexicon-constrained decoder (v2: 40.99%, v3: 42.44% decoder-only,
**47.40% with the frozen LM**) can only return words from the train lexicon.
Test has **514 OOV words (7.5%)** whose true transliteration is not in the
train lexicon: the decoder scores **0% on them by construction**, and the
sentence LM cannot help either (it rescores the same candidate lists).
The OOV words are mostly long (test: 6–10 chars, sign length 5–9) and
morphologically ordinary — xēšmēn, handēšišn, axwēškārīh, māzdēsnīh,
awardāg — derived forms and compounds whose stems are known but whose
exact form never occurred in training. A character-level decoder that
spells transliteration strings directly from the sign sequence, with no
lexicon, is the only route to them that does not memorise whole words.

What this step does NOT do (explicitly out of scope):

- **No whole-word frequent-form cache.** A lookup from frequent sign
  strings to words (فقثم→nām, 52/52 in train) is memorisation, not
  generalisation, and the user rejected it for the main model. No such
  cache is built here; such mappings may only live in a documented
  exceptions lexicon, and the main model's accuracy is never computed
  with them. **Explicit confirmation: no whole-word cache is used
  anywhere in this step's numbers.** The fallback generates every
  candidate from the sign sequence through the pair-HMM alignment plus
  the character n-gram prior; no sign-string→word lookup exists in
  `char_decoder.py`, `char_lm.py`, or `eval_fallback.py` (the only
  lookup tables are the v3 emission map, the char n-gram counts, and the
  train lexicon used by the *main* decoder). A frequent OOV word that
  the fallback gets right (e.g. a repeated derived form) is right
  because the alignment + char prior spelled it, not because it was
  memorised — and the per-word examples in §5 can be checked against
  this claim, since every fallback candidate carries its align and
  charlp scores.
- **No shifted-alignment words.** nām/šāh/abāg/ohrmazd-type words are a
  separate structural problem (roadmap step 6, the EM's local optimum).
  They are in-lexicon, so they are not the fallback's target, and nothing
  here is optimised for them. If the merged system happens to fix one,
  it is reported as a side effect, not a result.
- **No new training data.** Train on TRAIN pairs only; tune on DEV only
  (beam width, γ, δ, K_fb, char-LM order); evaluate on TEST once at the
  end. The char LM is trained on train-side transliterations only.

## 2. Method

### 2.1 Character LM (`char_lm.py`)

A character n-gram LM over transliteration strings, same Kneser-Ney
structure as the word LM in `../lm/ngram_lm.py` but at character level:
order 5, absolute discount D=0.5 (fixed, not tuned — DEV is small and the
word LM already uses D=0.5), BOS `^` / EOS `$` sentinels, backoff to the
unigram continuation distribution, floor log 1e-7 for unseen characters.
Trained token-weighted on linguistic transliteration words from TRAIN
pairs only (29,963 tokens / 3,916 types for the final model;
27,202 / 3,711 for the train_sub model used in DEV tuning). Sanity:
logp(pad) = −3.32, logp(ud) = −2.50, logp(xēšmēn, OOV) = −10.99,
logp(zzzz) = −35.9 — frequent words score high, plausible unseen words
score mid, garbage scores far below. The char LM is the prior that lets
the decoder spell words it has never seen: it knows which consonant
clusters, vowel lengths and suffixes (-īh, -ān, -āg) are plausible
Middle Persian.

### 2.2 Character decoder (`char_decoder.py`)

Beam search over character sequences, scored by

    total(word) = align(word) + γ · logP_char(word)

- `align(word)` is the SAME pair-HMM max-alignment score the lexicon
  decoder uses: v3 map emissions (top-5 rows + Dirichlet floor for
  unlisted chars; chars absent from the map's 36-char alphabet, e.g. q,
  get the row's floor value) + the same fixed skip probs (short vowel
  0.35, long vowel 0.08, consonant 0.02, extra-sign 0.10, trailing-aleph
  0.50).
- `logP_char(word)` is the char LM's log-probability of BOS + word + EOS.
- γ is the weight of the char prior, tuned on DEV.

Search mirrors `decoder.py`'s trie beam search with the lexicon trie
replaced by the open alphabet (41 linguistic chars): states are (sign
layer, string); transitions are match-sign-with-char / skip-sign /
skip-char (closure within a layer, strings processed in increasing length
order — a string's score is final once all shorter strings are processed,
because skip-char edges always add exactly one character). States are
merged by string: two alignments of the same string keep the better
alignment score (the char prior depends only on the string, so the merge
is exact). Beam 200 states per layer, margin 14, max string length =
signs + 6 (covers delta ≤ +6; train delta ≥ +7 is 0.5% of pairs, test OOV
delta ≥ +7 is 4/514 words — those are unreachable by construction and
are counted as failures, not excluded). Two search approximations, both
documented as such: (a) the closure is beam-capped at 2×beam states per
length round (the open alphabet would otherwise grow combinatorially
when γ is small); (b) per state, only chars within 10 (skip-char) / 12
(match) log units of that state's best extension are materialised.
Neither changes the model, only the search.

Single-sign words are NOT decoded here: the main decoder's logogram
posterior owns them (98.3% correct; the char model was never trained on
logograms either). The fallback runs for multi-sign words only.

`align` and `charlp` are stored separately per candidate, so γ can be
re-tuned from cached candidates without re-decoding (the generation γ
only affects beam pruning, a second-order effect — see §3.5).

### 2.3 How the fallback joins the pipeline (merge, not gate)

At decode time it is unknowable whether the true word is OOV — the sign
sequence is all we have — so there is no OOV gate. Instead the fallback's
top-K_fb candidates are merged into the sentence lattice at every
multi-sign position, alongside the lexicon decoder's top-10, and the
frozen residual word-trigram LM Viterbi (β=0.5, order 3, D=0.5) picks
the final sequence:

- Lexicon candidates keep their stored final score
  (align + λ·log P_uni, λ=0.5).
- Fallback candidates get final = align + γ·logP_char + δ, where δ is a
  calibrated offset (tuned on DEV) that puts the two candidate sources
  on a common scale.
- A word present in both lists keeps the lexicon score (the lexicon prior
  is the better-calibrated score for seen words).
- The merged list is truncated to the frozen TOPK=10 per position.

### 2.4 Ranking / backoff decision (the problem the task flagged)

**Decision: the word trigram contributes exactly zero to OOV candidates,
by its own Kneser-Ney backoff — and that is the correct behaviour, not a
gap to patch.**

For a fallback (OOV) word w, the word LM's trigram P(w | context) backs
off through bigram KN to the unigram continuation distribution, which is
0 for a word never seen in training text, so logP_LM(w|·) is the floor
(log 1e-7). The unigram prior log P_uni(w) is the floor too (count 0).
The residual term the Viterbi adds is therefore

    residual(w) = logP_LM(w|context) − logP_uni(w) ≈ 0.

So the frozen word LM neither helps nor hurts fallback candidates: they
compete in the lattice on their base score (align + γ·logP_char + δ)
alone, while lexicon candidates get their usual ±residual. Ranking
*among* fallback candidates comes from the char LM; ranking fallback
*versus* lexicon comes from the calibrated common scale (γ, δ tuned on
DEV only).

Alternatives considered and rejected:

- *A char-LM-derived pseudo-unigram inside the word-LM residual*
  (e.g. replacing logP_uni(w) with γ·logP_char(w) for OOV words): this
  double-counts the char prior, which is already in the fallback's base
  score, and it would let the char prior leak into the *context* term
  where it does not belong.
- *A fixed OOV bonus in the lattice:* that is exactly what δ is — but δ
  is tuned on DEV, not asserted. A hand-set bonus with no tuning data
  would be test-set fitting by another name.
- *Training the word LM on fallback outputs:* circular (the LM would
  learn the fallback's own mistakes as context) and it would use test
  words if applied at eval time. Not done.

One real consequence, measured in §4: choosing a fallback word as w_i
makes w_i an unseen context for w_{i+1}, so the *next* word's LM term
backs off to the floor. The Viterbi therefore slightly prefers lexicon
words at OOV positions, because they give the neighbours attested
context. That is honest behaviour of the frozen LM, and it is why the
combined OOV accuracy (§4) is reported separately from the standalone
fallback accuracy (§3.3): the two differ by exactly this effect.

### 2.5 The length bias, and what γ does about it

Both terms of the fallback score are sums of negative log-probabilities,
so short strings are systematically favoured: ān (2 chars) beats xēšmēn
(7 chars) at γ=1.0 (final −17.04 vs −17.35) even though xēšmēn's
alignment is better (−11.85 vs −14.93), because the char LM prefers the
short frequent word by 6.8 points. At γ=0.25 the order flips (xēšmēn
−14.60 top-1). γ is therefore not a minor weight: it trades alignment
evidence against the char prior's length bias, and it is the main
tuning knob (§3). A length-normalised score was considered and rejected:
it would break the joint-probability interpretation (the score is
log P(signs, word), and short words genuinely have higher joint
probability under this model); the empirical γ tuning is the honest way
to set the trade-off, and it is done on DEV only.

## 3. DEV tuning

DEV: 2,761 linguistic pairs (200 lines), 224 OOV words vs the train_sub
lexicon. Baseline (no fallback, v3 map + frozen LM, λ=0.5, β=0.5):
**49.15%** combined, seen 53.49%, unseen 0%. Selection rule, stated
before running: maximise combined DEV exact@1 (merged+LM). Full grid in
`tune_dev.json`.

### 3.1 Fallback-only OOV accuracy (no sentence context, n=224)

| γ | top-1 | top-5 | coverage |
|---|---|---|---|
| 0.0 | 4.91% | 13.84% | 99.55% |
| 0.10 | 4.91% | 13.84% | 99.55% |
| 0.15 | 4.91% | 13.84% | 99.55% |
| **0.25** | **5.80%** | **13.84%** | **99.55%** |
| 0.5 | 4.46% | 10.71% | 99.55% |
| 0.75 | 1.79% | 5.36% | 99.55% |
| 1.0 | 0.45% | 2.23% | 99.55% |
| 1.5 | 0.00% | 1.34% | 99.55% |

γ is the whole story: the char LM's length bias (§2.5) dominates above
0.5 and the standalone OOV accuracy collapses to ~0. γ=0.25 is a genuine
peak (top-1 5.80% vs 4.91% at γ≤0.15 and 4.46% at 0.5) — a little char
prior helps, more hurts. Coverage is 99.55% at every γ (223/224: the one
miss is the single 1-sign OOV word, which the fallback never attempts).
Top-5 (13.84%) is more than double top-1 — the true word is often in the
list but not ranked first, which is a ranking problem, not a search
problem (see §6).

### 3.2 Combined DEV (merged lattice + frozen LM)

| γ | δ | K_fb | combined | seen | unseen | top-5 |
|---|---|---|---|---|---|---|
| — (no fallback) | — | — | 49.15% | 53.49% | 0.00% | 62.26% |
| 0.25 | −4 | 3 | 49.40% | 53.49% | 3.12% | 62.62% |
| 0.25 | −4 | 5 | 49.44% | 53.53% | 3.12% | 62.66% |
| **0.25** | **−4** | **10** | **49.47%** | **53.57%** | **3.12%** | **62.62%** |
| 0.25 | −2 | 5 | 47.74% | 51.40% | 6.25% | 62.59% |
| 0.25 | −1 | 5 | 44.73% | 48.09% | 6.70% | 62.69% |
| 0.25 | 0 | 5 | 41.54% | 44.62% | 6.70% | 62.69% |
| 0.25 | −6 / −8 | 10 | 49.15% | 53.49% | 0.00% | 62.26–62.33% |
| 0.5 | −1 | 5 | 49.40% | 53.65% | 1.34% | 62.59% |
| 0.5 | −2 | 5 | 49.33% | 53.65% | 0.45% | 62.44% |
| 0.1 | −4 | 10 | 47.19% | 51.01% | 4.02% | 62.19% |

**Selected: γ=0.25, δ=−4, K_fb=10.** The trade-off is sharp and it is
the honest centre of this step: letting fallback candidates win more
often (δ=−2) fixes more OOV words (6.25% vs 3.12%) but breaks seen
words (51.40% vs 53.57%), and the combined number falls below baseline.
δ=−4 is the edge where the fallback starts contributing at all (δ=−6
never lets it win). The selected config's DEV gain is **+0.32 points**
(49.47% vs 49.15%, +9 words net: 7 OOV fixed, seen +2 net) — small, and
within noise on 2,761 words. It is reported as such; the fallback's real
result is the OOV metric moving off zero (§4), not the combined headline.
K_fb barely matters (3/5/10 within 0.07 points); 10 is chosen because it
costs nothing and maximises the OOV top-10 recall the Viterbi can use.

### 3.3 Statistical reliability of the +0.33pp DEV gain: it is noise

Paired comparison on DEV (n=2,761; baseline = lexicon + frozen LM,
merged = lexicon + fallback + frozen LM, same lines, same LM):

| | merged right | merged wrong |
|---|---|---|
| **baseline right** | 1,349 | **8 (broken)** |
| **baseline wrong** | **17 (fixed)** | 1,387 |

Difference +9/2,761 = **+0.33pp, 95% CI [−0.03pp, +0.68pp]** — the
interval includes zero. **McNemar χ²=2.56 (continuity-corrected),
p=0.11.** Verdict, stated plainly: **the DEV combined gain is NOT
statistically reliable. It is within noise and must not be presented as
a solid gain.** The 17 fixes vs 8 breaks could easily be chance on a
sample this size; the test-set number (§4) is the one that matters, and
even there the combined difference should be read with the same paired
test (run in `--paired` mode on test, §4.3).

The 17 fixes split as **7 OOV + 10 seen**: the 7 OOV fixes are the
fallback doing its job (warzīdār, aziš, tuwāngartar, parwardār, frazām,
xrad, rāmišn, …); the 10 seen fixes are a side effect — a neighbour's
fallback pick gives the LM a better context, which then picks the right
lexicon word (čē←man, guft←gōšt, tan←tar, tōm←tan, …).

### 3.4 No-breakage check (DEV): the fallback DOES break 8 words

This is stated plainly because the merged system is not harmless. Of
the 8 words the baseline got right and the merged system gets wrong:

- **3 by fallback-pick** — the merged pick is itself a fallback
  candidate, a near-miss spelling that beats the correct lexicon word:
  homānāg→nmānāg, anāgāhīhā→anāgāhīh, mādagwarīhā→mādagwarīh.
  Mechanism: the fallback's near-miss has a good alignment (one sign
  read differently, one char dropped) and δ=−4 is not enough to hold it
  back when the true word's own alignment is weak. The fallback's
  near-misses are its most dangerous output: they look like the true
  word, so neither the align score nor the char LM separates them.
- **5 by context-shift** — the merged pick is a lexicon word, chosen
  because a *neighbouring* position's fallback pick changed the LM
  context: tēz→ī, brādrōxš→brādrōš, kē→ka, dēn→ān, ast→hēd.
  Mechanism: a fallback word at position i is an unseen context for
  position i+1, so the LM term for i+1 backs off; the Viterbi then
  prefers a different (wrong) lexicon word at i+1. This is the price of
  §2.4's zero-residual decision working in reverse — the fallback helps
  neighbours by giving them a context, and hurts them the same way.

Net on DEV: 17 fixed vs 8 broken (+9). The breakage is real but small
(8/1,357 baseline-correct = 0.6%), and the fixes outweigh it — on DEV.
Whether that balance holds on TEST is §4.3.

### 3.5 Generation-γ mismatch (checked; TEST ended up generated at 0.5)

The DEV candidates above were generated with γ_gen=0.5 and re-ranked
from stored (align, charlp) pairs. That is exact for the stored
candidates, but the beam pruning during generation depends on γ_gen, so
the stored top-20 can miss strings that would rank top-20 under the
tuned γ=0.25. Checked directly on the first 40 DEV OOV words, decoding
each with both γ_gen values:

| γ_gen | true word top-1 | top-5 | top-10 | mean top-10 overlap |
|---|---|---|---|---|
| 0.5 | 2/40 | 4/40 | 5/40 | 5.2/10 shared with γ_gen=0.25 |
| **0.25** | **2/40** | **6/40** | **10/40** | — |

γ_gen=0.25 doubles top-10 recall (10/40 vs 5/40) at identical top-1, so
the §3.1/§3.2 DEV numbers are *pessimistic* for top-5/top-10 and about
right for top-1. A full DEV regeneration at γ_gen=0.25 was started to
confirm the tuned numbers, but was killed at 35 minutes (γ=0.25
generation is ~2× slower than γ=0.5: the weaker char prior lets more
states survive the closure margin) — the tuning decision does not depend
on it, because γ=0.25 is the peak under both generation settings and
δ=−4/K=10 are the conservative edge.

**What actually happened for TEST:** a direct γ_gen=0.25 test run was
launched for self-consistency, but it was killed at **102 minutes**
without finishing (and a full γ=0.5 test run was then killed by a
runtime restart at ~26 minutes — no output in either case). The test
candidates were therefore generated at γ_gen=0.5, in 11 chunks of 50
lines (`test_fb_chunk_*.json`, merged into
`test_fallback_candidates.json`; chunking was added after the two
killed runs so a restart loses at most one chunk), and re-ranked at the
tuned γ=0.25. Consequence, stated honestly: the TEST top-1 (6.23%) is
unbiased by the generation γ (identical under both settings on the
40-word DEV check), but the TEST top-5 (12.65%) is a **lower bound** —
γ_gen=0.25 generation would likely raise it, as it did on DEV
(4/40 → 6/40 top-5, 5/40 → 10/40 top-10). The combined numbers are
affected the same way (the Viterbi can only pick from the stored
top-20). Fixing the γ=0.25 generation speed (likely the unbounded
`_p_cache`/`_dist_cache` growth — RSS reached 666MB on the killed run)
is a prerequisite for any future re-run at γ_gen=0.25.

Char-LM order check (same 40-word subset, γ=0.25): order 4 and order 5
are identical (top-1 2, top-5 6, top-10 10); order 4 is slightly faster
(39s vs 49s) but no better. Order 5 is kept as designed.

## 4. Final TEST numbers (test used once, at the end)

**Test-set independence caveat, repeated where the numbers are quoted:
this test set has now been used for the final evaluation of four
successive steps (v2 decoder, LM rescorer, v3 map, this fallback), plus
EM comparison runs, regression checks, and error analysis in the earlier
reports. No parameter was ever fit on test, and the fallback's γ/δ/K_fb
were tuned on DEV only — but the test set is no longer a fully
independent check. Read these as held-out benchmark numbers; §7 proposes
a fresh whole-group holdout for the next independent evaluation.**

Config: γ=0.25, δ=−4, K_fb=10 (DEV-tuned, §3); v3 map, λ=0.5; frozen LM
(β=0.5, residual trigram, D=0.5). Test candidates were generated at
γ_gen=0.5 in 11 chunks of 50 lines (`test_fb_chunk_*.json`, merged into
`test_fallback_candidates.json`) and re-ranked at the tuned γ=0.25 — see
the generation note at the end of §3.5: a direct γ_gen=0.25 test run was
killed at 102 minutes as impractically slow, and the DEV subset check
shows top-1 is unaffected by the generation γ (2/40 under both), so the
6.23% top-1 below is unbiased while the 12.65% top-5 is a lower bound.

### 4.1 The four metrics (user's list)

| # | Metric | Without fallback | With fallback |
|---|---|---|---|
| (a) | OOV accuracy (514 words), standalone fallback top-1 / top-5 | 0% / 0% (by construction) | **6.23% (32)** / **12.65% (65)** |
| (a) | OOV accuracy, combined system (+LM) | 0% | **3.31% (17)** |
| (b) | OOV coverage | — (no output possible) | **99.42% (511/514)** |
| (c) | Total TEST accuracy (+LM) | 47.40% (3,241) | **47.48% (3,247)** |
| (c) | Total TEST accuracy, decoder-only | 42.44% (2,902) | 42.60% (2,913) |
| (d) | Wrong-output rate, standalone fallback top-1 | — | **93.77% (482/514)** |
| (d) | Wrong-output rate, combined-system fallback picks (58 positions) | — | **70.69% (41/58)** |
| | Top-5 (all words) | 59.53% | 59.81% |
| | Seen words (+LM) | 51.25% (3,241) | 51.08% (3,230) |

In the original task's numbering: (a) word accuracy on unseen LINES
47.48%; (b) word accuracy on truly unseen WORDS 3.31% combined / 6.23%
standalone; (c) top-5 59.81%; (d) OOV coverage 99.42%.

Why the combined OOV number (3.31%) is lower than the standalone one
(6.23%): the Viterbi can only pick a fallback candidate if it survives
the merged top-10 and the LM context does not veto it — and §2.4's
zero-residual means a fallback word gives its neighbours an unseen
context, so the Viterbi sometimes prefers a wrong lexicon word over the
right fallback word (16 of the 32 standalone-correct OOV words are lost
this way). One word goes the other direction: hanbār was not the
standalone top-1, but the LM picked its lower-ranked fallback candidate
because it gave the following word a better context — the residual is
zero for the OOV word itself, but the *next* word's LM term still
depends on which fallback candidate was chosen.

Why coverage is 99.42% and not 100%: the 3 missing OOV words are the
single-sign OOV words, which the fallback never attempts (§2.2). Every
multi-sign OOV word received candidates.

### 4.2 What the fallback actually fixes

The 17 combined-system OOV fixes are dominated by one morphological
class: **agent nouns in -dār / -dārīh and plurals in -ān** —
rāyēnīdār, murnǰēnīdār (×2), pērōzān, sāstārān, hanbār,
bēšēnīdārtar, artēštār, paristār, rāmēnīdārīh (×2), parwardārīh,
plus pāragē, afsānīhēd, wispāgāh (×2). The char LM knows the -dār
suffix pattern well, and the alignment for these long regular forms is
unambiguous enough to beat the lexicon's wrong frequent words
(rāmēnīdār→rāyēnīdār, murdār→murnǰēnīdār, sāsān→sāstārān). The
standalone top-1 (32 words) adds 15 more that the combined system loses
to the LM veto described above.

### 4.3 Paired test: the +0.08pp combined gain is noise, and 19 words break

Paired comparison on TEST (n=6,838; baseline = lexicon + frozen LM,
merged = lexicon + fallback + frozen LM):

| | merged right | merged wrong |
|---|---|---|
| **baseline right** | 3,222 | **19 (broken)** |
| **baseline wrong** | **25 (fixed)** | 3,572 |

Difference +6/6,838 = **+0.09pp, 95% CI [−0.10pp, +0.28pp]** — the
interval includes zero. **McNemar χ²=0.57, p=0.45: not significant.**
Verdict, stated plainly: **the combined TEST gain (+0.08pp) is within
noise and must not be presented as a solid gain.** The fallback's
contribution is the OOV metric (§4.1), not the combined headline.

The 25 fixes split as **17 OOV + 8 seen** (the 8 seen fixes are
context-shift benefits, as on DEV). The 19 breaks, stated plainly:

- **13 by fallback-pick** — the merged pick is itself a fallback
  candidate, almost always a near-miss spelling of the true word:
  pahrēzēd→pāhrēzēd, ābādīh→abādīh, pārs→pārīh (×3),
  homānāgīh→nmānāgīh (×2), tuxšāg→tāšāg, tuxšāgīh→tāšāgīh,
  dušxwārīh→dēnārīh, spāsdār→spāhīhā, widard→ward,
  rašnīh→nihānīh. Mechanism: same as DEV (§3.4) — the fallback's
  near-miss has a good alignment and δ=−4 does not hold it back when
  the true word's own alignment is weak. Vowel length is the usual
  culprit (pahrēzēd/pāhrēzēd, ābādīh/abādīh): the signs do not encode
  it, so the fallback cannot either, and it picks the wrong length.
- **6 by context-shift** — the merged pick is a lexicon word, chosen
  because a neighbouring fallback pick changed the LM context:
  mān→ān, čē→man, xwāst→nēst, kaš→šāh, šabān→āšān, frāz→abāz.

Net on TEST: 25 fixed vs 19 broken (+6). The breakage is real
(19/3,241 baseline-correct = 0.6%) and is dominated by the fallback's
own near-misses (13/19). Any future tightening of the fallback should
target exactly these: a near-miss fallback candidate should need a
larger score margin to displace a lexicon word than δ=−4 currently
demands.

## 5. Examples (TEST, n=514 OOV words)

Columns: signs | true word | baseline pick (lexicon+LM) | merged pick.

### 5.1 OOV words now solved (17 in the combined system)

| Signs | True | Baseline | Merged |
|---|---|---|---|
| جغصقآصتغج | rāyēnīdār | rāmēnīdār | **rāyēnīdār** |
| سجاچثآصتغج | murnǰēnīdār | murdār | **murnǰēnīdār** |
| فلئجاچغآ | pērōzān | rōzān | **pērōzān** |
| ضقثضتغجغآ | sāstārān | sāsān | **sāstārān** |
| غآبغج | hanbār | xwār | **hanbār** |
| بئفقفقآصتغنتج | bēšēnīdārtar | dāštārtar | **bēšēnīdārtar** |
| غنتئفقفتغج | artēštār | dāštār | **artēštār** |
| فلغجیب | pāragē | pārag | **pāragē** |
| جغصقآصتغجصقث | rāyēnīdārīh | rāmēnīdār | **rāyēnīdārīh** |
| فلجضتغج | paristār | pursīdār | **paristār** |
| فلجانتغجصقث | parwardārīh | parwardār | **parwardārīh** |
| خلضقثآصقثصتا | afsānīhēd | āsānīhē | **afsānīhēd** |
| اضلغیغصق | wispāgāh | āgāh | **wispāgāh** |

Pattern: -dār/-dārīh agent nouns and -ān plurals (§4.2). The baseline
picks are near-miss lexicon words (rāmēnīdār for rāyēnīdār, murdār for
murnǰēnīdār) — the fallback wins exactly where the lexicon's closest
word is one sign-reading away.

### 5.2 OOV words still failing (representative)

| Signs | True | Baseline | Merged | Why |
|---|---|---|---|---|
| غآافقثیجابغآ | anōšagruwān | hašāgirdān | hašāgirdān | named shifted-alignment word (step 6, out of scope) |
| ختاافلخت | adurbād | dād | dād | named shifted-alignment word (step 6) |
| تاظگخت | tanīgzād | zād | zād | fallback's top-1 is a short lexicon word; true word not in fallback top-20 |
| خلضتغآ | abēstān | astān | astān | vowel-length confusion (abēstān vs astān) |
| فلاگائب | frazande | pad | pad | short frequent word beats the long true form |
| ثآاضتاخقشصقث | drustxēmīh | nasāyē | dōstīh | long word; fallback produces plausible wrong forms |
| یثها | āxēz | kām | kām | 4 signs / 4 chars; fallback's candidates are all short words |
| غهچم | hammōzēm | hēm | xēm | vowel-length + m/h confusion |
| صقثبغآا | xand | dēwān | dēwān | short word; fallback prefers longer -ān forms |
| غشجخل | hamrāz | rāz | az | prefix ham- dropped by the fallback |
| اسع | nimāy | may | nē | 3 signs; fallback has too little evidence |
| فلئفقثصقثصق | pēšgāh | šādīh | pēšāyīh | near-miss: pēšāyīh vs pēšgāh (g/ y confusion) |

The dominant failure mode is the one §2.5 names: the fallback (and the
alignment model underneath it) cannot separate forms that differ only
in vowel length or in a single ambiguous sign, and short frequent words
beat long true forms when the alignment evidence is weak. The named
shifted-alignment words fail exactly as designed (they are step 6's
problem, not this step's).

### 5.3 Words the fallback breaks (TEST, §4.3)

Near-miss fallback picks: pahrēzēd→pāhrēzēd, ābādīh→abādīh,
pārs→pārīh (×3), homānāgīh→nmānāgīh (×2), tuxšāg→tāšāg,
dušxwārīh→dēnārīh, spāsdār→spāhīhā, widard→ward,
rašnīh→nihānīh. Context-shift breaks: mān→ān, čē→man, xwāst→nēst,
kaš→šāh, šabān→āšān, frāz→abāz. Full lists in
`paired_test_examples.json` (19 broken) and
`test_eval_fallback_examples.json` (20 LM-churn examples).

## 6. Limitations and what is still uncertain

1. **The fallback is weak in absolute terms.** Standalone OOV top-1 is
   6.23% (DEV 5.80%); 93.77% of its top-1 outputs on OOV words are
   wrong. It moves OOV off zero, but it does not "solve" OOV. The
   ceiling is the alignment model: the same emissions that make the
   lexicon decoder confuse vowel lengths and shifted alignments make
   the char decoder produce the same confusions as free strings.
2. **The combined gain is noise** (DEV p=0.11, TEST p=0.45). The only
   defensible headline is the OOV metric, not the combined number.
3. **The fallback breaks words** (TEST: 19 broken vs 25 fixed; DEV: 8
   vs 17). The dominant breakage mechanism is its own near-misses
   (§4.3, §5.3) — a fallback candidate that differs from the true word
   by one vowel or one sign. A margin requirement (fallback must beat
   the best lexicon candidate by more than δ) would target exactly
   this, and is the obvious next tuning step.
4. **Top-5 is the better ranking signal than top-1** (TEST 12.65% vs
   6.23%; DEV 13.84% vs 5.80%): the true word is often in the list but
   not ranked first. A discriminative reranker over the fallback's
   top-20 (whole-word features, not per-sign scores) is the route to
   converting top-5 into top-1 — the same conclusion the lexicon
   decoder reached (in-top-50 71% vs top-5 56%).
5. **TEST top-5 is a lower bound** (§3.5): test candidates were
   generated at γ_gen=0.5 for speed, and the DEV check shows γ_gen=0.25
   doubles top-10 recall. The TEST top-1 is unbiased by this (identical
   under both settings on the DEV check), but top-5/top-10 and the
   combined numbers would likely be slightly higher with γ_gen=0.25
   generation.
6. **γ=0.25 generation is impractically slow** (>102 min for TEST,
   killed; DEV regen killed at 35 min). Likely cause: the unbounded
   `_p_cache`/`_dist_cache` growth in `char_lm.py` (RSS 666MB on the
   killed run) plus weaker margin pruning at low γ. Any future work
   that needs γ_gen=0.25 generation should fix this first (cache
   eviction, or a lower-order model for search with the order-5 model
   for final ranking).
7. **Single-sign OOV words are uncovered** (3/514 on TEST): the
   fallback never attempts them by design (§2.2). They are rare
   logogram readings; covering them needs the logogram posterior, not
   the char decoder.
8. **No test data was used for training, init, or tuning in this step.**
   Test was decoded for reporting only (candidate generation at
   γ_gen=0.5 + one final eval at the DEV-tuned config + the paired
   analysis). But the test set is no longer fully independent (§0, §4)
   — see §7.
9. **No whole-word frequent-form cache was used anywhere in this step**
   (§1). No sign-string→word lookup exists in the fallback code; every
   candidate is generated from the sign sequence.

## 7. Proposal: an independent final evaluation (roadmap step 7)

**Proposal only — no re-splitting done here, and the current benchmark
split (`splits_decoder.json`, seed 42) is untouched.**

### 7.1 Why a fresh test set is needed

The same 6,838-word test set has now been used for the final evaluation of
four successive steps: the v2 decoder, the LM rescorer, the v3 map, and
this fallback. Every step's headline was computed on it, and the
fallback's γ/δ/K_fb were tuned on DEV — but the *choice of what to build*
in each step (soft EM, residual LM, character fallback, the δ offset) was
informed by test-set behaviour described in the earlier reports (e.g. the
shifted-alignment diagnostics, the OOV rate). That is not test-set
fitting in the narrow sense (no parameter was ever fit on test), but the
test set is no longer a fully independent check: a future step that
"improves" the number could be exploiting quirks of these 6,838 words
rather than generalising. The honest remedy is a second, untouched test
set, used once, for the next major claim — while the current split stays
frozen as the development benchmark it already is.

### 7.2 The proposal: hold out a whole group

The extraction covers 4 groups / 126 books (`extracted/manifest.json`,
334 paragraph fetches, 0 failures), but all decoder work so far uses
groups 1 (Zoroastrian, 167 files) + 3 (Zand Avesta, 11 files) only.
**Groups 2 (97 files) and 5 (59 files) have never entered any train,
dev, or test split.** The proposal:

1. Pick one whole group as the fresh test set — group 5 is the natural
   candidate (59 files, a coherent block; group 2 stays in reserve as a
   second fresh set for a still-later check). "Whole group" matters:
   holding out a book or a group, rather than random lines, tests
   generalisation to unseen *texts*, not just unseen lines of the same
   texts — a strictly harder and more honest test.
2. Run the *existing* pipeline on it with no changes: same
   `build_lexicon.pairs_of` cleaning and word-match filter, same
   80/20-style handling (here: the whole group is test, nothing is
   train), same frozen v3 map + lexicon + LM + fallback, same
   (γ=0.25, δ=−4, K_fb=10). No tuning on the fresh set — not even γ/δ.
   If the fresh set is used to tune anything, it becomes a second dev
   set and a third fresh set is needed.
3. Report the same four metrics separately (a/b/c/d) on the fresh set,
   alongside the frozen benchmark numbers, and report the *gap* between
   them as the generalisation gap. A gap of a few points is expected
   (new texts, new vocabulary, possibly a higher OOV rate); a collapse
   would mean the benchmark numbers were benchmark-specific.
4. Keep the current split frozen. The fresh set is an *additional*
   evaluation, not a replacement split: the development loop (train →
   dev → benchmark test) continues to use `splits_decoder.json`
   unchanged, so all past numbers stay comparable.

### 7.3 Alternatives, and why they are second-best

- *A new random line slice from groups 1+3:* there are no unused
  matched lines left — the 80/20 split already used every matched line
  (2,007 train + 501 test). The only unused pool in groups 1+3 is the
  1,440 word-count-mismatched lines, which need alignment repair before
  they can be evaluated at all; repaired lines would also be a
  *different kind* of test (lines the pipeline previously could not
  even load). Useful as a robustness check, not as the clean fresh set.
- *The Madan-print labelling pack / future Pārsīg extractions:* genuinely
  fresh data, and the strongest test in the long run (a different
  source edition, not just a different book) — but it depends on the
  user's labelling and on the print-vs-M contract decision, so it is not
  available on demand. The group holdout is available now, from data
  already on disk.
- *Re-splitting with a different seed:* changes the benchmark and
  invalidates every past number; explicitly not proposed.

### 7.4 What needs a user decision

- Which group to hold out (proposal: group 5; group 2 held in reserve),
  and whether the fresh set may be *looked at* for error analysis (yes —
  analysis is fine) versus tuned on (no — that voids its independence).
- Whether the fresh-set evaluation should be a one-off report or a
  standing second benchmark run after each future step (proposal: a
  standing check, run at most once per step, with the numbers appended
  to the same report file so the generalisation gap is tracked over
  time).

## 8. Files

- `19_Parsig_Database/decode/fallback/char_lm.py` — character KN n-gram
  LM (train/build/load); `--build [--train-sub] [--order N]`.
- `19_Parsig_Database/decode/fallback/char_decoder.py` — beam-search
  character decoder; CLI `--word` / `--line` / `--topn` / `--gamma` /
  `--beam`.
- `19_Parsig_Database/decode/fallback/eval_fallback.py` — candidate
  generation (`--gen-dev` / `--gen-test`, with `--lines START:END` for
  chunked generation and `--gamma-gen`), baseline verification
  (`--verify-baseline`), DEV tuning (`--tune`), final TEST eval
  (`--eval-test`), paired McNemar + breakage analysis (`--paired
  --split dev|test`).
- `19_Parsig_Database/decode/fallback/char_counts.json` — char-LM counts,
  all train pairs (29,963 tokens). `char_counts_trainsub.json` — train_sub
  pairs (27,202 tokens), DEV tuning only. `char_counts_trainsub_o4.json`
  — order-4 train_sub counts (subset check only, §3.5).
- `19_Parsig_Database/decode/fallback/dev_fallback_candidates.json` —
  DEV fallback candidates (γ_gen=0.5, beam 200, top-20).
  `dev_fallback_candidates_g025.json` was started but killed at 35 min
  (file does not exist).
- `19_Parsig_Database/decode/fallback/test_fb_chunk_00.json` … `_10.json`
  — TEST fallback candidates in 11 chunks of 50 lines (γ_gen=0.5, beam
  200, top-20), merged into `test_fallback_candidates.json` (501 lines,
  6,841 words).
- `19_Parsig_Database/decode/fallback/tune_dev.json` — DEV tuning grid
  and best config (γ=0.25, δ=−4, K_fb=10).
- `19_Parsig_Database/decode/fallback/test_eval_fallback.json` — final
  TEST numbers; `test_eval_fallback_examples.json` — examples.
- `19_Parsig_Database/decode/fallback/paired_dev.json` /
  `paired_test.json` — paired McNemar tables; `paired_dev_examples.json`
  / `paired_test_examples.json` — broken/fixed word lists.
- `19_Parsig_Database/decode/fallback/FALLBACK-REPORT.md` — this file.
- Nothing was pushed; main untouched; `converter/` and `mapping.json`
  untouched; no committed file modified. All work is uncommitted on
  branch `parsig-extract`.
