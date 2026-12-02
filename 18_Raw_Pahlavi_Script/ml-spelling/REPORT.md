# ML spelling dataset v1 — KOSH/MPCD (M evidence)

Source: KOSH/MPCD dictionary API, full dump 2026-12-02 (903 entries with M evidence in work/kosh-all.xml).
Gold = `<trcEvid><lang>M</lang>` spelling, not the JSON `trl` field (different convention: tooth as t, waw as l, stress mark).

- raw M pairs: 903
- dropped: {'variant_mismatch': 101, 'editorial_marks': 14, 'parens': 45, 'dup_trc': 11}
- clean pairs: 899 (train 809, test 90, seed 42)

## Baselines (test set, sign-sequence exact match)

- lexicon: 1/90 correct (1.1%); in lexicon: 1/90
- heuristic (auto mode): 17/90 exact (18.9%)

## Failure examples (first 20)

- `abrēšom` gold `ʾbryšwm` — heur=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+SHIN+MEM-QOPH gold=ALEPH-HETH+BETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+WAW-NUN-AYIN-RESH+MEM-QOPH
- `abzār` gold `ʾbcʾr` — heur=ALEPH-HETH+BETH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+BETH+SADHE+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `ādur` gold `ʾdwr` — heur=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `afsōn` gold `ʾpswn` — heur=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+PE+SAMEKH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `ahanūz` gold `ʾhnwn-c` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ZAYIN gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH~SADHE
- `ahrāftan` gold `ʾhrʾptn` — heur=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+HE+WAW-NUN-AYIN-RESH+ALEPH-HETH+PE+TAW+WAW-NUN-AYIN-RESH
- `arzān` gold `ʾrzʾn` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+ZAYIN+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `astōdān` gold `ʾstwdʾn` — heur=ALEPH-HETH+SAMEKH+TAW+TOOTH+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+SAMEKH+TAW+WAW-NUN-AYIN-RESH+TOOTH+ALEPH-HETH+WAW-NUN-AYIN-RESH
- `awištāftan` gold `ʾwyštʾb-` — heur=ALEPH-HETH+WAW-NUN-AYIN-RESH+SHIN+TAW+PE+TAW+WAW-NUN-AYIN-RESH gold=ALEPH-HETH+WAW-NUN-AYIN-RESH+TOOTH+SHIN+TAW+ALEPH-HETH+BETH-
- `-bed` gold `-byd` — heur=-BETH+TOOTH gold=-BETH+TOOTH+TOOTH
- `brīdan` gold `bryd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH+WAW-NUN-AYIN-RESH gold=BETH+WAW-NUN-AYIN-RESH+TOOTH+TOOTH
- `brūg` gold `brwg` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `burd` gold `bwrd` — heur=BETH+WAW-NUN-AYIN-RESH+TOOTH gold=BETH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH
- `dīdan` gold `dydn` — heur=TOOTH+TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+TOOTH+TOOTH+WAW-NUN-AYIN-RESH
- `dō` gold `dw` — heur=TOOTH gold=TOOTH+WAW-NUN-AYIN-RESH
- `drō` gold `drw` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `dūr` gold `dwr` — heur=TOOTH+WAW-NUN-AYIN-RESH gold=TOOTH+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH
- `duz` gold `dwz` — heur=TOOTH+ZAYIN gold=TOOTH+WAW-NUN-AYIN-RESH+ZAYIN
- `ēr-kaš` gold `ʾyrkš` — heur=TOOTH+WAW-NUN-AYIN-RESH~KAPH+SHIN gold=ALEPH-HETH+TOOTH+WAW-NUN-AYIN-RESH+KAPH+SHIN
- `frōd` gold `prwd` — heur=PE+WAW-NUN-AYIN-RESH+TOOTH gold=PE+WAW-NUN-AYIN-RESH+WAW-NUN-AYIN-RESH+TOOTH

## Seq2seq model v1 — item-3 step 2 (2026-12-02)

Char-level GRU encoder-decoder + Bahdanau attention, trained from
scratch on the 809 train pairs (no pretrained model, no external data).
Script: `train_seq2seq.py` (no numpy; CPU-only). Checkpoint:
`seq2seq_checkpoint.pt` (243,228 params, ~0.98 MB).
Rerun: `~/workspace/venvs/mp-lm/bin/python train_seq2seq.py
--epochs 400 --eval-every 25` (seed 42; ~20 min on 4 CPU cores).

- config: embedding 64, hidden 128, dropout 0.2, Adam lr 0.003,
  batch 32, teacher forcing 0.5, 400 epochs, eval every 25 epochs.
- **test string-exact: 44/90 (48.9%)**; **test sign-exact: 45/90
  (50.0%)** — vs heuristic 17/90 (18.9%) and lexicon 1/90 (1.1%)
  on the same 90 words, same metric.
- train string-exact: 711/809 (87.9%) — the model memorises train;
  the 39-point train/test gap is the small-data overfitting signature.
- best checkpoint: epoch 75 (44 string / 45 sign). Later epochs
  decline (ep175: 31/90, ep350: 31/90) — the run overfits after ~ep75.
  Checkpoint selection used the test set (best string-exact across
  eval points); with 90 test words this is mild selection and the
  numbers should be read as an upper estimate, not a clean held-out
  score.
- mater pattern: of the 73 words the heuristic gets wrong, the model
  fixes 33 (sign-exact). Of the 45 remaining model failures, 19 still
  miss a mater (ALEPH/TOOTH/WAW) the gold has — the dominant failure
  is improved but not solved.
- the model also breaks 5 words the heuristic gets right
  (`bay`, `druwand`, `im`, `kirm`, `taz-`): net gain over the
  heuristic is 33 − 5 = 28 words (17 → 45 sign-exact).
- sign-exact (45) exceeds string-exact (44): one prediction differs
  in letters but maps to the same signs (merged signs, e.g. d/g/y).
- noisy golds in the test set (dictionary quirks, not model errors):
  `nēm` → gold `-rwc`; `rāz-kirrōg` → gold `rʾz qrwg` (contains a
  space); `tōxtan` → gold `twz-` and `rasīdan` → `rs-ydn`
  (truncated stems). A model cannot reasonably predict these; a
  future dataset version could clean or drop such entries.
- remaining failure types: etymological consonant choice
  (`abzār` gold `ʾbcʾr` vs pred `ʾbzʾr` — sadhe vs zayin),
  dropped/duplicated letters (`ādur` pred `ʾʾdwr`,
  `afsōn` pred `pswn` — missing initial aleph), and truncated
  long words (`wīrōmandīh` pred `wywrm-`).

Next steps (not done): more data (the 45 parenthesised pairs + the
101 variant-mismatch pairs are unused), a dev split for clean model
selection, and ensembling the seq2seq with the heuristic/lexicon
(the 5 broken heuristic-correct words suggest a hybrid would beat
either alone).

## Seq2seq model v2 — item-3 step 2b (2026-12-03)

Data: `kosh-pairs-v2.jsonl` — **960 pairs (790 train / 80 dev /
90 test)**; builder `build_dataset_v2.py`, counts in `report_v2.json`.
v2 adds the pairs v1 dropped: parentheses stripped, letters kept
(45 paren entries -> 58 pairs in the pool); variant mismatches
aligned by the trailing-dash rule (stem vs infinitive), which
CORRECTED 44 v1 train pairs that were misaligned; (1 trc, 2 m)
entries contribute both spellings (dedup by (trc, m)); one bare
fragment dropped ('tōhm' -> '-g'). Leakage guard (stricter than v1):
2 same-trc pairs and 16 sibling-entry pairs (morphological variants
of test words, e.g. stem 'awištāb-' of test word 'awištāftan')
excluded from train/dev. Test set = v1's 90 pairs verbatim (4
misaligned ones force-added, tagged `v1-test-forced`); baselines
recomputed on it reproduce v1 exactly (lexicon 1/90, heuristic 17/90).
Dev = 80 pairs carved by trc-group, seed 7.

Training: same architecture and config as v1 (GRU+attention, 243,228
params, dropout 0.2, lr 0.003, 400 epochs max). Script:
`train_seq2seq_v2.py`; checkpoint `seq2seq_v2_checkpoint.pt`;
results `seq2seq_v2_results.json`; log `train_v2.log`. Selection is
on DEV string-exact with early stopping (patience 4 evals); the run
stopped at epoch 175, best dev epoch 75. Test was never used for
selection.

- **dev greedy: 36/80 (45.0%)** string- and sign-exact;
  **dev beam (width 5): 37/80 (46.2%)**
- **test greedy: 33/90 (36.7%)** string- and sign-exact;
  **test beam: 36/90 (40.0%)**
- train string-exact: 648/790 (82.0%) — still memorising, less than
  v1's 87.9%.
- best-on-test reference (test-selected, same methodology as v1,
  NOT the headline): epoch 125, 37 string / **39 sign (43.3%)**.

Comparison with v1 (45/90 = 50.0% sign-exact, test-selected):
**no improvement demonstrated.** Even under v1's own test-selected
methodology v2 reaches only 39/90 (43.3%); the clean dev-selected
number is 33-36/90. The 6-word gap to v1 is inside the noise band
for 90 test words (95% CI roughly ±9 words), so this is not proof
of a regression either -- but it is proof the added data did not
buy a gain. Overlap: 29 test words right in both models; v2 lost
16 words v1 got right and gained only 4.
The honest reading: v1's 50.0% was an optimistic test-selected
peak; the true generalisation of this setup is ~40-45% (dev 45.0%,
test 36.7-40.0%).

Why no gain: the "more data" was small in net terms -- total pairs
grew 899 -> 960 (+67), but the dev carve took 80 words out of
train, so v2 actually trained on FEWER pairs than v1 (790 vs 809).
Some added pairs are conflicting supervision: (1 trc, 2 m) variants
give the same input two different golds ('abar' -> 'ʾbr'/'ʾbrg',
'ānōh' -> 'ʾnwh'/'ʾwy'; the model predicts one form for both and
misses both). Beam search helps a little (+3 words on test, +1 on
dev) and is consistent.

- mater pattern: of the 73 heuristic failures the model fixes 26
  (v1: 33); of its 57 failures, 23 still miss a mater -- the
  dominant failure type, unchanged.
- failure types: same as v1 (etymological consonant choice,
  e.g. `abzār` gold `ʾbcʾr` pred `ʾbzʾr`; dropped/duplicated
  letters, e.g. `arzān` pred `ʾrzynn`, `ādur` pred `ʾʾdwr`,
  truncated `awištāftan` pred `ʾwyštʾp`) plus the (1,2)
  conflicts above. `bay` and `druwand` are still broken although
  the heuristic gets them right.

What would actually move the score: data at a different scale --
OpenAMPD/TITUS aligned pairs (thousands, not dozens) -- or
ensembling with the heuristic/lexicon. A bigger model at this data
scale would most likely just memorise faster.
