#!/usr/bin/env python3
"""Delete named files from the Hugging Face dataset - only the ones a person listed.

Why a list and not a rule: main, 1 Jan 2027, allowed deleting the files of one wrong book
(the Barelvi risala that reached the shelf) and nothing else. So this reads
library/delete_files.json, prints every path it touches, and refuses to run when the list is
empty. It never guesses a path.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, 'delete_files.json')
REPO = 'husainilibrary/husaini-library-books'
paths = []
if os.path.exists(LIST):
    paths = [p.strip() for p in json.load(open(LIST, encoding='utf-8')).get('paths', []) if p.strip()]
if not paths:
    print('cleanup: nothing listed, nothing deleted')
    sys.exit(0)
from huggingface_hub import HfApi
api = HfApi(token=os.environ['HF_TOKEN'])
bad = 0
for p in paths:
    try:
        api.delete_file(path_in_repo=p, repo_id=REPO, repo_type='dataset')
        print('deleted', p)
    except Exception as e:
        msg = str(e)[:160]
        if '404' in msg or 'not found' in msg.lower() or 'RepositoryNotFound' in type(e).__name__:
            print('already gone', p); continue   # a re-run must not fail the job
        bad += 1
        print('could not delete', p, type(e).__name__, msg)
print('cleanup: %d deleted, %d failed' % (len(paths) - bad, bad))
sys.exit(0 if not bad else 1)
