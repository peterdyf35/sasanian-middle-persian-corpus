# Extraction Report — OpenAMPD (Phase 2, Priority 1)

**Project:** Sasanian Middle Persian — Comprehensive Digital Corpus
**Source:** OpenAMPD — Open Archive of Middle Persian Documents, https://mp.melc.berkeley.edu/exist/apps/OpenAMPD/landing.html
**Work date:** 2026-12-01 (UTC; bulk run 21:2x–21:41:53Z) / 2026-12-02 +0330
**Worker:** Phase 2 Priority 1 (OpenAMPD only)
**License:** CC BY-NC-SA 4.0 (site-level link on landing page to creativecommons.org/licenses/by-nc-sa/4.0; per-document `dc:license` is `null` in DTS metadata — no per-doc license statement inside the TEI headers)
**Outputs dir:** `~/workspace/Sasanian_Middle_Persian_Corpus/03_OpenAMPD/`

## Executive summary

| Measure | Result |
|---|---|
| Documents available (site-stated, verified twice) | **152** |
| Document IDs enumerated | **152 / 152** (browse API + DTS API, cross-checked identical) |
| Raw TEI XML export tested | **152 / 152** via the working endpoint |
| Files downloaded (XML + HTML + meta per doc) | **456 / 456, HTTP 200, 0 failures** |
| Whole-app `.xar` downloaded | 1 (7,734,583 bytes; app code + registers, **no TEI documents inside**) |
| Total files in `original/` | **457** |
| Total size, documents only (XML+HTML+meta) | **1,974,607 bytes** (XML 1,191,294; HTML 758,548; meta 24,765) |
| Total size, `original/` incl. `.xar` | ~11 MB |
| XML files well-formed (parsed) | **152 / 152** |
| `xml:id` matches filename | **152 / 152** |
| Manifest checksum re-verification | **456 / 456 match, 0 mismatches** |
| ePUB / PDF / TeX export (5 docs × 3 formats) | **0 / 15 — all HTTP 500, server-side** |
| IIIF manifest (`/api/iiif/`) | **500 on every form tested** |
| Facsimile image via any tested URL | **Not retrieved** (see §7) |
| Rate limiting encountered (429/503) | **None** in ~550 requests |

**Politeness:** identifiable User-Agent (`SasanianCorpus-ResearchBot/1.0 (research; CC BY-NC-SA 4.0 corpus project)`), 0.7–1 s delay between requests, one retry on 5xx only. `robots.txt` does not exist (GET `/robots.txt` → 404 Jetty error page); nothing in the site's terms observed that forbids reading; no login was used, everything fetched was unauthenticated public content.

## Single most important finding

**PROVEN — raw TEI XML for all 152 documents IS retrievable, unauthenticated, in bulk.** The Phase 1 verdict ("raw TEI XML export 404s") is overturned: the failure was an addressing mistake, not a block. The endpoint `GET /api/document/{id}` treats `{id}` as a **relative file path under the data root**, not as the document ID — so `MP0003` 404s, but `data/docs/MP0003_Berk003.xml` returns 200 `application/xml`. The real filenames (e.g. `MP0003_Berk003.xml`, `MP0415_Berlin15.xml`) are exposed by the DTS collection endpoint, which Phase 1 had written off as an "empty stub" — the *document* endpoint was empty for a bare ID, but the *collection* endpoint is fully functional and lists all 152 members with filenames. Full corpus harvested: 152/152 XML + 152/152 HTML + 152/152 meta.

**UNPROVEN — facsimile images.** 129/152 TEI files carry `@facs` image references, but no tested URL serves the image: the IIIF manifest endpoint 500s, the e-editiones Cantaloupe image server 404s, and the Berkeley digicoll URL (the expansion the TEI header itself documents) returns an empty HTTP 202. Images remain the one unharvested layer.

## 1. Enumeration

Two independent enumerations, cross-checked identical (152 unique IDs, no dupes, no gaps):

- **Browse API:** `GET /exist/apps/OpenAMPD/api/collection?start={1,11,21,…,151}` — 10 docs/page, `data-pagination-total="152"` on every page. Page 16 (`start=151`) returns 2 docs (MP6000, MP6003). Saved: `work/enum_browse/page_start_*.html`.
- **DTS collection API:** `GET /exist/apps/OpenAMPD/api/dts/collection?id=documents&page={1..16}` — 10 members/page, `totalItems: 152`. Each member gives `@id` (`documents/<real-filename>`), `title`, and `dts:passage` (the full DTS document URL). Saved: `work/enum_dts/dts_page_*.json`; filename map: `work/id_to_file.tsv` (also `work/dts_files.txt`, `work/browse_ids.txt`, `work/dts_ids.txt`).

Filename pattern: `<DOCID>_<Shelfmark>.xml` — Berk. (`MP0003_Berk003.xml`), Berlin (`MP0401_Berlin1.xml`), LA (`MP0450_LA1.xml`), Tehran (`MP0500_TehranA.xml`), Tab. (`MP1019_Tab16.xml`), P. papyri (`MP2012_P13.xml`, `MP2300_P55.xml`, `MP2500_PWeillPehl.xml`), P.Pehl. (`MP3024_PPehl14.xml`), O. ostraca (`MP5250_O193.xml`), Qal‘eh Iraj (`MP5650_QalehIrajO1.xml`), P. Dura (`MP6000_PDura154.xml`), Khalili (`MP6003_Khalili129.xml`).

