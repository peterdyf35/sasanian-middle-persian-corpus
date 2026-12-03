#!/usr/bin/env python3
"""Segment Madan 1911 Part II (Dinkard Books VI-IX, PDF pp. 1-488) into
line images + word crops for the human labeling pack.

Full-book extension of labeling-pack-dk6/build-segment.py (3 pages,
pp. 7-9). Same method, same constants:
  render 200 DPI -> global threshold (grey < 140) -> horizontal
  projection (lines) -> vertical projection inside each line (words).
  Pahlavi is right-to-left, so words are numbered from the RIGHT
  within each line. No labels are guessed: labels.jsonl ships with
  empty transliteration/spelling fields.

pp. 7-9 are NOT re-segmented: their crops and labels.jsonl rows are
copied byte-identical from labeling-pack-dk6/.

Tape: automated tape detection was tried and FAILED validation against
the known tape rects on pp. 7-9 (block-median background detector:
false positives on show-through, e.g. a 407-block region on clean
p. 10; missed the real rects). Tape is therefore NOT auto-excluded
beyond pp. 7-9. Tape-damaged words on other pages must be flagged by
the human labeler in `notes` (see README); the import step excludes
flagged rows. Pages whose word counts are outliers vs. neighbours are
flagged in summary.json.

Printed page numbers: printed = pdf_page + 466 for pp. 8-488.
Validated against the OCR text layer: 261/279 parseable running-head
numbers agree exactly; the 18 disagreements are isolated OCR digit
errors (e.g. 7112, 999, 911), never a run -- no pagination shift.
p. 7 keeps its existing printed_page string verbatim.

Book ranges (verified visually from renders: each book opens with a
large Latin title "Dinkhard Book VII/VIII/IX" on its first page, then
normal body pages with running heads): VI pp. 7-124, VII pp. 125-210,
VIII pp. 211-320, IX pp. 321-488. Row ids use dk6/dk7/dk8/dk9.
"""
import json, shutil, sys
from pathlib import Path
from collections import deque
import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[3]  # Sasanian_Middle_Persian_Corpus-fullpack
SRC = Path("/home/hatch/workspace/madan-fullpack-work/renders")  # p-001.png ...
OLD_PACK = REPO / "18_Raw_Pahlavi_Script/mpcd-sourcing/labeling-pack-dk6"
OUT = REPO / "18_Raw_Pahlavi_Script/mpcd-sourcing/labeling-pack-part2-full"

INK_THR = 140
MIN_LINE_H = 20
LINE_GAP_MERGE = 4
MIN_WORD_GAP = 14
MIN_WORD_W = 6
PAD = 8
Y_TOP = 170
Y_BOT = 1860
# Book-opening pages: Latin title block at top, body starts lower (same as p. 7).
TITLE_TOP = 360
BOOK_OPENINGS = {125, 211, 321}  # first page of Books VII, VIII, IX
# (pdf_page -> y_top override) -- filled after visual check of renders.
Y_TOP_OVERRIDE = {p: TITLE_TOP for p in BOOK_OPENINGS}

# Front matter, identified by direct inspection (pdftotext + renders):
# geometry alone cannot separate Latin front-matter from Pahlavi body
# text (the stamp/title lines are wide and normal-height), so these
# six pages are skipped explicitly, with verified reasons.
FRONT_MATTER = {
    1: "blank scan page",
    2: "blank scan page",
    3: "blank scan page",
    4: "Internet Archive digitization stamp page (Latin; no Pahlavi text)",
    5: "volume title page (Latin; no Pahlavi text)",
    6: "near-blank (stray mark only; no text lines)",
}
# End matter, identified by direct visual inspection of the render:
END_MATTER = {
    488: "library due-date slip (UCLA; Latin; no Pahlavi text)",
}

def book_of(pdf_page):
    if pdf_page <= 124:
        return "VI", "dk6"
    if pdf_page <= 210:
        return "VII", "dk7"
    if pdf_page <= 320:
        return "VIII", "dk8"
    return "IX", "dk9"

def find_bands(profile, min_h, merge_gap):
    bands, start = [], None
    for i, v in enumerate(profile):
        if v and start is None:
            start = i
        elif not v and start is not None:
            bands.append([start, i])
            start = None
    if start is not None:
        bands.append([start, len(profile)])
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] <= merge_gap:
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    return [(s, e) for s, e in merged if e - s >= min_h]

def is_body_line(x0, x1, y0, y1):
    """A Pahlavi body line: wide and normal height. Title/heading lines
    are narrow/centred or very tall; footer numbers are tiny."""
    return (x1 - x0) > 600 and 25 <= (y1 - y0) <= 70

