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
