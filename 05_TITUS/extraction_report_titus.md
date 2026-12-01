# TITUS Extraction Report — Phase 2 (Data Acquisition + Technical Validation)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Source:** TITUS — Thesaurus Indogermanischer Text- und Sprachmaterialien, Goethe-Universität Frankfurt
**Index URL:** https://titus.uni-frankfurt.de/texte/texte2.htm (live; `Last-Modified: 23 Nov 2026` per Phase 1)
**Retrieval dates:** 2026-12-01/02 (all `retrieved_at` values in UTC in `manifest_fragment.csv`)
**Collection dir:** `05_TITUS/` (`original/` holds the downloaded files; `_work/` holds fetch logs, parsers and intermediate mappings)

## 1. Summary (verified, on-disk)

| Measure | Value |
|---|---|
| MP texts listed on the TITUS index | 28 HTML text links (matches Phase 1 count of 28) |
| Texts downloaded in full | **28 / 28 (100%)** |
| Content chunks downloaded | **2,187** (sequential `NNN.htm` files, all verified) |
| Total files on disk (chunks + navigation + word-index forms) | **2,355** |
| Total size (all files) | **54,388,649 bytes (~51.9 MiB)** |
| Content-chunk bytes alone | 54,044,265 bytes |
| Files verified by recomputed SHA-256 | 2,355 / 2,355, 0 mismatches |
| Terminal failures / blocked texts | **0** (no MP text was members-only or blocked) |
| Transient failures (all recovered on retry) | 10 timeout attempts (see §7) |
| Texts unavailable on TITUS (no link) | 7 (2 under preparation + 5 Desiderata, §6) |
| Sentences (`Sentence:`-marked texts only) | 5,063 |
| Words (stripped body text, incl. structural labels — approximate) | 976,816 |
| Manuscript lines (Manichaean texts, `Line of Ms.:`) | 20,910 |
| All six spec targets present | Yes — verified against chunk headers (§4) |

**Success rate:** 28/28 listed texts fully downloaded (100% of available texts). No text was claimed without a file on disk with a checksum.

## 2. What TITUS actually is (structure found)

- Each text has a **frameset page** (`<slug>.htm`, e.g. `arda.htm`) loading chunk 001 in the main frame, the retrieval-engine doc in a lower frame, and a right-hand index frame (`<prefix>xx.htm`, itself a frameset of the `x.htm` + `x1.htm` lookup forms).
- Content lives in **numbered chunk files** `<prefix>NNN.htm` (001, 002, …), one per chapter / text / part / fragment, depending on the text. There are **no per-text URLs on the index** — the index only links the frameset pages.
- Two lookup forms per text: `x.htm` (level-1 selector) and `x1.htm` (JS form that computes `prefix + zero-padded position + .htm`). The lookup forms are **not a reliable chunk census**: their option lists cover only the *first* book of multi-book texts (see §3).
- Every chunk is a complete HTML document (UTF-8, `text/html; charset=utf-8`), with a header block giving the title, the underlying print edition, the data-entry credits, and the TITUS version history with dates. Words are individual links into the TITUS search engine (`javascript:ci(...)`); each chunk ends with the TITUS copyright footer. No Pahlavi *script* in the Zoroastrian texts (Latin transcription/transliteration); the Manichaean texts additionally carry Manichaean-script Unicode.
- The **word index** (`<prefix>lx.htm`) is a *search form* (GET to `/database/titusinx/titusinx.asp`, with language selectors such as Pahlavi-trl., Pahlavi-trs., Youngavestan, Pazend) — the concordance itself is served dynamically by the retrieval engine and cannot be harvested as a static file. The `<prefix>lex.htm` files are small framesets pointing at the `lx.htm` forms; both were preserved.
- The **text retrieval engine documentation** (`texte/textex.htm`) was read: texts are subdivided into levels (chapter/paragraph/verse/page/line/sentence, per the print edition); every word double-click searches the text, and the Query Result Table searches all TITUS texts. No bulk-download or plain-text endpoint exists for the MP texts — plain-text retrieval is a TITUS-members-only service (`titus.fkidg1.uni-frankfurt.de`), and no MP text offered a `.txt`/`.xml`/TEI/PDF link. **Format is HTML transcription/transliteration only.**
- **Translation layer: unverified / effectively absent.** No chunk fetched contains a translation view; chunks show transcription (and, where applicable, transliteration) only. The jamas header credits Said Orian's *printed* translation (Tehran 1992) as the basis of the edition — that translation is not served as a TITUS layer. A live-browser check of the word-index/translation view remains open but is not expected to change this: the static corpus is transcription-only.