**OpenAPI spec** (probed first): `GET modules/lib/api.json` → 200 (79,457 bytes, 60+ operations) and `GET modules/custom-api.json` → 200 (5,082 bytes: `/api/works`, `/api/work/{id}`, `/api/panel-list/{id}`, `/biblio`). Swagger UI at `api.html`. The spec is what pointed at `/api/document/{id}`, `/api/collection`, `/api/dts/*`, `/api/iiif/{path}`.

## 2. The raw-XML breakthrough (why Phase 1 got 404)

The app's own code (read from the downloaded `.xar`, `modules/config.xqm` + `modules/lib/api/document.xql`) explains it:

- Documents are **addressed by `xml:id`** for display: `config:get-document($id)` = `collection(/db/apps/openampd-data)/id($id)`. That is why `/api/document/{id}/html`, `/meta`, `/print/{id}` all work with the bare ID `MP0003` — and why the browse page links are bare IDs.
- But the **source** function `dapi:source` does NOT use `get-document`; it builds `$config:data-root || "/" || $doc` and checks `doc-available($path)`, where `$config:data-root` = `/db/apps/openampd-data` and the documents live in `/data/docs/`. So it needs the real relative path **including the filename**: `data/docs/MP0003_Berk003.xml`.
- Filenames are not derivable from IDs (suffix is the shelfmark), and the browse HTML never exposes them. The DTS collection endpoint is the only public listing that does.

Working endpoints (both return the same TEI, see §5):
- **Primary:** `GET /api/document/data/docs/<FILENAME>` → 200 `application/xml` (152/152).
- **Alternate:** `GET /api/dts/document?id=/db/apps/openampd-data/data/docs/<FILENAME>` → 200 `application/xml` (tested on MP0003: 8,017 bytes vs 7,945 from the primary — the only difference is a leading `<?teipublisher odd="openampd.odd" view="div" template="open-ampd.html"?>` processing instruction).

Dead ends that were tested and ruled out (all 404 `errors:NOT_FOUND_404`, `document.xql:71`): `/api/document/MP0003`, `/api/document/MP0003.xml`, `/api/document/data/docs/MP0003.xml`, `/api/document/data%2Fdocs%2FMP0003.xml`, `/api/document/MP0003?format=xml`. Direct eXist REST (`/exist/rest/db/apps/openampd-data/data/docs/MP0003.xml`) → 404 app error page (not usable). `/api/collection/data/docs` → 200 but `data-pagination-total="0"` (subcollection not browsable that way).

## 3. Endpoint test matrix

| # | Endpoint (GET unless noted) | Result |
|---|---|---|
| 1 | `/robots.txt` | 404 (no robots.txt; Jetty 404 page) |
| 2 | `landing.html`, `index.html`, `api.html` | 200 |
| 3 | `modules/lib/api.json`, `modules/custom-api.json` | 200 (OpenAPI specs) |
| 4 | `api/collection?start=N` (16 pages) | 200, 152 IDs |
| 5 | `api/dts/collection?id=documents&page=N` (16 pages) | 200, 152 members + filenames |
| 6 | `api/document/data/docs/<FILE>` | **200 `application/xml`, 152/152** |
| 7 | `api/dts/document?id=<full db path>` | 200 `application/xml` (MP0003 tested) |
| 8 | `api/dts/document?id=MP0003` | 200, **0 bytes** (empty stub — only for bare ID) |
| 9 | `api/document/<ID>/html` | 200, 152/152 (TEI-transformed HTML fragment) |
| 10 | `api/document/<ID>/meta` | 200 JSON, 152/152 |
| 11 | `/<ID>` (document view page) | 200 (17,420 bytes for MP0003) |
| 12 | `print/<ID>` | 200 HTML (4,530 bytes, MP0003) |
| 13 | `api/document/<ID>/epub` | **500** `err:XPTY0004`, `document.xql:357` (5 docs, rechecked) |
| 14 | `api/document/<ID>/pdf` (incl. `?source=true`) | **500** `err:FORX0003`, `css.xql:41` "Regular expression matches zero-length string" (5 docs, rechecked) |
| 15 | `api/document/<ID>/tex` | **500** `err:XPTY0004` (HTML error page, 10,542 bytes; 5 docs, rechecked) |
| 16 | `api/document/data%2Fdocs%2F<FILENAME>/epub` | 404 (router rejects slashes in `{id}` for sub-routes) |
| 17 | `api/document/data%2Fdocs%2F<FILENAME>/tex` | 404 (`document.xql:371`) |
| 18 | `api/parts/MP0003/xml` | 200 JSON wrapper with transformed HTML content |
| 19 | `api/nlp/text/MP0003` | 200, 0 bytes (`text/text`) |
| 20 | `api/iiif/MP0003`, `api/iiif/MP0005` (MP0005 has `@facs`) | **500** `XPTY0004`, `iiif.xql:100` (`iiif:canvases` got 0 nodes) |
| 21 | `api/iiif/data/docs/MP0005_Berk005.xml` | 500 (same) |
| 22 | `api/panel-list/MP0003` | 200 (3 panels: Transliteration (PAL), Transcription (PAL), Translation (EN)) |
| 23 | `api/works?limit=200` | 200 JSON — bibliography register, not documents |
| 24 | `api/apps/download` (GET) | **200, 7,734,583 bytes, `application/zip`** (`.xar`); HEAD → 405 |
| 25 | Cantaloupe IIIF image URL (from `@facs`, §7) | 404 |
| 26 | Berkeley digicoll expanded `@facs` URL | 202, 0 bytes (empty) |
| 27 | Berkeley digicoll bare record URL | 202, 0 bytes (empty) |