def process_page(pdf_page):
    """Returns (records, summary_entry). summary_entry has status
    'kept' | 'skipped' | 'flagged' (flag set later in post-pass)."""
    book, prefix = book_of(pdf_page)
    printed = str(pdf_page + 466) if pdf_page >= 8 else ""
    path = SRC / f"p-{pdf_page:03d}.png"
    im = Image.open(path).convert("L")
    a = np.asarray(im)
    ink = a < INK_THR
    H, W = ink.shape
    y_top = Y_TOP_OVERRIDE.get(pdf_page, Y_TOP)
    x0, x1 = 90, W - 70
    rows = ink[y_top:Y_BOT, x0:x1].sum(axis=1) > 40
    lines = find_bands(rows, MIN_LINE_H, LINE_GAP_MERGE)
    # body-line test on full line widths
    body_lines = []
    for (ry0, ry1) in lines:
        ly0, ly1 = y_top + ry0 - 4, y_top + ry1 + 4
        band = ink[ly0:ly1, x0:x1]
        cols = band.sum(axis=0) > 0
        words = find_bands(cols, MIN_WORD_W, 0)
        if words:
            wx0 = x0 + min(w[0] for w in words)
            wx1 = x0 + max(w[1] for w in words)
            if is_body_line(wx0, wx1, ly0, ly1):
                body_lines.append((ry0, ry1))
    if not body_lines:
        if not lines:
            reason = "blank (no ink lines)"
        else:
            widths = []
            for (ry0, ry1) in lines:
                ly0, ly1 = y_top + ry0 - 4, y_top + ry1 + 4
                band = ink[ly0:ly1, x0:x1]
                cols = band.sum(axis=0) > 0
                ws = find_bands(cols, MIN_WORD_W, 0)
                if ws:
                    widths.append(max(w[1] for w in ws) - min(w[0] for w in ws))
            reason = (f"no Pahlavi body line ({len(lines)} non-body line(s), "
                      f"max line width {max(widths) if widths else 0}px "
                      f"-- title/front-matter/header-only)")
        return [], {"pdf_page": pdf_page, "printed_page": printed,
                    "book": book, "status": "skipped", "reason": reason,
                    "lines": 0, "words": 0, "excluded_tape_damaged": 0}
    page_dir = OUT / f"p{pdf_page:03d}"
    (page_dir / "words").mkdir(parents=True, exist_ok=True)
    (page_dir / "lines").mkdir(parents=True, exist_ok=True)
    records = []
    debug = im.convert("RGB")
    draw = ImageDraw.Draw(debug)
    for li, (ry0, ry1) in enumerate(lines, start=1):
        ly0, ly1 = y_top + ry0 - 4, y_top + ry1 + 4
        band = ink[ly0:ly1, x0:x1]
        cols = band.sum(axis=0) > 0
        words = find_bands(cols, MIN_WORD_W, 0)
        merged = []
        for w in words:
            if merged and w[0] - merged[-1][1] < MIN_WORD_GAP:
                merged[-1][1] = w[1]
            else:
                merged.append(list(w))
        words = [(s, e) for s, e in merged if e - s >= MIN_WORD_W]
        line_im = im.crop((x0, ly0, x1, ly1))
        line_im.save(page_dir / "lines" / f"{prefix}-p{pdf_page:03d}-l{li:02d}.png")
        words_rtl = sorted(words, key=lambda w: -w[0])
        for wi, (wx0, wx1) in enumerate(words_rtl, start=1):
            ax0, ax1 = x0 + wx0, x0 + wx1
            rect = (ax0, ly0, ax1, ly1)
            wid = f"{prefix}-p{pdf_page:03d}-l{li:02d}-w{wi:02d}"
            crop = im.crop((max(0, ax0 - PAD), max(0, ly0 - PAD),
                            min(W, ax1 + PAD), min(H, ly1 + PAD)))
            crop.save(page_dir / "words" / f"{wid}.png")
            draw.rectangle(rect, outline=(0, 180, 0), width=2)
            records.append({
                "id": wid,
                "image": f"p{pdf_page:03d}/words/{wid}.png",
                "line_image": f"p{pdf_page:03d}/lines/{prefix}-p{pdf_page:03d}-l{li:02d}.png",
                "source": "Madan 1911, Dinkard Part II (Books VI-IX)",
                "pdf_page": pdf_page,
                "printed_page": printed,
                "line": li,
                "word_in_line_rtl": wi,
                "bbox_px_200dpi": [ax0, ly0, ax1, ly1],
                "transliteration": "",
                "spelling": "",
                "notes": "",
            })
    debug.save(Path("/home/hatch/workspace/madan-fullpack-work/debug") / f"debug-p{pdf_page:03d}.png")
    return records, {"pdf_page": pdf_page, "printed_page": printed,
                     "book": book, "status": "kept",
                     "lines": len(lines), "words": len(records),
                     "excluded_tape_damaged": 0}

