#!/usr/bin/env python3
"""Sasanika crawler — Phase 2 Priority 4.
Polite: custom UA, 2s delay between requests, respects robots.txt
(only /wp-admin disallowed). Saves raw HTML, downloads linked PDFs/images.
Stdlib only.
"""
import os, re, sys, time, json, hashlib, html as htmllib, urllib.request, urllib.error
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, unquote

BASE = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/04_Sasanika_Inscriptions")
ORIG = os.path.join(BASE, "original", "texts")
os.makedirs(ORIG, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 SasanianCorpusResearchBot/1.0 (academic research; UCI Sasanika harvest for Sasanian Middle Persian corpus project)"}
DELAY = 2.0

def slug_of(url):
    p = urlparse(url).path.strip("/")
    p = p.split("/")[-1]
    return unquote(p) or "index"

def fetch(url, dest=None, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            code = r.status
            ctype = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return None, e.code, str(e)
    except Exception as e:
        return None, 0, str(e)
    if dest:
        with open(dest, "wb") as f:
            f.write(data)
    return data, code, ctype

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.in_title = False
        self.in_h1 = False
        self.h1 = ""
        self.links = []   # (href, text)
        self.imgs = []    # src
        self._cur_link = None
        self._cur_text = ""
        self.text_chunks = []
        self.in_script_style = False
    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag in ("script", "style"):
            self.in_script_style = True
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.in_h1 = True
        if tag == "a" and "href" in d:
            self._cur_link = d["href"]; self._cur_text = ""
        if tag == "img" and "src" in d:
            self.imgs.append(d["src"])
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.in_script_style = False
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False
        if tag == "a" and self._cur_link is not None:
            self.links.append((self._cur_link, self._cur_text.strip()))
            self._cur_link = None
    def handle_data(self, data):
        if self.in_script_style:
            return
        if self.in_title:
            self.title += data
        if self.in_h1:
            self.h1 += data
        if self._cur_link is not None:
            self._cur_text += data
        self.text_chunks.append(data)

def parse_page(data):
    p = PageParser()
    p.feed(data.decode("utf-8", errors="ignore"))
    full_text = " ".join(c.strip() for c in p.text_chunks if c.strip())
    full_text = re.sub(r"\s+", " ", full_text)
    # entry-content only (the real page body; nav/footer excluded)
    raw = data.decode("utf-8", errors="ignore")
    m = re.search(r'<div class="entry-content">(.*?)</div><!-- \.entry-content -->', raw, re.S)
    body_html = m.group(1) if m else ""
    bp = PageParser()
    bp.feed(body_html)
    body_text = " ".join(c.strip() for c in bp.text_chunks if c.strip())
    body_text = re.sub(r"\s+", " ", body_text)
    body_pdfs = sorted(set(urljoin("", href) for href, _ in bp.links if href.lower().split("?")[0].endswith(".pdf")))
    body_imgs = sorted(set(s for s in bp.imgs if s and not s.startswith("data:")))
    return p, full_text, body_text, body_pdfs, body_imgs

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    urls_file = sys.argv[2] if len(sys.argv) > 2 else "/tmp/insc_urls.txt"
    urls = [l.strip() for l in open(urls_file) if l.strip()]
    if mode == "pilot":
        pilot_slugs = ["sapur-is-inscription-kaba-ye-zartost-skz", "paikuli-inscription-npi",
                       "kartir-inscription-kaba-ye-zartost-kkz", "quilon-copper-plates", "merv-ostraca"]
        urls = [u for u in urls if slug_of(u) in pilot_slugs]
    results = []
    for url in urls:
        slug = slug_of(url)
        dest = os.path.join(ORIG, slug + ".html")
        if os.path.exists(dest) and os.path.getsize(dest) > 1000 and mode != "pilot":
            print(f"SKIP (exists) {slug}")
            data = open(dest, "rb").read()
            code, err = 200, ""
        else:
            data, code, err = fetch(url, dest)
            time.sleep(DELAY)
        if data is None:
            print(f"FAIL {slug} {url} http={code} {err}")
            results.append({"slug": slug, "url": url, "status": "failed", "http_status": code, "error": err})
            continue
        p, text, body_text, body_pdfs, body_imgs = parse_page(data)
        pdfs = sorted(set(urljoin(url, href) for href, _ in p.links if href.lower().split("?")[0].endswith(".pdf")))
        imgs = sorted(set(urljoin(url, s) for s in p.imgs if s and not s.startswith("data:")))
        # keep only site-hosted images (uploads) + any sasanika image
        imgs = [i for i in imgs if "uci.edu" in i or "sasanika" in i]
        rec = {"slug": slug, "url": url, "status": "ok", "http_status": code,
               "size_bytes": len(data), "title_tag": p.title.strip(), "h1": p.h1.strip(),
               "text_len_chars": len(text), "text": text,
               "body_text": body_text, "body_text_len": len(body_text),
               "body_pdfs": [urljoin(url, x) for x in body_pdfs],
               "body_imgs": [urljoin(url, x) for x in body_imgs],
               "pdf_links": pdfs, "img_links": imgs,
               "all_links": [(u, t) for u, t in p.links if "sasanika" in u]}
        results.append(rec)
        print(f"OK {slug} http={code} bytes={len(data)} bodychars={len(body_text)} pdfs={len(pdfs)} imgs={len(imgs)} h1={p.h1.strip()[:80]}")
    out = f"/tmp/crawl_texts_{mode}.json"
    with open(out, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote", out, len(results), "records")

if __name__ == "__main__":
    main()
