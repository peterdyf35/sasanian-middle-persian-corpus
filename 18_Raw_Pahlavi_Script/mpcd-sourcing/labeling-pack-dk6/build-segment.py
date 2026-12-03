#!/usr/bin/env python3
"""Segment Madan 1911 Part II (Dinkard Book VI opening, PDF pp. 7-9) into
line images + word crops for the human labeling pack.

Method: global threshold -> horizontal projection (lines) -> vertical
projection inside each line (words). Pahlavi is right-to-left, so words
are numbered from the RIGHT within each line. No labels are guessed:
labels.jsonl ships with empty transliteration/spelling fields.

Tape-repair regions (seen on the scans) are masked: words overlapping
them are EXCLUDED from the pack and counted, not silently kept.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SRC = Path("/tmp/madan-pack")
OUT = Path("/tmp/madan-pack/out")
INK_THR = 140          # dark print ink only; ghost text / tape / paper are lighter          # gray < 175 counts as ink
MIN_LINE_H = 20        # px at 200 dpi
LINE_GAP_MERGE = 4    # merge line bands separated by < 10 px
MIN_WORD_GAP = 14      # px: vertical-ink gap that splits words
MIN_WORD_W = 6         # px
PAD = 8

# (pdf_page, printed_page, y_text_top, y_text_bottom, tape_rects, mask_rects)
# mask_rects: non-text ink forced off before line detection (page numbers, stamps)
PAGES = [
    ("007", "60 (title page; volume pagination 474 follows on p.008)", 360, 1820,
     [(1070, 1030, 1279, 1923)], [(100, 1785, 280, 1845)]),
    ("008", "474", 170, 1860,
     [(1130, 1780, 1279, 1923)], []),
    ("009", "475", 170, 1860,
     [(800, 1370, 1279, 1570)], []),
]

def load_ink(path):
    im = Image.open(path).convert("L")
    a = np.asarray(im)
    return (a < INK_THR), im

def find_bands(profile, min_h, merge_gap):
    """profile: 1D bool array; return list of (start, end) bands."""
    bands, start = [], None
    for i, v in enumerate(profile):
        if v and start is None:
            start = i
        elif not v and start is not None:
            bands.append([start, i])
            start = None
    if start is not None:
        bands.append([start, len(profile)])
    # merge bands separated by small gaps
    merged = []
    for b in bands:
        if merged and b[0] - merged[-1][1] <= merge_gap:
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    return [(s, e) for s, e in merged if e - s >= min_h]

def overlaps(rect, words_rect):
    x0, y0, x1, y1 = rect
    wx0, wy0, wx1, wy1 = words_rect
    return not (wx1 < x0 or wx0 > x1 or wy1 < y0 or wy0 > y1)

def process_page(pdf_page, printed, y_top, y_bot, tapes, masks):
    ink, im = load_ink(SRC / f"p2-{pdf_page}.png")
    H, W = ink.shape
    for (mx0, my0, mx1, my1) in masks:
        ink[my0:my1, mx0:mx1] = False
    # text block x-range: full width minus margins
    x0, x1 = 90, W - 70
    rows = ink[y_top:y_bot, x0:x1].sum(axis=1) > 40
    lines = find_bands(rows, MIN_LINE_H, LINE_GAP_MERGE)
    page_dir = OUT / f"p{pdf_page}"
    (page_dir / "words").mkdir(parents=True, exist_ok=True)
    (page_dir / "lines").mkdir(parents=True, exist_ok=True)
    records, excluded = [], 0
    debug = im.convert("RGB")
    draw = ImageDraw.Draw(debug)
    for li, (ry0, ry1) in enumerate(lines, start=1):
        ly0, ly1 = y_top + ry0 - 4, y_top + ry1 + 4
        band = ink[ly0:ly1, x0:x1]
        cols = band.sum(axis=0) > 0
        words = find_bands(cols, MIN_WORD_W, 0)
        # split on gaps >= MIN_WORD_GAP: find_bands with merge_gap=0
        # already splits on any zero column; re-merge tiny gaps:
        merged = []
        for w in words:
            if merged and w[0] - merged[-1][1] < MIN_WORD_GAP:
                merged[-1][1] = w[1]
            else:
                merged.append(list(w))
        words = [(s, e) for s, e in merged if e - s >= MIN_WORD_W]
        # save line image
        line_im = im.crop((x0, ly0, x1, ly1))
        line_im.save(page_dir / "lines" / f"dk6-p{pdf_page}-l{li:02d}.png")
        # words numbered right-to-left
        words_rtl = sorted(words, key=lambda w: -w[0])
        for wi, (wx0, wx1) in enumerate(words_rtl, start=1):
            ax0, ax1 = x0 + wx0, x0 + wx1
            rect = (ax0, ly0, ax1, ly1)
            wid = f"dk6-p{pdf_page}-l{li:02d}-w{wi:02d}"
            if any(overlaps(t, rect) for t in tapes):
                excluded += 1
                draw.rectangle(rect, outline=(255, 0, 0), width=3)
                continue
            crop = im.crop((max(0, ax0 - PAD), max(0, ly0 - PAD),
                            min(W, ax1 + PAD), min(H, ly1 + PAD)))
            crop.save(page_dir / "words" / f"{wid}.png")
            draw.rectangle(rect, outline=(0, 180, 0), width=2)
            records.append({
                "id": wid,
                "image": f"p{pdf_page}/words/{wid}.png",
                "line_image": f"p{pdf_page}/lines/dk6-p{pdf_page}-l{li:02d}.png",
                "source": "Madan 1911, Dinkard Part II (Books VI-IX)",
                "pdf_page": int(pdf_page),
                "printed_page": printed,
                "line": li,
                "word_in_line_rtl": wi,
                "bbox_px_200dpi": [ax0, ly0, ax1, ly1],
                "transliteration": "",
                "spelling": "",
                "notes": "",
            })
    debug.save(OUT / f"debug-p{pdf_page}.png")
    return records, len(lines), excluded

def contact_sheet(page_dir, records):
    """One grid image per page: word crops with ids (for quick review)."""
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

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_records, summary = [], []
    for pdf_page, printed, y_top, y_bot, tapes, masks in PAGES:
        recs, n_lines, n_excl = process_page(pdf_page, printed, y_top, y_bot, tapes, masks)
        contact_sheet(OUT / f"p{pdf_page}", recs)
        summary.append({"pdf_page": int(pdf_page), "printed_page": printed,
                        "lines": n_lines, "words": len(recs),
                        "excluded_tape_damaged": n_excl})
        all_records.extend(recs)
        print(f"p{pdf_page} (printed {printed}): {n_lines} lines, "
              f"{len(recs)} words, {n_excl} excluded (tape)")
    with open(OUT / "labels.jsonl", "w", encoding="utf-8") as f:
        for r in all_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT / "summary.json", "w", encoding="utf-8") as f:
        json.dump({"pages": summary, "total_words": len(all_records)},
                  f, ensure_ascii=False, indent=1)
    print("TOTAL words:", len(all_records))

if __name__ == "__main__":
    main()
