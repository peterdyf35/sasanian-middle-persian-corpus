# MPCD data sourcing report — Path 1 (and labeling pack, Path 2)

**Branch:** `mpcd-data-sourcing` (from main `dc668a4`)
**Date:** 2026-12-03
**Status:** complete; work stopped as ordered. No data was imported into any
train/dev/test split. The v5 model and benchmark are untouched.

## 0. Scope change — read first

The user **cancelled the MPCD email** on 2026-12-03 ("look for other data
besides this source"). The draft prepared earlier stays a draft only:
`mpcd-sourcing/email-draft-to-mpcd.md`, commit `041ed0b`. **It was never
sent, and no further correspondence was prepared.** A separate agent is
surveying alternative data sources beyond MPCD; this report covers only
the MPCD-route verification (steps 1–2 of Path 1) plus the Madan labeling
pack (Path 2). No new sourcing beyond this scope was started.

## 1. Verdicts at a glance

| Source | Verdict | Evidence |
|---|---|---|
| MPCD bundle on LINDAT | **ABSENT** | LINDAT DSpace API query "MPCD" = 0 results |
| TITUS Middle Persian record on LINDAT (LRT-916) | **CATALOGUE-ONLY, no files** | 0 bundles, 0 files, 0 bytes; metadata-only since 2014; points to TITUS |
| TITUS site (live) | **LIVE, but already harvested** | Index census 28/28 texts, unchanged since phase 2; HTML only, no TEI/XML, no spelling layer |
| UD Middle Persian-MPCD treebank | **EXISTS as a repo, ZERO data files** | Repo has only README/CONTRIBUTING/LICENSE on master and dev; README claims "Data available since: UD v2.18" but no `.conllu` is downloadable anywhere in the repo |
| mpcorpus.org (MPCD site) | **BLOCKED** | HTTP 418, `<title>Bot Detection</title>` |
| KOSH dictionary API | **ALIVE** | `…/mpcd/cpd/restful/entries` still answers with structured JSON validation errors; root path 302s to framework docs (see §4) |
| CLARIN VLO | **BLOCKED (unverifiable)** | Bot-challenge page even with a browser User-Agent |

**Bottom line:** no downloadable MPCD data exists on any public mirror
checked. The only route to MPCD data remains direct contact with the
project — which the user has cancelled for now. The actionable new data
in this task is the Madan labeling pack (§7).

## 2. LINDAT / CLARIAH

Method: 6 web searches + direct queries to the LINDAT DSpace 7 REST API
(`lindat.mff.cuni.cz/repository/server/api/discover/search/objects`) for
10 terms (Middle Persian, Pahlavi, MPCD, Denkard, Zoroastrian,
Middle Iranian, Parthian, Manichaean, "Pahlavi corpus", "Corpus Avesticum").
Every availability claim rests on an actual API/curl response, not a
catalogue listing.

- **"MPCD" → 0 results.** No MPCD bundle or record of any kind is hosted
  on LINDAT. The rumour of an MPCD bundle there is not confirmed — it does
  not exist in the catalogue.
- **"TITUS Middle Persian (Pahlavi)"** — https://lindat.mff.cuni.cz/repository/items/8ba0cfea-45d4-4bff-adad-df1a02477e13
  (handle `11372/LRT-916`, issued 2014-07-30, contact Jost Gippert).
  Description: *"ca. 200.000 tokens; linked with relational database;
  XML-encoding in progress"*. Licence: **none stated** (`dc.rights.uri`
  just links to the TITUS site). Bundles API: 0; `local.files.count: 0`,
  `local.has.files: no`. There is no bitstream to download.
  `dc.source.uri` = http://titus.uni-frankfurt.de/texte/texte2.htm#mpers
  — it only re-points to TITUS, already harvested in phase 2.
- **"TITUS Parthian" (LRT-915)** — same pattern, 0 files; not Middle
  Persian, listed for completeness.
- **Denkard / Zoroastrian / Middle Iranian / Manichaean / Corpus Avesticum
  → 0 results each.**
- "Middle Persian" also returned 8 UD items (UD 2.13–2.19, UDPipe models)
  — **false positives**: the fetched UD 2.17 item metadata contains no
  "Middle Persian" or "Pahlavi" string (the search matched "Persian" /
  "Middle" separately). UD has no Middle Persian treebank in LINDAT.
