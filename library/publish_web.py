#!/usr/bin/env python3
"""Publish books from a book website, given a direct PDF URL.

The Internet Archive route (publish.py) builds its URL from an IA identifier. This one
takes the URL as it is, so a site's own download link works the same way: download,
cover from page 1, upload both to the Hugging Face dataset, insert the row through the
Supabase RPC with INGEST_KEY. Nothing is written to disk that holds a secret.

Input: library/staged_web.json - a list of {id, title, author, url}
Env:   DRY_RUN (1 default), HF_TOKEN, INGEST_KEY
Prints one line per book and a final "published N of M".
"""
import os, sys, json, re, hashlib, subprocess, urllib.request, urllib.parse, glob, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish

def safe_url(url):
    # the site stores some files under names with spaces and Urdu letters; quote the path
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, urllib.parse.quote(parts.path), parts.query, ''))

def fetch(url, dest, timeout=300):
    req = urllib.request.Request(safe_url(url), headers={'User-Agent': 'HusainiLibraryIngest/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, 'wb') as o:
        shutil.copyfileobj(r, o)

def publish_url(rec):
    # rec['page'] is the book's page on the source site (harvest_web keeps it). The row
    # records that page, so the book can always be traced back to what it was copied from.
    url = rec['url']; title = (rec.get('title') or '').strip()
    bid = 'w' + hashlib.sha1(url.encode()).hexdigest()[:11]
    work = '/tmp/web_%s' % bid; os.makedirs(work, exist_ok=True)
    pdf = '%s/%s.pdf' % (work, bid)
    try:
        fetch(url, pdf)
        size = os.path.getsize(pdf)
        if size < 20000 or open(pdf, 'rb').read(5) != b'%PDF-':
            msg = 'not a pdf (%d bytes)' % size
            print('NOTPDF %s | %s | %s' % (rec.get('id'), title, msg)); return False, msg
        subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-jpeg', '-scale-to', '600',
                        '-jpegopt', 'quality=72', pdf, '%s/cov' % work], check=True)
        cov = glob.glob('%s/cov-*.jpg' % work)[0]
        jpg = '%s/%s.jpg' % (work, bid); os.replace(cov, jpg)
        from huggingface_hub import HfApi
        api = HfApi(token=os.environ['HF_TOKEN'])
        api.upload_file(path_or_fileobj=pdf, path_in_repo='books/%s.pdf' % bid, repo_id=publish.REPO, repo_type='dataset')
        api.upload_file(path_or_fileobj=jpg, path_in_repo='books/%s.jpg' % bid, repo_id=publish.REPO, repo_type='dataset')
        row = {'id': bid, 'title': title, 'author': rec.get('author') or '', 'file_name': url.split('/')[-1],
               'file_type': 'application/pdf', 'file_size': size, 'uploaded_by': 'husaini_library', 'downloads': 0,
               'cover_color': '#4c8c6a',
               'file_url': 'https://huggingface.co/datasets/%s/resolve/main/books/%s.pdf' % (publish.REPO, bid),
               'storage_path': 'books/%s.pdf' % bid, 'category': publish.category(title),
               'description': 'EN: %s (source: %s)' % (title, rec.get('page') or rec.get('source') or url)}
        body = json.dumps({'p_key': os.environ['INGEST_KEY'], 'p_row': row}).encode()
        req = urllib.request.Request('%s/rest/v1/rpc/ingest_book' % publish.SB, data=body, method='POST',
                                     headers={'apikey': publish.ANON, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as r:
            ok = r.status in (200, 204)
        print(('OK    ' if ok else 'FAIL  ') + '%s | %s | %.1f MB' % (bid, title, size / 1048576))
        return ok, ('' if ok else 'the database refused the row')
    except Exception as e:
        msg = '%s: %s' % (type(e).__name__, str(e)[:160])
        print('ERROR %s | %s | %s' % (rec.get('id'), title, msg)); return False, msg
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    path = os.path.join(HERE, 'staged_web.json')
    if not os.path.exists(path):
        print('publish_web: no staged_web.json, nothing to do'); return 0
    items = json.load(open(path, encoding='utf-8'))
    if not items:
        print('publish_web: staged list is empty, nothing to do'); return 0
    dry = os.environ.get('DRY_RUN', '1') != '0'
    done = 0
    lines = []
    for rec in items:
        if not rec.get('url'):
            print('SKIP  %s | no url' % rec.get('id')); continue
        if dry:
            print('WOULD %s | %s | %s' % (rec.get('id'), rec.get('title'), rec['url'].split('/')[-1])); continue
        ok, why = publish_url(rec)
        lines.append('%s %s | %s%s' % ('OK  ' if ok else 'FAIL', rec.get('title'), rec['url'],
                                       ('  <- ' + why) if why else ''))
        if ok: done += 1
        time.sleep(1)
    try:
        rep = os.path.join(HERE, '..', 'report')
        os.makedirs(rep, exist_ok=True)
        open(os.path.join(rep, 'publish_web.md'), 'w', encoding='utf-8').write(
            '# publish_web %s\npublished %d of %d\n\n%s\n' % (
                time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), done, len(items), '\n'.join(lines)))
    except Exception:
        pass
    print('published %d of %d' % (done, len(items)))
    return 0

if __name__ == '__main__':
    sys.exit(main())
