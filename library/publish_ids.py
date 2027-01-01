#!/usr/bin/env python3
"""Publish an explicit list of reviewed Internet Archive identifiers.

Manual only: a human (or the agent acting for them) has already decided these ids
belong in the library. Every id still has to clear the same guards as the daily job:
readable PDF, not already live by title, and not matched by the deny list.
One line per id, then a count.

Env: IDS (comma/space/newline separated), DRY_RUN (1 default), HF_TOKEN, INGEST_KEY.
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ingest, publish

def main():
    raw = os.environ.get('IDS', '')
    path = os.path.join(HERE, 'staged_ids.txt')
    if not raw.strip() and os.path.exists(path):
        raw = open(path, encoding='utf-8').read()
    ids = [x.strip() for x in raw.replace(',', ' ').split() if x.strip()]
    if not ids:
        print('publish_ids: no staged ids, nothing to do'); return 0
    dry = os.environ.get('DRY_RUN', '1') != '0'
    have = ingest.existing_titles()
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
        if ingest.norm(title) in have:
            print('DUP   %s | %s' % (ident, title)); skipped.append(ident); continue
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
        if ok: done += 1; have.add(ingest.norm(title))
        log.append({**rec, 'action': 'published' if ok else 'failed', 'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        time.sleep(1)
    json.dump(log, open(logpath, 'w'), ensure_ascii=False, indent=1)
    print('published %d of %d (%d skipped)' % (done, len(ids), len(skipped)))
    return 0 if done or dry else 1

if __name__ == '__main__':
    sys.exit(main())
