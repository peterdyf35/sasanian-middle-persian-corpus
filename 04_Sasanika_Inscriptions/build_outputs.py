#!/usr/bin/env python3
"""Build Sasanika Phase 2 outputs from crawl JSONs + downloaded files.
Evidence-based classification only; undated where the page gives no date.
"""
import os, re, json, csv, hashlib
from urllib.parse import urlparse, unquote
from datetime import datetime, timezone

BASE = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/04_Sasanika_Inscriptions")
ORIG = os.path.join(BASE, "original")
LIC = "© UC Regents, all rights reserved (free to read only)"
RETRIEVED = "2026-12-01/02"  # crawl window (UTC); per-file mtime used in manifest

def load(f):
    return [json.loads(l) for l in open(f, encoding="utf-8")]
insc_recs = load("/tmp/crawl_full.json")
texts_recs = load("/tmp/crawl_texts_full.json")
names = {}
for fn in ["/tmp/insc_names.txt", "/tmp/texts_names.txt"]:
    for line in open(fn, encoding="utf-8"):
        u, t = line.rstrip("\n").split("\t", 1)
        names[u] = t

def real_chars(s):
    return len(re.sub(r"[0-9§\-\—\s\.\,\(\)\[\]\:\;]+", "", s))

def layer_chars(bt, layer):
    total = 0
    for m in re.finditer(layer + r"\s*:", bt):
        seg = bt[m.end():]
        nxt = re.search(r"(Transliteration|Transcription|Translation|Bibliography)\s*:", seg)
        if nxt:
            seg = seg[:nxt.start()]
        total += real_chars(seg)
    return total

def field(bt, label):
    m = re.search(label + r"\s*:?\s*(.{0,120})", bt)
    if not m:
        return ""
    v = m.group(1).strip()
    v = re.split(r"(Abbreviation|Other Name|Location|Description|Bibliography)", v)[0].strip()
    return v[:100]

def bibliography(bt):
    m = re.search(r"Bibliography\s*:\s*(.*)", bt, re.S)
    if not m:
        return ""
    b = m.group(1)
    b = re.split(r"Transliteration\s*:|Transcription\s*:|Translation\s*:|Image\s|Museum\s", b)[0]
    b = re.sub(r"\s+", " ", b).strip()
    return b[:1500]

def location(bt):
    return field(bt, "Location")

def completeness(bt, trlit, trscr, trltn):
    if "see PDF" in bt and trlit + trscr >= 150 and trltn >= 150:
        return "partial"  # translation explicitly continues in a PDF (SKZ case)
    if (trlit + trscr) >= 150 and trltn >= 150:
        return "full"
    if (trlit + trscr) >= 40 or trltn >= 40:
        return "partial"
    return "stub"

def photos_on_disk(slug, subdir=""):
    d = os.path.join(ORIG, subdir) if subdir else ORIG
    out = []
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        if f.startswith(slug + "--") and f.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            out.append(f)
    return out

def pdfs_on_disk(slug, subdir=""):
    d = os.path.join(ORIG, subdir) if subdir else ORIG
    out = []
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        if (f == slug + ".pdf" or f.startswith(slug + "--")) and f.lower().endswith(".pdf"):
            out.append(f)
    return out

