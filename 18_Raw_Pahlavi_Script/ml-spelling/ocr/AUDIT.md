# Item 4 — OCR on the Madan print: feasibility audit (v4)

Goal: extract new aligned transliteration → Middle Persian spelling (M) pairs
from the Madan 1911 Dēnkard print, to push the seq2seq spelling model from
v3 hybrid 52/90 = 57.8% toward 70% (63/90) on the same 90-word test.
Oracle ceiling with current components is only 55/90 = 61.1%, so the model
itself must improve with fresh data.

## 1. Tool selection

| Tool | Verdict |
|---|---|
| Kraken 7.2 (PyPI latest) | **Rejected (install path).** `pip install kraken` pulls torch 2.14.0 (CUDA build) + GBs of NVIDIA wheels (cuDNN etc.) on this GPU-less box; after ~20 min it was still unpacking. Killed; mp-lm venv untouched (torch 2.15.0+cpu intact). |
| Kraken 5.3.0 | **Rejected (dependency conflict).** Its metadata requires `torch~=2.4.0` + `lightning~=2.4.0` — a downgrade of the installed torch 2.15.0+cpu to a CUDA build. Also, a downloaded kraken wheel failed an execution-risk check and was deleted, not installed. |
| Calamari / TrOCR | Not attempted: same torch-stack weight (Calamari) / needs a pretrained transformer + custom tokenizer for Pahlavi (TrOCR). |
| **Hand-rolled CRNN (chosen)** | Small CNN + 2-layer BiLSTM + CTC, torch 2.15.0+cpu already in `mp-lm` venv. Only Pillow + numpy added (small, clean install). Full control over alphabet (Mehraban codepoints), segmentation, and evaluation. |

Speed notes (this box: 4 CPUs shared, ~1.5 effective, load ~2-4):
- `torch.set_num_threads`: 1 → 0.84 s/step, **2 → 0.65 s/step**, 4 → 1.10 s/step (thrashing). Use 2.
- Width-bucketed batching + reduced CNN channels (24/48/96) → **~2.4 min/epoch** for 10,565 word images (batch 32).

## 2. Synthetic training data

- Labels: Mehraban-codepoint strings from the user's converter v3 (subprocess only,
  never modified). TITUS words → auto/heuristic mode; KOSH M spellings → translit mode.
- Cleaning: `č`→`c`, `ǰ`→`j` before conversion (both are sadhe, 0686); 3,902
  words with other unknown chars dropped. Result: 300,735 TITUS words, 944 KOSH.
- Rendering: PIL + libraqm + Mehraban font (system python3), font-size 64,
  aged-paper background, light blur/rotation. RTL order verified visually
  (first word rightmost). Rendered size matches the 300-DPI print well.
- Word sets: train 10,565 unique Mehraban strings (TITUS non-dk6 + KOSH
  non-test, deduped by shape — ~40% of transliteration variants collapse to
  the same sign sequence); val 594 (500 random dk6 words + 94 held-out KOSH).
  The 90 seq2seq test words' M spellings are excluded from OCR training.
- Line sets (for later): 3,000 train lines + 200 val lines (dk6-ordered val).

## 3. Real-print segmentation (Madan part2, Book VI)

- Pages rendered at 300 DPI with pdftoppm (Book VI starts PDF p.7; ~20 lines/page,
  ~10 words/line, ~200 words/page → Book VI ≈ 127 pages).
- Line finding: row-projection valleys of the smoothed profile between
  line-core peaks (descenders bridge the inter-line space, so zero-ink rows
  never occur). A vertical tape/repair strip is masked by column ink fraction.
- Page 7: **19 lines, 181 words** (7–12 words/line) — matches the expected
  ~200 words/page. Header (Latin) excluded by crop; tape-edge artifacts
  filtered by aspect ratio/position at extraction time.

## 4. OCR results

