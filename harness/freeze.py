#!/usr/bin/env python3
"""freeze.py   the start list. Input: data/top-pypi-packages.json (public 30-day counts, list of its own date), the first 15,000 rows, and the release each candidate had
when data/readme/NAME.json was read. Output: data/start-list.tsv and data/CHECKSUMS.
Group A  a provider SDK stands in the package's requirements without an extra.
Group B  it stands only under an extra whose name is not one of the maintainers' own (WORK below)."""
import glob, hashlib, json, os, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDK = {'openai', 'anthropic', 'google-genai', 'google-generativeai', 'cohere', 'mistralai', 'litellm'}
WORK = {'dev', 'develop', 'development', 'test', 'tests', 'testing', 'docs', 'doc', 'documentation', 'lint', 'typing', 'types', 'ci', 'examples', 'example', 'benchmark', 'benchmarks', 'quality', 'instruments'}
norm = lambda s: re.sub(r'[-_.]+', '-', s).lower()
def one(f):
    d = json.load(open(f))
    if 'requires_dist' not in d:
        d['requires_dist'] = json.load(urllib.request.urlopen(urllib.request.Request(f'https://pypi.org/pypi/{d["name"]}/{d["version"]}/json', headers={'User-Agent': 'package-metadata-reader'}), timeout=30))['info']['requires_dist'] or []
    ex = {}; hard = set()
    for q in d['requires_dist']:
        n = norm(re.match(r'[A-Za-z0-9._-]+', q)[0]); e = re.findall(r'extra\s*==\s*["\']([^"\']+)', q)
        if n in SDK: (hard.add(n) if not e else [ex.setdefault(x, set()).add(n) for x in e])
    use = sorted(x for x in ex if norm(x) not in WORK and not norm(x).startswith(('dev-', 'test-')))
    d['group'] = 'A' if hard else 'B' if use else 'out: only in an extra for maintainers'; d['sdk'] = sorted(hard or {s for x in use for s in ex[x]}); d['extra_names'] = '' if hard else ','.join(use)
    json.dump(d, open(f, 'w'), indent=1); return d
with ThreadPoolExecutor(6) as p: D = sorted(p.map(one, glob.glob(r + '/data/readme/*.json')), key=lambda d: d['rank'])
with open(r + '/data/start-list.tsv', 'w') as f:
    f.write('group\trank\tpackage\tversion\tuploaded\tprovider_sdk\textras_installed\n')
    for d in D: f.write('\t'.join(map(str, (d['group'], d['rank'], d['name'], d['version'], (d['uploaded'] or '')[:10], ','.join(d['sdk']), d['extra_names'] or '-'))) + '\n')
with open(r + '/data/CHECKSUMS', 'w') as f:
    for p in ('data/top-pypi-packages.json', 'data/start-list.tsv', *sorted(os.path.relpath(x, r) for x in glob.glob(r + '/harness/*.py') + [r + '/harness/box', r + '/harness/pass.sh', r + '/data/days.tsv'] + glob.glob(r + '/data/pages/2026-12-27/*') + [x for d in ('harness/etc', 'harness/static', 'tests') for x in glob.glob(f'{r}/{d}/**', recursive=True) if os.path.isfile(x) and '__pycache__' not in x])): f.write(hashlib.sha256(open(r + '/' + p, 'rb').read()).hexdigest() + '  ' + p + '\n')
from collections import Counter
print(Counter(d['group'] for d in D)); print([d['name'] for d in D if d['group'].startswith('out')])
