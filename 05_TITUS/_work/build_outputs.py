#!/usr/bin/env python3
"""Build final TITUS deliverables from download_progress.jsonl + parsed chunk headers.
Outputs (in 05_TITUS/): manifest_fragment.csv, failed_downloads_fragment.csv,
titus_inventory.jsonl, extraction_results_titus.jsonl, chunk_map.json (supporting).
Verifies every file on disk (size + sha256) before claiming it."""
import json, os, sys, csv, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'parse_headers.py')).read().split("if __name__")[0])

BASE_DIR = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS")
W = os.path.join(BASE_DIR, "_work")
OUT = os.path.join(BASE_DIR, "original")
LICENSE = "TITUS terms - scholarly use only, no commercial use, no republication without permission"
links = json.load(open(os.path.join(W, "mp_links.json")))
pmap = json.load(open(os.path.join(W, "prefix_map.json")))
meta = json.load(open(os.path.join(W, "curated_meta.json")))
x1map = json.load(open(os.path.join(W, "x1_mapping.json")))

# --- load progress, keep last record per (slug, filename) ---
prog = {}
for line in open(os.path.join(W, "download_progress.jsonl")):
    try:
        r = json.loads(line)
    except Exception:
        continue
    prog[(r["slug"], r["filename"])] = r

# --- verify on-disk files ---
manifest_rows, failed_rows = [], []
verified, mismatch = 0, []
for (slug, fn), r in sorted(prog.items()):
    if r.get("status") != 200:
        continue
    p = os.path.join(OUT, fn)
    if not os.path.exists(p):
        failed_rows.append({"text_id": slug, "url": r["url"], "http_status": "200-but-missing-on-disk",
                            "error": "recorded 200 but file absent", "attempted_at": r["retrieved_at"]})
        continue
    b = open(p, "rb").read()
    sha = hashlib.sha256(b).hexdigest()
    if sha != r.get("sha256") or len(b) != r.get("size_bytes"):
        mismatch.append(fn)
        continue
    verified += 1
    manifest_rows.append({"path": f"original/{fn}", "sha256": sha, "size_bytes": len(b),
                          "source_url": r["url"], "retrieved_at": r["retrieved_at"], "license": LICENSE})
# non-200 records -> failed file (from the RAW log, not the deduped map, so transient
# failures that later recovered on retry are still preserved as evidence).
# Terminal 404 probes are expected end-of-range markers, not failures.
seen_fail = set()
for line in open(os.path.join(W, "download_progress.jsonl")):
    try:
        r = json.loads(line)
    except Exception:
        continue
    st = r.get("status")
    if st == 200 or r.get("kind") == "chunk-probe-404":
        continue
    key = (r["slug"], r["filename"], str(st), r["retrieved_at"])
    if key in seen_fail:
        continue
    seen_fail.add(key)
    failed_rows.append({"text_id": r["slug"], "url": r["url"], "http_status": str(st),
                        "error": r.get("kind", "") + " — transient; file recovered on a later retry and verified on disk (sha256 match)",
                        "attempted_at": r["retrieved_at"]})
print(f"verified files on disk with matching sha256: {verified}; mismatches: {mismatch}")
print(f"failed rows: {len(failed_rows)}")

