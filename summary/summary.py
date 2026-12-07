import urllib.request, json, os, datetime
API = 'https://ruwtcyjaqwujtlncpure.supabase.co/rest/v1/books'
KEY = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
since = (datetime.datetime.utcnow() - datetime.timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
def q(path, h):
    r = urllib.request.Request(API + path, headers={'apikey': KEY, **h})
    with urllib.request.urlopen(r, timeout=30) as x: return x.headers, json.loads(x.read() or b'[]')
hd, _ = q('?select=id', {'Prefer': 'count=exact', 'Range': '0-0'}); total = hd.get('content-range', '?').split('/')[-1]
_, new = q(f'?select=title&upload_date=gte.{since}&limit=50', {})
qp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'library', 'review_queue.json')
queue = len(json.load(open(qp))) if os.path.exists(qp) else 0
print(f'summary: library {total} books, {len(new)} added in last 24h, {queue} waiting in review queue')
