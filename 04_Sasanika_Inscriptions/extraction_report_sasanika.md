# Sasanika — Extraction Report (Phase 2, Priority 4)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Source:** Sasanika — Late Antique Near East Project, https://sites.uci.edu/sasanika/
**Harvest date:** 2026-12-01/02 (UTC)
**Scope:** the Inscriptions section (65 dedicated pages) + the sibling Middle Persian Texts section (31 entries).
**Method:** polite crawl — custom User-Agent identifying the academic project, 2 s delay between
page requests, 1 s between asset downloads; robots.txt checked first (only `/wp-admin/` disallowed;
no crawl-delay applies to this agent). All HTML saved unmodified; PDFs and photographs downloaded
from the links on each page (full-size images via `srcset`). Checksums (SHA-256) verified for every
manifest row after download.

## 1. Inventory summary

| | Count |
|---|---|
| Inscription pages listed on the index | 65 |
| Inscription pages fetched (HTTP 200) | 65 / 65 |
| Middle Persian Texts entries listed | 31 |
| Texts pages fetched (HTTP 200) | 30 / 31 (1 × HTTP 404, see §6) |
| HTML files on disk (`original/`) | 97 (65 inscriptions + 30 texts + 2 index pages) |
| PDF files on disk | 27 (15 inscription PDFs + 12 texts PDFs) |
| Photographs on disk | 86 of 87 linked (1 × HTTP 404, see §6) |
| **Total files on disk** | **210** |
| **Total size** | **201,638,379 bytes (~193 MB)** |
| Manifest rows (`manifest_fragment.csv`) | 211 (210 files; one file listed twice — same Denkard PDF reachable from two hosts, identical SHA-256) |
| Failed download attempts (`failed_downloads_fragment.csv`) | 14 rows (11 recovered on retry, 3 genuinely failed) |

Success rate: **65/65 inscription pages (100%)**, **30/31 texts pages (97%)**,
**113/116 asset downloads (97%)** after one retry pass; the 3 remaining failures are genuine
(§6). One crawl run was interrupted by a runtime restart at 54/65 inscription pages; the crawler
is idempotent (skips files already on disk) and the run was resumed cleanly to 65/65.

## 2. Period classification (inscriptions — each page classified separately)

Period is taken from the page's own `Period:`/`Date:` field, its description, or (for the Kartir
pages) the named author in the page title. **29 pages were NOT labelled Sasanian**: 26 carry no
usable date on the page at all and are recorded `undated` rather than assumed Sasanian.

| Period | Pages |
|---|---|
| Sasanian (224–651 CE, or a named Sasanian king) | 27 |
| Early Islamic (post-651 CE to 9th c.) | 10 |
| Later Middle Persian (10th c. and later) | 2 |
| Undated — no dating evidence on the page | 26 |
| **Total** | **65** |

Category flags (a page may carry more than one):

