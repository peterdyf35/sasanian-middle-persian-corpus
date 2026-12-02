#!/usr/bin/env python3
"""On-disk token counting for the 1M-token Middle Persian research mission.
Counts REAL words from files already on disk (Phase 2 harvest).
Method (transparent, per mission doc section 5):
- words = whitespace-separated tokens in the genuine MP text layer.
- Parallel renderings of the SAME text (transliteration vs transcription,
  Manichaean script vs transcription) are counted ONCE (canonical = the
  larger rendering); the other is reported separately as duplicate rendering.
- Translations, notes, headers, lexicon word-lists, metadata: NEVER counted
  as MP text; reported separately.
- Token estimate: words x RATIO, ratio stated per script family and labelled
  ESTIMATE (no base model/tokenizer chosen yet):
    Latin transliteration/transcription: 1.35 tokens/word
    Manichaean / Pahlavi-script Unicode text: 2.0 tokens/word
  (BPE subword tokenizers on diacritic-heavy transliterated text and on
  unseen Unicode scripts split words into >1 piece; ratios are planning
  estimates, not measurements.)
Output: JSON report next to this script.
"""
import re, glob, os, json
from html import unescape
import xml.etree.ElementTree as ET

BASE = '/home/hatch/workspace/Sasanian_Middle_Persian_Corpus'
OUT = os.path.join(BASE, '17_One_Million_Token_Research/work/count_ondisk.json')

def wsplit(s):
    return [w for w in re.split(r'\s+', (s or '').strip()) if w]

# ---------------------------------------------------------------- OpenAMPD
def count_openampd():
    NS = {'tei': 'http://www.tei-c.org/ns/1.0'}
    per_doc, totals = [], {'docs': 0, 'trl_words': 0, 'trc_words': 0,
                          'trans_words': 0, 'trl_chars': 0, 'trc_chars': 0,
                          'missing_trl': 0, 'missing_trc': 0, 'missing_trans': 0}
    for f in sorted(glob.glob(os.path.join(BASE, '03_OpenAMPD/original/*.xml'))):
        try:
            root = ET.parse(f).getroot()
        except Exception as e:
            per_doc.append({'file': os.path.basename(f), 'error': str(e)})
            continue
        d = {'doc': os.path.basename(f).replace('.xml', '')}
        for dtype, key in [('transliteration', 'trl'), ('transcription', 'trc'),
                           ('translation', 'trans')]:
            divs = root.findall(f".//tei:div[@type='{dtype}']", NS)
            txt = ' '.join(''.join(x.itertext()) for x in divs)
            ws = wsplit(txt)
            d[key + '_words'] = len(ws)
            d[key + '_chars'] = len(re.sub(r'\s+', '', txt))
            if not divs:
                totals['missing_' + key] += 1
        totals['docs'] += 1
        totals['trl_words'] += d['trl_words']
        totals['trc_words'] += d['trc_words']
        totals['trans_words'] += d['trans_words']
        totals['trl_chars'] += d['trl_chars']
        totals['trc_chars'] += d['trc_chars']
        per_doc.append(d)
    # canonical MP words per doc = max(trl, trc) — parallel renderings
    canon = sum(max(d.get('trl_words', 0), d.get('trc_words', 0))
                for d in per_doc if 'error' not in d)
    dup = sum(min(d.get('trl_words', 0), d.get('trc_words', 0))
              for d in per_doc if 'error' not in d)
    totals['canonical_mp_words'] = canon
    totals['duplicate_rendering_words'] = dup
    return {'totals': totals, 'per_doc': per_doc}

# ---------------------------------------------------------------- TITUS
ANCHOR_RE = re.compile(r'<a id=([A-Za-z0-9]+)[^>]*>(.*?)</a>', re.S)
TEXT_PREFIX = ('mipht', 'mimpt', 'miptt', 'ispst')

def titus_file_words(path):
    """Return (trl_words, trc_words, variant_words, n_text_anchors)."""
    h = open(path, encoding='utf-8', errors='replace').read()
    trl, trc, var = [], [], []
    for aid, txt in ANCHOR_RE.findall(h):
        if not aid.startswith(TEXT_PREFIX):
            continue
        core = re.sub(r'\d+$', '', aid)
        ws = wsplit(unescape(re.sub(r'<[^>]+>', ' ', txt)))
        if 'v' in core:
            var.extend(ws)
        elif 'l' in core[5:]:
            trl.extend(ws)
        else:
            trc.extend(ws)
    return len(trl), len(trc), len(var), len(trl) + len(trc) + len(var)

