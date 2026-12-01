#!/usr/bin/env python3
"""Second pass: fetch the real word-index content pages (<prefix>lx.htm) for all 28 texts.
The <prefix>lex.htm files fetched in pass 1 are framesets pointing at these.
Appends to the same download_progress.jsonl; saves as <slug>_<prefix>lx.htm in original/."""
import json, os, time, hashlib, urllib.request, urllib.error
from datetime import datetime, timezone
W = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS/_work")
OUT = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS/original")
BASE = "https://titus.uni-frankfurt.de/texte"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Muse-corpus-research (scholarly use; Sasanian Middle Persian digital corpus project)"}
links = json.load(open(os.path.join(W, "mp_links.json")))
pmap = json.load(open(os.path.join(W, "prefix_map.json")))
PROG = os.path.join(W, "download_progress.jsonl")
done = set()
for line in open(PROG):
    try:
        r = json.loads(line)
        if r.get("status") == 200:
            done.add((r["slug"], r["filename"]))
    except Exception:
        pass
def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
for item in links:
    slug, rel = item["slug"], item["rel"]
    d = rel.rsplit("/", 1)[0]
    prefix = pmap[slug]["prefix"]
    orig = prefix + "lx.htm"
    fn = f"{slug}_{orig}"
    if (slug, fn) in done and os.path.exists(os.path.join(OUT, fn)):
        print(f"{slug} lx already done", flush=True); continue
    url = f"{BASE}/{d}/{orig}"
    st, sz, sha = None, 0, None
    for attempt in (1, 2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                open(os.path.join(OUT, fn), "wb").write(body)
                st, sz, sha = r.status, len(body), hashlib.sha256(body).hexdigest()
                break
        except urllib.error.HTTPError as e:
            st = e.code
            if attempt == 1 and e.code != 404:
                time.sleep(5); continue
            break
        except Exception as e:
            st = f"ERR:{type(e).__name__}:{e}"
            if attempt == 1:
                time.sleep(5); continue
            break
    with open(PROG, "a") as f:
        f.write(json.dumps({"slug": slug, "kind": "word-index-content", "filename": fn, "url": url,
                            "status": st, "size_bytes": sz, "sha256": sha, "retrieved_at": utcnow()}, ensure_ascii=False) + "\n")
    print(f"{slug} word-index-content {orig} -> {st} {sz}", flush=True)
    time.sleep(0.5)
print("LX PASS DONE", flush=True)
