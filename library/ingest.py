#!/usr/bin/env python3
"""Daily book ingest for Husaini Library. Free, polite, no logins.
Source: Internet Archive search API (public). Decides per item:
  PUBLISH (classical allow-list match, PDF, size ok, not duplicate) -> HF upload + Supabase ingest_book RPC
  REVIEW  (unknown author/title)  -> review_queue.json, never published automatically
  SKIP    (deny-list, duplicate, too big, not PDF)
Env: DRY_RUN=1 (default), HF_TOKEN, INGEST_KEY (only needed when DRY_RUN=0).
"""
import os, re, json, time, sys, urllib.request, urllib.parse

SB = 'https://ruwtcyjaqwujtlncpure.supabase.co'
ANON = 'sb_publishable_wdMlDUIT0jzJImPlyexzbQ_kA5eSP49'
DRY = os.environ.get('DRY_RUN', '1') != '0'
MAX_PUBLISH = int(os.environ.get('MAX_PUBLISH', '5'))
MAX_MB = 120
HERE = os.path.dirname(os.path.abspath(__file__))

ALLOW = [  # regex, classical authors / works only; everything else goes to review
 r'\bsaduq\b', r'\bsadooq\b', 'صدوق', r'\bmufid\b', r'\bmufeed\b', 'شیخ مفید', 'کلینی', r'\bkulayni\b', r'\bkulaini\b',
 r'usool? ?e? ?kaa?fi', r'\bal-?kaa?fi\b', 'اصول کافی', 'فروع الکافی', r'\bmajlisi\b', 'مجلسی', r'bihar ?(ul|al|-ul)? ?anwar', 'بحار الانوار',
 r'ibn ?e? ?shahr', 'شہر آشوب', 'شهر آشوب', r'sahifa(h)? ?e? ?(sajj?ad|kamila)', 'صحیفہ سجادیہ', 'صحیفه سجادیه', r'nahj(ul|-ul| ul| al|-al)? ?e? ?balagh', 'نہج البلاغہ', 'نهج البلاغه',
 r'maqtal e? ?(abi ?mikhnaf|mufid|mufeed|khwarizmi|khawarzmi|darbandi|sadooq|saduq)', 'مقتل ابی مخنف', 'مقتل خوارزمی', 'مقتل دربندی', r'ziyarat e (ashura|jamia|waris)', r'mafatih', 'مفاتیح الجنان', r'tabrasi', 'طبرسی', 'احتجاج', r'ihtijaj', r'\buyun\b', 'عیون اخبار',
 r'\bkhisal\b', 'الخصال', r'\btusi\b', 'طوسی', r'\bilal[- ]?(ul|ush|al)[- ]?shara', 'علل الشرائع', r'\bamali\b', 'امالی', r'manaqib e? ?(ale|aal)',
]
BROAD = ['مناقب']  # generic manaqib mention alone is not enough to auto-publish
BROAD_LATIN = re.compile(r'\bmanaqib\b')
DENY = [  # skip: sunni, occult, school/modern, polemics, unclear
 'sunni','سنی','deobandi','دیوبند','barelvi','بریلوی','بریلوى','wahabi','salafi','hanafi','bukhari','muslim sharif','tirmidhi','abu dawood','ibn kathir','ibn taymiyyah',
 # Urdu imprints and author names, added 1 Jan 2027: a Barelvi risala (Ahmad Raza Khan, 'فاضل بریلوی')
 # reached the shelf because DENY carried only the Latin 'barelvi'. A title in Urdu script has to be
 # matched in Urdu script.
 'احمد رضا خان','رضا خان','قادری','برکاتی','بندیالوی','سیفی','چشتی','مجددی','نعیمی','مصباحی','رضوی بریلوی',
 'اہل سنت','اہلسنت','غیر مقلد','اہل حدیث','اہلحدیث','خلفائے راشدین','عشرہ مبشرہ','اعلیٰ حضرت','مکتبہ حامدیہ',
 'rawafiz','روافض','shaikhain','شیخین','afzali','افضلیت','radd','mazhab e haq','nasibi','ناصبی','takfir','tabarra',
 'jadu','jaadu','taweez','amliyat','black magic','ilm e jafar','numerology','horoscope','jantri','جنتری',
 'school','class ','textbook','guide book','past paper','mcq','ncert','novel','afsana','shayari','ghazal','imran series','romantic',
 'christian','bible','hindu','qadiani','ahmadi','hayat ul haiwan','حیات الحیوان',
]
LIVING_HINT = ['makarem','makarim','sistani','khamenei','khamenai','subhani','misbah','qaraati','qiraati','javadi amoli','shirazi',
 'ڈاکٹر','dr.','dr ','doctor','حج','hajj','umrah','عمرہ','professor','پروفیسر','gharavi','alamili','gharawi','khomeini','khumaini','muzaffar','shiabookspdf','sayyid hasan','najafi','نجفی']  # modern/living -> review, never auto