### 4.1 Synthetic val (word-level, 594 unseen words) — v1 model
CRNN 1.26M params, 20 epochs, batch 32, LR 1e-3 (StepLR 10, 0.5):

| epoch | train loss | val CER | val word-acc |
|---|---|---|---|
| 2 | 1.712 | 0.6302 | 0.8% |
| 4 | 0.813 | 0.3834 | 8.3% |
| 6 | 0.459 | 0.1973 | 34.7% |
| 8 | 0.322 | 0.1690 | 42.1% |
| 12 | 0.205 | 0.1713 | 35.9% |
| 14 | 0.176 | 0.2788 | 11.1% |
| **16** | 0.106 | **0.0479** | **79.6%** |
| 18 | 0.096 | 0.1494 | 41.1% |
| 20 | 0.088 | 0.0590 | 73.9% |

- **Best: epoch 16, val CER 0.0479, word-acc 79.6%** (`crnn_word_v1.pt`,
  also copied as `crnn_word_v1_ep16.pt`).
- Val metrics oscillate strongly at constant LR 1e-3 (0.169 → 0.279 → 0.048
  → 0.149 → 0.059) while train loss falls monotonically: LR too high / sharp
  minima from memorising single renders. The LR drop at epoch 15 unlocked
  the jump to 79.6%.
- Even at 79.6% synthetic, unseen-word errors are real: on synthetic renders
  of the 8 line-0 words the model gets only 1/8 exact (pad→`ععع`,
  ī→`-رر`, dādār→`عر`); ohrmazd exact.

### 4.2 Real print, page 7 (aligned vs TITUS dk6 heuristic Mehraban)
- Epoch-8 checkpoint: **5/151 = 3.3%** word-acc.
- **Epoch-16 checkpoint (best synthetic): 3/173 = 1.7% word-acc.**
- Outputs are degenerate on print: over-long, hallucinated dots and x1
  (U+F0000) glyphs, e.g. line-0 word 0 read as `ععم␀ث␀تر` (11 chars) for a
  ~6-letter word. Frequent short words that should anchor the alignment
  (ī→`ع`, ud→`ارع`) almost never match.
- Segmentation is NOT the problem: word-gap analysis on line 0 is cleanly
  bimodal (within-word 1–10 px, between-word 29–50 px); 8 boxes found for the
  expected 8 words; tight ink boxes verified visually.

### 4.3 ⚠️ Alignment uncertainty — the page-7 pairing is UNVERIFIED
- The print's line 0 has NO 9-letter word, but the TITUS opening's 5th word
  is šnāyišn (9 letters, ~160 px synthetic); the print's small (tooth) boxes
  sit at positions 3, 5, 7 (right-to-left) vs TITUS's ī at 3 and 6.
  A direct visual side-by-side (print line 0 vs synthetic render of the
  TITUS opening) confirms the shapes do not match.
- The TITUS opening's first words are parenthetical: "(pad nām ī yazd)" —
  an editorial reconstruction. The Madan print may start the text
  differently (or with a doxology the Shaked edition does not have).
- Width-pattern search over the first 3,000 dk6 words and pixel template
  matching (IoU vs synthetic renders of the first 500 dk6 words, best
  IoU 0.21–0.42, no consecutive run) both fail to locate the line.
- **Consequence: the 1.7–3.3% "print accuracy" numbers measure OCR vs an
  ASSUMED alignment, not OCR accuracy alone.** The real test must be a
  JOINT alignment: run a good OCR over many pages and slide the whole
  sequence against the dk6 stream (extract_align.py, Needleman-Wunsch,
  self-test 99.2% at realistic corruption) to find the true offset.
  The earlier "pairing by position" (grading/real-lines.png) is an
  assumption, not a verified fact.

### 4.4 Diagnosis — the domain gap is a scale mismatch (measured)
- **Ink-height fraction: training renders 0.43 vs print tight crops 0.87.**
  The loader resized the whole image to height 48, so print glyphs reached
  the model at ~2x the training scale; the CNN over-segments each glyph
  into 2 characters. (Print crop (48,140) vs a synthetic word (48,74).)
