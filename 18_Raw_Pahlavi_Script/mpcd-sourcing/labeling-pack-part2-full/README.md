# Madan print labeling pack — Dinkard Part II, full book (Books VI–IX)

**What this is:** word images cropped from the Madan 1911 printed edition
of the Dinkard (Part II, Books VI–IX), for a human reader to label with
transliteration and historical spelling. **No labels are pre-filled —
nothing here is guessed.** This is the full-book extension of
`labeling-pack-dk6/` (Book VI opening, PDF pp. 7–9, 583 words); those
three pages are copied into this pack byte-identical.

## Contents

| Item | Count |
|---|---|
| Text pages (PDF pp. 7–487) | 481 |
| Text lines | 10,519 |
| Word crops (`pNNN/words/*.png`) | 104,935 |
| Line images (`pNNN/lines/*.png`) | 10,519 |
| Contact sheets (`pNNN/contact-sheet.png`) | 481 (one per text page, words in reading order) |
| `labels.jsonl` | 104,935 rows, one per word |
| `summary.json` | per-page counts, skipped pages, flags |
| `build-segment-full.py` | the builder script (reproduces this pack) |

**Total size:** ~1.5 GB. Too large for Telegram (50 MB cap) — deliver in
chunks (per book, or per ~50 pages) when labeling starts.

## Books and pages

| Book | PDF pages | Printed pages | Words |
|---|---|---|---|
| VI | 7–124 | 474–590 | 25,501 |
| VII | 125–210 | 591–676 | 19,293 |
| VIII | 211–320 | 677–786 | 23,774 |
| IX | 321–487 | 787–953 | 36,367 |

Each book opens with a large Latin title page ("Dinkhard Book VII" etc.):
PDF pp. 7, 125, 211, 321. The title itself is excluded from
segmentation (body starts below it); the rest of the title page is
normal text. Printed page = PDF page + 466 for pp. 8–487 (validated:
261/279 OCR running-head numbers agree exactly; the 18 disagreements
are isolated OCR digit errors, never a run — no pagination shift).
p. 7 keeps its existing printed-page string from the 3-page pack.

## Skipped pages (7)

| PDF page | Reason |
|---|---|
| 1–3 | blank scan pages |
| 4 | Internet Archive digitization stamp page (Latin; no Pahlavi text) |
| 5 | volume title page (Latin; no Pahlavi text) |
| 6 | near-blank (stray mark only; no text lines) |
| 488 | library due-date slip, UCLA (Latin; no Pahlavi text) |

No page was flagged as a word-count outlier: words per page run
136–256 (median 219), lines per page 14–24. The thinnest page is
p. 210 (136 words, 14 lines — the last page of Book VII, ending
mid-page), which is genuine text, not a segmentation failure.

## How to label

1. Work in order: `labels.jsonl` is ordered by page, then line (top to
   bottom), then word **right-to-left** within the line (word 01 is the
   rightmost word — Pahlavi reads right to left). Each row's `image`
   points at the word crop; `line_image` shows the whole line for
   context. Row ids carry the book (`dk6`/`dk7`/`dk8`/`dk9`).
2. Fill in per row:
   - `transliteration` — the word in standard transliteration
     (MacKenzie/TITUS conventions, e.g. `kār`, `ud`, `hēč`).
   - `spelling` — the historical spelling as a sign sequence (the gold
     the seq2seq model must predict, e.g. `kʾl`, `ʾwd`).
   - `notes` — anything odd: damaged letter, uncertain reading, a word
     the cropper split or merged wrongly, a divider mark (the triangular
     three-dot mark counts as its own item — label it `DIVIDER` in
     notes). **Tape damage: flag it in notes** (see below).
3. If a crop is wrong (two words in one box, or one word split in two),
   do not fix the image — write it in `notes` with the row id; the pack
   builder re-crops it.
4. You do not have to finish the whole book. Label by book or by
   50-page chunk; every labelled chunk is usable on its own. Suggested
   order: Book VI first (it continues the already-built pp. 7–9), then
   VII, VIII, IX.

## How the crops were made

- Rendered at 200 DPI from
  `18_Raw_Pahlavi_Script/work/dinkard-madan-1911-part2.pdf`
  (`pdftoppm -r 200 -png`).
- Lines found by horizontal ink projection; words by vertical ink
  projection inside each line (gap ≥ 14 px at 200 DPI). Ink threshold:
  grey < 140, which excludes show-through from the reverse side of the
  page. Text block x-range 90–(W−70); y-range 170–1860, except book
  title pages (360–1860).
- Tape-damaged words: on pp. 7–9, 24 words overlapping tape repairs
  were excluded (recorded in the 3-page pack). **Beyond pp. 7–9, tape
  was NOT pre-excluded**: an automated tape detector (block-median
  background) was built and validated against the known tape rects on
  pp. 7–9 — it failed (false positives on show-through, e.g. a
  407-block region on clean p. 10; missed the real rects), so it was
  not used. If you see tape or other damage on a word, flag it in
  `notes`; the import step excludes flagged rows.
- Spot-checked visually: word boxes are tight on ~all words; a small
  number of words may be split at non-joining letters — flag them in
  `notes`.
- Reproduce with `build-segment-full.py` (renders expected in
  `~/workspace/madan-fullpack-work/renders/`, `p-NNN.png`).

## What this is for — and what the import step must still do

Each labelled row becomes one `(transliteration → spelling)` pair with
full provenance. Those pairs are the only way to grow the dataset past
the 956 KOSH pairs without MPCD access — and, because they come from
the printed edition rather than a dictionary, they also serve as the
honest held-out test for generalisation to fully unseen lemmas.
Labelled rows will enter a NEW dataset version, built independently
and evaluated separately; the v5 model and benchmark are untouched.

**Import step (not part of this pack):** every admitted row must gain
the mandatory §8 provenance fields from
`mpcd-sourcing/MPCD-SOURCING-REPORT.md` — `text`, `manuscript`,
`confidence`, `annotator`, `date`, `flags` (including leakage flags
against the v5 splits). A row missing any field is not admitted.

**Spelling contract — decide before importing:** labels from this pack
are **print spellings**: the Madan print merges distinctions that the
KOSH M-spellings keep (r vs l/w, z vs č/c, d vs t — e.g. print `kʾl`
where M has `kʾr` for `kār`). The new dataset version must declare
explicitly whether its gold is the M-string or the print string; the
two must not be mixed without a documented mapping.

## Source

Madan, D. M. (ed.) 1911. *The Complete Text of the Pahlavi Dinkard*,
Part II (Books VI–IX). Bombay. Public domain. Local file:
`18_Raw_Pahlavi_Script/work/dinkard-madan-1911-part2.pdf`.
