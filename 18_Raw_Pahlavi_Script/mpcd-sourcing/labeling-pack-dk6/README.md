# Madan print labeling pack — Dinkard Book VI opening

**What this is:** word images cropped from the Madan 1911 printed edition of the
Dinkard (Part II, Books VI–IX), for a human reader to label with transliteration
and historical spelling. **No labels are pre-filled — nothing here is guessed.**

## Contents

| Item | Count |
|---|---|
| Pages (PDF pp. 7–9 of Part II) | 3 |
| Text lines | 63 |
| Word crops (`pXXX/words/*.png`) | 583 |
| Line images (`pXXX/lines/*.png`) | 63 |
| Contact sheets (`pXXX/contact-sheet.png`) | 3 (one per page, words in reading order) |
| `labels.jsonl` | 583 rows, one per word |
| `summary.json` | per-page counts |

**Total size:** ~11 MB (under the 50 MB Telegram cap).

## Pages

| PDF page | Printed page | Notes |
|---|---|---|
| 7 | footer "60" (title page) | Book VI title page ("Dinkard Book VI"). The footer reads **60**, while the following pages are numbered 474, 475 in the volume — recorded as seen, not interpreted. A tape repair covers the right edge from ~line 10 down; 14 words overlapping it were excluded. |
| 8 | 474 | Running head "DINKARD BOOK VI". Clean page. |
| 9 | 475 | Running head "DINKARD BOOK VI". A tape strip covers part of lines 17–19 on the right; 10 words overlapping it were excluded. |

## How to label

1. Work in order: `labels.jsonl` is ordered by page, then line (top to bottom),
   then word **right-to-left** within the line (word 01 is the rightmost word —
   Pahlavi reads right to left). Each row's `image` points at the word crop;
   `line_image` shows the whole line for context.
2. Fill in per row:
   - `transliteration` — the word in standard transliteration (MacKenzie/TITUS
     conventions, e.g. `kār`, `ud`, `hēč`).
   - `spelling` — the historical spelling as a sign sequence (the gold the
     seq2seq model must predict, e.g. `kʾl`, `ʾwd`).
   - `notes` — anything odd: damaged letter, uncertain reading, a word the
     cropper split or merged wrongly, a divider mark (the triangular
     three-dot mark counts as its own item — label it `DIVIDER` in notes).
3. If a crop is wrong (two words in one box, or one word split in two), do not
   fix the image — write it in `notes` with the row id; the pack builder
   re-crops it.
4. You do not have to finish all 583 words. Even the first 50 labelled words
   are usable. Label page 7 first (Book VI opening), then 8, then 9.

## How the crops were made

- Rendered at 200 DPI from `18_Raw_Pahlavi_Script/work/dinkard-madan-1911-part2.pdf`.
- Lines found by horizontal ink projection; words by vertical ink projection
  inside each line (gap ≥ 14 px at 200 DPI). Ink threshold: grey < 140, which
  excludes show-through from the reverse side of the page.
- Tape-damaged words (24 total) were excluded, not kept: 14 on p. 7, 0 on
  p. 8, 10 on p. 9. The exclusion rectangles are in the builder script
  (`build-segment.py` in this folder) — re-run it to reproduce the pack.
- Spot-checked visually: word boxes are tight on ~all words; a small number
  of words may be split at non-joining letters — flag them in `notes`.

## What this is for

Each labelled row becomes one `(transliteration → spelling)` pair with full
provenance (source edition, printed page, line, word position, crop). Those
pairs are the only way to grow the dataset past the 956 KOSH pairs without
MPCD access — and, because they come from the printed edition rather than a
dictionary, they also serve as the honest held-out test for generalisation
to fully unseen lemmas. Labelled rows will enter a NEW dataset version,
built independently and evaluated separately; the v5 model and benchmark
are untouched.

## Source

Madan, D. M. (ed.) 1911. *The Complete Text of the Pahlavi Dinkard*, Part II
(Books VI–IX). Bombay. Public domain. Local file:
`18_Raw_Pahlavi_Script/work/dinkard-madan-1911-part2.pdf`.
