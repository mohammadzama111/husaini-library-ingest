import urllib.request, hashlib, json, sys, re
HOSTS = ['https://zama-shai-book-library.edgeone.app/', 'https://zama-shia-book-library.vercel.app/']
API = 'https://ruwtcyjaqwujtlncpure.supabase.co/rest/v1/books?select=id'
KEY = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
def get(u, h=None):
    r = urllib.request.Request(u, headers=h or {'User-Agent': 'library-health/1'})
    with urllib.request.urlopen(r, timeout=30) as x: return x.status, x.read(), x.headers
def norm(b):
    # the mirror carries a deliberate noindex; ignore that one line when comparing builds
    s = b.decode('utf-8', 'replace')
    s = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots">', s)
    return hashlib.sha256(s.encode()).hexdigest()[:10]
bad, raw, normed = [], [], []
for h in HOSTS:
    try:
        s, b, _ = get(h); raw.append(hashlib.sha256(b).hexdigest()[:10]); normed.append(norm(b))
        if s != 200 or len(b) < 1000: bad.append(f'{h} odd response')
    except Exception as e: bad.append(f'{h} down ({type(e).__name__})'); raw.append('-'); normed.append('-')
if len(set(normed)) > 1: bad.append('hosts differ: ' + ' vs '.join(normed) + ' (raw ' + ' vs '.join(raw) + ')')
try:
    s, b, hd = get(API, {'apikey': KEY, 'Prefer': 'count=exact', 'Range': '0-0'}); n = hd.get('content-range', '?').split('/')[-1]
except Exception as e: n = '?'; bad.append(f'database error ({type(e).__name__})')
if bad: print('health: PROBLEM ' + '; '.join(bad))
else: print(f'health: both sites on the same build (raw {raw[0]} vs {raw[1]}, mirror noindex ignored), database ok ({n} books)')
sys.exit(1 if bad else 0)
