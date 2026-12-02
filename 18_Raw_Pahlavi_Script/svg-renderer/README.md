# SVG renderer — Book Pahlavi as standalone SVG

Renders the converter's Mehraban output as **standalone SVG** (pure `<path>`
+ `<ellipse>`, no `<text>`, no font needed to view).

## Why

Two things the font alone cannot do:

1. **The dotted sadhe.** The printed textbook writes `c` (č/sadhe) with a dot
   below the bowl; the Mehraban font's tcheh glyph (U+0686) has no dot, and
   no glyph in the font is a bowl with a dot below (checked: full cmap, all
   four tcheh positional forms, ss02/ss03, PUA — see
   `../grading/mehraban-glyph-hunt.png`). This renderer draws the dot itself.
2. **Font-independent output.** The SVG is portable: it displays correctly
   anywhere, without the Mehraban font installed.

## How

- Input: Mehraban-codepoint text (the converter's `--target mehraban` output).
- Shaping: HarfBuzz (`uharfbuzz`) over the Mehraban font — positional forms,
  advances and ligatures come from the font's own shaping data in v1.
  The shaping step is isolated in `shape()`, so it can later be replaced by
  explicit Pahlavi joining rules (architecture item 2).
- Outlines: `fontTools` (`SVGPathPen`) reads each glyph's outline from the TTF.
- Dot: for every tcheh glyph (`u0686`, `uFB7A`–`uFB7D`) an ellipse is drawn
  under the **bowl** (the above-baseline part of the glyph), shifted right
  (`--dot-dx`, default 0.15 em) because the glyph's tail sweeps under the
  bowl centre — a dot placed there merges with the tail tip. Defaults
  (`--dot-dy 0.25`, `--dot-rx 0.085`, `--dot-ry 0.07`) were tuned visually
  against the printed page 35 (see `../grading/compare-svg-line1.png`).

## Usage

```sh
# converter -> renderer (exact spelling, translit mode)
python ../converter/translit_to_book_pahlavi.py --mode translit --target mehraban words.txt \
  | python render_svg.py -o out.svg -

# options
python render_svg.py --help
python render_svg.py --no-dot ...        # no sadhe dots
python render_svg.py --dot-dy 0.45 ...   # deeper dot
```

Needs `uharfbuzz` + `fontTools` (venv `~/workspace/venvs/v3test/`).

## Tests

```sh
python test_render_svg.py   # 6/6
```

Checks: glyph/dot counts for `hakarč` (5 paths, 1 dot), `hēč` (3 paths,
1 dot) and line 1 of page 35 (21 paths, 2 dots); no `<text>`; valid XML;
deterministic output; `--no-dot` gives zero dots; dot below the baseline.

## Known limits (v1)

- Form selection still comes from the font's shaping (HarfBuzz), not from
  Pahlavi joining rules written by us — that is the v2 step.
- The dot is placed by geometry (bowl centre + fixed shift), not by a
  per-form table; a medial tcheh has not been visually checked yet.
- The print also writes the tooth (`y`) with two dots below in some words
  (e.g. `nēvak`); v1 does not draw those — the user has not flagged them.
