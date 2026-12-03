# Module C — Manuscript Image → OCR → Transcription: CONTRACT

**Status: NO-GO for the pure-Mehraban route (final, 2026-12-03).**
This file is the contract only. There is no working OCR code in this
module, and none will be written until the acceptance gate below is met.
Anything that pretends otherwise is out of scope.

Source of every number below: `ml-spelling/ocr/AUDIT.md`
(§§1–5; the final verdict is in §5). The audit is the evidence; this
contract is its executable summary.

## 1. The honest numbers (AUDIT.md §5)

| System | Word accuracy on real Madan 1911 print (page 7) |
|---|---|
| CRNN v1, epoch 8 | **3.3%** (5/151) |
| CRNN v1, epoch 16 (best synthetic) | **1.7%** (3/173) |
| CRNN v2, epoch 2 | **2.3%** (4/173) |
| CRNN v2, epoch 4 | **0.0%** (0/173) |
| CRNN v2, epoch 6 | **1.2%** (2/173) |
| **Best across five checkpoints** | **3.3%** |

Acceptance gate before ANY pair extraction: **~50% word accuracy on a
held-out real-print page**. 3.3% is roughly two orders of magnitude below
that gate.

Synthetic data is NOT the gate: v1 reaches **79.6%** word accuracy and
v2 **51.2%** (epoch 6) on unseen Mehraban renders, which proves the CRNN
can learn the task on synthetic images — and proves nothing about the
print.

## 2. Root cause (measured, AUDIT.md §§4.4–4.7, §5)

**Typeface shape, not scale.** The scale fix (§4.4) did not help.

- The print's letters are bolder/wider per glyph than Mehraban's.
- The isolated tooth (`ī`) is a **U-bowl** in the print but a **hook**
  in Mehraban.
- The model over-segments every print glyph into 2–3 characters
  (e.g. line-0 word 0 read as 11 characters).
- Page-7 ↔ TITUS alignment is **unresolved**: no offset was found by
  1-glyph anchors (§4.7); the page-7 ↔ TITUS-opening pairing is still an
  assumption, so the 1.7–3.3% "print accuracy" numbers themselves rest
  on an unverified alignment.

**Consequence (AUDIT.md §5): no new pairs were extracted, so no v4
seq2seq model was trained. The spelling-model score stays at the v3
hybrid 52/90 = 57.8%; the 70% target (63/90) was NOT reached via OCR.**

## 3. Interface (defined, not implemented)

- **Input:** manuscript page image (PNG/JPG, ≥300 DPI, Book Pahlavi
  print, e.g. Madan 1911).
- **Output:** JSONL, one record per word:
  `{page, line, word_index, bbox, transcription, confidence, provenance}`
  (`provenance` carries page/line/word position and the model
  checkpoint that produced the reading).
- **Acceptance gate:** ≥~50% word accuracy on a held-out real-print page
  before any extraction. Below the gate, output nothing.

## 4. Unblockers, in order (AUDIT.md §5)

1. **Labelled real-print words from a human who reads Book Pahlavi**
   (a few hundred words, spanning many letters, with page/line/word
   provenance) → fine-tune the v2 CRNN on them. The user reads the
   print (page-35 report) — this is his time, not an agent task.
2. A matching font (**Ham-dibrih**) if it ever becomes downloadable
   (currently not downloadable).
3. A line-level CRNN + a language model over the TITUS stream, aligning
   whole lines instead of words — a bigger build, still needs a seed
   alignment to bootstrap.

## 5. Seed data already on disk

- `ml-spelling/ocr/print-ubowls/` — 17 real U-bowls + 20 dividers
  (Madan pp. 8–12) for future fine-tuning.
- All OCR artifacts are kept in `ml-spelling/ocr/` for a future
  attempt: v1/v2 checkpoints, training/validation word sets,
  segmentation and alignment tools, the U-bowl set, and the audit.

## 6. Independence

This module shares no code with the text-conversion engine (Modules
A, B, D). It only consumes that engine's outputs as reference data.