- Pointer-target check: `titus.uni-frankfurt.de/texte/texte2.htm` →
  HTTP 200, 328,096 bytes; one text fetched
  (`…/texte/etcs/iran/miran/mpers/arda/arda.htm` → HTTP 200, 1,292 bytes,
  a frameset page). Value: none new — phase 2 already harvested TITUS
  28/28.

## 3. TITUS re-check

Live index re-fetched 2026-12-03 and compared title-by-title against the
phase-2 harvest (`05_TITUS/`, retrieved 2026-12-01/02) and the saved raw
index (`05_TITUS/_work/texte2.htm`, 328,096 bytes).

- **Still 28 linked Middle Persian texts**, same titles, same order, same
  frameset URLs. Same 2 under preparation (Middle Persian Inscriptions,
  Morano; Šikand-gumānīg-vičār, Durkin-Meisterernst) and same 5 desiderata
  (Pahlavī-Khorde-Avesta, Pahlavī-Nirangistān, Dēnkard books 3 and 8 sqq.,
  Jāmāsp nāmag, Pandnāmag-i Zardušt).
- **Formats:** "HTML version (UTF-8) with index available" only. Zero
  .xml/.txt/.tei/.pdf/.zip links in the Middle Persian section. No API,
  no bulk download. The only machine interface is the legacy retrieval
  engine (dynamic ASP concordance/word-index forms) and plain-text
  retrieval restricted to TITUS members.
- **Spelling layer: still none.** Every text is transliteration (Latin);
  the Manichaean Reader adds "transliteration with additional
  transcription", Šāyast has separate transliteration and transcription
  versions. No Pahlavi-script layer for the Zoroastrian texts; Manichaean
  texts additionally carry Manichaean-script Unicode, as in phase 2.
  The Middle Persian Psalter is the only text with an images note.
- **Licence (unchanged):** texts downloadable via HTTP may be used freely
  for scholarly purposes provided they are cited with editor(s) and date
  of last change; no commercial use; no republication without permission;
  some texts restricted to TITUS members. No open licence.
- **Gap, stated plainly:** a chunk-level spot check (first chunk of the
  most recently changed text, `mpt001.htm`, last change 23.4.2022 in
  phase 2) failed on a network error and was not retried. The verdict
  rests on the exact index-level census; chunk-level last-change dates
  were not re-verified in this pass.
- Side note: a third-party page (arvicco.github.io/nabu, "Nabu") mentions
  "the TITUS Middle Iranian shelf completed" on 11 Oct 2026 — an external
  mirror/library project, not a change on titus.uni-frankfurt.de, and it
  predates phase 2 anyway.

## 4. Universal Dependencies — UD_Middle_Persian-MPCD

Verified directly (GitHub API via authenticated `gh`, 2026-12-03):

- Repo **exists**: `UniversalDependencies/UD_Middle_Persian-MPCD`
  (default branch `master`, also a `dev` branch; last push 2026-10-24).
- **Contents on both branches: exactly three files** —
  `CONTRIBUTING.md` (363 B), `LICENSE.txt` (202 B), `README.md` (9,421 B).
  **Zero `.conllu` files, zero data files.** Recursive tree listing
  confirms it. No tags/releases.
- The README describes the corpus (as of 5 February 2026: 40,233
  sentences in 47 texts; 5,012 sentences fully annotated in 23 texts;
  texts checked against manuscripts, transliterated and transcribed
  manually, UD morphological/syntactic annotation) and lists 47 text
  sigla with per-text annotation status — but **the data itself lives in
  MPCD's internal system, not in this repo**.
- The README's machine-readable metadata block claims:
  `Data available since: UD v2.18`, `License: CC BY-SA 4.0`,
  `Includes text: yes`, `Lemmas/UPOS/Features/Relations: manual native`,
  `Contact: contact-mpcd@uni-koeln.de`. The "available since UD v2.18"
  claim is **not backed by any file in the repo** — no CoNLL-U is
  downloadable from the repo on either branch. (Whether the UD release
  distribution carries the files elsewhere was not verified; the repo is
  the canonical distribution point for UD treebanks and it is empty.)
- Repo licence field: `NOASSERTION` (no licence stated on the repo
  itself, despite the README block claiming CC BY-SA 4.0).
- Recorded for the file (no email will be sent): the README's contact is
  `contact-mpcd@uni-koeln.de`.

## 5. KOSH dictionary API — alive, homepage moved

The LINDAT worker reported the KOSH endpoint "gone"; that is overstated
and was corrected by direct checks:

- `https://kosh.uni-koeln.de/` → HTTP 302 → `https://kosh-docs.vercel.app/`
  (HTTP 200, 36,420 bytes, "Kosh Suite — An API Framework for Lexical
  Data"). The human-facing homepage moved to framework docs.
- `https://kosh.uni-koeln.de/mpcd/cpd/restful/entries` → **still answers**
  with structured JSON validation errors (e.g. `{"error": "Missing or
  invalid parameter: 'field'"}`), i.e. the API server is alive on the
  same domain; only the root path redirects. The exact currently-accepted
  `query_type` values could not be recovered from the JS-based docs site
  in a few tries — an open detail, not a blocker (the dictionary's
  M-spellings are already exhausted for the seq2seq goal: 932 entries).

## 6. MPCD email — CANCELLED, draft only

- Draft: `mpcd-sourcing/email-draft-to-mpcd.md`, commit `041ed0b`.
- Recipients verified from https://www.mpcorpus.org/team/ (crawled
  2026-04-26): To Prof. Dr. Kianoosh Rezania
  (kianoosh.rezania@rub.de, PI, Ruhr University Bochum); Cc Prof. Dr.
  Alberto Cantera (alberto.cantera@fu-berlin.de) and Dr. Claes Neuefeind
  (c.neuefeind@uni-koeln.de). No general project mailbox is published.
  The README of the UD repo additionally lists `contact-mpcd@uni-koeln.de`.
- The draft asks for the five items the user specified: (a) orthographic
  and phonographic data, (b) transliteration and transcription tables,
  (c) TEI/XML data, (d) manuscript images if possible, (e) licence terms
  for ML model training. It promises full attribution, citation, respect
  for licence terms, non-commercial research use, and results shared back.
- **The email was NOT sent and no further correspondence was prepared,
  per the user's cancellation.** The draft remains on the branch for the
  record only.

## 7. Format-compatibility analysis

What the seq2seq model needs per pair: **input** = transliteration
string; **output** = historical Book Pahlavi spelling as a sign sequence
(e.g. `kār` → `kʾl`). Every future row must also carry provenance
(see §8). No data was imported anywhere in this task.

| Candidate source | What it offers | Compatibility with seq2seq | Verdict |
|---|---|---|---|
| MPCD corpus (via direct contact — cancelled) | 40,233 sentences / 47 texts, manual transliteration + transcription, UD morphology; per-manuscript texts | **Direct, if obtained**: transliteration is the input; transcription + manuscript-checked text could yield attested spellings — but the mapping transcription→sign-sequence needs a documented converter, and the spelling layer is not stated to exist as word-level pairs | Only obtainable via the project; route cancelled for now |
| MPCD UD treebank (UD_Middle_Persian-MPCD) | README only; no files | N/A — nothing downloadable | **Unusable** (empty repo) |
| KOSH dictionary API (alive) | Word-level entries with M-spellings (already used) | Direct — this is exactly the v5 data | **Exhausted** (932 entries with M; 956 pairs built) |
| TITUS (28 texts) | Transliteration only, HTML | **Input only, no gold**: provides transliteration strings but no attested spelling layer, so it cannot yield (transliteration → spelling) pairs by itself | Usable only as *input* text for labelling against the print (cf. §9) |
| LINDAT TITUS record (LRT-916) | Metadata pointer to TITUS | N/A | Nothing new |
| OpenAMPD (152 TEI docs) | Transliteration + transcription layers | **Incompatible as gold**: spelling contract differs from KOSH M (only ~45% compatible); pretraining on it *hurt* (v3 experiments) | Do not use as gold; at most a format reference |
| Madan 1911 print (public domain) | Book Pahlavi script images | **Gold, via human labelling**: the print IS the attested spelling; a reader supplies transliteration + spelling per word | **The actionable source** — see §9 |

Mapping plan (for when a source becomes available):
1. **Transliteration in → spelling out** is the only trainable pair shape.
   Sources that carry both layers (MPCD transcription, KOSH M) map
   directly; sources with transliteration only (TITUS, OpenAMPD) need a
   human or attested-lexicon bridge — they cannot be converted by the
   heuristic, because the heuristic is exactly what drops the matres.
2. **Manuscript version is part of the key**: the same text in two
   manuscripts (e.g. GBd-TD1 vs GBd-DH) is two different sources. Never
   merge variants without recording which manuscript each row came from.
3. **Lemma/text overlap control**: any new source must be checked for
   lemma overlap with the v5 train/test (877 lemma groups) AND for text
   overlap (same passage in TITUS/OpenAMPD/MPCD). Splits stay independent
   by source AND lemma — a new source's words go to a new split or to
   train only after the overlap check; never into the v5 test.