def contact_sheet(page_dir, records):
    thumbs = []
    for r in records:
        im = Image.open(OUT / r["image"]).convert("L")
        w, h = im.size
        scale = 220 / max(w, 1)
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))))
        thumbs.append((r["id"], im))
    if not thumbs:
        return
    cell_w, cell_h = 240, 110
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "white")
    d = ImageDraw.Draw(sheet)
    for i, (wid, im) in enumerate(thumbs):
        cx, cy = (i % cols) * cell_w, (i // cols) * cell_h
        sheet.paste(im.convert("RGB"), (cx + 10, cy + 22))
        d.text((cx + 8, cy + 4), wid, fill="black")
    sheet.save(page_dir / "contact-sheet.png")

def copy_old_pages():
    """pp. 7-9 byte-identical from labeling-pack-dk6."""
    old_labels = [json.loads(l) for l in
                  open(OLD_PACK / "labels.jsonl", encoding="utf-8")]
    old_summary = json.load(open(OLD_PACK / "summary.json", encoding="utf-8"))
    for p in (7, 8, 9):
        src = OLD_PACK / f"p{p:03d}"
        dst = OUT / f"p{p:03d}"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
    recs = [r for r in old_labels]
    entries = []
    for s in old_summary["pages"]:
        entries.append({"pdf_page": s["pdf_page"],
                        "printed_page": s["printed_page"], "book": "VI",
                        "status": "kept", "lines": s["lines"],
                        "words": s["words"],
                        "excluded_tape_damaged": s["excluded_tape_damaged"]})
    return recs, entries

def main():
    only = [int(x) for x in sys.argv[1:]] or None  # pilot: page numbers
    OUT.mkdir(parents=True, exist_ok=True)
    # Clean previous generated output (pilot leftovers); never touch the
    # builder script or README.md in this directory.
    for old in OUT.glob("p[0-9][0-9][0-9]"):
        shutil.rmtree(old)
    for old in ("labels.jsonl", "summary.json"):
        (OUT / old).unlink(missing_ok=True)
    all_records, summary = [], []
    old_recs, old_entries = copy_old_pages()
    all_records.extend(old_recs)
    summary.extend(old_entries)
    print("pp. 7-9 copied verbatim:", len(old_recs), "words")
    pages = only or list(range(1, 489))
    for pdf_page in pages:
        if pdf_page in (7, 8, 9):
            continue
        if pdf_page in FRONT_MATTER or pdf_page in END_MATTER:
            book, _ = book_of(pdf_page)
            reason = FRONT_MATTER.get(pdf_page) or END_MATTER[pdf_page]
            summary.append({"pdf_page": pdf_page,
                            "printed_page": "",
                            "book": book, "status": "skipped",
                            "reason": reason,
                            "lines": 0, "words": 0,
                            "excluded_tape_damaged": 0})
            print(f"p{pdf_page:03d}: skipped -- {reason}",
                  flush=True)
            continue
        recs, entry = process_page(pdf_page)
        if entry["status"] == "kept":
            page_recs = [r for r in recs]
            contact_sheet(OUT / f"p{pdf_page:03d}", page_recs)
            all_records.extend(page_recs)
        summary.append(entry)
        print(f"p{pdf_page:03d} ({entry['book']} printed {entry['printed_page']}): "
              f"{entry['status']} lines={entry['lines']} words={entry['words']}",
              flush=True)
    # outlier flagging: words vs rolling median of neighbours (+-5 kept pages)
    kept = [e for e in summary if e["status"] == "kept"]
    by_page = {e["pdf_page"]: e for e in kept}
    for e in kept:
        neigh = [by_page[p]["words"] for p in
                 range(e["pdf_page"] - 5, e["pdf_page"] + 6)
                 if p in by_page and p != e["pdf_page"]]
        if not neigh:
            continue
        med = sorted(neigh)[len(neigh) // 2]
        if med > 0 and (e["words"] < 0.4 * med or e["words"] > 1.6 * med):
            e["flag"] = (f"word-count outlier: {e['words']} words vs "
                         f"neighbours median {med} -- needs visual check")
        elif e["lines"] < 8 and e["words"] < 60:
            e["flag"] = (f"few lines/words ({e['lines']} lines, {e['words']} "
                         f"words) -- visual check recommended")
    summary.sort(key=lambda e: e["pdf_page"])
    # Sort rows by (pdf_page, line, word_in_line_rtl) ascending -- this
    # reproduces the old pack's row order exactly for pp. 7-9, so those
    # rows stay byte-identical. (Do NOT sort word_in_line_rtl descending.)
    all_records.sort(key=lambda r: (r["pdf_page"], r["line"], r["word_in_line_rtl"]))
    with open(OUT / "labels.jsonl", "w", encoding="utf-8") as f:
        for r in all_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    total = sum(e["words"] for e in summary if e["status"] == "kept")
    with open(OUT / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"pages": summary, "total_words": total,
                   "notes": [
                       "printed = pdf_page + 466 for pp. 8-488 (validated: "
                       "261/279 OCR running-head numbers agree; 18 isolated "
                       "OCR digit errors, no pagination shift). p. 7 keeps "
                       "its existing printed_page string.",
                       "Tape auto-detection failed validation (see builder "
                       "docstring); tape words beyond pp. 7-9 are NOT "
                       "pre-excluded -- labeler flags damage in notes.",
                       "Book ranges: VI pp. 7-124, VII pp. 125-210, "
                       "VIII pp. 211-320, IX pp. 321-488.",
                   ]}, f, ensure_ascii=False, indent=1)
    print("TOTAL words:", total)

if __name__ == "__main__":
    main()
