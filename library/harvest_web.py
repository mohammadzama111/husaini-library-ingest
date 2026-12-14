#!/usr/bin/env python3
"""Harvest book records from islamic-sources.com into a staged publish list.

Why this site: every book page embeds its own record as JSON - the book's PDF url, its
common title, and a `sect` field the site fills in itself. That turns the owner's content
rule into a field check: sect "shia" is in scope, anything else is skipped without
spending time on the title. The catalogue is enumerable from the book sitemaps.

usage: harvest_web.py [--limit N] [--sitemaps N]
Writes library/staged_web.json (merging with whatever is staged already) and prints counts.
"""
import os, sys, re, json, urllib.request, urllib.parse, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://islamic-sources.com'
SM = [SITE + '/ur/book-sitemap%s.xml' % s for s in ('', '2', '3')]
SB = 'https://ruwtcyjaqwujtlncpure.supabase.co'
ANON = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; HusainiLibraryHarvest/1.0; polite, a few pages a second)'}

def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')

def norm(t):
    t = (t or '').lower()
    t = re.sub(r'[\W_]+', ' ', t, flags=re.U)
    t = re.sub(r'\b(urdu|pdf|vol|volume|jild|part|book|translation|tarjuma|by|ki|ka|ke)\b', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def live_titles():
    out, start = set(), 0
    while True:
        req = urllib.request.Request('%s/rest/v1/books?select=title' % SB, headers={'apikey': ANON, 'Range': '%d-%d' % (start, start + 999)})
        with urllib.request.urlopen(req, timeout=60) as r:
            rows = json.loads(r.read())
        out |= {norm(x['title']) for x in rows}
        if len(rows) < 1000:
            return out
        start += 1000

def book_urls(n_sitemaps):
    urls = []
    for sm in SM[:n_sitemaps]:
        try:
            xml = get(sm)
        except Exception:
            continue
        urls += [u for u in re.findall(r'<loc>([^<]+)</loc>', xml) if '/archives/book/' in u]
    return urls

# The site fills `sect` in for everything it hosts, so the field alone cannot catch a book
# whose title says it refutes Shia fiqh. Those titles go to a review file for a human look
# instead of straight into the publish list.
SUSPECT = re.compile(
    r'جواب|رد |ردّ|حنفیہ|سنی|رضویہ|رضوی|قادری|بریلوی|دیوبند|وہابیت|ناصبی|سلفی|اہل حدیث|نعیمی|امجد علی|'
    r'مناظر اہل سنت|فاتح رضائیت|in answer to|refutation|refutation of', re.I)


def record_for(url):
    # the sitemap lists WordPress archive permalinks; the front end serves the same book
    # at /ur/books/<slug>, which is where the record JSON lives
    url = url.replace('/ur/archives/book/', '/ur/books/')
    try:
        p = get(url)
    except Exception:
        return None
    title = (re.findall(r'<title>([^<]*)</title>', p) or [''])[0].replace(' - Islamic sources', '').strip()
    recs = re.findall(r'"fields":\{"act_file":\[\{"act_file_name":"[^"]*","act_file_format":"pdf","act_file_doc":"([^"]+)"\}\].*?"act_joint_title":\{"title":"[^"]*","value":"([^"]*)"\}', p)
    pdf = next((u for u, t in recs if t.strip() == title), None)
    if pdf:
        # the record is JSON, so a filename with & arrives as \u0026 and a urllib request
        # rejects it; decode the escapes before the url is ever used
        pdf = pdf.encode('utf-8').decode('unicode_escape').encode('latin-1').decode('utf-8', 'replace')
    if not pdf:
        return None
    sect = ''
    m = re.search(r'"act_religion":\{"title":"[^"]*","value":"([^"]*)"\}', p)
    if m: sect = m.group(1).strip().lower()
    author = ''
    m = re.search(r'"act_author":\[\{"[^"]*":"([^"]+)"', p) or re.search(r'"act_nazer":\{"title":"[^"]*","value":"([^"]*)"\}', p)
    if m: author = m.group(1).strip()
    return {'id': urllib.parse.unquote(url.rsplit('/', 1)[-1])[:60], 'title': title, 'author': author, 'url': pdf, 'sect': sect, 'source': 'islamic-sources.com', 'page': url}

def main():
    limit = int(os.environ.get('LIMIT', '0')) or (int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 60)
    n_sm = int(sys.argv[sys.argv.index('--sitemaps') + 1]) if '--sitemaps' in sys.argv else 3
    path = os.path.join(HERE, 'staged_web.json')
    staged = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else []
    have = live_titles()
    staged_titles = {norm(x['title']) for x in staged}
    urls = book_urls(n_sm)
    seenpath = os.path.join(HERE, 'harvest_seen.json')
    seen = set(json.load(open(seenpath, encoding='utf-8'))) if os.path.exists(seenpath) else set()
    before = len(urls)
    urls = [u for u in urls if u.rsplit('/', 1)[-1] not in seen]
    print('sitemap urls: %d (%d already examined, %d to go)' % (before, len(seen), len(urls)))
    rev = []
    added = skipped_sect = dup = nopair = 0
    scanned = 0
    # walk in chunks and save after each one: a long sitemap must not lose the work done
    for i in range(0, len(urls), 40):
        if added >= limit:
            break
        chunk = urls[i:i + 40]
        with cf.ThreadPoolExecutor(max_workers=8) as ex:
            for rec in ex.map(record_for, chunk):
                scanned += 1
                if added >= limit:
                    break
                if not rec:
                    nopair += 1; continue
                if rec['sect'] and rec['sect'] != 'shia':
                    skipped_sect += 1; continue
                if SUSPECT.search(rec['title']) or SUSPECT.search(rec.get('author') or ''):
                    rec['why'] = 'title or author names a refutation / an Ahle Sunnat author'
                    rev.append(rec); continue
                n = norm(rec['title'])
                if n in have or n in staged_titles:
                    dup += 1; continue
                staged.append(rec); staged_titles.add(n); added += 1
        json.dump(staged, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        seen |= {u.rsplit('/', 1)[-1] for u in chunk}
        json.dump(sorted(seen), open(seenpath, 'w', encoding='utf-8'))
        print('  scanned %d, added %d' % (scanned, added), flush=True)
    json.dump(staged, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if rev:
        rp = os.path.join(HERE, 'web_review.json')
        old = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else []
        json.dump(old + rev, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('staged now %d (+%d this pass); skipped: %d not shia, %d already live/staged, %d no matching record' % (len(staged), added, skipped_sect, dup, nopair))
    for r in staged[-added:] if added else []:
        print('  +', r['sect'] or '?', '|', r['title'][:60], '|', r['url'].split('/')[-1][:50])

if __name__ == '__main__':
    main()
