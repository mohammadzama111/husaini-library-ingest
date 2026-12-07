#!/usr/bin/env python3
"""Modular daily runner. Every top-level folder with a job.json is a plug-in job:
  {"name": "...", "cmd": ["python3","-u","script.py"], "timeout": seconds}
It runs inside its own folder. Jobs are independent: one failing never stops another.
Adding a job = adding a folder; nothing else changes. Report picks up every job automatically.
A job runs only if platforms.json has it with enabled=true (registry; all OFF except library_ingest)."""
import subprocess, sys, json, os, datetime, glob
ROOT = os.path.dirname(os.path.abspath(__file__))
res = {}
REG = json.load(open(os.path.join(ROOT, 'platforms.json'))).get('jobs', {})
for jf in sorted(glob.glob(os.path.join(ROOT, '*', 'job.json'))):
    d = os.path.dirname(jf)
    try:
        cfg = json.load(open(jf))
    except Exception as e:
        res[os.path.basename(d)] = {'ok': False, 'summary': '', 'error': 'bad job.json'}; continue
    name = cfg.get('name', os.path.basename(d))
    reg = REG.get(cfg.get('registry_key', name))
    if reg is None:
        res[name] = {'ok': True, 'summary': 'not in platforms.json, skipped', 'error': ''}; continue
    if not reg.get('enabled') or cfg.get('enabled', True) is False:
        res[name] = {'ok': True, 'summary': 'off', 'error': ''}; continue
    try:
        p = subprocess.run(cfg['cmd'], cwd=d, capture_output=True, text=True, timeout=cfg.get('timeout', 1800))
        lines = [l for l in p.stdout.strip().splitlines() if l.strip()]
        res[name] = {'ok': p.returncode == 0, 'summary': (lines[-1] if lines else '')[:200],
                     'error': (p.stderr.strip().splitlines() or [''])[-1][:200] if p.returncode else ''}
    except Exception as e:
        res[name] = {'ok': False, 'summary': '', 'error': type(e).__name__ + ': ' + str(e)[:150]}
now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
md = [f'Daily report {now}']
for n, r in res.items():
    md.append(f"{'OK' if r['ok'] else 'FAILED'} {n}: {r['summary'] or r['error']}")
os.makedirs(os.path.join(ROOT, 'report'), exist_ok=True)
open(os.path.join(ROOT, 'report/daily_report.md'), 'w').write('\n'.join(md) + '\n')
json.dump({'time': now, 'jobs': res}, open(os.path.join(ROOT, 'report/daily_report.json'), 'w'), indent=1)
json.dump({'last_run_utc': now, 'all_ok': all(r['ok'] for r in res.values()), 'jobs': {n: ('ok' if r['ok'] else 'failed') for n, r in res.items()}, 'registry': {k: v.get('enabled') for k, v in REG.items()}}, open(os.path.join(ROOT, 'report/status.json'), 'w'), indent=1)
print('\n'.join(md))
sys.exit(0 if all(r['ok'] for r in res.values()) else 1)