- Secondary: the print face is bolder and wider relative to its height
  than Mehraban.

### 4.5 Fix in progress — v2 (restarted after a label bug)
- `load_image` (train_crnn.py, shared by predict_crnn.py) now normalises
  both domains: tight-crop to the ink bbox, pad vertically to a fixed
  ink-height fraction **0.66**, resize to 48.
- `render_words_v2.py`: 4 variants/word (font sizes 56/64/72, dilation
  MinFilter(3) p=0.4, blur/rotation jitter) → 42,260 images.
- Training augmentation: random horizontal stretch (now 0.7–1.5, was
  0.85–1.18) in `WordData(augment=True)`.
- Trainer: `--sched cosine` added; v2 uses LR 5e-4 from the start,
  30 epochs planned, eval every 2. (First v2 run: 15 epochs, ~11 min each.)
- **Label bug found and fixed (2026-12-03 ~07:05):** 193 training labels
  contained a trailing '-' (KOSH stem convention, e.g. `pywʾz-`), 155 of
  them word-final. The epoch-4 v2 checkpoint appended '-' to ~95% of
  print words (0/173 = 0.0% on page 7) — the model used '-' as a filler
  for uncertain/extra width. Fix: DROPPED all 198 hyphen/space/apostrophe
  labels from train (10,565→10,367), 22 from val (594→572), 792 variants
  from the v2 manifest (42,260→41,468). **OCR charset is now 15 pure sign
  codepoints** (14 Arabic + U+F0000); the model can no longer emit '-'.
  Training restarted from scratch with the cleaned labels.
- If v2 still fails on print, the remaining gap is pure glyph shape
  (typeface), not scale — then the options are the Ham-dibrih font or
  fine-tuning on labelled real-print words.

### 4.6 v2 final results (2026-12-03, training stopped at epoch 6 of 15)
CRNN v2, 41,468 images, LR 5e-4 cosine, stretch 0.7–1.5, INK_FRAC 0.66:

| epoch | train loss | val CER | val word-acc | print p7 word-acc |
|---|---|---|---|---|
| 2 | 0.669 | 0.2018 | 35.0% | **4/173 = 2.3%** |
| 4 | 0.268 | 0.2127 | 25.4% | **0/173 = 0.0%** |
| 6 | 0.172 | 0.1262 | **51.2%** | **2/173 = 1.2%** |

- Synthetic val improves steadily (35% → 51% by epoch 6, best checkpoint
  saved as `crnn_word_v2_final.pt` = epoch 6) but **print accuracy does not
  move at all (2.3% / 0.0% / 1.2%)**. The scale fix and dilation/stretch
  augmentation did NOT close the gap: the print outputs are still
  over-long, hallucinated strings (e.g. line-0 word 0 → `عرعچعرچمر`,
  9 chars for a ~6-letter word), i.e. the CNN still over-segments every
  print glyph into 2–3 characters. The gap is **glyph shape, not scale**:
  the print face is bolder/wider per glyph than Mehraban, and its most
  frequent single glyph — the isolated tooth ('ī') — is a **U-bowl** in
  the print vs a **hook** in Mehraban (verified visually; see §4.7).
- Training was stopped at epoch 6: three print checkpoints show no
  transfer, and the remaining epochs would only polish the synthetic
  number. The v2 checkpoint is kept for the record and for any future
  fine-tuning experiment.

### 4.7 Anchor search — no offset found (2026-12-03)
- **U-bowl discovery (verified visually):** the tiny print words (≤32 px)
  are U-bowl shaped, NOT Mehraban's hook tooth. On page 7: 16 one-component
  U-bowls + 9 four-component three-dot dividers + 4 two-component (peh/sadhe
  or broken bowl) + 3 artifacts, of 32 tiny words (17.7%).