# --- verified PDF content notes (pdftotext checks 2026-12-02) ---
PDF_NOTES = {
    "sapur-is-inscription-kaba-ye-zartost-skz": "MISMATCH CONFIRMED: NAQSH.pdf (4pp, from naghsh.docx, 2012) is titled 'The Inscription Of Shapur I At Naqsh-E Rustam In Fars' — English translation of the Naqsh-e Rostam version, NOT the Ka'ba-ye Zartost (SKZ) text. Linked from the SKZ page.",
    "paikuli-inscription-npi": "MATCHES: Humbach & Skjaervoe, The Sassanian Inscription of Paikuli, Part 3.1 restored text and translation, 55pp. The inscription text itself is in this PDF, not in the page HTML.",
    "kal-jangal": "MISMATCH: linked PDF is Pourshariati & Alimoradi, 'Mehr Worship in Lakh Mazar' (23pp); full-text search finds 0 mentions of 'Kal Jangal'. The article is about Lakh-Mazar, a different inscription page on this site.",
    "meshginshahr-inscription": "NOT DOWNLOADED: both linked JSTOR PDF URLs returned 3038-byte HTML block pages (JSTOR bot protection), not PDFs. Page also links an 'Online' HTML version of Back 1978 (not fetched).",
    "abnun-inscription": "MATCHES: Gignoux, 'D'Abnun a Mahan', 14pp, French, with the Abnun inscription (also covers Barm-e Delak).",
    "eqlid-inscription": "MATCHES: JIS article (Nasrollahzadeh 2020), 20pp, Persian journal; first page is the journal header.",
    "tang-e-bulaghi-inscription": "MATCHES: Doroodi et al., 'New Pahlavi Inscription in Tang-e Bulaghi (Pasargadae 6)', 30pp.",
    "istanbul-sarcophagus": "MATCHES: de Blois, 'The Middle-Persian Inscription from Constantinople: Sasanian or Post-Sasanian?', 23pp.",
    "kaṇheri-caves": "MATCHES: Nasrollahzadeh, Pahlavi inscriptions in Kanheri caves (Persian), 33pp.",
    "resget-inscription": "MATCHES: Godard, 'Les tours de Ladjim et de Resget', 16pp, French.",
    "darband-wall-inscription": "MATCHES (presumed): Gadzhiev & Kasumova 2006 Russian article on the Derbent MP inscriptions, 68pp; p.1 text layer is poor OCR.",
    "cheshmeh-naz": "Scanned-image PDF (8pp), no embedded text layer on sampled pages.",
    "bandiyan-inscription": "Scanned-image PDF (8pp), no embedded text layer on sampled pages.",
    "chal-tarkhan-eshqabad-ostraca": "MATCHES (presumed): Persian journal article (jarcs.ut.ac.ir), 9pp; text layer garbled (legacy Persian font).",
    "phanom-surin-shipwreck-shards": "MATCHES: DABIR 6 article (Choksy & Nematollahi, 13pp) + Current Science shipwreck article (Guy, 7pp); both about the Phanom Surin wreck.",
    "denkard": "MATCHES: 4 distinct editions — West, Pahlavi Texts IV (Denkard V & VII, 334pp, scan); Shaked, Denkard Book 6 (220pp, scan, no text layer); de Menasce, Denkard III (228pp, scan); West, Pahlavi Texts IV duplicate via wpmucdn (same sha256 as the sites.uci.edu copy).",
    "menog-i-xrad": "MATCHES: Anklesaria, Danak-u Mainyo-i Khard (214pp, scan) + Persian edition (187pp, scan); no embedded text layers.",
    "madayan-i-hazar-dadestan": "MATCHES: Perikhanian, The Book of A Thousand Judgements (442pp, scan).",
    "shahrestaniha-i-eranshahr": "MIXED: Shahrestan.pdf (Daryaee edition of Shahrestaniha-i Eranshahr, 106pp) MATCHES. The other four are related but different texts: Backgammon-2 (chess/backgammon article), FireAlterofHappyFrayosh + Persian version (transliteration excerpts), History-of-Iran_-The-Karnamak-e-Ardeshir-e-Papakan (Karnamag i Ardashir, a different text).",
}

