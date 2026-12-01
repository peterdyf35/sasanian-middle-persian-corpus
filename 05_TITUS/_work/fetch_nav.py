#!/usr/bin/env python3
"""Fetch TITUS MP navigation pages (landing framesets, index forms, x1 lookup forms, xx frames).
Polite: 0.7s delay, scholarly UA. Saves under _work/."""
import json, os, time, urllib.request, urllib.error
W = os.path.expanduser("~/workspace/Sasanian_Middle_Persian_Corpus/05_TITUS/_work")
BASE = "https://titus.uni-frankfurt.de/texte"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Muse-corpus-research (scholarly use; Sasanian Middle Persian digital corpus project)"}
LINKS = [
 ("mirma","etcs/iran/miran/manich/mirmankb/mirma.htm","Middle Persian Manichaean texts - complete edition (transliteration, by editions)","J. Gippert, D.N. MacKenzie and others"),
 ("manre","etcs/iran/miran/manich/manreadc/manre.htm","Middle Persian Manichaean texts - reader edition (transliteration + transcription, by reader texts)","J. Gippert, D.N. MacKenzie and others"),
 ("serms","etcs/iran/miran/manich/sermseel/serms.htm","Sermon of the Soul","W. Sundermann"),
 ("arda","etcs/iran/miran/mpers/arda/arda.htm","Arda-viraf-namag","P. Vavrousek"),
 ("andoshn","etcs/iran/miran/mpers/andoshn/andos.htm","Andarz-i Oshnar-i Danag","Th. Juel"),
 ("bundahis","etcs/iran/miran/mpers/bundahis/bunda.htm","Bundahisn","P. Olivier, J. Gippert, C.G. Cereti"),
 ("dadden","etcs/iran/miran/mpers/dadden/dadde.htm","Dadistan-i Denig","B. Ataei"),
 ("dk4","etcs/iran/miran/mpers/dk4/dk4.htm","Denkard Book 4","M. Hale"),
 ("dk5","etcs/iran/miran/mpers/dk5/dk5.htm","Denkard Book 5","M. Hale"),
 ("dk6","etcs/iran/miran/mpers/dk6/dk6.htm","Denkard Book 6","M. Hale"),
 ("dk7","etcs/iran/miran/mpers/dk7/dk7.htm","Denkard Book 7","I. Shafiee"),
 ("kap","etcs/iran/miran/mpers/kap/kap.htm","Karnamag-i Ardasir-i Pabagan","D.N. MacKenzie"),
 ("mx","etcs/iran/miran/mpers/mx/mx.htm","Menog-i xrad","D.N. MacKenzie"),
 ("mhd","etcs/iran/miran/mpers/mhd/mhd.htm","Madigan-i hazar Dadastan","M. Macuch, C. Naumann"),
 ("psalter","etcs/iran/miran/mpers/psalter/psalt.htm","Middle Persian Psalter","Th. Juel"),
 ("pahlriv","etcs/iran/miran/mpers/pahlriv/pahlr.htm","Pahlavi Rivayat","I. Safi'i, M. Taghi Asl"),
 ("yvrpt","etcs/iran/miran/mpers/avpt/yvrpt/yvrpt.htm","Pahlavi version of Yasna and Vispered","P.O. Skjaervo"),
 ("oavpt","etcs/iran/miran/mpers/avpt/oavpt/oavpt.htm","Pahlavi version of Old Avestan Texts","R. Musavi"),
 ("yavpt","etcs/iran/miran/mpers/avpt/yavpt/yavpt.htm","Pahlavi version of Young Avestan Texts (Yasna, Niyayish, Hadokht Nask, Vaetha Nask)","M. A. Andres-Toledo"),
 ("purs","etcs/iran/miran/mpers/avpt/purs/purs.htm","Pahlavi version of the Pursisniha","M. A. Andres Toledo"),
 ("vdp","etcs/iran/miran/mpers/avpt/vdp/vdp.htm","Pahlavi version of the Videvdad (Chapters 1-3 and 10-15)","A. Cantera Glera, M. A. Andres Toledo"),
 ("vd19","etcs/iran/miran/mpers/avpt/vd-19p/vd-19.htm","Pahlavi version of the Videvdad (Chapter 19)","Celine Redard"),
 ("snstrl","etcs/iran/miran/mpers/snstrl/snstr.htm","Sayast-ne-sayast (transliteration)","D. Durkin-Meisterernst"),
 ("snstrs","etcs/iran/miran/mpers/snstrs/snstr.htm","Sayast-ne-sayast (transcription)","D. Durkin-Meisterernst"),
 ("zadspram","etcs/iran/miran/mpers/zadspram/zadsp.htm","Vizidagiha-i Zadspram","L. Paul"),
 ("zwy","etcs/iran/miran/mpers/zwy/zwy.htm","Zand-i vohuman yasn","D. Durkin-Meisterernst"),
 ("jamas","etcs/iran/miran/mpers/jamasp/jamas.htm","Corpus of minor Middle Persian (Pahlavi) texts","J. Gippert, C.G. Cereti"),
 ("mpt","etcs/iran/miran/mpers/mpt/mpt.htm","Other minor Middle Persian (Pahlavi) texts","B. Ataei"),
]
def get(url, path):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            open(path, "wb").write(body)
            return r.status, len(body)
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:
        return f"ERR:{e}", 0
