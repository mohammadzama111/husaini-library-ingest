import urllib.request, hashlib, json, sys
HOSTS = ['https://zama-shai-book-library.edgeone.app/', 'https://zama-shia-book-library.vercel.app/']
API = 'https://ruwtcyjaqwujtlncpure.supabase.co/rest/v1/books?select=id'
KEY = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
def get(u, h=None):
    r = urllib.request.Request(u, headers=h or {'User-Agent': 'library-health/1'})
    with urllib.request.urlopen(r, timeout=30) as x: return x.status, x.read(), x.headers
bad, hashes = [], []
for h in HOSTS:
    try:
        s, b, _ = get(h); hashes.append(hashlib.sha256(b).hexdigest()[:10])
        if s != 200 or len(b) < 1000: bad.append(f'{h} odd response')
    except Exception as e: bad.append(f'{h} down ({type(e).__name__})'); hashes.append('-')
if len(set(hashes)) > 1: bad.append('hosts differ: ' + ' vs '.join(hashes))
try:
    s, b, hd = get(API, {'apikey': KEY, 'Prefer': 'count=exact', 'Range': '0-0'}); n = hd.get('content-range', '?').split('/')[-1]
except Exception as e: n = '?'; bad.append(f'database error ({type(e).__name__})')
print('health: ' + ('PROBLEM ' + '; '.join(bad) if bad else f'both sites up and identical, database ok ({n} books)'))
sys.exit(1 if bad else 0)