## 4. Per-doc results

`trl` = transliteration div live, `trc` = transcription div live, `trans-<lang>` = translation div live with that `xml:lang`. `facs?` = whether any `@facs` is present in the XML. "Live" means parsed TEI markup — several docs carry a layer only inside an XML comment reading "transcription/translation not published" (see §5); those are NOT counted as live here.

| doc_id | source file | xml bytes | html bytes | live layers | facs? |
|---|---|---|---|---|---|
| MP0003 | MP0003_Berk003.xml | 7945 | 5322 | trl,trc,trans-en | no |
| MP0004 | MP0004_Berk004.xml | 6609 | 3478 | trl,trc,trans-fr | no |
| MP0005 | MP0005_Berk005.xml | 7295 | 4388 | trl,trc,trans-de | yes |
| MP0008 | MP0008_Berk008.xml | 7701 | 8153 | trl,trc,trans-fr | yes |
| MP0009 | MP0009_Berk009.xml | 7236 | 4361 | trl,trc,trans-fr | yes |
| MP0013 | MP0013_Berk013.xml | 7924 | 5203 | trl,trc,trans-fr | yes |
| MP0022 | MP0022_Berk022.xml | 7203 | 4203 | trl,trc,trans-fr | no |
| MP0023 | MP0023_Berk023.xml | 7441 | 4426 | trl,trc,trans-fr | no |
| MP0024 | MP0024_Berk024.xml | 8050 | 5351 | trl,trc,trans-en | yes |
| MP0026 | MP0026_Berk026.xml | 7629 | 4587 | trl,trc,trans-fr | yes |
| MP0028 | MP0028_Berk028.xml | 11249 | 17811 | trl,trc,trans-fr | yes |
| MP0030 | MP0030_Berk030.xml | 7423 | 5411 | trl,trc,trans-fr | yes |
| MP0032 | MP0032_Berk032.xml | 8033 | 4603 | trl,trc,trans-en | yes |
| MP0035 | MP0035_Berk034.xml | 8104 | 4854 | trl,trans-en | yes |
| MP0038 | MP0038_Berk037.xml | 8486 | 4709 | trl,trans-en | yes |
| MP0044 | MP0044_Berk043A.xml | 9385 | 6739 | trl,trc,trans-en | yes |
| MP0045 | MP0045_Berk043B.xml | 7645 | 4810 | trl,trc,trans-en | yes |
| MP0046 | MP0046_Berk043C.xml | 9425 | 7075 | trl,trc,trans-en | yes |
| MP0047 | MP0047_Berk043D.xml | 7587 | 4759 | trl,trc,trans-en | yes |
| MP0048 | MP0048_Berk043E.xml | 6869 | 3844 | trl,trc,trans-en | yes |
| MP0067 | MP0067_Berk062.xml | 11370 | 9217 | trl,trc,trans-en | yes |
| MP0068 | MP0068_Berk063.xml | 8599 | 6188 | trl,trc,trans-fr | yes |
| MP0069 | MP0069_Berk064.xml | 8699 | 6287 | trl,trc,trans-fr | yes |
| MP0070 | MP0070_Berk065.xml | 7472 | 4346 | trl,trc,trans-en | yes |
| MP0071 | MP0071_Berk066.xml | 7649 | 4454 | trl,trc,trans-en | yes |
| MP0072 | MP0072_Berk067.xml | 6705 | 3411 | trl,trc,trans-en | yes |
| MP0073 | MP0073_Berk068.xml | 7460 | 4547 | trl,trc,trans-fr | yes |
| MP0074 | MP0074_Berk069.xml | 8265 | 5338 | trl,trc,trans-fr | yes |
| MP0075 | MP0075_Berk070.xml | 7254 | 4382 | trl,trc,trans-fr | yes |
| MP0076 | MP0076_Berk071.xml | 9085 | 6622 | trl,trc,trans-en | yes |
| MP0085 | MP0085_Berk080.xml | 9684 | 7929 | trl,trc,trans-en | yes |
| MP0093 | MP0093_Berk088.xml | 7006 | 4062 | trl,trc,trans-en | yes |
| MP0147 | MP0147_Berk142.xml | 8106 | 5695 | trl,trc,trans-en | yes |
| MP0286 | MP0286_Berk236.xml | 6507 | 3255 | trl,trc,trans-fr | yes |
| MP0401 | MP0401_Berlin1.xml | 7380 | 4078 | trl,trc,trans-de | yes |
| MP0402 | MP0402_Berlin2.xml | 7590 | 4686 | trl,trc,trans-de | yes |
| MP0403 | MP0403_Berlin3.xml | 7940 | 5140 | trl,trc,trans-de | yes |
| MP0404 | MP0404_Berlin4.xml | 6984 | 3558 | trl,trc,trans-en | yes |
| MP0405 | MP0405_Berlin5.xml | 7691 | 4591 | trl,trc,trans-en | yes |
| MP0406 | MP0406_Berlin6.xml | 7185 | 3786 | trl,trc,trans-en | yes |
| MP0407 | MP0407_Berlin7.xml | 7004 | 3617 | trl,trc,trans-en | yes |
| MP0408 | MP0408_Berlin8.xml | 7383 | 4111 | trl,trc,trans-en | yes |
| MP0409 | MP0409_Berlin9.xml | 8625 | 6077 | trl,trc,trans-en | yes |
| MP0410 | MP0410_Berlin10.xml | 8870 | 5884 | trl,trc,trans-en | yes |
| MP0411 | MP0411_Berlin11.xml | 8549 | 5765 | trl,trc,trans-de | yes |
| MP0412 | MP0412_Berlin12.xml | 7501 | 4459 | trl,trc,trans-en | yes |
| MP0413 | MP0413_Berlin13.xml | 7408 | 4417 | trl,trc,trans-de | yes |
| MP0414 | MP0414_Berlin14.xml | 7298 | 4123 | trl,trc,trans-de | yes |
| MP0415 | MP0415_Berlin15.xml | 7357 | 4438 | trl,trc,trans-de | yes |
| MP0416 | MP0416_Berlin16.xml | 7734 | 4391 | trl,trc,trans-en | yes |
| MP0417 | MP0417_Berlin17.xml | 6582 | 3319 | trl,trc,trans-de | yes |
| MP0418 | MP0418_Berlin18.xml | 9785 | 7667 | trl,trc,trans-de | yes |
| MP0419 | MP0419_Berlin19.xml | 7379 | 4290 | trl,trc,trans-de | yes |
| MP0420 | MP0420_Berlin20.xml | 7246 | 4185 | trl,trc,trans-de | yes |
| MP0421 | MP0421_Berlin21.xml | 7223 | 4036 | trl,trc,trans-de | yes |
| MP0422 | MP0422_Berlin22.xml | 7736 | 5002 | trl,trc,trans-de | yes |
| MP0423 | MP0423_Berlin23.xml | 7836 | 4942 | trl,trc,trans-de | yes |
| MP0424 | MP0424_Berlin24.xml | 5522 | 1869 | trl,trc,trans-de | yes |
| MP0425 | MP0425_Berlin25.xml | 7455 | 4296 | trl,trc,trans-de | yes |
| MP0426 | MP0426_Berlin26.xml | 7881 | 5053 | trl,trc,trans-de | yes |
| MP0427 | MP0427_Berlin27.xml | 11455 | 10216 | trl,trc,trans-de | yes |
| MP0428 | MP0428_Berlin28.xml | 7478 | 4316 | trl,trc,trans-de | yes |
| MP0429 | MP0429_Berlin29.xml | 6218 | 2908 | trl,trc,trans-de | yes |
| MP0430 | MP0430_Berlin30a.xml | 7824 | 4957 | trl,trc,trans-de | yes |
| MP0431 | MP0431_Berlin30b.xml | 7003 | 4093 | trl,trc,trans-de | yes |
| MP0432 | MP0432_Berlin31.xml | 6973 | 3986 | trl,trc,trans-de | yes |
| MP0434 | MP0434_Berlin33.xml | 7985 | 5380 | trl,trc,trans-de | yes |
| MP0435 | MP0435_Berlin34.xml | 7579 | 4309 | trl,trc,trans-en | yes |
| MP0436 | MP0436_Berlin35.xml | 6621 | 3298 | trl,trc,trans-de | yes |
| MP0437 | MP0437_Berlin36.xml | 8575 | 5713 | trl,trc,trans-en | yes |
| MP0438 | MP0438_Berlin37.xml | 8215 | 5372 | trl,trc,trans-de | yes |
| MP0439 | MP0439_Berlin38.xml | 9883 | 7781 | trl,trc,trans-en | yes |
| MP0440 | MP0440_Berlin39.xml | 5578 | 1950 | trl,trc,trans-de | yes |
| MP0441 | MP0441_Berlin40.xml | 6630 | 3328 | trl,trc,trans-de | yes |
| MP0450 | MP0450_LA1.xml | 6688 | 3599 | trl,trc,trans-de | yes |
| MP0451 | MP0451_LA2.xml | 10663 | 9125 | trl,trc,trans-de | yes |
| MP0452 | MP0452_LA3.xml | 8688 | 7228 | trl,trc,trans-de | yes |
| MP0453 | MP0453_LA4.xml | 7666 | 5349 | trl,trans-de | yes |
| MP0454 | MP0454_LA5.xml | 7214 | 4975 | trl,trc,trans-de | yes |
| MP0455 | MP0455_LA6.xml | 8427 | 6020 | trl,trc,trans-de | yes |
| MP0500 | MP0500_TehranA.xml | 8091 | 5249 | trl,trc,trans-de | no |
| MP0501 | MP0501_TehranB.xml | 6713 | 3475 | trl,trc,trans-de | no |
| MP0502 | MP0502_TehranC.xml | 7213 | 4164 | trl,trc,trans-de | no |
| MP0503 | MP0503_TehranD.xml | 6215 | 2775 | trl,trc,trans-de | no |
| MP0504 | MP0504_TehranE.xml | 5380 | 1631 | trl,trc,trans-de | no |
| MP0505 | MP0505_TehranF.xml | 6904 | 3633 | trl,trc,trans-de | no |
| MP0506 | MP0506_TehranG.xml | 7091 | 4236 | trl,trc,trans-de | no |
| MP0600 | MP0600_Unknown1.xml | 7153 | 3929 | trl,trc,trans-en | yes |
| MP0602 | MP0602_Amol1.xml | 7752 | 4731 | trl,trc,trans-en | yes |
| MP0603 | MP0603_Ebrahimi1.xml | 8214 | 5477 | trl,trc,trans-en | yes |
| MP1019 | MP1019_Tab16.xml | 12849 | 10909 | trl,trc,trans-en | no |
| MP1022 | MP1022_Tab19.xml | 12236 | 10638 | trl,trc,trans-en | no |
| MP1023 | MP1023_Tab20.xml | 8896 | 6003 | trl,trc,trans-en | no |
| MP1024 | MP1024_Tab21.xml | 12673 | 10480 | trl,trc,trans-en | no |
| MP1025 | MP1025_Tab22.xml | 17018 | 15820 | trl,trc,trans-de | no |
| MP1026 | MP1026_Tab22bis.xml | 14600 | 13533 | trl,trc,trans-en | no |
| MP1027 | MP1027_Tab24.xml | 39271 | 54373 | trl,trc,trans-en | yes |
| MP1029 | MP1029_Tab25.xml | 15925 | 14357 | trl,trc,trans-en | no |
| MP2012 | MP2012_P13.xml | 5600 | 1586 | trl | yes |
| MP2050 | MP2050_P25.xml | 5999 | 2596 | trl,trc,trans-de | yes |
| MP2051 | MP2051_P52.xml | 11172 | 7441 | trl,trc,trans-de | yes |
| MP2060 | MP2060_P26.xml | 5744 | 2079 | trl,trc | yes |
| MP2063 | MP2063_P29.xml | 6113 | 2646 | trl,trc | yes |
| MP2064 | MP2064_P30.xml | 6027 | 2756 | trl,trc,trans-de | yes |
| MP2065 | MP2065_P31.xml | 5584 | 1587 | trl | yes |
| MP2066 | MP2066_P32.xml | 5614 | 1883 | trl,trc | yes |
| MP2068 | MP2068_P34.xml | 5506 | 1480 | trl | yes |
| MP2074 | MP2074_P40.xml | 5500 | 1473 | trl | yes |
| MP2100 | MP2100_P44.xml | 13166 | 12228 | trl,trc,trans-en | yes |
| MP2101 | MP2101_P109.xml | 8484 | 5737 | trl,trc,trans-de | yes |
| MP2102 | MP2102_P110.xml | 6866 | 3525 | trl,trc,trans-de | yes |
| MP2103 | MP2103_P111.xml | 5871 | 1814 | trl | yes |
| MP2150 | MP2150_P45.xml | 6654 | 3244 | trl,trc,trans-en | yes |
| MP2151 | MP2151_P46.xml | 6726 | 3501 | trl,trc,trans-de | yes |
| MP2152 | MP2152_P47.xml | 5686 | 1730 | trl | yes |
| MP2153 | MP2153_P48.xml | 6745 | 2363 | trl,trc | yes |
| MP2154 | MP2154_P49.xml | 6756 | 2370 | trl | yes |
| MP2155 | MP2155_P112.xml | 5647 | 1656 | trl | yes |
| MP2201 | MP2201_P51.xml | 5776 | 1729 | trl | yes |
| MP2300 | MP2300_P55.xml | 7317 | 3321 | trl,trans-en | yes |
| MP2350 | MP2350_P56.xml | 5481 | 1906 | trl,trc,trans-de | yes |
| MP2351 | MP2351_P57.xml | 5725 | 1814 | trl | yes |
| MP2352 | MP2352_P59.xml | 6928 | 3922 | trl,trc,trans-de | yes |
| MP2400 | MP2400_P58.xml | 5968 | 2582 | trl,trc,trans-de | yes |
| MP2500 | MP2500_PWeillPehl.xml | 6935 | 3858 | trl,trc,trans-en | no |
| MP2525 | MP2525_AIBLPehl.xml | 7514 | 4356 | trl,trc,trans-fr | no |
| MP2561 | MP2561_PPehl562.xml | 6488 | 3069 | trl,trc,trans-en | yes |
| MP3000 | MP3000_P114.xml | 5848 | 2232 | trl,trc | yes |
| MP3001 | MP3001_P115.xml | 5989 | 1979 | trl | yes |
| MP3002 | MP3002_P116.xml | 6161 | 2577 | trl,trc | yes |
| MP3004 | MP3004_P118.xml | 6718 | 3295 | trl,trc | yes |
| MP3007 | MP3007_P121.xml | 5683 | 1578 | trl | yes |
| MP3024 | MP3024_PPehl14.xml | 5803 | 1820 | trl | yes |
| MP3026 | MP3026_PPehl16.xml | 5671 | 2155 | trl,trc,trans-de | yes |
| MP3077 | MP3077_PPehl67.xml | 5780 | 1656 | trl | yes |
| MP3257 | MP3257_PPehl247a.xml | 5845 | 2415 | trl,trc,trans-de | yes |
| MP3258 | MP3258_PPehl247b.xml | 5577 | 1336 | — | yes |
| MP3584 | MP3584_PPehl572.xml | 8028 | 4554 | trl,trans-en | yes |
| MP3589 | MP3589_PPehl577.xml | 7797 | 4948 | trl,trc,trans-de | yes |
| MP3591 | MP3591_PPehl579.xml | 7040 | 3241 | trl,trc,trans-de | yes |
| MP3593 | MP3593_PPehl581.xml | 5935 | 2274 | trl,trc | yes |
| MP3594 | MP3594_PPehl582.xml | 7193 | 3660 | trl,trc,trans-de | yes |
| MP3595 | MP3595_PPehl583.xml | 5746 | 1746 | trl | yes |
| MP5250 | MP5250_O193.xml | 5903 | 2253 | trl,trc | yes |
| MP5252 | MP5252_O196.xml | 5528 | 1679 | trl,trc | yes |
| MP5253 | MP5253_O197.xml | 6302 | 3085 | trl,trc,trans-de | yes |
| MP5254 | MP5254_O198.xml | 5886 | 2072 | trl | yes |
| MP5650 | MP5650_QalehIrajO1.xml | 8365 | 5354 | trl,trc,trans-en | no |
| MP5651 | MP5651_QalehIrajO2.xml | 6282 | 3021 | trl,trc,trans-en | no |
| MP5652 | MP5652_QalehIrajO3.xml | 8959 | 7083 | trl,trc,trans-en | no |
| MP6000 | MP6000_PDura154.xml | 9215 | 6283 | trl,trans-en | yes |
| MP6003 | MP6003_Khalili129.xml | 8647 | 9084 | trl,trc,trans-en | yes |

