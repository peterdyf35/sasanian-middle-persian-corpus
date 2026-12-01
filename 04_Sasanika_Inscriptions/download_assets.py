#!/usr/bin/env python3
"""Download PDFs + photographs linked from saved Sasanika pages.
Reads /tmp/crawl_full.json and /tmp/crawl_texts_full.json.
Full-size images: prefers largest srcset URL from saved HTML.
Writes manifest_fragment.csv / failed_downloads_fragment.csv rows (append-safe).
"""
import os, re, json, csv, time, hashlib, urllib.request, urllib.error
from urllib.parse import urlparse, unquote
from datetime import datetime, timezone

BASE = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/04_Sasanika_Inscriptions")
ORIG = os.path.join(BASE, "original")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 SasanianCorpusResearchBot/1.0 (academic research; UCI Sasanika harvest for Sasanian Middle Persian corpus project)"}
LICENSE = "© UC Regents, all rights reserved (free to read only)"
DELAY = 1.0

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def fetch(url, dest, timeout=90):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200:
                return False, r.status, f"HTTP {r.status}"
            data = r.read()
    except urllib.error.HTTPError as e:
        return False, e.code, f"HTTPError {e.code}"
    except Exception as e:
        return False, 0, str(e)[:200]
    with open(dest, "wb") as f:
        f.write(data)
    return True, 200, ""

def fullsize_imgs(html_path):
    """Return list of (url) for images in entry-content, preferring largest srcset."""
    h = open(html_path, encoding="utf-8", errors="ignore").read()
    m = re.search(r'<div class="entry-content">(.*?)</div><!-- \.entry-content -->', h, re.S)
    body = m.group(1) if m else h
    out = []
    for tag in re.finditer(r'<img[^>]+>', body):
        t = tag.group(0)
        srcset = re.search(r'srcset="([^"]+)"', t)
        best = None; bestw = -1
        if srcset:
            for part in srcset.group(1).split(","):
                part = part.strip().split()
                if not part:
                    continue
                u = part[0]
                w = 0
                if len(part) > 1 and part[1].endswith("w"):
                    try: w = int(part[1][:-1])
                    except ValueError: pass
                if w >= bestw:
                    bestw = w; best = u
        src = re.search(r'\ssrc="([^"]+)"', t)
        url = best or (src.group(1) if src else None)
        if url and "yellowhori" not in url:
            out.append(url)
    return sorted(set(out))

def main():
    manifest_path = os.path.join(BASE, "manifest_fragment.csv")
    failed_path = os.path.join(BASE, "failed_downloads_fragment.csv")
    manifest_exists = os.path.exists(manifest_path)
    failed_exists = os.path.exists(failed_path)
    mf = open(manifest_path, "a", newline="", encoding="utf-8")
    ff = open(failed_path, "a", newline="", encoding="utf-8")
    mw = csv.writer(mf); fw = csv.writer(ff)
    if not manifest_exists:
        mw.writerow(["path", "sha256", "size_bytes", "source_url", "retrieved_at", "license"])
    if not failed_exists:
        fw.writerow(["inscription_id", "url", "http_status", "error", "attempted_at"])

    jobs = []  # (slug, kind, url, dest_dir, dest_name)
    for crawlfile, subdir in [("/tmp/crawl_full.json", ""), ("/tmp/crawl_texts_full.json", "texts")]:
        for line in open(crawlfile, encoding="utf-8"):
            r = json.loads(line)
            if r.get("status") != "ok":
                continue
            slug = r["slug"]
            ddir = os.path.join(ORIG, subdir) if subdir else ORIG
            html_path = os.path.join(ddir, slug + ".html")
            # PDFs
            pdfs = r.get("body_pdfs", [])
            for i, url in enumerate(pdfs):
                base = unquote(urlparse(url).path.split("/")[-1])
                if not base.lower().endswith(".pdf"):
                    base += ".pdf"
                name = f"{slug}.pdf" if len(pdfs) == 1 else f"{slug}--{base}"
                jobs.append((slug, "pdf", url, ddir, name))
            # Images (full-size via srcset)
            if os.path.exists(html_path):
                for url in fullsize_imgs(html_path):
                    base = unquote(urlparse(url).path.split("/")[-1])
                    if not base:
                        continue
                    name = f"{slug}--{base}"
                    jobs.append((slug, "img", url, ddir, name))
    print("jobs:", len(jobs), "pdfs:", sum(1 for j in jobs if j[1] == "pdf"), "imgs:", sum(1 for j in jobs if j[1] == "img"))
    ok = 0; fail = 0; skipped = 0
    for slug, kind, url, ddir, name in jobs:
        dest = os.path.join(ddir, name)
        rel = os.path.relpath(dest, BASE)
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            # already have it; ensure manifest row exists (recompute checksum cheaply)
            mw.writerow([rel, sha256(dest), os.path.getsize(dest), url, utcnow(), LICENSE])
            skipped += 1
            continue
        good, code, err = fetch(url, dest)
        time.sleep(DELAY)
        if good and os.path.getsize(dest) > 500:
            mw.writerow([rel, sha256(dest), os.path.getsize(dest), url, utcnow(), LICENSE])
            ok += 1
            print(f"OK {kind} {slug} {name} {os.path.getsize(dest)}")
        else:
            if os.path.exists(dest):
                os.remove(dest)
            fw.writerow([slug, url, code, err, utcnow()])
            fail += 1
            print(f"FAIL {kind} {slug} {url} http={code} {err}")
        mf.flush(); ff.flush()
    mf.close(); ff.close()
    print(f"done: downloaded={ok} skipped-already={skipped} failed={fail}")

if __name__ == "__main__":
    main()
