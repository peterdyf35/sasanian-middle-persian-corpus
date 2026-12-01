#!/bin/bash
# OpenAMPD bulk extraction — Phase 2, Priority 1
# Enumerate (browse + DTS) then download XML + HTML + meta for all 152 docs.
# Polite: 0.7s delay between requests, identifiable UA, one retry on 5xx/network error.
# Logs: work/bulk.log ; outputs: original/<MPid>.xml|.html|.meta.json
set -u
BASE="https://mp.melc.berkeley.edu/exist/apps/OpenAMPD"
UA="Mozilla/5.0 (X11; Linux x86_64) SasanianCorpus-ResearchBot/1.0 (research; CC BY-NC-SA 4.0 corpus project)"
ROOT="$HOME/workspace/Sasanian_Middle_Persian_Corpus/03_OpenAMPD"
ORIG="$ROOT/original"
WORK="$ROOT/work"
LOG="$WORK/bulk.log"
MANIFEST="$ROOT/manifest_fragment.csv"
FAILED="$ROOT/failed_downloads_fragment.csv"
JSONL="$ROOT/extraction_results_openampd.jsonl"
mkdir -p "$ORIG" "$WORK/enum_browse" "$WORK/enum_dts"
echo "bulk run started $(date -u +%FT%TZ)" | tee -a "$LOG"

# ---------- Phase A: enumeration ----------
echo "== enumeration: browse ==" | tee -a "$LOG"
: > "$WORK/browse_ids.txt"
for s in 1 11 21 31 41 51 61 71 81 91 101 111 121 131 141 151; do
  f="$WORK/enum_browse/page_start_$s.html"
  code=$(curl -sS -A "$UA" -o "$f" -w "%{http_code}" "$BASE/api/collection?start=$s")
  echo "browse start=$s -> $code" | tee -a "$LOG"
  grep -oE 'href="(MP[0-9]+)"' "$f" | sed -E 's/href="(MP[0-9]+)"/\1/' >> "$WORK/browse_ids.txt"
  sleep 1
done
sort -u "$WORK/browse_ids.txt" -o "$WORK/browse_ids.txt"
echo "browse unique ids: $(wc -l < "$WORK/browse_ids.txt")" | tee -a "$LOG"

echo "== enumeration: DTS collection ==" | tee -a "$LOG"
: > "$WORK/dts_files.txt"
for p in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
  f="$WORK/enum_dts/dts_page_$p.json"
  code=$(curl -sS -A "$UA" -o "$f" -w "%{http_code}" "$BASE/api/dts/collection?id=documents&page=$p")
  echo "dts page=$p -> $code" | tee -a "$LOG"
  python3 -c "
import json,sys
d=json.load(open('$f'))
for m in d.get('member',[]):
    print(m['@id'].replace('documents/','')+'\t'+m.get('title',''))
" >> "$WORK/dts_files.txt"
  sleep 1
done
sort -u "$WORK/dts_files.txt" -o "$WORK/dts_files.txt"
echo "dts unique files: $(wc -l < "$WORK/dts_files.txt")" | tee -a "$LOG"
# cross-check id sets
cut -f1 "$WORK/dts_files.txt" | sed -E 's/^(MP[0-9]+)_.*/\1/' | sort -u > "$WORK/dts_ids.txt"
if diff -q "$WORK/browse_ids.txt" "$WORK/dts_ids.txt" >/dev/null; then
  echo "CROSS-CHECK OK: browse ids == dts ids" | tee -a "$LOG"
else
  echo "CROSS-CHECK MISMATCH:" | tee -a "$LOG"; diff "$WORK/browse_ids.txt" "$WORK/dts_ids.txt" | tee -a "$LOG"
fi
# build id -> filename map
python3 - "$WORK/dts_files.txt" "$WORK/id_to_file.tsv" <<'EOF'
import sys
out = open(sys.argv[2], 'w')
for line in open(sys.argv[1]):
    fn, title = line.rstrip('\n').split('\t', 1)
    docid = fn.split('_')[0]
    out.write(f"{docid}\t{fn}\t{title}\n")
out.close()
EOF
echo "map rows: $(wc -l < "$WORK/id_to_file.tsv")" | tee -a "$LOG"