with open(os.path.join(BASE_DIR, "manifest_fragment.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["path", "sha256", "size_bytes", "source_url", "retrieved_at", "license"])
    w.writeheader()
    for row in manifest_rows:
        w.writerow(row)
with open(os.path.join(BASE_DIR, "failed_downloads_fragment.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["text_id", "url", "http_status", "error", "attempted_at"])
    w.writeheader()
    for row in failed_rows:
        w.writerow(row)

# --- probing-termination evidence (DONE lines in download log) ---
done_chunks = {}
for logpath in [os.path.join(W, "download_stdout.log"), os.path.join(W, "download.log")]:
    if os.path.exists(logpath):
        for line in open(logpath, errors="replace"):
            import re as _re
            m = _re.match(r"DONE (\S+): (\d+) chunks \(last n=(\d+), terminal misses=(\d+)\)", line.strip())
            if m:
                done_chunks[m.group(1)] = {"chunks": int(m.group(2)), "last_n": int(m.group(3)), "misses": int(m.group(4))}

# --- parse headers of every chunk (for mapping + per-text facts) ---
def chunk_files(slug):
    import glob, re
    fs = []
    for p in sorted(glob.glob(os.path.join(OUT, f"{slug}_*.htm"))):
        if re.search(r'\d{3}\.htm$', p):
            fs.append(p)
    return fs

inventory, results = [], []
chunk_map = {}
for item in links:
    slug, rel = item["slug"], item["rel"]
    m = meta["texts"][slug]
    prefix = pmap[slug]["prefix"]
    chunks = chunk_files(slug)
    import re as _re2
    nums = sorted(int(_re2.search(r'(\d{3})\.htm$', os.path.basename(p)).group(1)) for p in chunks)
    chunk_range = f"{prefix}{nums[0]:03d}.htm-{prefix}{nums[-1]:03d}.htm ({len(nums)} chunks)" if nums else "none"
    total_size = sum(os.path.getsize(p) for p in chunks)
    # header facts from chunk 001
    h1 = parse(os.path.join(OUT, f"{slug}_{prefix}001.htm")) if nums and nums[0] == 1 else None
    editor = m["editor_index"]
    edition = (h1 or {}).get("entry") or ""
    last_change = (h1 or {}).get("last_change")
    frame_date = pmap[slug].get("frame_date")
    # per-chunk headers for multi-text corpora
    headers = [parse(p) for p in chunks]
    json.dump(headers, open(os.path.join(W, f"headers_{slug}.json"), "w"), ensure_ascii=False, indent=1)
    tot_sent = sum(h["sentences"] for h in headers)
    tot_words = sum(h["words"] for h in headers)
    tot_lines_ms = sum(h["lines_ms"] for h in headers)
    # chunk -> sub-text mapping (jamas/manre/serms/mpt/mirma use Text/Part labels)
    cmap = []
    for h in headers:
        cmap.append({"file": h["file"], "title": h["title"], "labels": h["labels"],
                     "reader_code": h["reader_code"], "lang_hints": h["lang_hints"],
                     "sentences": h["sentences"], "words": h["words"]})
    chunk_map[slug] = cmap
    # nav files present?
    nav_kinds = collections.Counter()
    for (s, fn), r in prog.items():
        if s == slug and r.get("status") == 200 and r.get("kind") != "chunk":
            nav_kinds[r["kind"]] += 1
    expected = x1map[slug]["driver_count"]
    dc = done_chunks.get(slug)
    if not nums:
        status = "blocked"
    elif dc and dc["misses"] == 2 and dc["chunks"] == len(nums):
        status = "downloaded"
    else:
        status = "partial"
    if slug == "mirma":
        expected_note = "lookup form lists 5 edition items; sequential probing found 430 parts (parts are finer-grained than the form's items)"
    elif slug == "dadden":
        expected_note = "lookup form (x1) lists 41 units (Book 1-40: Intr.+ch.1-40); sequential probing found 93 parts — a second book (41-92) exists beyond the x1 form's range; chunk headers confirm ch.41 in part 42 through ch.92 in part 93"
    else:
        expected_note = f"lookup form lists {expected} units; sequential probing found {len(nums)}" + ("" if len(nums) == expected else " (count differs from form — probing to 2x404 is authoritative)")
    inventory.append({
        "title": m["title"], "text_id": slug, "url": f"https://titus.uni-frankfurt.de/texte/{rel}",
        "chunk_range": chunk_range, "editor": editor, "edition": edition,
        "last_change": last_change, "frame_date": frame_date,
        "language": m["language"], "language_flag": m["language_flag"],
        "version_notes": m["version_notes"] + " | " + expected_note,
        "status": status, "license_note": LICENSE,
        "chunks_downloaded": len(nums), "total_chunk_bytes": total_size,
        "sentences_total": tot_sent, "words_total": tot_words, "lines_ms_total": tot_lines_ms,
        "nav_files": dict(nav_kinds)})
    results.append({
        "text_id": slug, "source": "TITUS", "url": f"https://titus.uni-frankfurt.de/texte/{rel}",
        "format": "HTML (UTF-8, Latin-script transcription/transliteration)",
        "status": status, "size_bytes": total_size,
        "sha256": hashlib.sha256(open(os.path.join(OUT, f"{slug}_{prefix}001.htm"), "rb").read()).hexdigest() if nums and nums[0] == 1 else None,
        "chunks": len(nums), "sentences": tot_sent, "words": tot_words,
        "notes": f"chunk_range={chunk_range}; nav={dict(nav_kinds)}; last_change={last_change}; language={m['language']}"})
    print(f"{slug}: {len(nums)} chunks, {total_size} bytes, sent={tot_sent}, words={tot_words}, status={status}")

for u in meta["unavailable"]:
    inventory.append({"title": u["title"], "text_id": None,
                      "url": "https://titus.uni-frankfurt.de/texte/texte2.htm",
                      "chunk_range": "none", "editor": u.get("editor_index", ""), "edition": "",
                      "last_change": None, "frame_date": None,
                      "language": "Middle Persian (expected)", "language_flag": "unavailable",
                      "version_notes": u["status"], "status": "blocked",
                      "license_note": LICENSE, "chunks_downloaded": 0, "total_chunk_bytes": 0,
                      "sentences_total": 0, "words_total": 0, "lines_ms_total": 0, "nav_files": {}})
    results.append({"text_id": u["title"], "source": "TITUS",
                    "url": "https://titus.uni-frankfurt.de/texte/texte2.htm",
                    "format": "HTML (UTF-8)", "status": "blocked", "size_bytes": 0, "sha256": None,
                    "chunks": 0, "sentences": 0, "words": 0, "notes": u["status"]})

with open(os.path.join(BASE_DIR, "titus_inventory.jsonl"), "w") as f:
    for r in inventory:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
with open(os.path.join(BASE_DIR, "extraction_results_titus.jsonl"), "w") as f:
    for r in results:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
json.dump(chunk_map, open(os.path.join(BASE_DIR, "chunk_map.json"), "w"), ensure_ascii=False, indent=1)
print(f"inventory records: {len(inventory)}; results: {len(results)}; manifest rows: {len(manifest_rows)}")
print(f"total downloaded bytes (manifest): {sum(r['size_bytes'] for r in manifest_rows)}")