## 3. Chunk-mapping method (how the ranges were established)

1. Fetched the index (`texte2.htm`, 328,096 bytes) and extracted all 28 MP links under `etcs/iran/miran/mpers/` and `etcs/iran/miran/manich/` (robots.txt allows `/texte/etcs/`; it disallows only `/texte/etcc/`, `/texte/etcx/` and others — verified).
2. Fetched each text's frameset, index form, `x1` lookup form and right frame (all 28 × 4, all HTTP 200) and parsed: chunk prefix, frame date, and the lookup form's driver select (which select's position drives the chunk number, and its option list).
3. **Probed sequentially** from `<prefix>001.htm` upward, downloading each 200 and stopping only after **two consecutive 404s**. This — not the lookup-form option count — is the completeness criterion, because the forms undercount multi-book texts. Evidence:
   - `mirma`: form lists 5 edition items → **430 parts** found.
   - `dadden`: form lists 41 units (Book 1–40) → **93 parts** found; headers confirm Book 41–92 (ch. 41 in part 42 … ch. 92 in part 93).
   - `yvrpt`: form lists 72 (Yasna) → **96 parts**; headers confirm Yasna ch. 0–71 (parts 1–72) + Visperad ch. 1–24 (parts 73–96).
   - `yavpt`: form lists 4 (Yasna) → **11 parts** (Yasna + Niyayish + Hadokht Nask + Vaetha Nask).
   - `snstrl`/`snstrs`: form lists 10 (Book MT) → **23 chapters** each (MT ch. 1–10 + ST ch. 11–23).
   - `mpt`: form lists 5 (MYF ch. I–V) → **7 parts** (MYF + Farrox Nāmag + Abar Čīm ī drōn).
   - All other texts matched their form counts exactly (e.g. `dk6` 613, `arda` 101, `manre` 134).
4. Mapped chunks to sub-texts from **chunk headers + first lines** (parser in `_work/parse_headers.py`): every chunk's title, `Text:`/`Chapter:`/`Part No.:`/`Item of Ed.:` labels, `Text in Reader:` code, sentence/line/word counts and first words were extracted to `_work/headers_<slug>.json` and summarised in `chunk_map.json`. The jamas mapping was verified position-by-position: all 37 option values match the `Text:` label in the corresponding chunk header.
5. Per-text citation strings (editor + last-change date) were taken from each text's chunk-001 header (`TITUS version by Jost Gippert, Frankfurt a/M, <dates…>`; last date = last change) and are recorded in `titus_inventory.jsonl` (`edition`, `last_change`, `frame_date`).

## 4. Per-text table

`chunks` = content chunks downloaded. `last change` = last date in the chunk-001 TITUS-version list. Editors are from the index page (full edition string in the inventory).

| # | Text (slug) | Chunks | Size (chunks) | Sentences | Words* | Last change | Language |
|---|---|---|---|---|---|---|---|
| 1 | Corpus of Manichaean Texts, arr. by eds. (`mirma`) | 430 | 10,925,432 | 0† | 232,448 | 17.1.2021 | Mixed MP / Parthian / Sogdian (per part) |
| 2 | Manichaean Reader, arr. by texts (`manre`) | 134 | 4,746,394 | 0† | 85,864 | 7.11.2009 | Mixed MP / Parthian (per text) |
| 3 | Sermon of the Soul (`serms`) | 23 | 1,113,547 | 0† | 23,775 | 6.9.2002 | **Parthian + Sogdian — no MP** |
| 4 | Ardā-virāf-nāmag (`arda`) | 101 | 1,112,987 | 521 | 21,144 | 9.12.2008 | Middle Persian |
| 5 | Andarz-i Ōshnar-i Dānāg (`andoshn`) | 16 | 274,603 | 56 | 5,099 | 6.8.2010 | Middle Persian |
| 6 | Bundahišn, Indian recension (`bundahis`) | 29 | 1,529,522 | 789 | 24,861 | 30.1.2006 | Middle Persian |
| 7 | Dādistān-i Dēnīg (`dadden`) | 93 | 2,531,512 | 0† | 40,625 | 22.1.2023 | Middle Persian |
| 8 | Dēnkard Book 4 (`dk4`) | 111 | 569,586 | 0† | 10,756 | 2.1.2021 | Middle Persian |
| 9 | Dēnkard Book 5 (`dk5`) | 24 | 647,393 | 0† | 10,477 | 9.1.2021 | Middle Persian |
| 10 | Dēnkard Book 6 (`dk6`) | 613 | 3,195,767 | 0† | 60,292 | 2.1.2021 | Middle Persian |
| 11 | Dēnkard Book 7 (`dk7`) | 12 | 1,310,794 | 0† | 22,368 | 2.1.2021 | Middle Persian |
| 12 | Kārnāmag-i Ardašīr-i Pābagān (`kap`) | 19 | 501,527 | 294 | 8,723 | 31.10.2010 | Middle Persian |
| 13 | Mēnōg-i xrad (`mx`) | 63 | 1,177,634 | 1,271 | 20,235 | 9.1.2021 | Middle Persian |
| 14 | Mādigān-i hazār Dādastān (`mhd`) | 42 | 2,707,607 | 0† | 48,901 | 4.2.2010 | Middle Persian (transliteration) |
| 15 | Middle Persian Psalter (`psalter`) | 27 | 308,844 | 0† | 5,229 | 31.12.2020 | MP (translation of the Psalms) |
| 16 | Pahlavī Rivāyat (`pahlriv`) | 65 | 2,031,111 | 0† | 32,961 | 2.1.2021 | Middle Persian |
| 17 | Pahlavi Yasna + Visperad (`yvrpt`) | 96 | 4,371,088 | 0† | 64,920 | 3.1.2021 | MP translation of Avestan |
| 18 | Pahlavi Old Avestan Texts (`oavpt`) | 23 | 1,360,150 | 0† | 20,446 | 3.1.2021 | MP translation of Avestan |
| 19 | Pahlavi Young Avestan Texts (`yavpt`) | 11 | 772,527 | 0† | 12,159 | 3.1.2021 | MP translation of Avestan |
| 20 | Pahlavi Pursišnīhā (`purs`) | 59 | 565,895 | 0† | 10,372 | 4.1.2021 | MP translation of Avestan |
| 21 | Pahlavi Vidēvdād ch. 1–3, 10–15 (`vdp`) | 9 | 4,324,636 | 0† | 80,195 | 9.1.2021 | MP translation of Avestan (+ embedded Avestan) |
| 22 | Pahlavi Vidēvdād ch. 19 (`vd19`) | 50 | 1,198,158 | 0† | 19,871 | 24.3.2021 | MP translation of Avestan |
| 23 | Šāyast-nē-šāyast, transliteration (`snstrl`) | 23 | 1,371,129 | 0† | 23,643 | 9.12.2008 | Middle Persian |
| 24 | Šāyast-nē-šāyast, transcription (`snstrs`) | 23 | 1,406,239 | 0† | 23,117 | 9.12.2008 | Middle Persian |
| 25 | Vizīdagīhā-i Zadspram (`zadspram`) | 36 | 1,226,520 | 525 | 22,451 | 4.2.2010 | Middle Persian |
| 26 | Zand-ī vohuman yasn (`zwy`) | 11 | 394,338 | 207 | 7,134 | 24.11.2002 | Middle Persian |
| 27 | Corpus of minor MP texts, Jamasp-Asana (`jamas`) | 37 | 1,988,951 | 1,400 | 32,659 | 18.8.2008 | Middle Persian |
| 28 | Other minor MP texts (`mpt`) | 7 | 380,374 | 0† | 6,091 | 23.4.2022 | Middle Persian |
| | **Total** | **2,187** | **54,044,265** | **5,063** | **976,816** | | |

\* Words = whitespace-split tokens of the tag-stripped chunk body, including structural labels (`Chapter:`, `Paragraph:` …) — an approximate size metric, not a tokenised word count.
† Sentence count 0 means the edition numbers paragraphs/lines instead of sentences (`Sentence:` markers are used only in arda, andoshn, bundahis, kap, mx, zadspram, zwy, jamas).

**Spec targets — all present and header-verified:**
- Ayādgār ī Zarērān — `jamas001.htm` (Text: Ay.Zar., 119 sentences; re-verified byte-identical to the Phase 1 probe, 243,892 bytes, SHA-256 `04e29256…`)
- Draxt ī Asūrīg — `jamas025.htm` (Text: Dr.Asur., 118 sentences)
- Šahrestānīhā ī Ērān — `jamas002.htm` (Text: Sahr.Er., 61 sentences)
- Xusrav ī Kavādān ud Rēdag-ē — `jamas004.htm` (Text: Husr.Kaw.Red., 125 sentences)
- Andarz ī Ādurpād ī Māraspandān — `jamas012.htm` (Text: Hand.Adurb.Marasp., 154 sentences)
- Wizārišn ī Čatrang — `jamas026.htm` (Text: Wiz.Catr., 38 sentences)

**jamas (37 minor texts) chunk map** (chunk → text, from headers; full table in `chunk_map.json`):
001 Ay.Zar. · 002 Sahr.Er. · 003 Abd.Sah.Sist. · 004 Husr.Kaw.Red. · 005–008 Hand.Pes.A–D · 009 Cid.Hand.Por. · 010 Hand.Dan.Mazd. · 011 Hand.Husr.Kaw. · 012 Hand.Adurb.Marasp. · 013 Frgm. · 014 Hand.Wehz.Farr.Per. · 015–016 Pass.A–B · 017 Saxw.Ad.Farr. · 018 Waz.Baxt-Afr. · 019 Nih.Get. · 020–021 Col.A–B · 022 Ner.Zahr · 023 Ay.Wuz.Mihr · 024 Fraw.Hord. · 025 Dr.Asur. · 026 Wiz.Catr. · 027 Hand.Dastw. · 028 Mad.Sih-roz.Fragm. · 029 Panj-Xem · 030 Nam.nibes. · 031 Paym.Kad.Xwad. · 032 Waz.Adurb.Marasp. · 033 Dar.Hunsand. · 034 Stayen.Afr. · 035 Wahr.Warz. · 036 Xem-Xr.Farr.Mard · 037 Frazam.Nib.

**mpt (7 parts) chunk map:** 001–005 Mādayān ī Yōšt i Friyān (ch. I–V) · 006 Farrox Nāmag (Farr.Nam.) · 007 Abar Čīm ī drōn (CiD).

## 5. Language-separation decisions

- **Sermon of the Soul (`serms`) — NOT Middle Persian, excluded from the MP corpus proper.** Proven from chunk 001's header: *"The Manichaean 'Sermon of The Soul' (Parthian and Sogdian) as edited by Werner Sundermann, Der Sermon von der Seele. Edition der parthischen und soghdischen Version…"* (Berlin 1988); chunk 002 is headed *"Parthischer Text"*. The file is cross-listed under the Parthian, Middle Persian and Sogdian sections of the index — the MP listing is a cross-reference, not a language claim. All 23 chunks were still downloaded and are recorded with language `Parthian and Sogdian (NO Middle Persian)` so the decision is auditable.
- **Manichaean corpora (`mirma`, `manre`) — mixed language, kept separate per chunk.** `mirma` header (chunk 001): *"Middle Iranian Manichæan Texts (Middle Persian, Parthian and Sogdian)"*; `manre` header: *"Middle Persian and Parthian Manichæan Texts — on the basis of Mary Boyce, A Reader in Manichaean Middle Persian and Parthian (Leiden 1975)"*. Per-chunk language hints from headers were extracted for all 564 chunks (`chunk_map.json`, `lang_hints`): only 52/430 mirma chunks and 4/134 manre chunks state a language in the header. Examples: mirma003 (Mir.Man. II) MP only; mirma005 (Mir.Man. III) Parthian + MP; mirma031 (Giants, Text C) Sogdian; mirma042 (Giants, Text N) Parthian; manre103 (Parthian Hymn-Cycles) Parthian; manre128 (Prayers and Invocations) MP. Grouping by (Edition, Item of Ed.) resolves only 62/430 mirma chunks. **Per-chunk MP/Parthian/Sogdian separation for the remaining parts requires the editions' own language assignments (or linguistic identification) and is recorded as open work, not guessed.**
- **Pahlavi versions of Avestan texts (`yvrpt`, `oavpt`, `yavpt`, `purs`, `vdp`, `vd19`) — Middle Persian translations (Zand), flagged as translations, never merged with MP originals.** The Avestan original is *not* a separate text here; the MP Zand quotes its Avestan lemma in-line. Embedded-Avestan probe (counting `ą`, which occurs in Avestan transliteration but not in MP): `vdp` heavy (1,007× `ą`, 2,101× `ə` in 9 chunks — interlinear Avestan throughout); `purs` some (36× `ą`); `yvrpt` trace (13×); `oavpt` trace (5×); `yavpt` none (0×); `vd19` none (0×). `vdp` must be treated as mixed-content at the line level if the corpus is ever split by language.
- **Middle Persian Psalter (`psalter`) — MP translation** of the Psalms (not an MP original composition); flagged as translation.
- **Two versions of one text kept separate, never merged:** `snstrl` (transliteration) vs `snstrs` (transcription) of Šāyast-nē-šāyast — 23 chunks each, stored under separate slugs. (Their word-index forms are byte-identical in size and were preserved separately.)
- **All other texts — Middle Persian originals** (Zoroastrian literary/religious/didactic works, incl. Denkard 4–7, Bundahišn, Mēnōg-i xrad, Ardā-virāf-nāmag, Kārnāmag, Dādistān-i Dēnīg, Mādigān-i hazār Dādastān, Pahlavī Rivāyat, Zadspram, Zand-ī vohuman yasn, and the 37 + 7 minor texts). `mhd` is marked `(trl.)` = transliteration in its frameset title.

## 6. Not available on TITUS (recorded as blocked, no download attempted beyond the index)

| Item | Reason (from the index page) |
|---|---|
| Middle Persian Inscriptions (E. Morano) | *under preparation* — no link |
| Šikand-gumānīg-vičār (D. Durkin-Meisterernst) | *under preparation* — no link |
| Pahlavī-Khorde-Avesta | Desiderata — not available |
| Pahlavī-Nirangistān | Desiderata — not available |
| Dēnkard (books 3 and 8 sqq.) | Desiderata — not available |
| Jāmāsp nāmag | Desiderata — not available |
| Pandnāmag-i Zardušt | Desiderata — not available |

No MP text was members-only: all 28 listed texts were publicly reachable over plain HTTP. (Members-only restrictions on TITUS apply to other corpora and to plain-text retrieval; the MP HTML is public.)

## 7. Method, politeness, incidents

- Polite User-Agent identifying the scholarly corpus project; sequential requests; 0.5 s delay, raised to 1.2 s after rate-limit symptoms (below); `robots.txt` respected (only `/texte/etcc/`, `/texte/etcx/` etc. are disallowed; `/texte/etcs/` is allowed). No bypass attempts, no login, no members-only URLs touched.
- **Incident 1 — false early termination (dk6).** The first downloader version counted *any* non-200 response as a terminal miss; two consecutive timeouts ended `dk6` after 37 chunks. The run was stopped, the script fixed (only HTTP 404 terminates a text; other errors retry 3× with backoff, pause, and never terminate), and resumed — `dk6` completed at exactly 613 chunks. Lesson recorded in `_work/download_all.py`.
- **Incident 2 — transient timeout bursts.** Two bursts of `URLError: timed out` (dk6/dk7 boundary and `vdp` chunks 004–008), 10 failed attempts in total, all recorded in `failed_downloads_fragment.csv`. During both bursts, direct `curl` checks of the same URLs returned HTTP 200 in ~2 s, i.e. the server was up; the pattern matches egress/proxy rate-limiting of a long sustained crawl rather than a server outage. Mitigation: 4-minute pause + delay raised 0.5 s → 1.2 s + abort-after-15-consecutive-failures guard (never triggered after the change). **Every timed-out file was recovered on a later retry and is verified on disk by SHA-256.**
- **Incident 3 — `/tmp` wipe.** Scratch files first kept in `/tmp/titus` were lost to a VM `/tmp` cleanup mid-task; all work was moved under `05_TITUS/_work/` and the navigation fetch was repeated (identical results: all 28 × 4 navigation pages HTTP 200).
- **Encoding verified:** 2,353/2,355 files decode as clean UTF-8; all 2,355 end with `</HTML>` and contain the TITUS marker; scholarly diacritics (ā ē ō š ž etc.) preserved byte-for-byte — files were saved unmodified from the HTTP response body.
- **Encoding verified:** 2,353/2,355 files decode as clean UTF-8; **2 files contain 2 invalid bytes each in the source data itself** — `snstrl_snstr002.htm` (2× lone `0xCC`) and `zwy_zwy005.htm` (2× lone `0xCA`), each a truncated combining diacritic. A re-fetch of both URLs returned byte-identical content (same SHA-256), proving the glitch is in the TITUS source files, not in the download. Both files were preserved unmodified, as required; downstream parsers should decode with `errors='replace'` and will lose at most 2 diacritics per file.
- **Pilot-first:** 3 pilot texts (arda, mx, kap) plus jamas001/026 were fetched and header-parsed *before* the bulk run; parsing (title, edition, version dates, sentence counts — jamas001: 119 sentences, matching Phase 1) verified, then scaled.

## 8. Licensing

Per the TITUS terms reproduced on every index/frameset page and in `texte/textex.htm`: texts downloadable via HTTP may be used **freely for scholarly purposes provided they are cited as sources with the editor(s) and the date of last change**; they **must not be used commercially**; **no republication without permission**; some texts are restricted to TITUS members. **There is no open licence.** All TITUS material in this collection is therefore kept in a **separately licensed collection** (`05_TITUS/`), must not be mixed with CC-licensed material (e.g. OpenAMPD), and every file's `license` field in `manifest_fragment.csv` carries the TITUS terms string. Citation strings (editor + last-change date) are recorded per text in `titus_inventory.jsonl`.

## 9. Remaining obstacles / open work

1. **Per-chunk language separation inside `mirma` (430 parts) and `manre` (134 texts)** is incomplete: only 52/430 and 4/134 chunks state a language in their headers. Resolving the rest needs Boyce's Reader language labels (manre) and the Mir.Man./HR/WL etc. edition language assignments (mirma), or linguistic identification — not header parsing.
2. **No plain text / TEI / API.** The corpus is HTML transcription only; the word-index/concordance and the search engine are dynamic (ASP backend) and were not harvested. Any token-level corpus build must parse the HTML chunks (word links + sentence/paragraph/line anchors are present and regular).
3. **Translation layer absent.** No English (or other) translation is served with these texts on TITUS; parallel-text work must come from elsewhere (e.g. avesta.org for the Zoroastrian texts).
4. **Unverified in a live browser:** the word-index search and the double-click KWIC flow (Phase 1 open item) — not needed for the static harvest, but relevant if the project later wants concordance data.
5. **Manuscript images** (e.g. the Psalter's images, the Turfan images linked from mirma) were not downloaded — out of scope for this text harvest; the mirma headers link DTA images per fragment.
6. **Rate-limit sensitivity:** sustained crawling trips timeouts; any future re-crawl should keep the ≥1.2 s delay and the abort-after-15-failures guard.

## 10. Deliverables in `05_TITUS/`

| File | Contents |
|---|---|
| `original/` | 2,355 unmodified HTML files, named `<text-slug>_<original-filename>.htm` (2,187 content chunks + 28 framesets + 28 index forms + 28 lookup forms + 28 right frames + 28 `lex.htm` framesets + 28 `lx.htm` word-index search forms) |
| `titus_inventory.jsonl` | 35 records: 28 downloaded texts (title, URL, chunk range, editor, edition, last change, frame date, language + flag, version notes, status, licence, chunk/byte/sentence/word counts) + 7 unavailable items |
| `manifest_fragment.csv` | 2,355 rows: path, SHA-256, size, source URL, retrieved_at (UTC ISO), licence |
| `failed_downloads_fragment.csv` | 10 rows: the transient timeout attempts (all recovered and verified; no terminal failures) |
| `extraction_results_titus.jsonl` | 35 per-text extraction outcomes (text_id, source, URL, format, status, size, SHA-256 of chunk 001, counts, notes) |
| `chunk_map.json` | Per-chunk mapping for all 28 texts (file, title, header labels, Reader code, language hints, sentence/word counts) |
| `extraction_report_titus.md` | This report |
| `_work/` | Fetch/download/build scripts, logs, raw index + navigation pages, per-chunk header parses (`headers_<slug>.json`), mapping tables — reproducibility material, not part of the corpus proper |