def norm(t):
    t = t.lower()
    t = re.sub(r'[\W_]+', ' ', t, flags=re.U)
    t = re.sub(r'\b(urdu|pdf|vol|volume|jild|part|book|translation|tarjuma|by|ki|ka|ke|ur|en)\b', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def get(url, headers=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=headers or {'User-Agent': 'HusainiLibraryIngest/1.0 (polite; daily)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            time.sleep(2 * (i + 1))
    return None

def existing_titles():
    out, start = set(), 0
    while True:
        h = {'apikey': ANON, 'Range': f'{start}-{start+999}'}
        b = get(f'{SB}/rest/v1/books?select=title', h)
        if b is None: raise SystemExit('cannot read books table')
        rows = json.loads(b)
        out |= {norm(r['title']) for r in rows}
        if len(rows) < 1000: break
        start += 1000
    return out

def existing_books():
    """Every row's title, author and file size, keyed by the normalised title.

    The title alone is not proof that a staged id is already on the shelf: a different
    book with an identical title would be skipped and nobody would see it go (main,
    2 Jan 2027). So this returns enough to compare author and size as well, and the
    publisher sends anything it cannot settle to library/dup_uncertain.json instead of
    dropping it silently.
    """
    out, start = {}, 0
    while True:
        h = {'apikey': ANON, 'Range': f'{start}-{start+999}'}
        b = get(f'{SB}/rest/v1/books?select=title,author,file_size,file_url&limit=1000&offset={start}', h)
        if b is None: raise SystemExit('cannot read books table')
        rows = json.loads(b)
        for r in rows:
            out.setdefault(norm(r.get('title') or ''), []).append({
                'title': r.get('title') or '', 'author': r.get('author') or '',
                'size': int(r.get('file_size') or 0), 'file_url': r.get('file_url') or ''})
        if len(rows) < 1000: break
        start += 1000
    return out


def classify(title, creator):
    s = f'{title} {creator or ""}'.lower()
    if any(d in s for d in DENY): return 'SKIP', 'deny-list'
    if any(l in s for l in LIVING_HINT): return 'REVIEW', 'possible modern/living author'
    if any(re.search(a, s) for a in ALLOW): return 'PUBLISH', 'classical allow-list'
    if any(b in s for b in BROAD) or BROAD_LATIN.search(s): return 'REVIEW', 'generic manaqib match'
    return 'REVIEW', 'unknown author/title'

QUERIES = [
 'subject:shia AND language:urdu', 'title:(nahj al balagha) AND language:urdu', 'title:(maqtal) AND language:urdu',
 'title:(saduq OR sadooq) AND language:urdu', 'title:(mufid OR mufeed) AND language:urdu', 'title:(majlisi) AND language:urdu',
 'title:(sahifa sajjadiya) AND language:urdu', 'title:(ziyarat) AND language:urdu', 'title:(manaqib) AND language:urdu',
]

def search(q, rows=40):
    url = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({
        'q': f'({q}) AND mediatype:texts', 'fl[]': ['identifier', 'title', 'creator', 'downloads'], 'rows': rows, 'output': 'json'}, doseq=True)
    b = get(url)
    return json.loads(b)['response']['docs'] if b else []

def pdf_file(ident):
    b = get(f'https://archive.org/metadata/{ident}')
    if not b: return None
    files = json.loads(b).get('files', [])
    pdfs = [f for f in files if f.get('name', '').lower().endswith('.pdf') and f.get('source') in ('original', None)]
    pdfs = [f for f in pdfs if int(f.get('size', 0) or 0) > 20000]
    if not pdfs: return None
    pdfs.sort(key=lambda f: -int(f.get('size', 0) or 0))
    return pdfs[0]

def main():
    have = existing_titles()
    qpath = os.path.join(HERE, 'review_queue.json'); lpath = os.path.join(HERE, 'ingest_log.json')
    queue = json.load(open(qpath)) if os.path.exists(qpath) else []
    seen_ids = {q['id'] for q in queue}
    log = json.load(open(lpath)) if os.path.exists(lpath) else []
    done_ids = {l['id'] for l in log}
    published = 0; stats = {'PUBLISH': 0, 'REVIEW': 0, 'SKIP': 0, 'DUP': 0}
    for q in QUERIES[:int(os.environ.get('NQ','99'))]:
        for d in search(q):
            ident = d['identifier']; title = d.get('title') or ident
            if isinstance(title, list): title = title[0]
            creator = d.get('creator'); creator = ', '.join(creator) if isinstance(creator, list) else creator
            if ident in done_ids or ident in seen_ids: continue
            if norm(title) in have: stats['DUP'] += 1; continue
            act, why = classify(title, creator)
            f = pdf_file(ident) if act != 'SKIP' else None
            if act != 'SKIP' and not f: act, why = 'SKIP', 'no pdf'
            if f and int(f['size']) > MAX_MB * 1024 * 1024: act, why = 'REVIEW', 'too big for auto'
            stats[act] += 1
            rec = {'id': ident, 'title': title, 'creator': creator, 'why': why, 'file': f and f['name'], 'size': f and int(f['size'])}
            if act == 'REVIEW':
                # The search API truncates long titles; the metadata API has the whole one. On
                # 1 Jan a Barelvi risala was queued with its title cut at 60 characters, so the
                # words that identify it ("فاضل بریلوی") were missing from the record a person
                # reads before deciding. Ask the metadata endpoint for the real title and creator.
                try:
                    _b = get('https://archive.org/metadata/%s' % ident)
                    _md = (json.loads(_b).get('metadata') or {}) if _b else {}
                    _t = _md.get('title'); _t = (_t[0] if isinstance(_t, list) else _t) or title
                    _c = _md.get('creator'); _c = ', '.join(_c) if isinstance(_c, list) else (_c or creator or '')
                    rec['title'] = _t.strip()
                    rec['creator'] = _c.strip()
                    rec['title_source'] = 'metadata'
                except Exception:
                    pass
                queue.append(rec); seen_ids.add(ident)
            elif act == 'SKIP': log.append({**rec, 'action': 'skip'}); done_ids.add(ident)
            elif act == 'PUBLISH':
                if published >= MAX_PUBLISH: continue
                if DRY: print('WOULD PUBLISH', title, '|', creator, '|', f['name'], f['size']); continue
                import publish  # same folder; needs HF_TOKEN + INGEST_KEY
                if publish.publish(rec, f): published += 1; have.add(norm(title)); log.append({**rec, 'action': 'published'}); done_ids.add(ident)
            time.sleep(1)
    json.dump(queue, open(qpath, 'w'), ensure_ascii=False, indent=1)
    json.dump(log, open(lpath, 'w'), ensure_ascii=False, indent=1)
    print('stats', stats, 'published', published, 'review_queue', len(queue))

if __name__ == '__main__':
    main()