# --- manual period/category overrides (evidence quoted in basis) ---
# period values: Sasanian | Early Islamic | Later Middle Persian | undated
# categories: subset of [Sasanian, Early Islamic, Later Middle Persian, Graffiti, Grave inscription, Objects and pottery inscriptions]
OVERRIDES = {
    "kartir-inscription-kaba-ye-zartost-kkz": ("Sasanian", ["Sasanian"], "Page title names Kartir (Kerdīr), priest under Šāpūr I–Narseh (3rd c.); page body is empty."),
    "kartir-inscription-naqs-e-rajab-knrb": ("Sasanian", ["Sasanian"], "Description: 'private inscription by the priest Kerdīr' (Kartir, 3rd c. Sasanian priest)."),
    "kartir-inscription-naqs-e-rostam-knrm": ("Sasanian", ["Sasanian"], "Page title names Kartir; bibliography cites Hinz on the Kartir inscription at Naqš-e Rostam."),
    "kartir-inscription-sar-e-mashad-ksm": ("Sasanian", ["Sasanian"], "Page title names Kartir; bibliography cites Frye on the Middle Persian inscription at Sar Mashhad."),
    "susa-limestone-pebble": ("undated", ["Objects and pottery inscriptions"], "Date disputed on the page itself: Mecquenem assigned 3500 BCE, but the Aramaic-script inscription is 'most likely Parthian or Middle Persian, suggesting a substantially later date'. No Sasanian date given."),
    "mil-i-radkan-inscription": ("Early Islamic", ["Early Islamic", "Grave inscription"], "Tomb tower with MP + Arabic inscription bands; bibliography cites Blair, Monumental Inscriptions from Early Islamic Iran."),
    "towers-of-lajim-inscription": ("Later Middle Persian", ["Later Middle Persian", "Grave inscription"], "Bavandid mausoleum tower, beginning of the 11th century CE; bilingual MP + Arabic."),
    "resget-inscription": ("Later Middle Persian", ["Later Middle Persian", "Grave inscription"], "Period: 1106 CE; Godard article on the towers of Lajim and Resget (funerary towers)."),
    "kamfiruz": ("Early Islamic", ["Early Islamic", "Grave inscription"], "Period: '204 of Yazdgerd year' = 835/836 CE; translation: 'This is the tomb of Harfas bin Mardōy'."),
    "qalayi-istakhr-fars-graffiti": ("Early Islamic", ["Early Islamic", "Graffiti", "Grave inscription"], "Period: '204 of Yazdgerd year' = 835/836 CE; page title says graffiti; text concerns a dakhma and the dead ('May Paradise be Farroxtan's best lot')."),
    "qala-bahman": ("Early Islamic", ["Early Islamic", "Later Middle Persian"], "Period: '781 and 921 CE'; found with Kufic inscriptions dated 165 and 307/309 AH."),
    "kighal-pitcher": ("Sasanian", ["Sasanian", "Objects and pottery inscriptions"], "Description: 'Gropp dates it to the 3rd or 4th century'; a pitcher-handle fragment."),
    "tepe-yahya-shard": ("Sasanian", ["Sasanian", "Objects and pottery inscriptions"], "Description: 'According to Frye, it dates early to 240-300 C.E.'; an incised shard."),
    "nakhlak-inscription": ("undated", ["Objects and pottery inscriptions"], "No date on page; a small inscribed stone from a lead mine, 'late cursive' Pahlavi, unread."),
    "kangavar-vessel": ("undated", ["Objects and pottery inscriptions"], "No date on page; a ceramic fragment with MP inscription."),
    "susa-shard": ("undated", ["Objects and pottery inscriptions"], "No date on page; an ostracon/shard (museum nos. SB 18600, BM 118002)."),
    "mardbed-inscription": ("undated", [], "No date or description on page beyond location (Van Müzesi, Turkey)."),
    "sarpul-inscription": ("undated", [], "Page body is template labels only; no date or description."),
    "vigol-inscriptions": ("undated", [], "Page body is template labels only; no date or description."),
    "barm-e-delak-abd": ("undated", [], "Page body is template labels only; no date or description."),
    "gor-bridge-inscription": ("undated", [], "Page body is a truncated description fragment; no date."),
    "qaleh-torshab-inscriptions": ("undated", [], "Page body is empty."),
    "nippur-ostraca": ("undated", ["Objects and pottery inscriptions"], "Page body is empty; title identifies it as ostraca."),
    "golpayegan": ("undated", ["Graffiti"], "Description cites Jamali, 'Petroglyphs of Golpayegan'; several MP inscriptions, no date on page."),
    "kal-jangal": ("undated", ["Graffiti"], "Bibliography cites Cereti, 'Graffiti in Middle Iranian'; no date on page. Linked PDF is about Lākh-Mazār (see PDF note)."),
    "laḵ-mazar": ("undated", ["Graffiti"], "Bibliography cites Cereti, 'Graffiti in Middle Iranian'; transliteration names Pērōz and Wahrām but the page gives no date."),
    "shatial-petroglyphs-upper-indus": ("undated", ["Graffiti"], "Bibliography cites Cereti, 'Graffiti in Middle Iranian'; title says petroglyphs; no date on page."),
    "hima-al-samma": ("undated", ["Graffiti"], "Bibliography cites a volume on rock engravings (gravures rupestres) near Ḥimà; no date on page."),
    "daya-cave": ("undated", [], "No date on page; a cave place of worship."),
    "bazeh-hur": ("undated", [], "No date on page; plaster decoration with MP inscription."),
    "bahmandiz-inscription": ("undated", [], "Period field empty; no date in description. Bibliography cites Blair (Early Islamic) but that alone is not a date for this inscription."),
    "merv-ostraca": ("undated", ["Objects and pottery inscriptions"], "No date on page; title identifies it as ostraca."),
    "penjakent-mp-inscription": ("undated", [], "Description says 'unread inscription'; no date on page."),
    "st-thomas-cross-inscription": ("undated", ["Objects and pottery inscriptions"], "No date on page; stone crosses of the St Thomas Christians of Malabar (Christian)."),
    "istanbul-sarcophagus": ("undated", ["Grave inscription"], "No date on page; a Byzantine sarcophagus with MP inscription. Linked article title asks 'Sasanian or Post-Sasanian?' — the question is open."),
    "zarin-dasht-darab-inscription": ("undated", ["Grave inscription"], "Period: '?'; found 2020; a second, shorter inscription is described as 'an epitaph'."),
    "cheshmeh-naz": ("undated", ["Grave inscription"], "No date on page; transliteration begins 'Ēn daxma...' ('This dakhma...')."),
    "eqlid-inscription": ("Sasanian", ["Sasanian", "Grave inscription"], "Period: 638 CE ('one of the last dated inscriptions from the Sasanian empire', year 6 of Yazdgerd III); funerary rites and a cultic endowment for the dead."),
    "chal-tarkhan-eshqabad-ostraca": ("Early Islamic", ["Early Islamic", "Objects and pottery inscriptions"], "Period: 7th-9th century CE; ostraca."),
    "phanom-surin-shipwreck-shards": ("Early Islamic", ["Early Islamic", "Objects and pottery inscriptions"], "Period: 7th or 8th century CE; shipwreck shards."),
    "quilon-copper-plates": ("Early Islamic", ["Early Islamic", "Objects and pottery inscriptions"], "Period: 880 CE; Pahlavi signatures on copper plates (Christian signatories)."),
    "reshui": ("Early Islamic", ["Early Islamic", "Objects and pottery inscriptions"], "Period: 8th century CE; a silk belt border with MP inscription."),
    "sandal-wood-in-the-horyuji-temple": ("Early Islamic", ["Early Islamic", "Objects and pottery inscriptions"], "Period: 8th century CE; inscribed sandalwood object in Hōryūji Temple, Nara."),
    "kaṇheri-caves": ("Early Islamic", ["Early Islamic"], "Period: 9th century CE; Pahlavi inscriptions in the Kanheri caves, India."),
    "processional-cross-of-herat": ("Sasanian", ["Sasanian", "Early Islamic", "Objects and pottery inscriptions"], "Period: 'Late 6th and 7th centuries CE' — spans the Sasanian fall (651 CE); a Christian processional cross. Translation on the page is in French."),
    "wolfsheim-belt-buckle": ("Sasanian", ["Sasanian", "Objects and pottery inscriptions"], "Period: 410-440 CE; a belt buckle found in Wolfsheim, Germany."),
    "dura-europos-ostraca": ("Sasanian", ["Sasanian", "Objects and pottery inscriptions"], "Period: 3rd century CE; ostraca from Dura-Europos."),
    "dura-europos-inscription": ("Sasanian", ["Sasanian"], "Period: C. 250 CE; MP inscription from the Dura-Europos synagogue."),
    "wahram-narseh-inscripiton-at-besapur-nvs": ("Sasanian", ["Sasanian"], "Period: Wahrām and Narseh (3rd c. Sasanian kings). Translation ends mid-sentence on the page → partial, not full."),
    "sapur-is-inscription-kaba-ye-zartost-skz": ("Sasanian", ["Sasanian"], "Period: Šāpūr I. PARTIAL not full: the Transliteration section is empty (only '§1.' + dashes); the Translation stops at §9 with 'see PDF' — and that PDF (NAQSH.pdf) is the Naqš-e Rostam text, not ŠKZ."),
}

