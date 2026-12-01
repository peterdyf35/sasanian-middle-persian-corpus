#!/usr/bin/env python3
"""Parse TITUS chunk files: title, text label, citation (editor/edition/version dates),
sentence/line counts, word count, language hints. Emits one JSON object per file."""
import re, sys, html, json

def strip_tags(s):
    s = re.sub(r'<SCRIPT.*?</SCRIPT>', ' ', s, flags=re.S | re.I)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'[ \t\r\n\f]+', ' ', s).strip()

def parse(path):
    raw = open(path, encoding='utf-8', errors='replace').read()
    body = raw.split('<BODY', 1)[1] if '<BODY' in raw else raw
    head_raw = body.split('Sentence:', 1)[0]
    head = strip_tags(head_raw)
    full_text = strip_tags(body)
    m_title = re.search(r'<span id=title>(.*?)</span>', raw, re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', m_title.group(1))).strip() if m_title else None
    if not title:
        # fallback: header line after TITUS, e.g. "Middle Persian Corpus Jamasp-Asana Part No. 26"
        m = re.search(r'TITUS\s+(.{10,160}?)\s*(?:Text:|Chapter:|Part No\.|Book:)', head)
        title = m.group(1).strip() if m else None
    n_sent = len(re.findall(r'Sentence:', raw))
    n_lines_ms = len(re.findall(r'Line of Ms\.:', raw))
    n_lines_ed = len(re.findall(r'Line of edition:', raw))
    words = len(full_text.split())
    labels = {}
    head_top = head[:1500]
    for lab in ['Text', 'Chapter', 'Part No', 'Book', 'Fragment', 'Item of Ed', 'Edition', 'Manuscript page', 'Paragraph']:
        m = re.search(r'\b' + re.escape(lab) + r'\b\.?\s*:?\s*([^\s]{1,40})', head_top)
        if m and m.group(1) not in ('in',):
            labels[lab] = m.group(1)
    # reader cross-reference (mirma/manre)
    m_reader = re.search(r'Text in Reader:\s*([A-Za-z0-9_\.]+)', head)
    reader = m_reader.group(1) if m_reader else None
    # language hints in header
    lang_hints = sorted(set(re.findall(r'(Middle Persian|Parthian|Sogdian|Avestan|Pahlavi)', head)))
    m_ver = re.search(r'TITUS version.*?by\s+(.*?)(?:\[References|Copyright|Provisional|$)', head, re.S)
    version = m_ver.group(1).strip() if m_ver else None
    dates = re.findall(r'\d{1,2}\.\d{1,2}\.\d{4}', version) if version else []
    m_entry = re.search(r'(Data entry by.*?)(?:; TITUS version|TITUS version)', head, re.S)
    entry = m_entry.group(1).strip() if m_entry else None
    if not entry:
        m2 = re.search(r'(On the basis of the edition by.*?)(?:; TITUS version|TITUS version)', head, re.S)
        entry = m2.group(1).strip() if m2 else None
    if not entry:
        m3 = re.search(r'(prepared by.*?)(?:; TITUS version|TITUS version)', head, re.S)
        entry = m3.group(1).strip() if m3 else None
    # first sentence text, cleaned of structural markers
    first = None
    m_first = re.search(r'Sentence:\s*[_0-9]*\s*(.+?)(?:Sentence:|Line of edition:|Page:|$)', full_text, re.S)
    if m_first:
        first = re.sub(r'\s+', ' ', m_first.group(1)).strip()[:160]
    return {"file": path.split('/')[-1], "title": title, "labels": labels,
            "reader_code": reader, "lang_hints": lang_hints,
            "entry": entry, "version": version, "version_dates": dates,
            "last_change": dates[-1] if dates else None,
            "sentences": n_sent, "lines_ms": n_lines_ms, "lines_ed": n_lines_ed,
            "words": words, "first_words": first, "header_text": head[:900]}

if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(json.dumps(parse(p), ensure_ascii=False))