TOTALS: xml 1191294 bytes, html 758548 bytes, meta 24765 bytes, combined 1974607 bytes

## 5. XML structure findings

All 152 files are TEI P5, namespace `http://www.tei-c.org/ns/1.0`, root `<TEI xml:id="<DOCID>" type="document">`, preceded by two `<?xml-model?>` PIs pointing at `tei_all.rng` (RELAX NG + Schematron). Verified: 152/152 parse as well-formed XML; `xml:id` == filename doc ID in 152/152.

### 5.1 Header (`teiHeader`)

- `fileDesc/titleStmt`: `<title>` e.g. "MP0003 / Berk. 3"; `<funder>` "Adam Benkato / UC Berkeley"; `respStmt`s — DW Dieter Weber (Text edition), AB Adam Benkato (Preparation / TEI encoding), AZ Arash Zeini (TEI design and encoding); some docs add OC Owen Cooksy (TEI encoding).
- `editionStmt/edition`: "First online OpenAMPD edition of …".
- `publicationStmt/p`: "This document is published and distributed online by OpenAMPD, UC Berkeley."
- `sourceDesc/listBibl`: previous edition(s) — `<bibl corresp="#Weber_2023">` + `<biblScope unit="page">` + note. `sourceDesc/msDesc`: `msIdentifier` (country, institution e.g. "University of California, Berkeley, Bancroft Library", `idno type="shelfmark"`, `type="siglum"`, `type="OpenAMPD"`); `physDesc/objectDesc` (support material e.g. Textile, dimensions in cm, extent in lines recto/verso); `additions` (e.g. "Bulla(e): Absent.").
- `encodingDesc/listPrefixDef`: three prefix defs — `bibl` → `../registers/bibliography.xml#$1`, `people` → `../registers/people.xml#$1`, **`berkeley` → `https://digicoll.lib.berkeley.edu/record/$1`** ("expands the `@facs` attribute to form URIs for retrieving the relevant images").
- `profileDesc`: `textClass/keywords/term` (`type="DocType"` e.g. `čak`, `type="location"` e.g. Central Iran, `type="tag"`); `calendarDesc` (Pahlavi Post-Yazdgird era, Julian); `settingDesc` (find-site); `creation` with two `<date>`s (Pahlavi `when="0049-03"` "Month Hordad, 49 PY" + Julian `when="0700-07"` "July-Aug, 700 CE" for MP0003).