GROUP_MAP = {
    'arda': ('zoroastrian', 'Ardā Wīrāz Nāmag'),
    'bundahis': ('zoroastrian', 'Bundahišn (Indian)'),
    'dadden': ('zoroastrian', 'Dādestān ī Dēnīg'),
    'dk4': ('zoroastrian', 'Dēnkard Book 4'),
    'dk5': ('zoroastrian', 'Dēnkard Book 5'),
    'dk6': ('zoroastrian', 'Dēnkard Book 6'),
    'dk7': ('zoroastrian', 'Dēnkard Book 7'),
    'kap': ('zoroastrian', 'Kārnāmag ī Ardašīr'),
    'mx': ('zoroastrian', 'Mēnōg ī Xrad'),
    'mhd': ('zoroastrian', 'Mādayān ī Hazār Dādestān'),
    'pahlriv': ('zoroastrian', 'Pahlavi Rivāyat'),
    'purs': ('zand', 'Pursišnīhā (Pahlavi Zand)'),
    'andoshn': ('zoroastrian', 'Handarz ī Ōšnar ī Dānāg'),
    'oavpt': ('zand', 'Pahlavi Zand of Old Avestan Yasna'),
    'yavpt': ('zand', 'Pahlavi Zand of Young Avestan Yasna'),
    'yvrpt': ('zand', 'Pahlavi Zand of Yasna + Visperad'),
    'vdp': ('zand', 'Pahlavi Zand of Videvdad'),
    'psalter': ('psalter', 'Middle Persian Psalter'),
    'mirma': ('manichaean_mixed', 'Corpus of Manichaean Texts (MP+Parthian+Sogdian)'),
    'manre': ('manichaean_mixed', 'Manichaean Reader (MP+Parthian+Sogdian)'),
    'serms': ('parthian_sogdian', 'Sermon of the Soul (Parthian+Sogdian, NOT MP)'),
    'vd19': ('zand', 'Pahlavi Zand of Videvdad ch.19'),
    'snstrl': ('zoroastrian', 'Šāyast-nē-šāyast'),
    'snstrs': ('zoroastrian', 'Šāyast-nē-šāyast'),
    'zadspram': ('zoroastrian', 'Vizīdagīhā ī Zādspram'),
    'zwy': ('zoroastrian', 'Zand ī Vohuman Yasn'),
    'jamas': ('zoroastrian', 'Minor texts (Jamasp-Asana)'),
    'mpt': ('zoroastrian', 'Other minor texts'),
}

def count_titus():
    files = sorted(glob.glob(os.path.join(BASE, '05_TITUS/original/*.htm')))
    groups = {}
    lex_files, frame_files, text_files = [], [], []
    for f in files:
        b = os.path.basename(f)
        if b.endswith('lex.htm'):
            lex_files.append(b)
            continue
        if not re.search(r'\d+\.htm$', b):
            frame_files.append(b)
            continue
        grp = b.split('_')[0]
        trl, trc, var, n = titus_file_words(f)
        if n == 0:
            frame_files.append(b)
            continue
        text_files.append(b)
        # parallel-rendering rule
        if trl > 0 and trc > 0 and min(trl, trc) / max(trl, trc) > 0.6:
            canon, dup = max(trl, trc), min(trl, trc)
        else:
            canon, dup = trl + trc, 0
        g = groups.setdefault(grp, {'files': 0, 'canonical_words': 0,
                                    'duplicate_rendering_words': 0,
                                    'variant_words': 0, 'trl_words': 0,
                                    'trc_words': 0})
        g['files'] += 1
        g['canonical_words'] += canon
        g['duplicate_rendering_words'] += dup
        g['variant_words'] += var
        g['trl_words'] += trl
        g['trc_words'] += trc
    for grp, g in groups.items():
        sub, name = GROUP_MAP.get(grp, ('unknown', grp))
        g['subcorpus'] = sub
        g['work'] = name
    # cross-slug dedup: snstrl (transliteration) and snstrs (transcription) are
    # two renderings of ONE work — count the larger once, keep both file counts
    if 'snstrl' in groups and 'snstrs' in groups:
        a, b = groups.pop('snstrl'), groups.pop('snstrs')
        merged = dict(a)
        merged['canonical_words'] = max(a['canonical_words'], b['canonical_words'])
        merged['duplicate_rendering_words'] = max(a['duplicate_rendering_words'], b['duplicate_rendering_words']) + min(a['canonical_words'], b['canonical_words'])
        merged['trl_words'] = max(a['trl_words'], b['trl_words'])
        merged['trc_words'] = max(a['trc_words'], b['trc_words'])
        merged['files'] = a['files'] + b['files']
        merged['work'] = 'Šāyast-nē-šāyast (trl+trc counted once)'
        groups['snstr'] = merged
    return {'n_files_total': len(files), 'n_text_chunks': len(text_files),
            'n_frame_index': len(frame_files), 'n_lexicon': len(lex_files),
            'groups': groups}