- **Correction to the 17% assumption:** 1-glyph words are 16.9% of dk6,
  but 'ī' (tooth) is only **5.5%** (1,401/25,446); the rest are kaph
  (6.1%, 'ku/ke'), waw (2.3%), peh (1.7%), sadhe (1.0%). The U-bowl is
  any single bowl glyph, not specifically 'ī'.
- **Anchor search 1 (ī positions, page 7):** best offset matched only
  5 of 12 ī-candidates. **Anchor search 2 (all 1-glyph words, pages 7–12,
  53 candidates / 959 words):** best offset matched 16–17 of 53, with
  ~143 expected in-window — scores all deeply negative, no peak.
  (`find_offset_anchors.py`, corrected to 1-/2-component tiny words.)
- **Conclusion:** the print's word positions do not align with the dk6
  stream at ANY offset by the 1-glyph anchor — either the Madan edition's
  word boundaries differ from TITUS's (attached vs split words), or the
  segmentation merges/splits words (pages 9/11/12 have far fewer tiny
  words: 6/8/10 vs 32/31 on pages 7/8). The page-7 alignment remains
  **unverified** (§4.3).
- **U-bowl training set extracted for a possible fine-tune:**
  `print-ubowls/` — 17 U-bowls (label 'ع') + 20 dividers (label ':',
  for alignment evidence only) from pages 8–12 (`extract_ubowls.py`).
  Page 7 kept as the eval page. **Not used**: a U-bowl-only fine-tune
  would teach one sign (5.5% of words) and cannot fix the systemic
  over-segmentation of every other glyph.

### 4.8 Ham-dibrih font (web search, 2026-12-03)
- Not publicly downloadable. The PahGen paper mentions "an improved
  version 2 of the font developed by the authors" but gives no link.
  Avesta.org Khusro/Ardashir/Shapur/Bahram are keyboard-mapped
  typesetting fonts for a human typist, not a standard-encoded font.
  **No ready-made matching font exists.**

## 5. Go / no-go — FINAL: NO-GO for the pure-Mehraban route (2026-12-03)

- **Synthetic OCR: GO** — v1 79.6%, v2 51.2% (epoch 6) word-acc on
  unseen words proves the CRNN can learn the task on Mehraban renders.
- **Real-print OCR: NO-GO** — best print word-acc across five checkpoints
  (v1 ep8 3.3%, v1 ep16 1.7%, v2 ep2 2.3%, v2 ep4 0.0%, v2 ep6 1.2%) is
  **3.3%**, two orders of magnitude below the ~50% needed for reliable
  pair extraction. The scale fix (§4.4) did not help; the blocker is
  **glyph shape (typeface)**: the print's letters are bolder/wider per
  glyph than Mehraban's, its isolated tooth is a U-bowl (not a hook),
  and the model over-segments every print glyph into 2–3 characters.
- **Alignment: UNRESOLVED** — no offset found by 1-glyph anchors
  (§4.7); the page-7 ↔ TITUS-opening pairing is still an assumption.
- **Consequence for the 70% goal: NO new pairs were extracted, so no
  v4 seq2seq model was trained. The seq2seq score stays at the v3
  hybrid 52/90 = 57.8%; the 70% target (63/90) was NOT reached via OCR.**
- **What would actually unblock it (in order of likelihood):**
  1. **Labelled real-print words from a human who reads Book Pahlavi**
     (a few hundred words, spanning many letters, with page/line/word
     provenance) → fine-tune the v2 CRNN on them. The user reads the
     print (page-35 report) — this is his time, not an agent task.
  2. A matching font (Ham-dibrih) if it ever becomes downloadable.
  3. A line-level CRNN + language model over the TITUS stream, aligning
     whole lines instead of words — a bigger build, still needs a
     seed alignment to bootstrap.
- All OCR artifacts are kept in `ocr/` for a future attempt: v1/v2
  checkpoints, training/validation word sets, segmentation and
  alignment tools, the U-bowl set, and this audit.