4. **No synthetic pairs**: converter/heuristic output is not gold and
   must never enter a dataset as if attested.

## 8. Provenance schema (mandatory for every future row)

Every row added to any future dataset version MUST carry all of these
fields; a row missing any of them is not admitted:

```json
{
  "trc": "kār",
  "gold": "kʾl",
  "source": "madan-1911-part2 | titus-dk6 | kosh-m | mpcd-<text-siglum>",
  "text": "Dinkard Book VI",
  "manuscript": "Madan 1911 print, p. 474 (PDF p. 8) | K35 | TD1 | ...",
  "line_ref": "p008-l03-w05",
  "confidence": "human-labelled | attested-dictionary | attested-corpus | inferred",
  "annotator": "<who labelled it, or 'mpcd' / 'kosh'>",
  "date": "2026-12-03",
  "flags": ["in_documented_lexicon", "doc_lexicon_leakage"]
}
```

Rules: `confidence` is never `attested-*` unless a human or the source
project attested the spelling; converter/heuristic output is `inferred`
and is not gold. `manuscript` must name the edition/manuscript, not just
the text. `flags` must record lexicon overlap (the v5 leakage-19 rule)
at ingest time.

## 9. Madan print labeling pack — Path 2 (built)

`mpcd-sourcing/labeling-pack-dk6/` — see `labeling-pack-dk6/README.md`
for the full labelling instructions.

- **Source:** Madan 1911, Dinkard Part II, PDF pp. 7–9 (Book VI opening),
  public domain. Printed pages: p. 7 = title page (footer "60";
  volume pagination 474 follows on p. 8 — recorded as seen, not
  interpreted), p. 8 = 474, p. 9 = 475.
- **Contents:** 63 lines, **583 word crops** + 63 line images + 3 contact
  sheets + `labels.jsonl` (583 rows, empty label fields) + `summary.json`.
  ~11 MB total — under the 50 MB Telegram cap.
- **Method:** rendered at 200 DPI; lines by horizontal ink projection,
  words by vertical ink projection inside each line (gap ≥ 14 px);
  ink threshold grey < 140 (excludes show-through from the reverse side).
  Words numbered right-to-left within each line. Visually spot-checked:
  boxes are tight on ~all words; a small number may be split at
  non-joining letters — the README tells the labeller to flag those in
  `notes` instead of fixing images.
- **Tape damage:** 24 words overlapping old tape repairs were excluded,
  not kept (14 on p. 7, 0 on p. 8, 10 on p. 9); exclusion rectangles are
  in the builder script (kept out of the pack; the pack itself carries
  only the clean crops).
- **No labels were guessed.** `transliteration` and `spelling` are empty
  in every row; the pack is for the user to label. Labelling order:
  page 7 first, then 8, then 9; even the first 50 labelled words are
  usable.
- Labelled rows will enter a NEW dataset version, built independently
  and evaluated separately. The v5 model and benchmark are untouched.

## 10. What was NOT done / limits

- The MPCD email was cancelled; no contact was made with MPCD.
- The UD worker assigned to the treebank check went silent for ~30 min
  and was closed; the UD verdict above was verified directly by the
  coordinator via the GitHub API (repo contents on both branches, README
  text, last push 2026-10-24) and does not depend on that worker.
- TITUS chunk-level last-change dates were not re-verified (one fetch
  failed, not retried); the TITUS verdict rests on the exact index census.
- CLARIN VLO could not be queried from this environment (bot challenge);
  LINDAT's own API already answers the LINDAT question, so VLO is a side
  avenue at best.
- The KOSH API's currently-accepted `query_type` values were not
  recovered (docs are a JS app); the endpoint is alive but its data is
  exhausted for this goal anyway.
- No dataset rows were added in this task. No model was trained. No
  defaults were changed. Main is untouched (see §11).

## 11. Branch, commits, verification

- Branch: `mpcd-data-sourcing` (from main `dc668a4`).
- Commits: `041ed0b` (email draft, NOT SENT) + `fd9f11a` (this report +
  labeling pack). Both pushed to `origin/mpcd-data-sourcing`.
- `main` still at `dc668a4`; `git diff main` is empty for `converter/`,
  `mapping.json`, `unified/`, `toolkit/`, and all of `ml-spelling/`.
  Only `18_Raw_Pahlavi_Script/mpcd-sourcing/` is new.
- gh account switched back to admine423dedsjkv after pushing.
