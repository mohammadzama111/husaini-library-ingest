"""Publish one approved item: download PDF from Internet Archive, make cover, upload to Hugging Face, insert via Supabase RPC.
Secrets come only from environment (GitHub Actions secrets): HF_TOKEN, INGEST_KEY. Nothing is written to disk that contains them."""
import os, re, json, hashlib, subprocess, urllib.request, urllib.parse, glob, shutil, time

SB = 'https://ruwtcyjaqwujtlncpure.supabase.co'
ANON = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'  # public publishable key (read-only by RLS)
REPO = 'husainilibrary/husaini-library-books'
CAT = 'Aqaid'

def category(title):
    t = title.lower()
    if any(k in t for k in ('maqtal', 'مقتل', 'tareekh', 'تاریخ')): return 'Tareekh'
    if any(k in t for k in ('ziyarat', 'زیارت', 'dua', 'دعا', 'sahifa', 'صحیفہ', 'mafatih', 'مفاتیح')): return 'Duas & Ziyarat'
    if any(k in t for k in ('kafi', 'کافی', 'bihar', 'بحار', 'amali', 'امالی', 'khisal', 'خصال', 'ilal', 'علل')): return 'Aqaid'
    return CAT

def publish(rec, f):
    ident = rec['id']; name = f['name']
    bid = 'a' + hashlib.sha1(ident.encode()).hexdigest()[:11]   # stable id: reruns never duplicate
    work = f'/tmp/ing_{bid}'; os.makedirs(work, exist_ok=True)
    pdf = f'{work}/{bid}.pdf'
    url = 'https://archive.org/download/%s/%s' % (ident, urllib.parse.quote(name))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'HusainiLibraryIngest/1.0'})
        with urllib.request.urlopen(req, timeout=300) as r, open(pdf, 'wb') as o:
            shutil.copyfileobj(r, o)
        size = os.path.getsize(pdf)
        if size < 20000 or open(pdf, 'rb').read(5) != b'%PDF-': print('not a pdf', ident); return False
        subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-jpeg', '-scale-to', '600', '-jpegopt', 'quality=72', pdf, f'{work}/cov'], check=True)
        cov = glob.glob(f'{work}/cov-*.jpg')[0]; os.replace(cov, f'{work}/{bid}.jpg')
        from huggingface_hub import HfApi
        api = HfApi(token=os.environ['HF_TOKEN'])
        api.upload_file(path_or_fileobj=pdf, path_in_repo=f'books/{bid}.pdf', repo_id=REPO, repo_type='dataset')
        api.upload_file(path_or_fileobj=f'{work}/{bid}.jpg', path_in_repo=f'books/{bid}.jpg', repo_id=REPO, repo_type='dataset')
        # The row's title is the book's own name from the source record, not the file name: the
        # file name is "Mujhe_hai_Hukum_e_Azan_2024_AbuAbdullah.pdf" and a reader should never see
        # that. The file name is only the fallback when the record carries no title.
        title = (rec.get('title') or '').strip() or re.sub(r'\.pdf$', '', name, flags=re.I).strip()
        # The source *page*, not just the site: a row that records only a domain cannot be
        # checked against what it came from later, and 1,490 rows arrived that way.
        row = {'id': bid, 'title': title, 'author': (rec.get('creator') or '').strip(), 'file_name': name, 'file_type': 'application/pdf', 'file_size': size,
               'uploaded_by': 'husaini_library', 'downloads': 0, 'cover_color': '#4c8c6a',
               'file_url': f'https://huggingface.co/datasets/{REPO}/resolve/main/books/{bid}.pdf', 'storage_path': f'books/{bid}.pdf',
               'category': category(title), 'description': 'EN: ' + rec['title'] + ' (source: https://archive.org/details/' + ident + ')'}
        body = json.dumps({'p_key': os.environ['INGEST_KEY'], 'p_row': row}).encode()
        req = urllib.request.Request(f'{SB}/rest/v1/rpc/ingest_book', data=body, method='POST',
                                     headers={'apikey': ANON, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as r:
            ok = r.status in (200, 204)
        print('published', bid, title); return ok
    except Exception as e:
        print('publish failed', ident, type(e).__name__); return False
    finally:
        shutil.rmtree(work, ignore_errors=True)
