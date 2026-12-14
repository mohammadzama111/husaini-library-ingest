#!/usr/bin/env python3
"""Read the opening pages of an Internet Archive item without downloading the PDF.

Archive.org keeps an OCR text file next to the scan (<item>_djvu.txt). Reading its
first lines is how an item whose metadata says only "unknown author/title" gets a
real title and author instead of sitting in the review queue forever.

usage: titlepage.py <id> [<id> ...]     prints the first CHARS characters per item
env:   CHARS (default 1800)
"""
import sys, json, os, re, urllib.request
CHARS = int(os.environ.get('CHARS', '1800'))

def get(url, timeout=90):
    req = urllib.request.Request(url, headers={'User-Agent': 'HusainiLibraryIngest/1.0 (polite)'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def text_for(ident):
    meta = json.loads(get('https://archive.org/metadata/%s' % ident))
    files = meta.get('files', [])
    cands = [f['name'] for f in files if f.get('name', '').lower().endswith('_djvu.txt')]
    if not cands:
        cands = [f['name'] for f in files if f.get('name', '').lower().endswith('.txt')]
    if not cands:
        return None, 'no ocr text on the item'
    name = sorted(cands, key=len)[0]
    raw = get('https://archive.org/download/%s/%s' % (ident, urllib.request.quote(name)))
    t = raw.decode('utf-8', 'replace')
    t = re.sub(r'\n{2,}', '\n', t)
    return name, t

for ident in sys.argv[1:]:
    print('=' * 70)
    print('ID:', ident)
    try:
        name, t = text_for(ident)
    except Exception as e:
        print('ERROR', type(e).__name__, e); continue
    if t is None:
        print('NO TEXT:', name); continue
    print('ocr file:', name, 'chars:', len(t))
    print(t[:CHARS].strip())
