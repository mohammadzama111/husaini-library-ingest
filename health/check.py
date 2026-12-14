"""Library health: two hosts, one database.

What it must catch, in the order that matters:
  * a host down, or serving a page that is not the site
  * the canonical catalogue and the table disagreeing (the failure that went unnoticed
    for three days: the shelf said 1,235 while the table held 1,298)
  * the mirror serving something the canonical host does not, or running ahead of it

What it must NOT do: go red every morning because the mirror is deliberately one deploy
behind between the daily publish and the 11:00 catch-up. That is a scheduled lag, so it is
reported as a warning that names the distance. It only fails when the mirror is more than
a full day behind, because by then the fallback is not a fallback.
"""
import urllib.request, json, re, sys, datetime

CANON = 'https://zama-shai-book-library.edgeone.app/'
MIRROR = 'https://zama-shia-book-library.vercel.app/'
API = 'https://ruwtcyjaqwujtlncpure.supabase.co/rest/v1/books?select=id'
KEY = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
LAG_LIMIT_HOURS = 24
UA = {'User-Agent': 'library-health/2'}

def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read(), r.headers

def stamp(base):
    s, b, _ = get(base + 'version.txt')
    name, ts, digest = b.decode().strip().split()[:3]
    when = datetime.datetime.fromisoformat(ts.replace('Z', '+00:00'))
    return name, when, digest

def number(name):
    m = re.search(r'(\d+)$', name or '')
    return int(m.group(1)) if m else None

def catalogue(base):
    """The catalogue the served page actually fetches, and its row count."""
    s, page, _ = get(base)
    html = page.decode('utf-8', 'replace')
    m = re.search(r'data/books\.([a-f0-9]+)\.json', html)
    if not m:
        return None, None, 'no catalogue reference in the served page'
    s, body, _ = get('%sdata/books.%s.json' % (base, m.group(1)))
    d = json.loads(body)
    rows = d if isinstance(d, list) else d.get('books', [])
    return m.group(1), len(rows), None

bad, warn = [], []
try:
    c_name, c_when, c_digest = stamp(CANON)
except Exception as e:
    bad.append('canonical version.txt unreadable (%s)' % type(e).__name__); c_name = c_when = None
try:
    m_name, m_when, m_digest = stamp(MIRROR)
except Exception as e:
    bad.append('mirror version.txt unreadable (%s)' % type(e).__name__); m_name = m_when = None

for base, label in ((CANON, 'canonical'), (MIRROR, 'mirror')):
    try:
        s, b, _ = get(base)
        if s != 200 or len(b) < 1000:
            bad.append('%s homepage odd response (%s, %d bytes)' % (label, s, len(b)))
    except Exception as e:
        bad.append('%s homepage down (%s)' % (label, type(e).__name__))
    try:
        s, b, _ = get(base + 'books.html')
        if s != 200 or len(b) < 1000:
            bad.append('%s books.html odd response (%s)' % (label, s))
    except Exception as e:
        bad.append('%s books.html down (%s)' % (label, type(e).__name__))

try:
    s, b, hd = get(API, {'apikey': KEY, 'Prefer': 'count=exact', 'Range': '0-0'})
    table = int(hd.get('content-range', '/0').split('/')[-1])
except Exception as e:
    table = None; bad.append('database error (%s)' % type(e).__name__)

c_rows = m_rows = None
if c_name:
    try:
        _, c_rows, err = catalogue(CANON)
        if err: bad.append('canonical: ' + err)
    except Exception as e:
        bad.append('canonical catalogue unreadable (%s)' % type(e).__name__)
if m_name:
    try:
        _, m_rows, err = catalogue(MIRROR)
        if err: bad.append('mirror: ' + err)
    except Exception as e:
        bad.append('mirror catalogue unreadable (%s)' % type(e).__name__)

if table is not None and c_rows is not None and c_rows > table:
    bad.append('canonical shelf %d is larger than the table %d' % (c_rows, table))
if table is not None and c_rows is not None and table - c_rows > max(10, table // 100):
    bad.append('canonical shelf %d is %d rows behind the table %d' % (c_rows, table - c_rows, table))

if c_name and m_name:
    if number(m_name) and number(c_name) and number(m_name) > number(c_name):
        bad.append('mirror %s is ahead of canonical %s' % (m_name, c_name))
    elif m_digest != c_digest:
        age_h = (datetime.datetime.now(datetime.timezone.utc) - m_when).total_seconds() / 3600.0
        dist = (number(c_name) - number(m_name)) if (number(c_name) and number(m_name)) else None
        msg = 'mirror on %s, canonical on %s%s, last mirror deploy %s (%.1fh ago)' % (
            m_name, c_name, ' (%d builds behind)' % dist if dist is not None else '',
            m_when.strftime('%d %b %H:%MZ'), age_h)
        if age_h > LAG_LIMIT_HOURS:
            bad.append('mirror more than a day behind: ' + msg)
        else:
            warn.append(msg)

if c_rows is not None:
    print('health: canonical %s shelf %d of %d table rows' % (c_name, c_rows, table if table is not None else -1))
if bad:
    print('health: PROBLEM ' + '; '.join(bad))
for w in warn:
    print('health: WARNING ' + w)
if not bad:
    print('health: OK' + (' (mirror lag is a scheduled catch-up, not a failure)' if warn else ''))
sys.exit(1 if bad else 0)
