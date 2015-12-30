"""Samoan-language version of the Constitution of Samoa (official edition as at 31 December 2015).

Reproduces constitution/constitution/sm/ from the official Samoan text (O le Faavae o le Malo Tutoatasi o Samoa),
as carried on WIPO Lex: https://wipolex-res.wipo.int/edocs/lexdocs/laws/sm/ws/ws029sm.pdf

    pdftotext -layout -enc UTF-8 ws029sm.pdf ws029sm.txt
    python append_sm.py ws029sm.txt <output-dir>

Splits the text into one file per article (art-NNN.md, art-NNN-a.md for lettered articles: the Samoan
letters A E I O U F G ... are the English a b c d e f ...) plus schedules.md.
Stdlib only.
"""
import re, sys, os, json
"""Parse Samoan constitution text (pdftotext -layout) into articles."""
def load(path):
    t = open(path, encoding='utf8').read().replace('\f', '\n')
    return t.split('\n')
def clean(lines):
    out = []
    for l in lines:
        if re.fullmatch(r'\s*\d{1,3}\s*', l):  # page number
            continue
        out.append(l.rstrip())
    return out
def parse(lines, start_re, end_re, head_re=r'^(\d+[A-Z]?)\.\s+(\S.*)$'):
    # body
    s = next(i for i, l in enumerate(lines) if re.search(start_re, l))
    e = next(i for i, l in enumerate(lines) if i > s and re.search(end_re, l))
    body = lines[s:e]
    arts = []; cur = None; pend = None
    for l in body:
        m = re.match(head_re, l)
        if pend is not None:
            pend[1] += ' ' + l.strip()
            if re.search(r'[:.]$', l.strip()):
                cur = {'num': pend[0], 'title': pend[1], 'lines': []}; arts.append(cur); pend = None
            continue
        if m and (not arts or True):
            num, title = m.group(1), m.group(2).strip()
            # sequence check: heading numbers increase
            if arts:
                pn = int(re.match(r'\d+', arts[-1]['num']).group())
                cn = int(re.match(r'\d+', num).group())
                if cn < pn or cn > pn + 2:
                    cur['lines'].append(l); continue
                if cn == pn and num == arts[-1]['num']:
                    cur['lines'].append(l); continue
            if re.search(r'[:.]$', title):
                cur = {'num': num, 'title': title, 'lines': []}; arts.append(cur)
            else:
                pend = [num, title]
            continue
        if cur is not None:
            cur['lines'].append(l)
    return arts
def paras(lines):
    out = []; buf = None
    for l in lines:
        s = l.strip()
        if not s:
            continue
        if re.match(r'^\(([0-9]+[A-Za-z]?|[a-z]{1,2}|[ivx]+|[A-Za-zāēīōū]{1,3})\)\s', s) or re.match(r'^\(.{0,6}\)$', s):
            if buf: out.append(buf)
            buf = s
        elif re.match(r'^[–\-•]\s', s) or buf is None:
            if buf: out.append(buf)
            buf = s
        else:
            buf += ' ' + s
    if buf: out.append(buf)
    return out
SM = ['A','E','I','O','U','F','G','L','M','N','P','S','T','V','H','K','R']
def fname(num):
    m = re.fullmatch(r'(\d+)([A-Z]?)', num)
    n, s = int(m.group(1)), m.group(2)
    return 'art-%03d%s.md' % (n, ('-' + chr(97 + SM.index(s))) if s else '')
def build(txt, out):
    lines = clean(load(txt))
    arts = parse(lines, r'^1\. Igoa ma le faamatalaga:', r'^\s+FAAMATALAGA\s*$')
    os.makedirs(out, exist_ok=True)
    for a in arts:
        body = '\n'.join(paras(a['lines']))
        open(os.path.join(out, fname(a['num'])), 'w', encoding='utf8', newline='\n').write('# %s. %s\n%s\n' % (a['num'], a['title'].rstrip(':'), body))
    s = next(i for i, l in enumerate(lines) if re.match(r'^\s+FAAMATALAGA\s*$', l))
    e = next(i for i, l in enumerate(lines) if 'FAAMATALAGA OTOOTO' in l)
    sch = [l.strip() for l in lines[s+1:e] if l.strip()]
    # schedules: headings are upper-case centered lines; keep lines, join wrapped
    text = ['# Faamatalaga']
    buf = ''
    for l in sch:
        if re.match(r'^\d+\. ', l) or l.isupper() or l.startswith('(') or re.match(r'^[A-Z]+ [A-Z]', l) and l.isupper():
            if buf: text.append(buf)
            buf = l
        else:
            buf += ' ' + l
    if buf: text.append(buf)
    open(os.path.join(out, 'schedules.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(text) + '\n')
    return arts
if __name__ == '__main__':
    arts = build(sys.argv[1], sys.argv[2]); print(len(arts), 'articles')