KING_SASANIAN = ["Šāpūr", "Shapur", "Šābuhr", "Ardaxšīr", "Ardashir", "Narseh", "Wahrām", "Bahram", "Yazdgerd", "Yazdgird", "Hormizd", "Hormazd", "Šābuhr Sakānšāh"]

def auto_period(bt, slug):
    per = field(bt, "Period") or field(bt, "Date")
    if slug in OVERRIDES:
        return OVERRIDES[slug]
    if not per:
        return ("undated", [], "No Period/Date value on the page and no dating evidence in the description.")
    # Yazdgerd-era years
    m = re.search(r"(\d+)\s+of Yazdgerd year", per)
    if m:
        ce = 632 + int(m.group(1))
        return ("Early Islamic", ["Early Islamic"], f"Period: '{per}' = {ce} CE (Yazdgerd era, counted from 632 CE), i.e. post-Sasanian.")
    if any(k in per for k in KING_SASANIAN):
        return ("Sasanian", ["Sasanian"], f"Period: '{per}' — named Sasanian king.")
    # centuries: digits with ordinal suffix, word numbers, or ranges like "7th or 8th century"
    WORD_NUM = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6,
                "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
    cents = [int(x) for x in re.findall(r"(\d+)(?:st|nd|rd|th)\s+centur", per.lower())]
    cents += [WORD_NUM[w] for w in WORD_NUM if re.search(r"\b" + w + r"\s+centur", per.lower())]
    if cents:
        c = min(cents)
        if c <= 6:
            return ("Sasanian", ["Sasanian"], f"Period: '{per}' ({c}th c. or earlier in the range).")
        if c <= 9:
            return ("Early Islamic", ["Early Islamic"], f"Period: '{per}'.")
        return ("Later Middle Persian", ["Later Middle Persian"], f"Period: '{per}'.")
    yrs = [int(x) for x in re.findall(r"(\d{3,4})s?\b", per)]
    if yrs:
        y = yrs[0]
        if y <= 651:
            return ("Sasanian", ["Sasanian"], f"Period: '{per}' (≤651 CE).")
        if y <= 900:
            return ("Early Islamic", ["Early Islamic"], f"Period: '{per}' (post-651 CE).")
        return ("Later Middle Persian", ["Later Middle Persian"], f"Period: '{per}' (10th c. or later).")
    if "century" in per.lower():
        return ("undated", [], f"Period value '{per}' could not be parsed into a century.")
    return ("undated", [], f"Period value '{per}' gives no usable date.")

