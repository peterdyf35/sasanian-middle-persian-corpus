#!/usr/bin/env python3
"""MIRTEXT (MP entries) vs TITUS mirma+manre overlap test.
Both sides are Latin transliteration; normalize (strip diacritics/aleph/ayin,
fold long vowels, drop brackets/punctuation) then compare 8-word shingles.
"""
import re, glob, unicodedata
from html import unescape

BASE = '/home/hatch/workspace/Sasanian_Middle_Persian_Corpus'
WORK = BASE + '/17_One_Million_Token_Research/work'

def norm_word(w):
    w = unicodedata.normalize('NFKD', w)
    w = ''.join(c for c in w if not unicodedata.combining(c))
    w = w.lower()
    w = (w.replace('ʾ', '').replace('ʿ', '').replace('՚', '').replace('ՙ', '')
          .replace('’', '').replace("'", '').replace('`', '')
          .replace('š', 's').replace('ṯ', 't').replace('ẖ', 'h')
          .replace('ẅ', 'w').replace('ẍ', 'x').replace('č', 'c')
          .replace('ġ', 'g').replace('ž', 'z').replace('ḏ', 'd')
          .replace('ṣ', 's').replace('ṭ', 't').replace('ẓ', 'z')
          .replace('ā', 'a').replace('ē', 'e').replace('ī', 'i')
          .replace('ō', 'o').replace('ū', 'u').replace('ą', 'a'))
    w = re.sub(r'[^a-z]', '', w)
    return w

def norm_words(text):
    return [n for n in (norm_word(w) for w in re.split(r'\s+', text)) if n]

def shingles(words, n=8):
    return {' '.join(words[i:i+n]) for i in range(len(words)-n+1)}

# ---- MIRTEXT: parse HTML, MP entries only
html = open(WORK + '/wmirtext.html', encoding='utf-8', errors='replace').read()
html = re.sub(r'<br\s*/?>', '\n', html, flags=re.I)
html = re.sub(r'<[^>]+>', ' ', html)
html = unescape(html)
lines = html.split('\n')
mp_words_raw, cur_lang = [], None
hdr = re.compile(r'^\s*[A-Za-z0-9][A-Za-z0-9._\-/]*\s*\{[^}]*\}\s*\{(MP|Parth|Sogd)\.?')
for ln in lines:
    m = hdr.search(ln)
    if m:
        cur_lang = m.group(1)
        # text after the language tag on the same line
        tail = ln[m.end():]
        if cur_lang == 'MP':
            mp_words_raw.extend(re.split(r'\s+', tail))
        continue
    if cur_lang == 'MP':
        # strip line reference prefix like "M3/R/1/"
        ln2 = re.sub(r'^\s*[A-Za-z0-9][A-Za-z0-9._\-/]*/\s*', '', ln)
        mp_words_raw.extend(re.split(r'\s+', ln2))
# refined: drop tokens with no letters, {...} annotations, bare markers
def refined(raw):
    out = []
    for w in raw:
        w2 = re.sub(r'\{[^}]*\}', '', w)
        w2 = w2.replace('°', '').replace('*', '')
        if re.search(r'[A-Za-zʾʿšṯẖẅẍčġžḏṣṭẓāēīōū]', w2):
            out.append(w2)
    return out
mp_ref = refined(mp_words_raw)
mp_norm = norm_words(' '.join(mp_ref))
print('MIRTEXT MP raw tokens:', len(mp_words_raw), '| refined:', len(mp_ref),
      '| normalized words:', len(mp_norm))

# ---- TITUS mirma + manre (trl family only)
ANCHOR_RE = re.compile(r'<a id=([A-Za-z0-9]+)[^>]*>(.*?)</a>', re.S)
def titus_trl_words(path):
    h = open(path, encoding='utf-8', errors='replace').read()
    out = []
    for aid, txt in ANCHOR_RE.findall(h):
        if not aid.startswith(('mimptl', 'mipttl')):
            continue
        core = re.sub(r'\d+$', '', aid)
        if 'v' in core:
            continue
        out.extend(re.split(r'\s+', unescape(re.sub(r'<[^>]+>', ' ', txt))))
    return out

for grp, pat in [('mirma', 'mirma_mirma[0-9]*.htm'), ('manre', 'manre_manre[0-9]*.htm')]:
    files = sorted(glob.glob(BASE + '/05_TITUS/original/' + pat))
    words = []
    for f in files:
        words.extend(titus_trl_words(f))
    nw = norm_words(' '.join(words))
    print(f'TITUS {grp}: raw trl tokens={len(words)} normalized={len(nw)}')
    sh_mir = shingles(mp_norm)
    sh_t = shingles(nw)
    inter = sh_mir & sh_t
    print(f'  MIRTEXT shingles: {len(sh_mir)} | {grp} shingles: {len(sh_t)} | '
          f'overlap: {len(inter)} = {100*len(inter)/max(len(sh_mir),1):.1f}% of MIRTEXT, '
          f'{100*len(inter)/max(len(sh_t),1):.1f}% of {grp}')
    globals()['sh_' + grp] = sh_t

# combined
sh_both = globals()['sh_mirma'] | globals()['sh_manre']
inter = shingles(mp_norm) & sh_both
print(f'COMBINED mirma+manre: MIRTEXT shingles {len(shingles(mp_norm))}, '
      f'overlap {len(inter)} = {100*len(inter)/max(len(shingles(mp_norm)),1):.1f}% of MIRTEXT MP')
