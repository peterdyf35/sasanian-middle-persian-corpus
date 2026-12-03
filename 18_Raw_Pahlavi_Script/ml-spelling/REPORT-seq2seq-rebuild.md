# Seq2Seq dataset rebuild — lemma-disjoint re-evaluation (v5)

Branch: `seq2seq-lemma-disjoint` (from main `dc668a4`). Date: 2026-12-03.
User order: `-__-__T-986fbfc1.md`, item 3 (rebuild the eval set) + item 4
(re-evaluate). Decisions 1–2 (Module B stays opt-in; R8–R10 stay
experimental) are verification-only — see §1. No defaults changed.
Main untouched; see §9.

## Headline

| Model (clean test, n=144, all lemmas unseen) | Exact Match | Sign acc. | CER-char | Hybrid |
|---|---|---|---|---|
| Single seed-42, beam | 79/144 = 54.9% | 80/144 = 55.6% | 0.150 | — |
| **Ensemble, 3 seeds, beam vote** | **86/144 = 59.7%** | **87/144 = 60.4%** | **0.127** | **88/144 = 61.1%** |
| Ensemble, unflagged subset (n=103) | 67/103 = 65.1% | — | — | 68/103 = 66.0% |
| Heuristic baseline (same test) | — | 23/144 = 16.0% | — | — |
| Lexicon baseline (same test) | 4/144 = 2.8% | 4/144 = 2.8% | — | — |
| Oracle ceiling (lexicon ∪ model ∪ heuristic) | — | — | — | 89/144 = 61.8% |

Wilson 95% CIs: ensemble EM 59.7% (51.6–67.4%); hybrid 61.1%
(53.0–68.7%). The test is still small — ±8pp — but it is 60% larger
than the old 90-word test and, for the first time, lemma-disjoint.

**The verdict the rebuild was built to deliver:** the old numbers were
NOT wildly inflated in headline percentage — the v3 ensemble scored
51/90 sign (56.7%) on the old test and the v5 ensemble scores 87/144
sign (60.4%) on the clean test; the CIs overlap heavily. BUT the old
test itself is proven non-independent: the same new ensemble scores
**71/90 = 78.9%** on the old 90 words (59 of which are in its training
set), Wilson CI 69.4–86.1%, which does NOT overlap the clean-test CI.
The old benchmark could not have detected a ~19pp memorisation
inflation, and must never be quoted as an independent benchmark again.
It is preserved verbatim in `kosh-pairs-v1-test-historical.jsonl` for
historical comparison only.

## 1. Decisions 1–2 — verification only (nothing changed)

- **Module B experimental generator:** still opt-in. This branch touches
  only `ml-spelling/`; `git diff main -- converter/ mapping.json
  unified/ toolkit/` is EMPTY. No unified default, no baseline, no
  ranking code was modified. The `signs_batched` fix (§6) is in the
  seq2seq evaluation helper only.
- **Rules R8–R10:** still experimental / flag-gated. No rule file was
  touched; the v5 candidate evaluation does not use R1–R11 at all (the
  seq2seq model is a separate path, per the user's three-problem
  separation: rules = mater recovery, lexicon = attested spelling,
  seq2seq = probabilistic reconstruction / ranking).

## 2. The dataset rebuild (v5)

Script: `build_dataset_v5.py` (deterministic from
`work/kosh-pairs-m.json` + seed). Pair generation reuses the v2/v3
rules verbatim (paren-stripping, variant alignment, editorial-mark
drops); the only changes are the split and the flags.

**Lemma groups.** Pairs are grouped by union-find over shared
`entry_id` OR shared `trc` string. This merges (a) the infinitive +
stem variants of one KOSH entry (e.g. `abaxšāyīdan, abaxšāy-`), and
(b) the 16 headwords that appear as TWO KOSH entries (e.g. `abar`,
`abzār` — homonyms / duplicate entries). 7 of the 16 collapse
already in the one-gold-per-trc dedup (same trc, two entries, e.g.
`abzār`); the rest collapse in the exact-duplicate / editorial-mark
steps — the final grouping has zero multi-entry components
(verified: `lemma_groups_multi_entry: 0`).
label (`lemma`) = alphabetically-first trc in the component.
Result: **877 lemma groups** from 903 entries (largest group: 2 pairs;
79 groups have 2 trcs).

