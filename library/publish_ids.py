#!/usr/bin/env python3
"""Publish an explicit list of reviewed Internet Archive identifiers.

Manual only: a human (or the agent acting for them) has already decided these ids
belong in the library. Every id still has to clear the same guards as the daily job:
readable PDF, not already live by title, and not matched by the deny list.
One line per id, then a count.

Env: IDS (comma/space/newline separated), DRY_RUN (1 default), HF_TOKEN, INGEST_KEY.
"""
import os, re, sys, json, time, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ingest, publish


def _same_author(a, b):
    a, b = ingest.norm(a or ''), ingest.norm(b or '')
    if not a or not b: return None                       # nothing to compare, not a no
    return a == b or a in b or b in a


def _close(x, y, tol=0.12):
    if not x or not y: return None
    return abs(x - y) <= tol * max(x, y)


PAGES_MAX_MB = 60      # a page count is not worth pulling a 200 MB scan for


def _pages_of(url, size=0, name=''):
    """Page count of a PDF we can fetch, or 0. pdfinfo comes with the workflow's poppler-utils."""
    if not url: return 0
    if size and size > PAGES_MAX_MB * 1024 * 1024:
        return 0
    try:
        b = ingest.get(url)
        if not b: return 0
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as fh:
            fh.write(b); path = fh.name
        try:
            out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=180).stdout
            m = re.search(r'^Pages:\s+(\d+)', out, re.M)
            return int(m.group(1)) if m else 0
        finally:
            os.unlink(path)
    except Exception:                                    # noqa: BLE001 - a page count we cannot read is just missing
        return 0


def dup_check(nt, title, creator, ident, have):
    """Is this staged id the same book as the row whose title it shares?

    Title alone is not proof: a different book with an identical title would be skipped
    and nobody would ever see it go (main, 2 Jan 2027). So compare the author and the file
    size too, and where those disagree, the page count of the two files. Only a clear
    match is DUP; anything else is SHAK and goes to library/dup_uncertain.json for main.
    """
    rows = have[nt]
    f = ingest.pdf_file(ident) or {}
    size = int(f.get('size', 0) or 0)
    best = None
    for r in rows:
        sa, so = _same_author(creator, r.get('author')), _close(size, r.get('size'))
        score = (2 if sa is True else 0) + (1 if so is True else 0)
        if best is None or score > best[0]:
            best = (score, sa, so, r)
    _, sa, so, r = best
    if sa is True and so is True:
        return 'DUP', 'same author and file size (%d bytes)' % size, r
    if sa is None and so is True:
        return 'DUP', 'no author on either side, same file size (%d bytes)' % size, r
    cand_pages = _pages_of('https://archive.org/download/%s/%s' % (ident, urllib_quote(f.get('name', ''))), size)
    row_pages = _pages_of(r.get('file_url'), r.get('size') or 0)
    if cand_pages and row_pages and abs(cand_pages - row_pages) <= 2:
        return 'DUP', 'same page count (%d) though author/size differ' % cand_pages, r
    why = 'author %r vs %r; size %s vs %s; pages %s vs %s' % (
        creator or '', r.get('author') or '', size or '?', r.get('size') or '?',
        cand_pages or '?', row_pages or '?')
    return 'SHAK', why, r


def urllib_quote(name):
    import urllib.parse
    return urllib.parse.quote(name or '')


def main():
    raw = os.environ.get('IDS', '')
    path = os.path.join(HERE, 'staged_ids.txt')
    if not raw.strip() and os.path.exists(path):
        raw = open(path, encoding='utf-8').read()
    ids = [x.strip() for x in raw.replace(',', ' ').split() if x.strip()]
    if not ids:
        print('publish_ids: no staged ids, nothing to do'); return 0
    dry = os.environ.get('DRY_RUN', '1') != '0'
    have = ingest.existing_books()
    shak = []
    logpath = os.path.join(HERE, 'publish_ids_log.json')
    log = json.load(open(logpath)) if os.path.exists(logpath) else []
    done = 0; skipped = []
    limit = int(os.environ.get('LIMIT', '0') or 0)
    for ident in ids:
        if limit and done >= limit:
            print('LIMIT reached (%d published this run)' % done); break
        b = ingest.get('https://archive.org/metadata/%s' % ident)
        if not b:
            print('MISS  %s (no metadata)' % ident); skipped.append(ident); continue
        md = json.loads(b).get('metadata', {}) or {}
        title = md.get('title') or ident
        if isinstance(title, list): title = title[0]
        creator = md.get('creator'); creator = ', '.join(creator) if isinstance(creator, list) else (creator or '')
        nt = ingest.norm(title)
        if nt in have:
            verdict, why, row = dup_check(nt, title, creator, ident, have)
            if verdict == 'DUP':
                print('DUP   %s | %s | %s' % (ident, title, why)); skipped.append(ident); continue
            shak.append({'id': ident, 'title': title, 'creator': creator,
                         'matched_title': row.get('title'), 'matched_author': row.get('author'),
                         'why': why, 'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
            print('SHAK  %s | %s | %s' % (ident, title, why)); skipped.append(ident); continue
        act, why = ingest.classify(title, creator)
        if act == 'SKIP':
            print('FILTER %s | %s | %s' % (ident, title, why)); skipped.append(ident); continue
        f = ingest.pdf_file(ident)
        if not f:
            print('NOPDF %s | %s' % (ident, title)); skipped.append(ident); continue
        rec = {'id': ident, 'title': title, 'creator': creator, 'why': 'reviewed, explicit', 'file': f['name'], 'size': int(f.get('size', 0) or 0)}
        max_mb = int(os.environ.get('MAX_MB', '120'))
        if rec['size'] > max_mb * 1024 * 1024:
            print('TOOBIG %s | %s | %d MB > %d MB' % (ident, title, rec['size'] // 1048576, max_mb))
            skipped.append(ident); continue
        if dry:
            print('WOULD %s | %s | %s | %s bytes' % (ident, title, f['name'], rec['size'])); continue
        ok = publish.publish(rec, f)
        print(('OK    ' if ok else 'FAIL  ') + '%s | %s' % (ident, title))
        if ok:
            done += 1
            have.setdefault(ingest.norm(title), []).append(
                {'title': title, 'author': creator, 'size': rec['size'], 'file_url': ''})
        log.append({**rec, 'action': 'published' if ok else 'failed', 'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        time.sleep(1)
    json.dump(log, open(logpath, 'w'), ensure_ascii=False, indent=1)
    spath = os.path.join(HERE, 'dup_uncertain.json')
    if shak:
        json.dump(shak, open(spath, 'w'), ensure_ascii=False, indent=1)
        print('%d id(s) share a title with a shelf book but could not be shown to be the same book '
              '- see library/dup_uncertain.json' % len(shak))
    print('published %d of %d (%d skipped)' % (done, len(ids), len(skipped)))
    return 0 if done or dry else 1

if __name__ == '__main__':
    sys.exit(main())
