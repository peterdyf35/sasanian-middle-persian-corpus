#!/usr/bin/env python3
"""Pārsīg Database full extraction (read-only).

Walks the site's own API the way its React frontend does:
  surf/allbookgroups/{lang}
  surf/bookgroupsbook/{group}/{lang}
  surf/bookschapter/{book}/{lang}
  surf/chaptersparagraph/{chapter}
  surf/paragraph/{book}/{chapter}/{item}
  persiansurf/bookversionbook/{book}
  persiansurf/paragraph/{book}/{chapter}/{version}

Auth: the site's own public client credential, read at runtime from the
public JS bundle (local copy in this folder). The credential value is never
hardcoded here and never printed in logs.

Storage (resumable: existing non-empty files are skipped):
  <out>/catalog/groups.json
  <out>/catalog/books_<group>.json
  <out>/catalog/chapters_<book>.json
  <out>/catalog/items_<chapter>.json
  <out>/catalog/versions_<book>.json
  <out>/raw/<group>/<book>/<chapter>__<item>.json          (surf/paragraph)
  <out>/raw_fa/<group>/<book>/<chapter>__<version>.json     (persiansurf/paragraph)
  <out>/manifest.json   (counts + failures)
  <out>/run.log

Usage:
  python3 extract_parsig.py --probe            # one group/book/chapter, print shapes
  python3 extract_parsig.py                    # full run (resumable)
  python3 extract_parsig.py --out DIR --sleep 0.7
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import requests

BASE = "https://mpdb.parsigdatabase.com/"
LANG = "fa"
BUNDLE = Path(__file__).resolve().parent / "main.js"
DEFAULT_OUT = Path(__file__).resolve().parent / "extracted"
SLEEP = 0.7
TIMEOUT = 60
RETRIES = 3


def get_token() -> str:
    """Read the site's public client credential from its JS bundle."""
    text = BUNDLE.read_text(errors="ignore")
    m = re.search(r"Basic [A-Za-z0-9+/=]{20,}", text)
    if not m:
        raise SystemExit(f"no Basic token found in {BUNDLE}")
    return m.group(0)


class Client:
    def __init__(self, token: str, sleep: float):
        self.s = requests.Session()
        self.s.headers.update(
            {
                "Authorization": token,
                "Accept": "application/json",
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
            }
        )
        self.sleep = sleep
        self.failures = []

    def get(self, path: str):
        """GET path (relative to BASE). Returns parsed JSON or None on failure.

        Aborts the whole run on 401/403 (auth broken); records and returns
        None for other failures after retries.
        """
        url = BASE + path
        for attempt in range(RETRIES):
            try:
                r = self.s.get(url, timeout=TIMEOUT)
            except requests.RequestException as e:
                print(f"  [retry {attempt+1}] {path}: {e}", flush=True)
                time.sleep(2 * (attempt + 1))
                continue
            if r.status_code in (401, 403):
                raise SystemExit(
                    f"AUTH FAILED {r.status_code} on {path} — stopping. "
                    "The site credential may have changed; re-fetch main.js."
                )
            if r.status_code == 429 or r.status_code >= 500:
                print(
                    f"  [retry {attempt+1}] {path}: HTTP {r.status_code}",
                    flush=True,
                )
                time.sleep(5 * (attempt + 1))
                continue
            try:
                r.raise_for_status()
            except requests.HTTPError as e:
                print(f"  [fail] {path}: {e}", flush=True)
                self.failures.append({"path": path, "error": str(e)})
                return None
            time.sleep(self.sleep)
            try:
                return r.json()
            except ValueError:
                print(f"  [fail] {path}: non-JSON response", flush=True)
                self.failures.append({"path": path, "error": "non-JSON"})
                return None
        print(f"  [fail] {path}: retries exhausted", flush=True)
        self.failures.append({"path": path, "error": "retries exhausted"})
        return None


def save_json(path: Path, data) -> bool:
    """Save JSON; return False if a non-empty file already exists (resume)."""
    if path.exists() and path.stat().st_size > 0:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return True


def describe(data, label: str, depth: int = 0):
    """Print a short shape summary of a response (never prints secrets)."""
    if isinstance(data, list):
        print(f"  {label}: list[{len(data)}]", flush=True)
        if data and isinstance(data[0], dict):
            print(f"    keys: {sorted(data[0].keys())}", flush=True)
            print(
                "    first: "
                + json.dumps(data[0], ensure_ascii=False)[:400],
                flush=True,
            )
    elif isinstance(data, dict):
        print(f"  {label}: dict keys: {sorted(data.keys())}", flush=True)
        print(
            "    " + json.dumps(data, ensure_ascii=False)[:400], flush=True
        )
    else:
        print(f"  {label}: {type(data).__name__}: {str(data)[:200]}", flush=True)