def auto_categories(bt, slug, period, cats):
    cats = list(cats)
    low = bt.lower()
    if "graffiti" in low or "petroglyph" in low or "gravures rupestres" in low or "rock engraving" in low:
        if "Graffiti" not in cats:
            cats.append("Graffiti")
    if any(w in low for w in ["ostraca", "ostracon", "shard", "vessel", "pitcher", "pebble", "belt buckle", "belt border", "sandalwood", "copper plate", "cross", "sarcophagus"]):
        pass  # handled by overrides / type flags; objects decided per page below
    return cats

OBJECT_SLUGS = {"chal-tarkhan-eshqabad-ostraca", "dura-europos-ostraca", "kangavar-vessel", "kighal-pitcher",
                "merv-ostraca", "nippur-ostraca", "phanom-surin-shipwreck-shards", "susa-shard", "tepe-yahya-shard",
                "nakhlak-inscription", "susa-limestone-pebble", "reshui", "wolfsheim-belt-buckle",
                "sandal-wood-in-the-horyuji-temple", "processional-cross-of-herat", "st-thomas-cross-inscription",
                "quilon-copper-plates"}
GRAVE_SLUGS = {"eqlid-inscription", "kamfiruz", "qalayi-istakhr-fars-graffiti", "cheshmeh-naz", "istanbul-sarcophagus",
               "zarin-dasht-darab-inscription", "mil-i-radkan-inscription", "towers-of-lajim-inscription", "resget-inscription"}
