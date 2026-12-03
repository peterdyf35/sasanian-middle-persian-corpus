# Licences

Every source the unified converter touches, with its licence and link.
Anything marked **open** is a blocker for redistribution until resolved.

| Source | Licence | Link / location | Note |
|---|---|---|---|
| Converter v3 (`../converter/`, incl. `mapping.json`, `lexicon.json`) | user's own code (repo licence applies) | `18_Raw_Pahlavi_Script/converter/` | never modified by this folder |
| SVG renderer (`../svg-renderer/`) | repo licence applies | `18_Raw_Pahlavi_Script/svg-renderer/` | never modified |
| ML spelling (`../ml-spelling/`) | repo licence applies | `18_Raw_Pahlavi_Script/ml-spelling/` | checkpoints + KOSH-derived pairs; KOSH data is dictionary evidence, not copied text |
| Tokenizer (`19_Tokenizer_Prototype/`) | repo licence applies | `19_Tokenizer_Prototype/` | model trained on TITUS transliteration |
| Mehraban Book Pahlavi font | **OPEN CONFLICT — GPL-3.0 (repo `LICENSE` file) vs CC BY-ND 4.0 (font name table, ID 14)** | https://github.com/rosettatype/mehraban-book-pahlavi | The font file says GPL-3.0; the font's own name table points to https://creativecommons.org/licenses/by-nd/4.0/. Do not ship anything bundling the font until this is clarified. The converter's `font/` copy is used for rendering and cmap checks only. |
| Vyshantha `latinpahlavitransliterate` | MIT (Copyright (c) 2024 Simha) | https://github.com/Vyshantha/latinpahlavitransliterate | Only the cleaned mapping table (`vyshantha-mapping.json`, outside the repo) is used, for cross-checking. The raw `transliterate.js` is NOT copied into the repo (it contains a credential in a comment, which was never copied or used). |
| ParsiPy v0.1 | MIT (Copyright (c) 2025 OpenSciLab) | https://github.com/openscilab/parsipy | Audited statically; no code or data copied into the repo. Paper: arXiv:2503.17810. |
| PahGen / Parsig-English dataset | **UNDECLARED — no licence in the HF card or README** | https://huggingface.co/datasets (PahGen train parquet) | No PahGen data file is committed to this repo. The 50-pair sample lives outside the repo and only aggregate statistics are reported. Use is validation-only until a licence is declared. |
| KOSH / MPCD dictionary API | public access without a key (tested 2026-12-03: HTTP 200); no formal API licence stated | https://kosh.uni-koeln.de/mpcd/ | Used as the spelling authority for lexicon entries. Handbooks: **no licence stated — no handbook images are copied**. |
| Pandey proposal (Unicode) | proposal document (not a licence) | Pandey 2024, §5/§6.1 | Sign identities / codepoint proposals only; consulted, not copied. |
| MacKenzie transliteration | scholarly convention (not a licence) | MacKenzie, *A Concise Pahlavi Dictionary* | Transliteration scheme used by the converter. |
| Graphify (graph tool) | see Graphify upstream | https://github.com/graphifyy/graphifyy | Used to build `graph/`; no Graphify code is vendored. |