log = open(os.path.join(W, "nav_fetch.log"), "w")
def note(s):
    print(s, flush=True); log.write(s+"\n"); log.flush()
# save link table
json.dump([{"slug":a,"rel":b,"title":c,"editor":d} for a,b,c,d in LINKS], open(os.path.join(W,"mp_links.json"),"w"), ensure_ascii=False, indent=1)
# 1. index + robots
for name, url in [("texte2.htm", BASE+"/texte2.htm"), ("textex.htm", BASE+"/textex.htm"), ("robots.txt","https://titus.uni-frankfurt.de/robots.txt")]:
    st, sz = get(url, os.path.join(W, name)); note(f"root {name} {st} {sz}"); time.sleep(0.7)
import re
pmap = {}
for slug, rel, title, ed in LINKS:
    d = rel.rsplit("/",1)[0]
    st, sz = get(f"{BASE}/{rel}", os.path.join(W,"landing",slug+".htm")); note(f"landing {slug} {st} {sz}"); time.sleep(0.7)
    data = open(os.path.join(W,"landing",slug+".htm"), encoding="utf-8", errors="replace").read()
    m = re.search(r'<frame src="([\w\-]+?)001\.htm"', data)
    idx = re.search(r'<A HREF="([\w\-]+?x\.htm)">', data)
    date = re.search(r'Frankfurt a/M, ([\d\.]+)\.', data)
    ttl = re.search(r'<TITLE>(.*?)</TITLE>', data)
    pmap[slug] = {"prefix": m.group(1) if m else None, "index": idx.group(1) if idx else None,
                  "frame_date": date.group(1) if date else None, "frame_title": ttl.group(1) if ttl else None, "dir": d}
    st, sz = get(f"{BASE}/{d}/{pmap[slug]['index']}", os.path.join(W,"index",slug+".htm")); note(f"index {slug} {st} {sz}"); time.sleep(0.7)
    p = pmap[slug]["prefix"]
    st, sz = get(f"{BASE}/{d}/{p}x1.htm", os.path.join(W,"x1",slug+".htm")); note(f"x1 {slug} {st} {sz}"); time.sleep(0.7)
    st, sz = get(f"{BASE}/{d}/{p}xx.htm", os.path.join(W,"xx",slug+".htm")); note(f"xx {slug} {st} {sz}"); time.sleep(0.7)
json.dump(pmap, open(os.path.join(W,"prefix_map.json"),"w"), ensure_ascii=False, indent=1)
note("DONE nav fetch")