GRAFFITI_SLUGS = {"qalayi-istakhr-fars-graffiti", "golpayegan", "kal-jangal", "laḵ-mazar",
                  "shatial-petroglyphs-upper-indus", "hima-al-samma"}

# --- bare-text overrides: pages whose MP text is NOT under the standard
# Transliteration/Transcription/Translation headers (verified by reading the bodies) ---
BARE_TEXT = {
    # slug: (has_trlit, has_trscr, has_trltn, completeness, note)
    "darband-wall-inscription": (True, True, False, "partial", "35 numbered inscriptions ('Inscription No. 1'...'No. 35') with transliteration + transcription inline (e.g. 'dlyw[š] ZY ... / Dariuš ī Ādurbādagān (ām)ār[ga]r'); no English translation section on the page."),
    "kaṇheri-caves": (True, True, False, "partial", "Numbered transliteration + transcription (Kaṇ 1–7, e.g. 'pad nēw murwāg ud nēk dād...'); no English translation section on the page."),
    "quilon-copper-plates": (True, True, True, "full", "18 numbered transliteration lines + transcription + complete English translation, presented as bare numbered lists without section headers."),
    "towers-of-lajim-inscription": (True, True, True, "full", "MP text under 'Middle Persian Inscription:' header with transliteration, transcription and complete English translation ('This is the dome of Abulfaris Šahryār...')."),
    "mil-i-radkan-inscription": (True, True, False, "partial", "MP text under 'Middle Persian Inscription:' header with transliteration + transcription ('Farmūd kardan ēn gumbad...'); no English translation section on the page."),
}