# ---------- Phase B: per-doc downloads ----------
# manifest / failed headers (fresh for this run)
echo "path,sha256,size_bytes,source_url,retrieved_at,license" > "$MANIFEST"
echo "doc_id,url,http_status,error,attempted_at" > "$FAILED"
: > "$JSONL"

dl() { # dl <docid> <url> <outfile> <format>
  local docid="$1" url="$2" out="$3" fmt="$4" code size sha ts
  code=$(curl -sS -A "$UA" -o "$out" -w "%{http_code}" "$url" 2>>"$LOG")
  ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  if [ "$code" = "200" ] && [ -s "$out" ]; then
    size=$(stat -c%s "$out"); sha=$(sha256sum "$out" | cut -d' ' -f1)
    echo "original/$(basename "$out"),$sha,$size,$url,$ts,CC BY-NC-SA 4.0" >> "$MANIFEST"
    printf '{"doc_id":"%s","source":"OpenAMPD","url":"%s","format":"%s","status":"ok","size_bytes":%s,"sha256":"%s","notes":"HTTP 200"}\n' \
      "$docid" "$url" "$fmt" "$size" "$sha" >> "$JSONL"
    echo "OK $docid $fmt $code $size" >> "$LOG"
  else
    local err="HTTP $code"
    [ -s "$out" ] && err="$err: $(head -c 200 "$out" | tr '\n' ' ' | tr ',' ';')"
    rm -f "$out"
    # one retry after 5s on 5xx / 000 / 429
    case "$code" in 500|502|503|429|000)
      sleep 5
      code=$(curl -sS -A "$UA" -o "$out" -w "%{http_code}" "$url" 2>>"$LOG")
      ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      if [ "$code" = "200" ] && [ -s "$out" ]; then
        size=$(stat -c%s "$out"); sha=$(sha256sum "$out" | cut -d' ' -f1)
        echo "original/$(basename "$out"),$sha,$size,$url,$ts,CC BY-NC-SA 4.0" >> "$MANIFEST"
        printf '{"doc_id":"%s","source":"OpenAMPD","url":"%s","format":"%s","status":"ok","size_bytes":%s,"sha256":"%s","notes":"HTTP 200 after retry"}\n' \
          "$docid" "$url" "$fmt" "$size" "$sha" >> "$JSONL"
        echo "OK-RETRY $docid $fmt $code $size" >> "$LOG"
        return 0
      fi
      ;;
    esac
    echo "$docid,$url,$code,\"$err\",$ts" >> "$FAILED"
    printf '{"doc_id":"%s","source":"OpenAMPD","url":"%s","format":"%s","status":"failed","size_bytes":0,"sha256":"","notes":"%s"}\n' \
      "$docid" "$url" "$fmt" "$err" >> "$JSONL"
    echo "FAIL $docid $fmt $code" >> "$LOG"
  fi
  sleep 0.7
}

echo "== downloads ==" | tee -a "$LOG"
n=0
while IFS=$'\t' read -r docid fname title; do
  n=$((n+1))
  echo "[$n/152] $docid ($fname)" >> "$LOG"
  dl "$docid" "$BASE/api/document/data/docs/$fname" "$ORIG/$docid.xml" "tei-xml"
  dl "$docid" "$BASE/api/document/$docid/html" "$ORIG/$docid.html" "html"
  dl "$docid" "$BASE/api/document/$docid/meta" "$ORIG/$docid.meta.json" "meta-json"
done < "$WORK/id_to_file.tsv"

# ---------- Phase C: export-format spot checks on 5 docs ----------
echo "== export spot checks ==" | tee -a "$LOG"
for docid in MP0003 MP0401 MP0500 MP2500 MP6003; do
  for fmt in epub pdf tex; do
    out="$WORK/probe2/${docid}_${fmt}.bin"
    code=$(curl -sS -A "$UA" -o "$out" -w "%{http_code} %{size_download} %{content_type}" "$BASE/api/document/$docid/$fmt")
    echo "EXPORT $docid $fmt -> $code" | tee -a "$LOG"
    sleep 1
  done
done

echo "bulk run finished $(date -u +%FT%TZ)" | tee -a "$LOG"
echo "manifest rows: $(($(wc -l < "$MANIFEST")-1)), failed rows: $(($(wc -l < "$FAILED")-1))" | tee -a "$LOG"
ls "$ORIG" | wc -l | tee -a "$LOG"
du -sh "$ORIG" | tee -a "$LOG"