### 5.2 Body (`text/body`) — the three layers

Each layer is a `<div type="…">` with `<ab xml:id="<DOCID>_<trl|trc|trans>-pN">` blocks and `<lb n="…" xml:id="…-lN"/>` line breaks:

| Layer | `div type` | `xml:lang` | Live in N docs |
|---|---|---|---|
| Transliteration | `transliteration` | `pal` | **151 / 152** |
| Transcription | `transcription` | `pal` | **129 / 152** |
| Translation | `translation` | `en` 51, `de` 58, `fr` 16 | **125 / 152** |

Notes:
- **Translations are NOT all English:** German 58, English 51, French 16 (live divs). Two further docs (MP2065, MP3258) carry `xml:lang="XXX"` on a translation div that is commented out.
- **"Not published" placeholders:** 20 docs have a transcription div ONLY inside an XML comment containing the text "transcription not published"; 27 docs have a translation div ONLY inside a comment reading "translation not published" (e.g. MP2012). The rendered HTML confirms it: MP2012's HTML has only the transliteration `ab` (1 `tei-div2`, 0 `MP2012_trc` occurrences). These layers are genuinely absent from the edition, not an access failure.
- **MP3258 is the empty document:** all three layers are commented out; its XML is header-only (5,577 bytes) and its HTML fragment (1,336 bytes) contains zero text `ab`s.
- **105/152 files contain XML comments**, mostly the stub `<!--facs="local:"-->` after a `<pb>` (a commented-out facs attribute) plus the not-published placeholders above. Total commented-out div text ≈ 9,464 chars.
- **Element census (raw string counts across the 152 files, including the small commented-out portion):** `lb` 3,775; `ab` 493; `div` 453 (string count; live divs 151+129+125 = 405); `persName` 723; `placeName` 22; `term` 468; `date` 303; `measure` 207; `note` 212; `gap` 66; `supplied` 41; `unclear` 73; `damage` 57; `add`/`del`/`handShift` 0; `<graphic>` 0.
- **Facsimile pointers:** 156 `<pb>` milestones total; **129/152 docs have at least one `@facs`** (23 without, incl. MP0003). Format: `berkeley:recid:85218-5.recto_ii.jpg/full/full/0/default.jpg` — i.e. a Berkeley record id plus a IIIF image-request suffix (`/full/full/0/default.jpg`). No `<graphic>` elements anywhere.