def probe(client: Client):
    print("== PROBE ==", flush=True)
    groups = client.get(f"surf/allbookgroups/{LANG}")
    if groups is None:
        raise SystemExit("probe failed at allbookgroups")
    describe(groups, "groups")
    g = groups[0]
    gcode = g.get("Code")
    print(f"first group Code={gcode!r} Name={g.get('Name')!r}", flush=True)
    books = client.get(f"surf/bookgroupsbook/{gcode}/{LANG}")
    describe(books, "books")
    b = books[0]
    bcode = b.get("Code")
    print(f"first book Code={bcode!r} Name={b.get('Name')!r}", flush=True)
    chapters = client.get(f"surf/bookschapter/{bcode}/{LANG}")
    describe(chapters, "chapters")
    if not chapters:
        print("no chapters; would try pseudo-chapter 'All'", flush=True)
        return
    c = chapters[0]
    ccode = c.get("Code")
    print(f"first chapter Code={ccode!r} Name={c.get('Name')!r}", flush=True)
    items = client.get(f"surf/chaptersparagraph/{ccode}")
    describe(items, "items")
    if isinstance(items, list) and len(items) == 1:
        item = items[0].get("Code")
    elif isinstance(items, list) and len(items) > 1:
        item = "All"
    else:
        item = None
    print(f"item to fetch: {item!r}", flush=True)
    if item is not None:
        para = client.get(f"surf/paragraph/{bcode}/{ccode}/{item}")
        describe(para, "paragraph")
    vers = client.get(f"persiansurf/bookversionbook/{bcode}")
    describe(vers, "versions")
    if isinstance(vers, list) and vers:
        vcode = vers[0].get("Code")
        para_fa = client.get(
            f"persiansurf/paragraph/{bcode}/{ccode}/{vcode}"
        )
        describe(para_fa, "paragraph_fa")
    print("== PROBE DONE ==", flush=True)


def full_run(client: Client, out: Path):
    cat = out / "catalog"
    raw = out / "raw"
    raw_fa = out / "raw_fa"
    manifest = {
        "groups": 0,
        "books": 0,
        "chapters": 0,
        "paragraph_fetches": 0,
        "paragraph_fa_fetches": 0,
        "skipped_existing": 0,
        "failures": [],
    }

    def save(path: Path, data) -> bool:
        ok = save_json(path, data)
        if not ok:
            manifest["skipped_existing"] += 1
        return ok

    groups = client.get(f"surf/allbookgroups/{LANG}")
    if groups is None:
        raise SystemExit("failed at allbookgroups")
    save(cat / "groups.json", groups)
    manifest["groups"] = len(groups)
    print(f"groups: {len(groups)}", flush=True)

    for g in groups:
        gcode = g.get("Code")
        if gcode is None:
            manifest["failures"].append({"group": g, "error": "no Code"})
            continue
        books = client.get(f"surf/bookgroupsbook/{gcode}/{LANG}")
        if books is None:
            continue
        save(cat / f"books_{gcode}.json", books)
        manifest["books"] += len(books)
        print(f"group {gcode}: {len(books)} books", flush=True)

        for b in books:
            bcode = b.get("Code")
            if bcode is None:
                manifest["failures"].append({"book": b, "error": "no Code"})
                continue
            chapters = client.get(f"surf/bookschapter/{bcode}/{LANG}")
            if chapters is None:
                continue
            save(cat / f"chapters_{bcode}.json", chapters)
            if not chapters:
                # Texts without named chapters (e.g. short texts): the UI
                # uses the pseudo-chapter "All".
                chapters = [{"Code": "All", "Name": "All"}]
            manifest["chapters"] += len(chapters)

            # Persian versions for this book (first one is the UI default).
            versions = client.get(f"persiansurf/bookversionbook/{bcode}")
            vcode = None
            if versions is not None:
                save(cat / f"versions_{bcode}.json", versions)
                if isinstance(versions, list) and versions:
                    vcode = versions[0].get("Code")

            for c in chapters:
                ccode = c.get("Code")
                if ccode is None:
                    manifest["failures"].append(
                        {"chapter": c, "error": "no Code"}
                    )
                    continue
                items = client.get(f"surf/chaptersparagraph/{ccode}")
                if items is None:
                    continue
                save(cat / f"items_{ccode}.json", items)
                if isinstance(items, list) and len(items) == 1:
                    item = items[0].get("Code")
                elif isinstance(items, list) and len(items) > 1:
                    item = "All"
                else:
                    item = None
                if item is None:
                    manifest["failures"].append(
                        {"chapter": ccode, "error": "no paragraph item"}
                    )
                    continue
                ppath = raw / str(gcode) / str(bcode) / f"{ccode}__{item}.json"
                if not (ppath.exists() and ppath.stat().st_size > 0):
                    para = client.get(
                        f"surf/paragraph/{bcode}/{ccode}/{item}"
                    )
                    if para is not None:
                        save(ppath, para)
                        manifest["paragraph_fetches"] += 1
                else:
                    manifest["skipped_existing"] += 1
                if vcode is not None:
                    fpath = (
                        raw_fa
                        / str(gcode)
                        / str(bcode)
                        / f"{ccode}__{vcode}.json"
                    )
                    if not (fpath.exists() and fpath.stat().st_size > 0):
                        para_fa = client.get(
                            f"persiansurf/paragraph/{bcode}/{ccode}/{vcode}"
                        )
                        if para_fa is not None:
                            save(fpath, para_fa)
                            manifest["paragraph_fa_fetches"] += 1
                    else:
                        manifest["skipped_existing"] += 1

    manifest["failures"].extend(client.failures)
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("== DONE ==", flush=True)
    print(json.dumps(manifest, ensure_ascii=False, indent=1), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--sleep", type=float, default=SLEEP)
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()

    token = get_token()
    print("token found in bundle (value not printed)", flush=True)
    client = Client(token, args.sleep)
    if args.probe:
        probe(client)
    else:
        full_run(client, Path(args.out))


if __name__ == "__main__":
    main()