# ---------------------------------------------------------------- Sasanika
def sasanika_sections(html):
    """Extract Transliteration/Transcription/Translation section text."""
    t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', html, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = unescape(t)
    t = re.sub(r'[ \t\r\n]+', ' ', t)
    secs = {}
    markers = ['Transliteration:', 'Transcription:', 'Translation:',
               'Greek Version:', 'Parthian Version:', 'Middle Persian Version:',
               'Bibliography:', 'Armenian Version:']
    idx = []
    for m in markers:
        i = t.find(m)
        if i >= 0:
            idx.append((i, m))
    idx.sort()
    for j, (i, m) in enumerate(idx):
        end = idx[j + 1][0] if j + 1 < len(idx) else min(len(t), i + 20000)
        secs[m.rstrip(':')] = t[i + len(m):end].strip()
    return secs

def count_sasanika():
    inv = [json.loads(l) for l in open(
        os.path.join(BASE, '04_Sasanika_Inscriptions/inscriptions_inventory.jsonl'),
        encoding='utf-8') if l.strip()]
    per_page = []
    tot = {'pages': len(inv), 'pages_with_text': 0, 'canonical_words': 0,
           'translation_words': 0, 'by_period': {}}
    for r in inv:
        if not (r.get('has_transliteration') or r.get('has_transcription')
                or r.get('text_completeness') in ('full', 'partial')):
            continue
        p = os.path.join(BASE, '04_Sasanika_Inscriptions', r['html_file'])
        if not os.path.exists(p):
            continue
        secs = sasanika_sections(open(p, encoding='utf-8', errors='replace').read())
        trl = len(wsplit(secs.get('Transliteration', '')))
        trc = len(wsplit(secs.get('Transcription', '')))
        trans = len(wsplit(secs.get('Translation', '')))
        if trl > 0 and trc > 0 and min(trl, trc) / max(trl, trc) > 0.6:
            canon, dup = max(trl, trc), min(trl, trc)
        else:
            canon, dup = trl + trc, 0
        tot['pages_with_text'] += 1
        tot['canonical_words'] += canon
        tot['translation_words'] += trans
        per = tot['by_period'].setdefault(r.get('period', 'unknown'),
                                          {'pages': 0, 'words': 0})
        per['pages'] += 1
        per['words'] += canon
        per_page.append({'id': r['identifier'], 'period': r.get('period'),
                         'trl_words': trl, 'trc_words': trc,
                         'canonical_words': canon,
                         'translation_words': trans,
                         'inv_trl_chars': r.get('transliteration_real_chars'),
                         'inv_trc_chars': r.get('transcription_real_chars')})
    return {'totals': tot, 'per_page': per_page}

if __name__ == '__main__':
    rep = {}
    rep['openampd'] = count_openampd()
    rep['titus'] = count_titus()
    rep['sasanika'] = count_sasanika()
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1)
    o = rep['openampd']['totals']
    print('OpenAMPD: docs=%d trl_words=%d trc_words=%d trans_words=%d canonical=%d dup_render=%d missing trl/trc/trans=%d/%d/%d'
          % (o['docs'], o['trl_words'], o['trc_words'], o['trans_words'],
             o['canonical_mp_words'], o['duplicate_rendering_words'],
             o['missing_trl'], o['missing_trc'], o['missing_trans']))
    t = rep['titus']
    print('TITUS: files=%d text_chunks=%d frame/index=%d lexicon=%d'
          % (t['n_files_total'], t['n_text_chunks'], t['n_frame_index'], t['n_lexicon']))
    for g in sorted(t['groups']):
        gg = t['groups'][g]
        print('  %-9s %-18s files=%4d canonical=%7d dup=%6d var=%5d'
              % (g, gg['subcorpus'], gg['files'], gg['canonical_words'],
                 gg['duplicate_rendering_words'], gg['variant_words']))
    s = rep['sasanika']['totals']
    print('Sasanika: pages=%d with_text=%d canonical_words=%d translation_words=%d'
          % (s['pages'], s['pages_with_text'], s['canonical_words'], s['translation_words']))
    for per, v in s['by_period'].items():
        print('  %-18s pages=%d words=%d' % (per, v['pages'], v['words']))