### 5.3 Meta endpoint

`GET /api/document/<ID>/meta` returns JSON: `{"lastModified": "2026-08-20T11:55:57.437-07:00", "title": "MP0003 / Berk. 3", "collection": "data/docs", "view": "div", "odd": "openampd.odd", "template": "open-ampd.html"}`. Saved per doc as `<DOCID>.meta.json` (152/152 parse as JSON).

### 5.4 HTML transform

`GET /api/document/<ID>/html` returns the TEI-transformed HTML fragment (`<html class="tei-TEI" id="<DOCID>">`, classes `tei-ab`, `tei-lb`, line numbers). All 152 start with `<!DOCTYPE html>`. The full document view page (`/<ID>`, 17,420 bytes for MP0003) adds the app chrome and the download menu (`pb-download` types tex/pdf/epub + `pb-edit-xml` "view TEI") — the same menu the browse list had removed ("Arash removed the Download link under each document", HTML comment in the browse template). The in-browser XML button points at the same broken `/api/document/{id}` source path (§2), so a live-browser click would fail identically — no browser step can rescue the raw XML; the filename-path endpoint is the fix.

## 6. Export formats (ePUB / PDF / TeX) — verdict: server-side broken

Tested on MP0003, MP0401, MP0500, MP2500, MP6003, twice each (bulk run + timestamped recheck, 2026-12-01 ~21:41–21:43Z): **15/15 HTTP 500**. Details in `failed_downloads_fragment.csv` (15 rows).

