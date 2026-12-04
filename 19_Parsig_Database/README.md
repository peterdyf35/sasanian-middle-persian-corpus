# Pārsīg Database — Full Extraction

Full read-only extraction of [Pārsīg Database](https://parsigdatabase.com/surf/?lang=fa)
(`https://parsigdatabase.com`), performed 2026-12-04 from the site's own API
(the same endpoints its React frontend uses).

## Licence / citation

The site states (confirmed by the project owner to the user):

> استفاده از داده‌های این سایت با ذکر منبع بلامانع است.
> — ©2020 Pārsīgdatabase. All Rights Reserved.

Use of the site's data with citation is permitted. **Cite Pārsīg Database
(`https://parsigdatabase.com`) in every use of these files.**

## What was extracted

| | count |
|---|---|
| Text groups | 4 |
| Books / texts | 126 |
| Chapters | 334 |
| Paragraph lines | 4,507 |
| Lines with `Text` (script) | 4,351 |
| Lines with `Transcription` | 4,507 |
| Persian versions (`persiansurf`) | 0 — the API returned an empty version list for every book |

Groups: (1) متون فارسی میانه زردشتی — 40 texts; (2) متون زند اوستا — 2 texts;
(3) کتیبه‌های خصوصی ساسانی و پساساسانی — 25 inscription types;
(4) متون مانوی — 59 texts.

156 paragraph lines have a transliteration but no `Text` (mostly inscriptions /
entries whose script line is absent on the site itself) — recorded as-is,
nothing guessed.

## Layout

- `extracted/catalog/` — groups, per-group book lists, per-book chapter lists,
  per-chapter item lists, per-book version lists (all empty).
- `extracted/raw/<group>/<book>/<chapter>__<item>.json` — one file per chapter,
  a list of paragraph objects.
- `extracted/manifest.json` — run counts (groups/books/chapters/fetches/failures).
- `extract_parsig.py` — the extraction script (resumable; skips existing
  non-empty files).

Each paragraph object has:

- `Code`, `ChapterCode`, `Sequence`
- `Text` — the Middle Persian line **in Pahlavi script, font-mapped onto
  Arabic codepoints** (see below)
- `Transcription` — the line's transliteration (Latin), with the source
  edition cited inside the section text
- `Translation` — Persian translation (English too where the site has it)

## ⚠️ The Book Pahlavi script text is NOT Unicode Pahlavi

`Text` on Book Pahlavi lines is rendered on the site with the Ham-dibirih font
(v1.00, 26 January 2004; `@font-face{font-family:Ham-dib2;src:url(/static/media/Ham-dib2.4e16593cf5561ea3c0a3.ttf)}`,
applied via `.Pahlavi` / `.rtlDataPahlavi` / `p.right_align_pahlavi`, all RTL),
which maps Pahlavi glyphs onto Arabic codepoints. Copying it yields garbled
Arabic letters — those codepoints are **not** the text. The raw string is
Arabic letters separated by ZWNJ (`U+200C`), with tatweel (`U+0640`) and
`:` (`U+003A`) as the sentence divider. The font's cmap carries only Arabic
glyph names, so there is no codepoint→sign table in the font itself.

The decode path is statistical alignment of each line's `Text` against its own
`Transcription` (same line, same order). Until that map is built and validated,
use `Transcription` as the data and treat `Text` as raw font-mapped bytes.

**Exception — Manichaean lines ARE real Unicode.** Manichaean `Text` uses
genuine Manichaean codepoints (`U+10AC0`–`U+10AEF`, e.g. `𐫛` U+10ADB),
rendered with `NotoSansManichaean-Regular`. Those lines can be read and
processed directly as Unicode (ZWNJ separators included).

`Text` coverage by group: Zoroastrian (group 1) 3,796/3,858 lines; Zand Avesta
(group 2) only 3/97 lines (the site itself has almost no script text there);
inscriptions (group 3) 152/152; Manichaean (group 5) 400/400. Total 4,351/4,507.

## Re-running the extraction

1. Download the site's frontend bundle as `main.js` in this folder
   (from `https://parsigdatabase.com/` — the JS file under `/static/js/`).
   **`main.js` is deliberately NOT committed here**: the script reads the
   site's public client credential from it at runtime, and the bundle is the
   site's own file.
2. `python3 extract_parsig.py --probe` — one group/book/chapter, prints shapes.
3. `python3 extract_parsig.py` — full run (resumable).
   Needs `requests` (`pip install requests`). Polite: sequential, 0.7 s
   between requests, 3 retries on 429/5xx, aborts on 401/403.

Extraction history: the first attempt from the operator's VM hung on every
authenticated request (TCP+TLS connected, then zero bytes until timeout),
while unauthenticated requests got a fast 401. The same script, unchanged,
ran cleanly from the Alwaysdata server in Paris (admine) — 334/334 fetches,
0 failures. The hang was specific to the first machine's egress path, not
to the site or the credential.

## Provenance

- Source: https://parsigdatabase.com/surf/?lang=fa (API `https://mpdb.parsigdatabase.com/`)
- Extracted: 2026-12-04, from the Alwaysdata `admineisihdijdhk` server.
- Licence: use with citation permitted (see above).
- Nothing in `extracted/` was edited after download; `manifest.json` is the
  script's own run record.
