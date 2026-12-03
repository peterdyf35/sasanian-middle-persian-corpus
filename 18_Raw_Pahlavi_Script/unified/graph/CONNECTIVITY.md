# Connectivity — what connects to what in the unified graph

Graph: `graph.json` / `graph.html` (Graphify 0.9.124, `--code-only`,
343 nodes · 705 edges · 15 communities · 98% EXTRACTED / 2% INFERRED).
Built 2026-12-03 from a staging copy of 30 code files; the staging copy
was deleted afterwards. **The raw `transliterate.js` was never copied into
the repo** (it contains a credential in a comment); the graph itself was
checked to contain no credential string.

## Read this first: two kinds of link

The graph only sees **static** structure (imports, calls, definitions).
The unified pipeline's real wiring is **runtime** — subprocess calls whose
target is a string, invisible to the AST. Both are listed below, and the
two kinds are never conflated:

| Kind | How verified |
|---|---|
| graph edge | Graphify AST extraction (`graph.json`), plus `graphify query` / `path` / `explain` |
| runtime link | reading the calling code + a live end-to-end run (tests in `test_unified.py`) |
| data link | a file read at runtime (mapping, lexicon, checkpoint, model) |

## Components and their origin

| Component (graph dir) | Origin | Files |
|---|---|---|
| `unified/` | **this folder** — the new orchestrator | `unified_convert.py`, `crosscheck_vyshantha.py`, `validate_pahgen.py`, `test_unified.py` |
| `converter/` | user's v3 converter (repo) | `translit_to_book_pahlavi.py`, `test_converter.py` |
| `svg-renderer/` | SVG renderer v1 (repo) | `render_svg.py`, `test_render_svg.py` |
| `ml-spelling/` | seq2seq spelling work (repo) | `train_seq2seq*.py`, `predict_v3.py`, `predict.py`, `ensemble_eval.py`, `hybrid_eval.py`, `build_dataset*.py` |
| `tokenizer/` | tokenizer prototype (repo) | `train_tokenizer.py` (the model file itself is data, not code) |
| `parsipy/` | ParsiPy v0.1 clone, MIT (work folder, not the repo) | `parsipy/*.py` |
| `vyshantha/` | Vyshantha clone, MIT (work folder, not the repo) | `transliterate.js` only |

## Runtime links (the actual pipeline — not in the graph)

| From | To | Mechanism | Verified by |
|---|---|---|---|
| `unified_convert.main()` | `converter/translit_to_book_pahlavi.py` | `run_converter()` → subprocess, system `python3`, text on stdin | Denkard end-to-end test: output byte-identical to the converter alone |
| `unified_convert.main()` | `svg-renderer/render_svg.py` | `run_svg()` → subprocess, v3test venv (uharfbuzz) | page-35 SVG test: 21 paths, 2 dots, 0 `<text>` |
| `unified_convert.ml_rewrite()` | `ml-spelling/predict_v3.py` + E2 checkpoint | subprocess, mp-lm venv (torch); beam spelling parsed from stdout | `--ml` smoke test on `kār`: 0 gaps |
| `unified_convert.run_tokenize()` | `19_Tokenizer_Prototype/mp-bpe-4000.model` | subprocess, mp-lm venv (sentencepiece) | `--tokenize` test: `drwd` → `103 3956 3945` |
| `unified_convert.signs_to_mehraban()` | `converter/mapping.json` | read + inverted at runtime | unit test: `TOOTH` → U+0639 |
| `unified_convert.ml_rewrite()` | `converter/lexicon.json` | read (words in it are skipped for ML) | `--ml` run: `ud` resolved by lexicon, not the model |
| `crosscheck_vyshantha.py` | `vyshantha-mapping.json` (work folder) + `converter/mapping.json` | read-only comparison | cross-check test: report contains the DALETH row |
| `validate_pahgen.py` | `pahgen-sample.jsonl` (work folder, outside the repo) + converter subprocess | read-only; aggregate stats only | validation test: 45/50 clean |

## Graph edges (static, from `graph.json`)

- **Unified community (18 nodes):** `main()` calls `run_converter()`,
  `run_svg()`, `ml_rewrite()`, `run_tokenize()`, `signs_to_mehraban()`;
  `signs_to_mehraban()` calls `load_mapping()` (verified with
  `graphify explain signs_to_mehraban`: degree 6, incl. the test call).
- **Converter community (25 nodes):** `convert_text()` →
  `convert_text_ex()` → `convert_word()` → `_convert_part()`; `_load_lexicon()`
  reads `lexicon.json`; `check_font()` / `check_golden()` are the font tests.
- **ML communities:** `predict_v3.main()` imports `Encoder`, `Decoder`,
  `encode`, `greedy_decode`, `beam_decode`, `signs_batched`,
  `load_lexicon` from `train_seq2seq_v3.py`; `load_lexicon()` reads both
  the converter lexicon and the huzwaresh lexicon. `ensemble_eval` /
  `hybrid_eval` call `signs_batched()` (EXTRACTED edges).
- **SVG community (5 nodes):** `main()` → `render()` → `shape()` →
  `glyph_path_and_bounds()` / `glyph_bowl_center_x()`.
- **ParsiPy community (15 nodes):** `pipeline()` → `Task`;
  `POSTagger` → `POSTaggerModel`; `p2t.get_transliteration()` →
  `oov_transliterate()`. No edge from ParsiPy to any other component —
  it is reference/audit material only, not wired into the pipeline.
- **Vyshantha community (5 nodes):** `transliterate()`, `loadBookPahlavi()`,
  `loadInscriptionalPahlavi()`, `loadAvestan()`, `openTab()`. No edge to
  any other component — it is cross-check material only.
- **Tokenizer:** `train_tokenizer.py` is a standalone script (trains the
  model); the runtime link to the model file is a data link, not a code edge.
- **Import cycles:** none detected.

## Verification queries (run 2026-12-03 on the final `graph.json`)

1. `graphify query "how does unified_convert reach the converter
   translit_to_book_pahlavi" --graph graph/graph.json`
   → BFS depth 2, 134 nodes: both endpoints found — `run_converter()` in
   `unified_convert.py` and `convert_text_ex()` / `convert_word()` /
   `convert_text()` in the converter — **but no edge between them**.
   `graphify path "run_converter" "convert_text"` confirms it:
   **"No directed path found"**. The link is the subprocess call, not a
   static edge — exactly as designed (the wrapper must not import the
   user's code).
2. `graphify query "how does predict_v3 reach the lexicon" --graph
   graph/graph.json`
   → BFS depth 2, 111 nodes: `predict_v3.main()` imports `load_lexicon`
   from `train_seq2seq_v3.py`, and `load_lexicon()` reads the converter
   lexicon **and** the huzwaresh lexicon; the converter's own
   `_load_lexicon()` is a separate loader for the same converter lexicon
   file. Verified in the source: `load_lexicon()` iterates
   `(CONV_LEXICON, LEXICON)`.

## What the graph does NOT show (honest limits)

- Subprocess orchestration (the whole pipeline) — see the runtime table.
- Data files: `mapping.json`, `lexicon.json`, checkpoints, the BPE model,
  the PahGen sample — none are code nodes.
- The Mehraban font: a binary asset, not parsed.
- Community labels are placeholders ("Community N") — no LLM backend was
  configured, so Graphify kept numeric names.
