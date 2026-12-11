# 試作55：トレース（capture55.py の trace_*.json）から、どのスレッドで何が長かったか（dur > thr ms）を時刻順に
import sys, json
ev = json.load(open(sys.argv[1]))
thr = float(sys.argv[2]) if len(sys.argv) > 2 else 15
names = {(e['pid'], e['tid']): e['args']['name'] for e in ev if e.get('ph') == 'M' and e.get('name') == 'thread_name'}
mk = [e['ts'] for e in ev if e.get('name') == 'pf-t0']
ts0 = mk[0] if mk else min(e['ts'] for e in ev if e.get('ts'))
skip = {'ThreadControllerImpl::RunTask', 'RunTask', 'ThreadPool_RunTask', 'TaskGraphRunner::RunTask'}
rows = [e for e in ev if e.get('ph') == 'X' and e.get('dur', 0) > thr * 1000 and e['name'] not in skip]
last = None
for e in sorted(rows, key=lambda e: e['ts']):
    th = names.get((e['pid'], e['tid']), '?')
    if th in ('ThreadPoolForegroundWorker', 'ThreadPoolBackgroundWorker', 'CrBrowserMain', 'Chrome_IOThread'): continue
    a = e.get('args', {}).get('data', {}) or {}
    extra = a.get('functionName') or a.get('url', '')[-40:] if isinstance(a, dict) else ''
    print(f"{(e['ts'] - ts0) / 1000:8.0f}ms {e['dur'] / 1000:6.1f} {th[:22]:22} {e['name'][:48]} {extra or ''}")