| Category | Pages |
|---|---|
| Sasanian | 27 |
| Early Islamic | 11 (incl. the Processional Cross of Herat, late 6th–7th c., which spans the fall) |
| Later Middle Persian | 3 (Resget 1106 CE; Lajim, 11th c.; Qala Bahman, 781 **and** 921 CE) |
| Graffiti | 6 (Qal'ayi Istakhr; Golpayegan; Kal Jangal; Lāḵ-Mazār; Shatial; Hima) |
| Grave inscription | 9 (Eqlid; Kamfiruz; Qal'ayi Istakhr; Cheshmeh-Naz; Istanbul sarcophagus; Zarin Dasht epitaph; Mil-i Radkan; Lajim; Resget) |
| Objects and pottery inscriptions | 17 (all ostraca, vessels, shards, pitchers, pebbles, belts, crosses, copper plates) |

Notable dating points (all quoted in `classification_basis` per record):
- "204 of Yazdgerd year" (Kamfiruz, Qal'ayi Istakhr graffiti) = **835/836 CE** — Yazdgerd era
  counts from 632 CE — so these are **Early Islamic**, not Sasanian, despite being MP inscriptions.
- Eqlid, 638 CE, is late Sasanian (before 651) and is also a grave inscription (funerary rites,
  daxmag, cultic endowment).
- The Susa Limestone Pebble is left **undated**: the page itself records the dispute (Mecquenem's
  3500 BCE vs. an Aramaic-script inscription "most likely Parthian or Middle Persian").
- The Istanbul sarcophagus is left **undated**: the linked article's title asks "Sasanian or
  Post-Sasanian?" — the question is open on the page.

## 3. Text completeness (inscriptions)

Completeness is judged on the actual inscription text in the page HTML, measured as real
(non-digit/dash/punctuation) characters per layer. The site's template prints the
`Transliteration:` / `Transcription:` / `Translation:` headings even when the sections are
empty, so header presence was **not** counted as text. Five pages present their text without
those headers (bare numbered lists, or a "Middle Persian Inscription:" header) and were
classified by reading the bodies.

| Completeness | Pages | Meaning |
|---|---|---|
| full | 15 | transliteration/transcription **and** translation present and ending complete |
| partial | 13 | at least one layer present, but incomplete (empty transliteration, truncated translation, or translation only) |
| stub | 37 | no inscription text in HTML (metadata / description / bibliography only, sometimes with a PDF link) |
| **Total** | **65** | |

- Pages with any MP text in HTML: **28** (15 full + 13 partial).
- Pages with transliteration: 23; with transcription: 25; with translation: 25 (counts include the
  five bare-text pages).
- **No page carries Pahlavi-script (Unicode U+10B60–U+10B7F) text.** All Middle Persian text on
  the site is Latin transliteration / transcription. This is a hard limit of the source for any
  script-based work.
- Bibliography present on 56 of 65 pages; 9 pages have no bibliography (mostly the empty ones).
- Full-text pages (15): ANRm, Hajjiabad (ŠH), ŠNRb, ŠTBn-I/II, ŠPs-I/II, Abnun, Mehr-Narseh,
  Meshginshahr, Qal'ayi Istakhr graffiti, Eqlid, Kamfiruz, Tang-e Bulaghi, Processional Cross of
  Herat (translation in French), Quilon Copper Plates, Towers of Lajim.

### Correction to the Phase 1 note on ŠKZ

Phase 1 reported the ŠKZ page as carrying "full MP transliteration + English translation". That
is **not** what the page contains:
- the **Transliteration section is empty** (only "§1." followed by dashes);
- the **Transcription** is present (§§1–9+);
- the **Translation is truncated** — it stops at §9 ("...Thrace, see PDF") and the rest is
  deferred to the linked PDF.
- ŠKZ is therefore classified **partial**, not full. See §5 for what that PDF actually is.

## 4. Photographs

- 87 photographs linked inside the pages' entry content (full-size versions taken from `srcset`).
- 86 downloaded; 1 failed (Dura Europos Ostraca, a `Screenshot-2024-08-01-at-12.17.15` link with
  no file extension → HTTP 404).
- Largest photo sets: Wolfsheim belt buckle (6 recovered of 6 linked), Susa shard (5), Paikuli (3).
- The site's decorative divider image (`yellowhori.png`) was excluded.

## 5. PDF verification (every linked PDF checked with `pdftotext`/`pdfinfo`)

25 distinct PDFs were linked from inscription pages (17 URLs) and texts pages (13 URLs); 27 files
are on disk because the Denkard West PDF is reachable from two hosts (identical SHA-256).
Two JSTOR links were **not** downloaded (see §6). All 27 files on disk start with `%PDF-`.

### 5.1 NAQSH.pdf — Phase 1 mismatch CONFIRMED

- Linked from: Šāpūr I's inscription, Ka'ba-ye Zartošt (ŠKZ) page.
- File: `sapur-is-inscription-kaba-ye-zartost-skz.pdf`, 4 pages, 107,235 bytes, created 2012 from
  `naghsh.docx`.
- Content: titled **"The Inscription Of Shapur I At Naqsh-E Rustam In Fars"** — it is the English
  translation of the **Naqš-e Rostam** version of Šāpūr I's res gestae, **not** the Ka'ba-ye
  Zartošt (ŠKZ) text. The ŠKZ page's own translation stops at §9 with "see PDF", so a reader
  following that link gets the wrong inscription's text (the two versions are parallel but
  distinct monuments). **Phase 1 finding confirmed and now precisely characterised.**

### 5.2 Second mismatch: Kal Jangal

- Linked from: Kal Jangal page.
- File: `kal-jangal.pdf`, 23 pages — Pourshariati & Alimoradi, "Mehr Worship in **Lākh Mazār**".
- Full-text search finds **0 mentions of "Kal Jangal"**. The article is about Lāḵ-Mazār, a
  different inscription page on the same site. **Confirmed mismatch.**

### 5.3 Mixed bag: Šahrestānīhā ī Ērānšahr page

- `Shahrestan.pdf` (Daryaee edition, 106 pp.) **matches** — the actual Šahrestānīhā text.
- The other four linked PDFs are related but different texts: `Backgammon-2.pdf` (chess/backgammon
  article), the two `FireAlterofHappyFrayosh` PDFs (transliteration excerpts), and the
  Kārnāmag ī Ardašīr PDF (a different text entirely).

### 5.4 PDFs that match their parent page

Paikuli (Humbach & Skjærvø, Part 3.1 restored text + translation, 55 pp. — **the inscription text
itself lives in this PDF, not in the page HTML**); Abnun (Gignoux, 14 pp.); Eqlid (JIS article,
20 pp.); Tang-e Bulaghi (30 pp.); Istanbul sarcophagus (de Blois, 23 pp.); Kaṇheri (Nasrollahzadeh,
33 pp.); Resget (Godard, 16 pp.); Darband (Gadzhiev & Kasumova 2006, Russian, 68 pp., poor OCR
text layer); Chal Tarkhan (Persian journal article, 9 pp., garbled legacy-font text layer);
Phanom Surin (DABIR 6 article + Current Science shipwreck article); Denkard (West V & VII,
334 pp.; Shaked Book 6, 220 pp.; de Menasce Book III, 228 pp.; West Pahlavi Texts IV, 572 pp.);
Mēnōg ī Xrad (Anklesaria, 214 pp. + Persian edition, 187 pp.); Madayan ī Hazār Dādestān
(Perikhanian, 442 pp.).

### 5.5 Scanned-image PDFs (no embedded text layer)

Bandiyan (8 pp.), Cheshmeh-Naz (8 pp.), Shaked Denkard Book 6, West Denkard V & VII, de Menasce
Denkard III, both Mēnōg ī Xrad PDFs — `pdftotext` returns nothing on sampled pages. These need
OCR (or manual transcription) before any text use; they are **not** machine-readable as shipped.

## 6. Failures

| # | Target | Cause |
|---|---|---|
| 1 | Zand ī Wahman Yasn texts page | **HTTP 404** — the index link is stale; the page does not exist |
| 2 | Dura Europos Ostraca photograph (`Screenshot-2024-08-01-at-12.17.15`, no extension) | **HTTP 404** |
| 3 | Meshginshahr JSTOR PDF `24048886` | JSTOR returned a 3,038-byte HTML block page, not a PDF (bot protection) |
| 4 | Meshginshahr JSTOR PDF `613329` | Same as above |
| — | 11 further asset downloads | Failed on first attempt only because of a bug in my own downloader (non-ASCII URLs: Cyrillic, `©`, combining diacritics, Persian filenames were not percent-encoded). **All 11 recovered on a retry pass** with proper URL quoting; the original failed attempts remain logged in `failed_downloads_fragment.csv` for the record. |

## 7. Middle Persian Texts section — findings

- 31 entries listed on https://sites.uci.edu/sasanika/texts/; 30 pages fetched, 1 failed (ZWY, 404).
- **28 of 30 fetched pages are stubs in HTML**: 13 pages have a completely empty body (0 chars),
  9 have only the template labels (42–56 chars), and 6 more (Dādestan ī Dēnīg, Denkard,
  Mādayān ī Hazār Dādestān, Mēnōg ī Xrad, Šahrestānīhā ī Ērānšahr, Māh ī Frawardīn rōz ī Hordād)
  have only a description / bibliography / link list. (The 29th stub in the results file is the
  404'd Zand ī Wahman Yasn page.)
- **1 full-text page: Sūr ī Saxwan** — a complete transcription (7,103 real chars) in HTML, no
  translation.
- **1 partial page**: Abar Madan ī Shah Wahram (English translation, 1,272 chars, no MP text).
- The real content of this section is in its **12 linked PDFs** (Denkard 4 editions, Mēnōg ī Xrad 2,
  Madayan 1, Šahrestānīhā 5) — all downloaded; see §5.4/§5.5. The six spec-relevant literary texts
  (Ayādgār ī Zarērān, Draxt ī Asūrīg, Šahrestānīhā, Xusrav ī Kavādān ud Rēdag-ē, Andarz ī
  Ādurpād, Wizārišn ī Čatrang) have **empty pages here** — their texts must come from TITUS/MPCD,
  not Sasanika. Šahrestānīhā is the exception only via its PDFs.
- No photographs are linked from any Texts page.

## 8. Licensing

No licence is stated anywhere on the site. Footer: © 2026 UC Regents. Working licence note
recorded on every record and manifest row: **"© UC Regents, all rights reserved (free to read
only)"**. The linked PDFs are mostly previously published journal articles / book scans whose
rights sit with their publishers/authors — they are stored in the project directory for research
use only and must not be redistributed. Reuse terms should be clarified with the project
(contact via the site) before any republication.

## 9. Remaining obstacles / notes for the coordinator

1. **37 of 65 inscription pages have no text in HTML at all.** The epigraphic backbone of the
   corpus will therefore come from (a) the 28 pages with text, (b) the linked PDFs (notably
   Paikuli, whose text is PDF-only), and (c) external editions (CII, Back, Gignoux, MacKenzie).
   A "Sasanika text layer" built from HTML alone would cover only ~43% of the pages.
2. **Two confirmed wrong-PDF links** (NAQSH.pdf, Kal Jangal PDF) — any downstream use must apply
   the per-PDF notes in `inscriptions_inventory.jsonl` (`pdf_note`), not trust link placement.
3. **JSTOR links are unharvestable** from this environment (bot-protection HTML instead of PDF);
   the Meshginshahr text needs a browser session or a library copy.
4. **Seven PDFs are image-only scans** with no text layer; OCR is a separate work item.
5. **The ZWY texts page is a dead link (404)** — worth reporting to the project along with the
   two wrong-PDF links.
6. **Empty pages are the norm, not the exception, in the Texts section** (28/30 stubs). Do not
   plan any TITUS-overlap work on the assumption that Sasanika hosts these texts.
7. One file in the manifest appears twice (same SHA-256, two source hosts for the Denkard West
   PDF) — harmless duplication, kept deliberately as provenance.

## 10. Outputs

All under `~/workspace/Sasanian_Middle_Persian_Corpus/04_Sasanika_Inscriptions/`:

- `original/` — 210 files, unmodified (97 HTML, 27 PDFs, 86 photographs).
- `inscriptions_inventory.jsonl` — 65 records, one per inscription page.
- `extraction_results_sasanika.jsonl` — 96 records (65 inscriptions + 31 texts entries).
- `manifest_fragment.csv` — 211 rows (path, sha256, size_bytes, source_url, retrieved_at, license);
  every row's SHA-256 and size were re-verified against disk after the build.
- `failed_downloads_fragment.csv` — 14 rows (inscription_id, url, http_status, error, attempted_at).
- `crawl_sasanika.py`, `crawl_texts.py`, `download_assets.py`, `build_outputs.py` — the
  reproducible harvest/analysis scripts.
- This report: `extraction_report_sasanika.md`.
