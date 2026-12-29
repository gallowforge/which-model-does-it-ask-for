#!/usr/bin/env python3
"""test_days.py   days.py on small planted pages (tests/pages), one for each form it reads, with the known answer. Writes nothing outside a copy of the tool's output."""
import csv, os, shutil, subprocess, sys, tempfile
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); keep = r + '/data/days.tsv'; save = tempfile.mktemp()
shutil.copy(keep, save)
try:
    subprocess.run([sys.executable, r + '/harness/days.py', '--day', '2026-12-26', '--pages', r + '/tests/pages'], check=True, capture_output=True)
    T = {x['id']: x for x in csv.DictReader((l for l in open(keep) if not l.startswith('#')), delimiter='\t')}
finally: shutil.move(save, keep)
WANT = {'p-old-1': ('no longer answered', '2026-10-23'), 'p-old-1-0125': ('no longer answered', '2026-10-23'), 'p-soon-1': ('a day to come', '2027-01-14'),
        'p-claude-1': ('no announced day', ''), 'p-claude-2-20250929': ('no longer answered', '2026-11-30'), 'p-claude-2': ('no longer answered', '2026-11-30'),
        'p-gem-gone': ('no longer answered', '2026-06-01'), 'p-gem-listed': ('past earliest day, still listed', '2026-06-01'),
        'p-gem-route': ('answered by another model', '2026-12-01'), 'p-gem-now': ('answered by another model', ''),
        'p-agent-1': ('no longer answered', '2026-10-05'), 'p-gem-lower': ('answered by another model', '2026-11-06'), 'p-gem-prose': ('no longer answered', '2026-06-01'), 'p-twice': ('no longer answered', '2024-01-04'),
        'p-embed-v2': ('no longer answered', '2026-04-04'), 'p-embed-light-v2': ('no longer answered', '2026-04-04'),
        'codestral-p2508': ('a day to come', '2026-12-31'), 'codestral-p-latest': ('a day to come', '2026-12-31')}
bad = 0
for i, (s, d) in WANT.items():
    x = T.get(i); got = (x['state'], x['shutdown']) if x else None; ok = got == (s, d); bad += not ok; print('ok  ' if ok else 'BAD ', i, '' if ok else got)
for i, (a, d) in {'p-gem-route': ('p-gem-new', '2026-12-01'), 'p-gem-now': ('p-gem-new', '2026-10-08')}.items():
    ok = (T[i]['answered_by'], T[i]['reroute_day']) == (a, d); bad += not ok; print('ok  ' if ok else 'BAD ', i, 'reroute', '' if ok else (T[i]['answered_by'], T[i]['reroute_day']))
nb = T['p-claude-1']['not_before'] == '2027-11-09'; bad += not nb; print('ok  ' if nb else 'BAD ', 'p-claude-1 not_before')
for i in ('p-feature', '/v1/planted'): bad += i in T; print('BAD ' if i in T else 'ok  ', i, 'is not read as a model')
ex = 'p-deprecated-only' not in T or not T['p-deprecated-only']['shutdown']; bad += not ex; print('ok  ' if ex else 'BAD ', 'a deprecation day alone gives no shutdown day')
sys.exit(bool(bad))
