#!/usr/bin/env python3
"""fetch.py N   for each candidate among the N most downloaded packages (../data/population/candidates.tsv, written by population.py): the text, requirements and version of its release, from the public PyPI metadata. Files that exist are kept, so the frozen release stays."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); rows = [l.rstrip('\n').split('\t') for l in open(os.path.dirname(r) + '/data/population/candidates.tsv') if l[0].isdigit()]
def g(x):
    f = f'{r}/data/readme/{x[1]}.json'
    if os.path.exists(f): return 0
    for k in range(3):
        try: d = json.load(urllib.request.urlopen(urllib.request.Request(f'https://pypi.org/pypi/{x[1]}/{x[3]}/json', headers={'User-Agent': 'package-metadata-reader'}), timeout=30)); break
        except Exception:
            if k == 2: print('not read', x[1]); return 0
    i = d['info']; json.dump({'name': x[1], 'version': x[3], 'rank': int(x[0]), 'requires': x[4], 'extras': x[5], 'description': i['description'], 'requires_dist': i['requires_dist'] or [], 'urls': i['project_urls'], 'requires_python': i['requires_python'], 'uploaded': min(u['upload_time'] for u in d['urls']) if d['urls'] else None}, open(f, 'w'), indent=1); return 1
with ThreadPoolExecutor(8) as ex: print(sum(ex.map(g, [x for x in rows if int(x[0]) <= int(sys.argv[1])])), 'new')