- **ePUB** `api/document/<ID>/epub` → 500 `err:XPTY0004` at `document.xql:357`, "dynamic type of a value does not match" (response body includes the document's title/author, i.e. it fails while building the ePUB). Phase 1's ePUB 500 is confirmed, not transient.
- **PDF** `api/document/<ID>/pdf` (and `?source=true`, which should return FO XML) → 500 `err:FORX0003` at `tei-publisher-lib-4.0.2/content/css.xql:41`, "Regular expression matches zero-length string" — a bug in the stock TEI Publisher CSS→FO handling, independent of the document.
- **TeX** `api/document/<ID>/tex` → 500 `err:XPTY0004` ("root($arg) … Expected cardinality: zero or one"), served as the app's HTML error page (10,542 bytes).
- Full-path IDs (`data%2Fdocs%2F<FILENAME>`) 404 on these sub-routes — the router only accepts bare `xml:id`s there, and bare IDs 500. There is no working combination.
- Consequence: if PDF/ePUB are ever needed, they must be generated locally from the harvested TEI (the ODD `openampd.odd` and CSS are inside the downloaded `.xar`), or the server bug must be fixed upstream. The print view (`/print/<ID>`, 200) works and is a usable HTML fallback.

## 7. Images / IIIF — verdict: not retrievable

- **IIIF manifest** `GET /api/iiif/<ID>` → 500 `XPTY0004` at `iiif.xql:100` (`iiif:canvases($doc)` got 0 nodes) for MP0003 (no `@facs`) **and** MP0005 (has `@facs`), and for the full-path form — the endpoint is broken regardless of facsimile presence. The app's IIIF config (`iiif-config.xqm`, in the `.xar`) builds canvases from `tei:pb/@facs` via an e-editiones Cantaloupe base (`https://apps.existsolutions.com/cantaloupe/iiif/2`).
- **Cantaloupe direct:** `https://apps.existsolutions.com/cantaloupe/iiif/2/recid:85218-5.recto_ii.jpg/full/full/0/default.jpg` (MP0005's first `@facs`, prefix stripped per the config's `milestone-id`) → **404**. The e-editiones demo image server does not host these images.
- **Berkeley digicoll direct (the expansion the TEI header documents):** `https://digicoll.lib.berkeley.edu/record/recid:85218-5.recto_ii.jpg/full/full/0/default.jpg` → **202, 0 bytes, `text/html`**; bare record `https://digicoll.lib.berkeley.edu/record/85218` → **202, 0 bytes**. The 202 suggests an async viewer/redirect that curl cannot follow to an image; no image bytes were obtained from any URL form.
- **What exists:** 129/152 TEI files carry `@facs` values (Berkeley record ids + IIIF suffix). The identifiers are real (Bancroft Library Pahlavi Archive), so images likely exist behind Berkeley's digicoll viewer — but no machine-retrievable image URL was proven. This needs either a live-browser session on digicoll, or asking the project (Benkato/Zeini) for the image files / a working IIIF endpoint. Do not claim any image as collected: zero image files are in `original/`.

## 8. Bulk extraction — verdict: YES, fully supported by enumeration + per-doc loop

No bulk-download endpoint exists (the only "bulk" offer, the whole-app `.xar`, contains no documents — §9), but enumeration + per-doc download is a complete bulk procedure: 152/152 retrieved with zero failures at a polite rate. Exact procedure (what `work/bulk_download.sh` ran):

```bash
BASE="https://mp.melc.berkeley.edu/exist/apps/OpenAMPD"
UA="Mozilla/5.0 (X11; Linux x86_64) SasanianCorpus-ResearchBot/1.0 (research; CC BY-NC-SA 4.0 corpus project)"
# 1. Enumerate filenames (16 pages each; cross-check the ID sets)
for s in 1 11 21 31 41 51 61 71 81 91 101 111 121 131 141 151; do
  curl -sS -A "$UA" -o "page_start_$s.html" "$BASE/api/collection?start=$s"; sleep 1
done
for p in $(seq 1 16); do
  curl -sS -A "$UA" -o "dts_page_$p.json" "$BASE/api/dts/collection?id=documents&page=$p"; sleep 1
done
# dts_page_*.json member[].@id = "documents/<FILENAME>"; DOCID = prefix before "_"
# 2. Download per document (0.7 s between requests; one retry after 5 s on 5xx)
curl -sS -A "$UA" -o "<DOCID>.xml"       "$BASE/api/document/data/docs/<FILENAME>"
curl -sS -A "$UA" -o "<DOCID>.html"      "$BASE/api/document/<DOCID>/html"
curl -sS -A "$UA" -o "<DOCID>.meta.json"  "$BASE/api/document/<DOCID>/meta"
```

## 9. The `.xar` (whole-app download)

`GET /api/apps/download` → 200, 7,734,583 bytes, saved as `original/OpenAMPD-app.xar` (SHA-256 `26afd5a0e32c956007d9ded40167fc523542e6cba81cc54f3aee1bfff06dd276`). Zip listing: **164 entries, 0 under any `docs` path, 16 `.xml` files** — the app code (XQuery modules incl. `config.xqm`, `document.xql`, `iiif-config.xqm`), the ODDs (`openampd.odd` etc. + generated CSS), `data/taxonomy.xml`, `data/registers/` (persons, places, keywords, organizations, templates), i18n, CSS/images. **No `data/docs/*.xml`**: the documents live in the separate `openampd-data` app, which the package does not include. The `.xar` is still valuable: it documents the endpoint behaviour (§2), supplies the ODD for local transforms, and contains the authority registers. (Note: the `.xar` contains executable app code; it was downloaded and listed only, never executed or installed. License note: the CC BY-NC-SA 4.0 statement covers the documents/registers; the app code itself is TEI Publisher/e-editiones upstream code under its own licences.)

## 10. Integrity results

- **XML well-formedness:** 152/152 parse with Python `xml.etree` (no errors). (Schema validation against `tei_all.rng` was not run — no local RNG validator was invoked; the files carry the `xml-model` PI asserting TEI All.)
- **Manifest:** `manifest_fragment.csv` — 457 rows (456 docs + `.xar`); re-computed SHA-256 + size for all 457 files after download: **0 mismatches**.
- **JSONL:** `extraction_results_openampd.jsonl` — 472 lines (456 ok + 15 export failures + 1 `.xar`), all parse as JSON.
- **Failures:** `failed_downloads_fragment.csv` — 15 rows, all export 500s (rechecked). Zero failed document downloads.
- **No zero-byte files** in `original/`; HTML 152/152 start with `<!DOCTYPE html>`; meta JSON 152/152 parse.
- **No rate limiting:** no 429/503 in ~550 requests; server responses stayed fast (sub-second to ~2 s).

## 11. Remaining obstacles / follow-ups

1. **Images (biggest gap):** no working image URL proven. Next steps: live-browser session on a digicoll record URL, or contact Adam Benkato / Arash Zeini for image files or a working IIIF endpoint. The `@facs` identifiers (129 docs) are the key to request.
2. **ePUB/PDF/TeX:** server-side 500s on all tested docs; needs an upstream fix, or local generation from the harvested TEI with the ODD in the `.xar`. Not blocking the corpus (XML + HTML are harvested).
3. **Missing layers are content gaps, not access gaps:** 23 docs have no live transcription, 27 no live translation, MP3258 has no live text at all ("not published" placeholders in comments). Nothing to extract there; flag for the corpus design (these docs are transliteration-only).
4. **Translations are multilingual (de 58 / en 51 / fr 16):** the parallel-text layer needs language-aware handling, not "English translation" as Phase 1 assumed.
5. **DTS document endpoint quirk:** bare-ID requests return 200 with 0 bytes (not an error) — do not mistake for success; always use the full db path.
6. **Licence:** site-level CC BY-NC-SA 4.0; per-doc licence field is null. NC/SA constraints on redistribution/commercial training still apply as Phase 1 noted.

## 12. Files delivered

| File | Contents |
|---|---|
| `original/` (457 files) | `MP####.xml` (152), `MP####.html` (152), `MP####.meta.json` (152), `OpenAMPD-app.xar` (1) — all unmodified downloads |
| `manifest_fragment.csv` | 457 rows: path, sha256, size_bytes, source_url, retrieved_at (UTC), license |
| `failed_downloads_fragment.csv` | 15 rows: the ePUB/PDF/TeX 500s (5 docs × 3 formats, timestamped recheck) |
| `extraction_results_openampd.jsonl` | 472 lines: 456 ok + 15 export failures + 1 `.xar` |
| `extraction_report_openampd.md` | This report |
| `work/bulk_download.sh` | The exact enumeration + download script that was run |
| `work/bulk.log`, `work/bulk_stdout.log` | Run log (per-request OK/FAIL lines, cross-check, counts) |
| `work/enum_browse/`, `work/enum_dts/` | Raw enumeration pages (16 browse HTML + 16 DTS JSON) |
| `work/id_to_file.tsv`, `work/browse_ids.txt`, `work/dts_ids.txt`, `work/dts_files.txt` | ID ↔ filename map and cross-check inputs |
| `work/perdoc_table.md` | The per-doc table in §4 as a standalone file |
| `work/probe2/` | Probe evidence: ePUB/PDF/TeX error bodies, print page, IIIF errors, DTS doc, digicoll probes |
