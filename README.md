# Sasanian Middle Persian Digital Corpus

A research-grade, traceable digital corpus of Sasanian-era Middle Persian
(Parsig / Pārsīg) and closely related historical Middle Persian materials,
built for continued pretraining, fine-tuning, translation, and linguistic
analysis. Accuracy, provenance, and legal usability come before raw size.

> **Status (2026-12-02): Phase 2 in progress.** OpenAMPD (152/152 documents),
> Sasanika, and the MPCD access investigation are complete. TITUS extraction
> is still syncing — a follow-up push will add its final manifests. No model
> training has started.

## Clean vs. raw ("dirty") data

Sources are segregated by verification and licensing status, not just by origin:

| Category | Meaning | Contents |
|---|---|---|
| **Clean** | Verified live, openly licensed, structured/parsed | `03_OpenAMPD/` (CC BY-NC-SA 4.0; 152 docs, TEI XML + HTML + metadata), `01_Source_Inventory/`, all manifests, reports, and scripts in this repo |
| **Raw / dirty** | Original downloads as received; unverified, or restricted/unclear licence — kept segregated, never mixed into the clean set | `02_MPCD/` (corpus behind an anti-bot wall; only public papers + access report), `04_Sasanika_Inscriptions/` (© UC Regents, no licence stated), `05_TITUS/` (scholarly use only, **no commercial use**) |

Rules that govern this repo (from the project spec):

- Never fabricate texts, metadata, or references. Unknown fields stay `null`/`unknown`.
- Never mix transliteration, transcription, and reconstructed pronunciation.
- Never treat machine-generated OCR as verified ground truth.
- Never assume ancient material makes a modern edition, translation, or
  photograph public domain. Each asset's licence is evaluated separately.
- For restricted material, the inventory, metadata, source URL, and checksums
  are published so the download is reproducible — the content itself stays in
  its segregated folder with its licence stated.

## Per-source licences (as observed 2026-12-01/02)

| Source | Licence / terms | Content in this repo |
|---|---|---|
| OpenAMPD | CC BY-NC-SA 4.0 | Full: 152 docs (XML + HTML + metadata) |
| TITUS | Scholarly use only, no commercial use | Full HTML texts, segregated under `05_TITUS/` |
| Sasanika | © UC Regents, no licence stated | Inscription pages + inventory, segregated under `04_Sasanika_Inscriptions/` |
| MPCD | Unknown / not observed | Access investigation + 2 public papers only; corpus not downloadable |
| ParsiPy | MIT (tool, not a dataset) | Static review only; live install/run blocked in this environment |

## Structure

```
Sasanian_Middle_Persian_Corpus/
├── README.md                          # this file
├── 00_Project_Documentation/          # methodology, scope, collection log, ParsiPy test
├── 01_Source_Inventory/               # sources.jsonl / sources.csv / source_evaluation.md
├── 02_MPCD/                           # MPCD access investigation + public papers
├── 03_OpenAMPD/                       # CLEAN — 152 documents (original/ + manifests)
├── 04_Sasanika_Inscriptions/          # RAW — inscription crawl + inventory
├── 05_TITUS/                          # RAW — Middle Persian HTML texts
├── 06_Additional_Text_Collections/    # (planned)
├── 07_Dictionaries/                   # (planned)
├── 08_Grammar/                        # (planned)
├── 09_Parallel_Texts/                 # (planned)
├── 10_Manuscript_Images/              # (planned)
├── 11_OCR_Dataset/                    # (planned)
├── 12_NLP_Annotations/                # (planned)
├── 13_Processed_Datasets/             # (planned)
├── 14_Licensing/                      # (planned — licensing_manifest.csv)
├── 15_Quality_Control/                # (planned)
└── 16_Training_Exports/               # (planned — NOT started)
```

Each downloaded file is recorded with SHA-256, size, source URL, retrieval
timestamp, and licence in its source folder's manifest. Originals are never
overwritten by processed versions.

## Reproduce

Every source folder documents its own extraction procedure
(`extraction_results_*.jsonl`, `manifest_fragment.csv`,
`failed_downloads_fragment.csv`). Consolidated manifests
(`downloaded_files_manifest.csv`, `licensing_manifest.csv`,
`technical_extraction_report.md`, `dataset_statistics.json`) land at the
project root when Phase 2 reconciliation finishes.

## Scope

Middle Persian (Parsig), Sasanian period (224–651 CE) plus post-Sasanian
witnesses that preserve older forms. Manichaean and inscriptional Middle
Persian are separate subcorpora. Parthian is a separate comparative corpus.
Old Persian and Avestan are excluded from core training data. New Persian is
used only for modern translations.
