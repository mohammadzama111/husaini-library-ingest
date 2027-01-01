#!/usr/bin/env python3
"""Publish a reviewed id list, in batches, without touching the daily job.

Why this exists (main, 1 Jan 2027): the 159-item review queue had books that were already
decided but had no way out, because the publish path lives inside daily-run, which is off on
purpose. This runner reads two files that a person edits and a push carries:

  library/staged_ids.txt      one archive.org identifier per line, '#' for a comment
  library/publish_config.json {"dry_run": true, "batch": 8, "max_mb": 200, "run": 1}

Every run takes the first `batch` ids and runs the same guards as the daily job (readable PDF,
not already live by title, not on the deny list). Re-running is safe: a book already on the
shelf is skipped as DUP, so bumping `run` in the config walks the list batch by batch.
Nothing here touches daily-run.yml or platforms.json.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
cfg_path = os.path.join(HERE, 'publish_config.json')
ids_path = os.path.join(HERE, 'staged_ids.txt')
cfg = json.load(open(cfg_path, encoding='utf-8')) if os.path.exists(cfg_path) else {}
ids = [l.strip() for l in open(ids_path, encoding='utf-8').read().splitlines()
       if l.strip() and not l.strip().startswith('#')]
batch = int(cfg.get('batch', 8))
os.environ['DRY_RUN'] = '1' if cfg.get('dry_run', True) else '0'
os.environ['MAX_MB'] = str(cfg.get('max_mb', 200))
# All ids go in; LIMIT caps how many actually publish. Slicing the list here would keep
# re-reading the same first ids once they are live, and each run would stop at the same place.
os.environ['IDS'] = ' '.join(ids)
os.environ['LIMIT'] = str(batch)
print('reviewed publish: run %s, %d id(s) staged, batch %d, dry_run=%s, max_mb=%s'
      % (cfg.get('run', 1), len(ids), batch, os.environ['DRY_RUN'], os.environ['MAX_MB']))
sys.path.insert(0, HERE)
import publish_ids
sys.exit(publish_ids.main())
