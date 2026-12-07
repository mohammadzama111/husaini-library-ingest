import urllib.request, json, os, sys
API = 'https://ruwtcyjaqwujtlncpure.supabase.co/rest/v1/books'
KEY = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
COLS = 'id,title,author,category,file_name,file_size,upload_date,downloads,cover_color,file_url,storage_path,description,status'
rows, i = [], 0
while True:
    r = urllib.request.Request(f'{API}?select={COLS}&order=id', headers={'apikey': KEY, 'Range-Unit': 'items', 'Range': f'{i}-{i+999}'})
    with urllib.request.urlopen(r, timeout=60) as x: part = json.loads(x.read())
    rows += part
    if len(part) < 1000: break
    i += 1000
here = os.path.dirname(os.path.abspath(__file__)); p = os.path.join(here, 'books_latest.json')
old = len(json.load(open(p))) if os.path.exists(p) else 0
if old and len(rows) < old * 0.9:
    print(f'backup: PROBLEM count dropped {old} -> {len(rows)}, kept old copy'); sys.exit(1)
json.dump(rows, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
print(f'backup: saved {len(rows)} books (previous {old}); public columns only, no emails')