**Split (seed 20261203, recorded in `dataset-v5.json` and in every
row's manifest):** train 75% / dev 10% / test 15% by pair count,
shuffled lemma groups, greedy assignment to targets.

| Split | Pairs | Lemmas | in documented lexicon | of which leakage-19 | converter lex. | huzwāresh lex. |
|---|---|---|---|---|---|---|
| train | 716 | 662 | 158 | 13 | 1 | 14 |
| dev | 96 | 84 | 20 | 0 | 0 | 2 |
| test | 144 | 131 | 41 | 6 | 1 | 4 |
| **total** | **956** | **877** | **219** | **19** | **2** | **20** |

**Verification (asserted in the build script, all pass):** no lemma,
no entry_id and no trc string appears in more than one split
(`all_splits_pairwise_lemma_disjoint: true`).

**Pool size.** 903 raw KOSH entries → 980 generated pairs → 6 exact
duplicates → 974 → 18 multi-gold trcs deduped to one gold (first-listed
M variant, v3 rule; the dropped spellings are listed in
`dataset-v5.json: dropped_multi_gold`). Final pool: **956 pairs**.
The pool is 12 pairs larger than v3's 944: v2 had excluded 18 pairs
as leakage against the OLD test (2 same-trc + 16 sibling-entry) and
force-added 4 v1 test pairs the rules do not reproduce; v5 restores
the 18 and drops the 4 forced pairs, and drops 18 multi-golds where
v3 dropped 16 (944 + 18 − 4 − 2 = 956). One dedup artifact, inherited
from v3 and preserved for comparability: keeping the first-listed
spelling occasionally keeps a stem spelling (e.g. `spās` → `ʾs-`,
identical in v3).

**Why the pool could not grow.** KOSH M is exhausted (903 entries in
`work/kosh-pairs-m.json`; 932 with M in the full dictionary — the
difference is entries whose M evidence is a fragment/parenthetical
only). OpenAMPD spellings were NOT imported as gold (v3 audit: their
convention agrees with KOSH M on only 44.2%). TITUS has no spelling
layer. So the test grew 90 → 144 only by re-splitting, not by new
data. A bigger clean test needs a new source (MPCD access, or
labelled Madan print words — the OCR route, still blocked on
labelling).

**Leakage flags.** Every row carries `in_documented_lexicon` (trc is
one of the 247 transliterations of the documented lexicon, 251
entries — read-only from the `matres-lexicon-exp` branch, see
`doc-lexicon-trcs.json` for provenance; that branch was not touched),
`doc_lexicon_leakage` (the 19), `in_converter_lexicon`, and
`in_huzwaresh_lexicon`. Flagged words are NOT removed from test
(that would bias it); metrics are reported on the full test and on
the unflagged subset, and the unflagged subset is the headline for
any lexicon-using baseline. Note the model itself never consults any
lexicon during training, so its numbers are identical on both
subsets up to the subset's difficulty — and in fact the flagged
subset is HARDER for the model (46.3% vs 65.1% unflagged), so the
flag does not inflate the model score; if anything the headline
59.7% is dragged down by the flagged words.

**The 19 vs 17 discrepancy.** The matres report cited 17
documented-lexicon entries from the seq2seq test split. Recount by
the exact-match rule (transliteration in the old 90-word test AND
`written_form` == old test gold) gives **19**; the independent rule
(KOSH `entry_id` in the old-test entry set) gives the IDENTICAL 19:
`-bed, abrēšom, dād, hištan, hunarāwand, im, kišwar, kē, meh,
pahikar, piring, uzdēs, winārdan, wisbed, wisāy-, zīstan, ēr-kaš,
ōy, ōzan-`. The counting rule behind the cited 17 is not
reproducible from the repo, so the discrepancy is unresolved; the
operative flag for the NEW test set is `in_documented_lexicon` (all
247 transliterations), which covers every documented-lexicon word
regardless of which 17-subset was meant.

**Old-test redistribution.** The 90 historical words land 59 in new
train, 6 in new dev, 21 in new test, 4 absent (the 4 v1-forced pairs
— `awištāftan, tōxtan, wināhīdan, wiyāftan` — that the v2 rules do
not reproduce). No gold spelling differs between the historical file
and v5 for shared trcs. The historical re-score (§5) is therefore a
memorisation measure, labelled as such.

## 3. Training

Recipe: the winning v3 config (E2) unchanged — GRU encoder-decoder +
Bahdanau attention + pointer-generator copy, emb 64, hidden 128,
dropout 0.2, lr 0.003, batch 32, teacher forcing 0.5, max 400 epochs,
eval every 25, patience 4 evals. **No OpenAMPD pre-training** (v3
showed it hurts). Checkpoint selection on **DEV only** (best dev
string-exact); test numbers during training are reference-only and
never select anything. Three seeds (42, 7, 123), run sequentially
with `run_v5.sh` (nohup, ~13 min/seed). Params: 243,357.

| Seed | Best dev epoch | Epochs run | Train EM (greedy) | Dev beam sign | Test beam sign | Test hybrid |
|---|---|---|---|---|---|---|
| 42 | 25 | 125 | 492/716 = 68.7% | 46/96 | 80/144 | 82/144 |
| 7 | 100 | 200 | 619/716 = 86.5% | 51/96 | 82/144 | 85/144 |
| 123 | 100 | 200 | 609/716 = 85.1% | 49/96 | 73/144 | 78/144 |

Seed variance on test is large (beam EM 79/82/70) — the ensemble
exists for exactly this reason. Note seed 42 stopped early (best dev
at epoch 25) with a much weaker train fit (68.7% vs ~86%) yet a
comparable test score: less memorisation, same generalisation.

Code changes to the trainer (additive only, defaults unchanged):
`train_seq2seq_v3.py` gained `--data` (default still
`kosh-pairs-v3.jsonl`) and records the data file in results;
`ensemble_eval.py` gained `--data` the same way.

## 4. Results — full metrics (evaluate_v5.py)

Definitions: Exact Match = Latin string identical to gold.
Sign accuracy = converter sign sequences identical. CER-char =
Levenshtein over Latin chars / gold chars. CER-sign = Levenshtein
over converter sign tokens / gold signs. WER: each sample is ONE
word, so WER = 1 − Exact Match by definition (reported for
completeness, not as an independent signal).

### 4.1 Test set (n=144) — the headline

| Predictor | EM | Sign acc. | CER-char | CER-sign | WER |
|---|---|---|---|---|---|
| Heuristic (converter auto) | — | 23/144 = 16.0% | — | 0.314 | — |
| Lexicon lookup (converter + huzwāresh) | 4/144 = 2.8% | 4/144 = 2.8% | — | — | — |
| Single s42, greedy | 76/144 = 52.8% | 77/144 = 53.5% | 0.168 | 0.165 | 0.472 |
| Single s42, beam | 79/144 = 54.9% | 80/144 = 55.6% | 0.150 | 0.150 | 0.451 |
| **Ensemble, beam vote** | **86/144 = 59.7%** | **87/144 = 60.4%** | **0.127** | **0.140** | **0.403** |
| Hybrid (lexicon → ensemble → heuristic, thr −0.5 from dev) | 88/144 = 61.1% | — | — | — | — |
| Oracle (lexicon ∪ ensemble ∪ heuristic) | 89/144 = 61.8% | — | — | — | — |

The hybrid adds only +2 words over the ensemble (and the oracle only
+1 more): the lexicon covers 4 test words and the heuristic is right
on only 16% — there is almost no headroom left in this pipeline.
The binding constraint is the model itself, exactly as in v3 (oracle
61.1% there, 61.8% here).

### 4.2 Dev (n=96) and train (n=716)

| Split / predictor | EM | Sign acc. | CER-char |
|---|---|---|---|
| Dev, single s42 beam | 45/96 = 46.9% | 46/96 = 47.9% | 0.191 |
| Dev, ensemble beam | 53/96 = 55.2% | 54/96 = 56.2% | 0.186 |
| Dev, hybrid (thr −0.5) | 55/96 = 57.3% | — | — |
| Train, single s42 beam | 507/716 = 70.8% | 513/716 = 71.7% | 0.091 |
| Train, ensemble greedy vote | 630/716 = 88.0% | 631/716 = 88.1% | 0.035 |

### 4.3 Overfitting (single s42, beam — the v3-comparable measure)

- EM gap train − test: **15.9pp** (70.8% → 54.9%, beam vs beam).
  Like-for-like against v3 E2 (greedy train vs beam test): v3
  85.2% → 51.1% = 34.1pp; v5 s42 68.7% → 54.9% = 13.8pp.
- CER-char gap test − train: **0.059** (0.091 → 0.150).
The smaller v5 gap is driven by seed 42's early best-dev epoch
(less train memorisation); seeds 7/123 fit train to ~86% and would
show a larger gap. Overfitting is moderate and expected at 716
training words; it is NOT the binding problem — the dev/test scores
track each other (dev 55.2% / test 59.7% ensemble EM), so checkpoint
selection on dev transfers.

### 4.4 Generalisation by unseen lemma (test breakdown, ensemble beam)

All 144 test words are unseen lemmas by construction. Breakdowns:

| Slice | EM | n |
|---|---|---|
| Lemma group size 1 (singleton) | 70/118 = 59.3% | 118 |
| Lemma group size 2 (infinitive + stem in pool) | 16/26 = 61.5% | 26 |
| trc length 1–4 | 33/49 = 67.4% | 49 |
| trc length 5–7 | 49/80 = 61.3% | 80 |
| trc length 8+ | 4/15 = 26.7% | 15 |
| Unflagged (not in documented lexicon) | 67/103 = 65.1% | 103 |
| In documented lexicon | 19/41 = 46.3% | 41 |
| Of which: old-test leakage-19 | 4/6 = 66.7% | 6 |

No lemma-size effect (59% vs 62% — the infinitive/stem sibling in
the pool does not help, because the sibling is in the SAME split by
construction and the model never sees it in training either). The
real gradient is word length: 8+ letter words collapse to 26.7% —
long words need more matres predicted correctly, and one wrong mater
fails the whole word. The documented-lexicon words are harder
(46.3%): they include the hard §d words the matres report flagged
as ungeneratable by rule — the model's errors concentrate there too.

## 5. Comparison with v1 / v2 / v3 (and the old-90 re-score)

| Version | Test | Selection | Model | EM (string) | Sign acc. | Hybrid |
|---|---|---|---|---|---|---|
| v1 | old 90 | **on test** (optimistic) | GRU, s42 | 44/90 = 48.9% | 45/90 = 50.0% | — |
| v2 | old 90 | on dev (80) | GRU, s42 | 36/90 = 40.0% (beam) | 36/90 = 40.0% | — |
| v3 E2 | old 90 | on dev (75) | GRU+copy, s42 | 46/90 = 51.1% (beam) | 48/90 = 53.3% | 48/90 = 53.3% |
| v3 ensemble | old 90 | on dev | 3 seeds | 50/90 = 55.6% | 51/90 = 56.7% | 52/90 = 57.8% |
| **v5 ensemble** | **new 144** | **on dev (96)** | **GRU+copy, 3 seeds** | **86/144 = 59.7%** | **87/144 = 60.4%** | **88/144 = 61.1%** |
| v5 ensemble on old 90 | old 90 | — (not a benchmark) | same v5 model | 71/90 = 78.9% | 71/90 = 78.9% | — |

Baselines on the same tests: heuristic sign 17/90 (18.9%) on the old
test vs 23/144 (16.0%) on the new test; lexicon 1/90 (1.1%) vs
4/144 (2.8%). The baselines did not move; only the test changed.

Reading the table honestly:
- The v5 clean score (59.7%) is statistically indistinguishable from
  the v3 score (56.7% sign): Wilson 95% CIs (51.6–67.4%) vs
  (46.4–66.4%) overlap almost completely. The rebuild did NOT reveal
  a collapse. The model generalises to unseen lemmas at ~60%.
- The v1 50.0% was test-selected and is not comparable to anything.
- The v2→v3→v5 progression (40.0% → 53.3% → 54.9% single-model
  beam sign) is real but modest; most of the v3 gain over v2 was the
  copy mechanism, not data.
- The old-90 re-score (78.9%) is the proof the old benchmark was
  unsafe: a model that trained on 59 of those 90 words scores 19pp
  higher on them than on unseen lemmas (CI 69.4–86.1% vs 51.6–67.4%,
  no overlap). The old 57.8% hybrid headline happened to land near
  the clean 61.1% by luck (different test difficulty + weaker old
  training), not because the old test was clean.

## 6. Two bugs found and fixed during this work

1. **`signs_batched` batch-desync (train_seq2seq_v3.py).** One empty
   model prediction (`''`, common early in training) made the
   converter drop that output line; the old code then returned None
   for the WHOLE batch — observed live as test string 76/144 with
   sign 0/144 at epoch 25 of the first run. Checkpoint SELECTION
   (dev string-exact) was unaffected, but all sign scores in that
   run were corrupt. Fixed: empty items are excluded from the
   subprocess call and mapped back to None individually (metric
   definition unchanged — an empty prediction is still
   sign-incorrect). Verified with a synthetic test (mixed batch with
   empty/whitespace items: only those come back None; clean batches
   byte-identical). The affected run was killed at epoch 25 and
   restarted from scratch; no corrupted numbers are reported here.
2. **Split-name mismatch (`val` vs `dev`).** The first v5 build named
   the validation split `val`; the trainer selects on `dev`, so it
   saw `dev=0` and would have selected on an empty set. Caught in
   the first log line, run killed, build script fixed to `dev`,
   dataset rebuilt (same seed → same assignment, only the label
   changed), training restarted. The v5 file now uses
   train/dev/test throughout.

## 7. Limitations (honest)

- The clean test is still only 144 words (±8pp CIs). The user asked
  for a bigger test; the KOSH M pool is exhausted and no new source
  was available in this task. A 300-word test would need MPCD access
  or labelled print words.
- Seed variance is large (test beam EM 79/82/70 across seeds). The
  ensemble is doing real work (+4–7pp over the mean single model),
  but a single-seed headline would be fragile — always quote the
  ensemble.
- The hybrid/oracle ceiling (~62%) has barely moved since v3
  (61.1%). The lexicon + heuristic add almost nothing on top of the
  ensemble; further gains need a better model or more data, not a
  better combination.
- Long words (8+ letters) are the weak spot (26.7%). This is the
  mater-prediction problem the Module B rules attack from the other
  side — the two approaches are complementary, not competing.
- The historical file's rows predate the flag schema, so
  `evaluate_v5_results.json` reports its `doc_lexicon_leakage`
  count as 0; the correct count is 19 (verified directly: all 19
  leakage transliterations are members of the old 90, plus `garān`
  makes 20 in-documented-lexicon words there).

## 8. What was NOT done (per the orders)

- Module B generator NOT promoted; no default changed anywhere.
- R8–R10 NOT promoted; no rule file touched.
- No OpenAMPD spelling imported as gold; no TITUS data used.
- No test data into train or any lexicon (converter lexicon,
  huzwaresh lexicon and documented lexicon are all byte-identical
  to main / to the branch read).
- No change to main. Work stops here, as ordered.

## 9. Files (branch `seq2seq-lemma-disjoint`)

New: `ml-spelling/build_dataset_v5.py`, `dataset-v5.json`,
`doc-lexicon-trcs.json`, `kosh-pairs-v5.jsonl`,
`kosh-pairs-v1-test-historical.jsonl`, `evaluate_v5.py`,
`run_v5.sh`, `run_v5.log`, `REPORT-seq2seq-rebuild.md` (this file),
`seq2seq_v5_e2_copy_s{42,7,123}_checkpoint.pt` (+ `_results.json`),
`ensemble_v5_results.json`, `evaluate_v5_results.json`.
Modified: `ml-spelling/train_seq2seq_v3.py` (`--data` flag +
`signs_batched` fix + data file in results), `ml-spelling/
ensemble_eval.py` (`--data` flag + data file in results).
Untouched (verified `git diff main` empty): `converter/`,
`mapping.json`, `unified/`, `toolkit/`, and all of main.

Reproduce: `python3 build_dataset_v5.py` (seed 20261203) →
`./run_v5.sh` (3 seeds + ensemble, ~45 min on CPU) →
`python evaluate_v5.py` (~15 min). Venv:
`~/workspace/venvs/mp-lm/bin/python` (torch 2.15.0+cpu).