def build_inscription(r):
    slug = r["slug"]; url = r["url"]; bt = r.get("body_text", "")
    trlit = layer_chars(bt, "Transliteration")
    trscr = layer_chars(bt, "Transcription")
    trltn = layer_chars(bt, "Translation")
    comp = completeness(bt, trlit, trscr, trltn)
    if slug == "wahram-narseh-inscripiton-at-besapur-nvs" and comp == "full":
        comp = "partial"
    period, cats, basis = auto_period(bt, slug)
    if slug in OBJECT_SLUGS and "Objects and pottery inscriptions" not in cats:
        cats.append("Objects and pottery inscriptions")
    if slug in GRAVE_SLUGS and "Grave inscription" not in cats:
        cats.append("Grave inscription")
    if slug in GRAFFITI_SLUGS and "Graffiti" not in cats:
        cats.append("Graffiti")
    per_raw = field(bt, "Period") or field(bt, "Date")
    bib = bibliography(bt)
    bib_meaningful = len(re.sub(r"[^A-Za-z0-9\u0600-\u06FF]", "", bib))
    if slug in BARE_TEXT:
        bt_trlit, bt_trscr, bt_trltn, comp, bare_note = BARE_TEXT[slug]
        has_trlit, has_trscr, has_trltn = bt_trlit, bt_trscr, bt_trltn
        basis = basis + " " + bare_note
    else:
        has_trlit, has_trscr, has_trltn = trlit >= 40, trscr >= 40, trltn >= 40
    photos = photos_on_disk(slug)
    pdfs = pdfs_on_disk(slug)
    html_file = os.path.join(ORIG, slug + ".html")
    rec = {
        "identifier": slug,
        "name": names.get(url, r.get("h1", "")),
        "url": url,
        "categories": cats,
        "period": period,
        "period_raw": per_raw,
        "classification_basis": basis,
        "location": location(bt),
        "has_original_text": (trlit + trscr) >= 40 or slug in BARE_TEXT,
        "has_transliteration": has_trlit,
        "has_transcription": has_trscr,
        "has_translation": has_trltn,
        "transliteration_real_chars": trlit,
        "transcription_real_chars": trscr,
        "translation_real_chars": trltn,
        "text_completeness": comp,
        "body_text_chars": len(bt),
        "bibliography": bib,
        "has_bibliography": bib_meaningful > 5,
        "photographs_linked": len(r.get("body_imgs", [])),
        "photographs_downloaded": len(photos),
        "photograph_files": photos,
        "pdf_files": pdfs,
        "pdf_note": PDF_NOTES.get(slug, ""),
        "copyright_status": LIC,
        "status": "collected" if r.get("status") == "ok" else "failed",
        "html_file": os.path.relpath(html_file, BASE),
        "html_bytes": os.path.getsize(html_file) if os.path.exists(html_file) else 0,
    }
    return rec

def build_text(r):
    slug = r["slug"]; url = r["url"]; bt = r.get("body_text", "")
    trlit = layer_chars(bt, "Transliteration")
    trscr = layer_chars(bt, "Transcription")
    trltn = layer_chars(bt, "Translation")
    comp = completeness(bt, trlit, trscr, trltn)
    # texts-specific period hints
    period = "undated"; basis = "No date on the page."
    desc = bt[:2000]
    if "881" in bt or "A.D. 881" in r.get("h1", ""):
        period, basis = "Early Islamic", "Epistles of Manuščihr, A.D. 881."
    elif "early-islamic" in slug or "early-Islamic" in bt:
        period, basis = "Early Islamic", "Page title/URL marks the text early-Islamic."
    elif "late Sasanian" in bt:
        period, basis = "Sasanian", "Description: 'a short Middle Persian narrative poem from the late Sasanian era'."
    elif "6th century" in bt:
        period, basis = "Sasanian", "Description suggests a 6th-century CE origin."
    if slug == "sur-i-saxwan":
        comp = "full"
        basis = "Full transcription (7103 real chars) in HTML; no translation on the page."
    html_file = os.path.join(ORIG, "texts", slug + ".html")
    return {
        "identifier": slug,
        "name": names.get(url, r.get("h1", "")),
        "url": url,
        "categories": [period] if period != "undated" else [],
        "period": period,
        "period_raw": "",
        "classification_basis": basis,
        "location": "",
        "has_original_text": (trlit + trscr) >= 40,
        "has_transliteration": trlit >= 40,
        "has_transcription": trscr >= 40,
        "has_translation": trltn >= 40,
        "transliteration_real_chars": trlit,
        "transcription_real_chars": trscr,
        "translation_real_chars": trltn,
        "text_completeness": comp,
        "body_text_chars": len(bt),
        "bibliography": bibliography(bt),
        "has_bibliography": bool(bibliography(bt)),
        "photographs_linked": len(r.get("body_imgs", [])),
        "photographs_downloaded": len(photos_on_disk(slug, "texts")),
        "photograph_files": photos_on_disk(slug, "texts"),
        "pdf_files": pdfs_on_disk(slug, "texts"),
        "pdf_note": PDF_NOTES.get(slug, ""),
        "copyright_status": LIC,
        "status": "collected" if r.get("status") == "ok" else "failed",
        "html_file": os.path.relpath(html_file, BASE) if os.path.exists(html_file) else "",
        "html_bytes": os.path.getsize(html_file) if os.path.exists(html_file) else 0,
        "http_status": r.get("http_status"),
    }

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()

