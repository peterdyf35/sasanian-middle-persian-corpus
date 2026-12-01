#!/usr/bin/env python3
"""Bulk-download all TITUS Middle Persian HTML texts (content chunks + navigation + word indexes).
Polite: sequential, 0.5s delay, scholarly UA. Resumable via progress jsonl.
Saves to ../original/ as <slug>_<original-filename>.htm (unmodified bytes)."""
import json, os, sys, time, hashlib, urllib.request, urllib.error
from datetime import datetime, timezone
W = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS/_work")
OUT = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS/original")
BASE = "https://titus.uni-frankfurt.de/texte"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Muse-corpus-research (scholarly use; Sasanian Middle Persian digital corpus project)"}
DELAY = 1.2
links = json.load(open(os.path.join(W, "mp_links.json")))
pmap = json.load(open(os.path.join(W, "prefix_map.json")))
PROG = os.path.join(W, "download_progress.jsonl")
LOG = os.path.join(W, "download.log")
done = set()
if os.path.exists(PROG):
    for line in open(PROG):
        try:
            r = json.loads(line)
            if r.get("status") == 200:
                done.add((r["slug"], r["filename"]))
        except Exception:
            pass
logf = open(LOG, "a")
FAIL_STREAK = [0]  # consecutive non-404 failures across the whole run; abort at 15 (resumable)
def note(s):
    print(s, flush=True); logf.write(s + "\n"); logf.flush()
def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
def fetch(url, path):
    """Returns (status, size, sha256 or None). Retries 3x on exception/5xx with backoff.
    404 returns immediately (it is a legitimate end-of-range signal)."""
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
                open(path, "wb").write(body)
                return r.status, len(body), hashlib.sha256(body).hexdigest()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, 0, None
            if attempt < 3:
                time.sleep(5 * attempt); continue
            return e.code, 0, None
        except Exception as e:
            if attempt < 3:
                time.sleep(10 * attempt); continue
            return f"ERR:{type(e).__name__}:{e}", 0, None
    return "ERR:unreachable", 0, None
def record(slug, kind, filename, url, status, size, sha):
    r = {"slug": slug, "kind": kind, "filename": filename, "url": url,
         "status": status, "size_bytes": size, "sha256": sha, "retrieved_at": utcnow()}
    with open(PROG, "a") as f:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return r
note(f"START bulk download; already-done files: {len(done)}")
for item in links:
    slug, rel = item["slug"], item["rel"]
    d = rel.rsplit("/", 1)[0]
    prefix = pmap[slug]["prefix"]
    base_name = rel.rsplit("/", 1)[1]  # e.g. arda.htm
    # --- navigation files: frameset, index, x1, xx, word-index ---
    nav = [
        ("frameset", base_name),
        ("index", pmap[slug]["index"]),
        ("lookup-x1", prefix + "x1.htm"),
        ("rightframe-xx", prefix + "xx.htm"),
        ("word-index", prefix + "lex.htm"),
    ]
    for kind, orig in nav:
        fn = f"{slug}_{orig}"
        if (slug, fn) in done and os.path.exists(os.path.join(OUT, fn)):
            continue
        url = f"{BASE}/{d}/{orig}"
        st, sz, sha = fetch(url, os.path.join(OUT, fn))
        record(slug, kind, fn, url, st, sz, sha)
        note(f"{slug} {kind} {orig} -> {st} {sz}")
        time.sleep(DELAY)
    # --- content chunks: sequential probe; ONLY 404s terminate (2 consecutive).
    # Any other failure is logged and skipped WITHOUT counting toward termination;
    # after 5 consecutive non-404 errors, pause 120s (server breather) and continue.
    n, misses, got, err_streak = 1, 0, 0, 0
    while n <= 3000 and misses < 2:
        orig = f"{prefix}{n:03d}.htm"
        fn = f"{slug}_{orig}"
        if (slug, fn) in done and os.path.exists(os.path.join(OUT, fn)):
            got += 1; n += 1; misses = 0; err_streak = 0
            continue
        url = f"{BASE}/{d}/{orig}"
        st, sz, sha = fetch(url, os.path.join(OUT, fn))
        if st == 200:
            record(slug, "chunk", fn, url, st, sz, sha)
            got += 1; misses = 0; err_streak = 0; FAIL_STREAK[0] = 0
            if got % 50 == 0:
                note(f"{slug} chunks: {got} so far (n={n})")
        elif st == 404:
            record(slug, "chunk-probe-404", fn, url, st, 0, None)
            if os.path.exists(os.path.join(OUT, fn)):
                os.remove(os.path.join(OUT, fn))
            misses += 1; err_streak = 0; FAIL_STREAK[0] = 0
        else:
            record(slug, "chunk-FAILED", fn, url, st, 0, None)
            note(f"{slug} chunk {orig} FAILED status={st} (not counted toward termination)")
            err_streak += 1; FAIL_STREAK[0] += 1
            if FAIL_STREAK[0] >= 15:
                note("ABORTING RUN: 15 consecutive failures (likely rate-limiting) — resume later with the same script")
                logf.close()
                sys.exit(2)
            if err_streak >= 5:
                note(f"{slug} 5 consecutive errors — server breather 120s")
                time.sleep(120)
                err_streak = 0
            else:
                time.sleep(30)
        n += 1
        time.sleep(DELAY)
    note(f"DONE {slug}: {got} chunks (last n={n-1}, terminal misses={misses})")
note("ALL DONE")