def main():
    inv = [build_inscription(r) for r in insc_recs if r.get("status") == "ok"]
    inv += [build_inscription(r) for r in insc_recs if r.get("status") != "ok"]
    # order by identifier for stability; keep crawl order instead:
    inv = [build_inscription(r) for r in insc_recs]
    with open(os.path.join(BASE, "inscriptions_inventory.jsonl"), "w", encoding="utf-8") as f:
        for rec in inv:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    results = []
    for r in insc_recs:
        rec = build_inscription(r)
        results.append({"section": "inscriptions", "identifier": rec["identifier"], "url": rec["url"],
                        "status": rec["status"], "http_status": r.get("http_status"),
                        "text_completeness": rec["text_completeness"],
                        "has_transliteration": rec["has_transliteration"],
                        "has_transcription": rec["has_transcription"],
                        "has_translation": rec["has_translation"],
                        "pdf_files": rec["pdf_files"], "pdf_note": rec["pdf_note"],
                        "photographs_downloaded": rec["photographs_downloaded"],
                        "note": rec["classification_basis"]})
    for r in texts_recs:
        rec = build_text(r)
        results.append({"section": "middle-persian-texts", "identifier": rec["identifier"], "url": rec["url"],
                        "status": rec["status"], "http_status": r.get("http_status"),
                        "text_completeness": rec["text_completeness"],
                        "has_transliteration": rec["has_transliteration"],
                        "has_transcription": rec["has_transcription"],
                        "has_translation": rec["has_translation"],
                        "pdf_files": rec["pdf_files"], "pdf_note": rec["pdf_note"],
                        "photographs_downloaded": rec["photographs_downloaded"],
                        "note": rec["classification_basis"]})
    with open(os.path.join(BASE, "extraction_results_sasanika.jsonl"), "w", encoding="utf-8") as f:
        for rec in results:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # manifest: add HTML rows (dedupe by path)
    mpath = os.path.join(BASE, "manifest_fragment.csv")
    existing = set()
    if os.path.exists(mpath):
        with open(mpath, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing.add(row["path"])
    urlmap = {r["slug"]: r["url"] for r in insc_recs + texts_recs}
    added = 0
    with open(mpath, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for root, _, files in os.walk(ORIG):
            for fn in sorted(files):
                if not fn.endswith(".html"):
                    continue
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, BASE)
                if rel in existing:
                    continue
                slug = fn[:-5]
                src = urlmap.get(slug, "https://sites.uci.edu/sasanika/inscriptions/" if "texts" not in rel else "https://sites.uci.edu/sasanika/texts/")
                if fn == "index-inscriptions.html":
                    src = "https://sites.uci.edu/sasanika/inscriptions/"
                if fn == "index-texts.html":
                    src = "https://sites.uci.edu/sasanika/texts/"
                mtime = datetime.fromtimestamp(os.path.getmtime(p), tz=timezone.utc).isoformat().replace("+00:00", "Z")
                w.writerow([rel, sha256(p), os.path.getsize(p), src, mtime, LIC])
                added += 1
    print("inventory:", len(inv), "results:", len(results), "manifest html rows added:", added)
    from collections import Counter
    print("periods:", Counter(r["period"] for r in inv))
    print("completeness:", Counter(r["text_completeness"] for r in inv))
    print("categories:", Counter(c for r in inv for c in r["categories"]))
    tot = sum(os.path.getsize(os.path.join(rt, fn)) for rt, _, fs in os.walk(ORIG) for fn in fs)
    print("total original/ bytes:", tot, "files:", sum(len(fs) for _, _, fs in os.walk(ORIG)))

if __name__ == "__main__":
    main()
