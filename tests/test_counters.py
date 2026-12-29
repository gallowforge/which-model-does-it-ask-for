#!/usr/bin/env python3
"""test_counters.py   both counters on 295 planted records in two planted passes whose N, K, 'differs' and verdicts are known, for three sets: a mixed one, one in which no model is gone (K must be 0),
and one with too many differences (H3 must be refuted). The expected counts come from the planting, not from a counter. Uses the real start list and the pages of the counted day."""
import csv, json, os, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DAY = '2026-12-27'
L = [x for x in csv.DictReader(open(r + '/data/start-list.tsv'), delimiter='\t') if x['group'] in 'AB']; bad = 0; F = '```'
known = re.findall(r"'([a-z0-9-]+)'", re.search(r'KNOWN_BEFORE = \[(.*?)\]', open(r + '/tests/recount2.py').read(), re.S)[1])
D = {x['id']: x for x in csv.DictReader((l for l in open(r + '/data/days.tsv') if not l.startswith('#')), delimiter='\t')}
HIT = ['gpt-3.5-turbo', 'openai/gpt-3.5-turbo', 'gpt-4o-mini', 'gpt-5-mini']; NOT = ['gpt-5.4', 'claude-sonnet-4-6', 'models/gemini-3.8-flash', 'some-house-model', 'anthropic.claude-planted', 'gemini-3.5-flash', 'gpt-3.5-turbo-planted']
q = lambda m, h='127.0.0.1:9': {'method': 'POST', 'path': '/v1/chat/completions', 'host': h, 'fixed_host': h[0] == 'a', 'refused': False, 'model': m, 'model_from': 'body', 'n': 1}
def record(kind, m, m2):   # what the harness would write
    no = {'method': 'CONNECT', 'path': 'example.com:443', 'host': 'example.com:443', 'refused': True, 'model': None}
    if kind == 'none': return [], {'source': None, 'models': [], 'reason': 'planted', 'readme': {'requests': [no]}}
    d = {'source': 'README', 'models': [m], 'readme': {'requests': [no, q(m), q(m)]}, 'fixed_host': []}
    if kind == 'default': return [{'src': f'Client().ask("{m}-xl")'}], dict(d, named=[], defaults=[m])
    if kind == 'fixed': d['readme'] = {'requests': [q(m, 'api.openai.com')]}; d['fixed_host'] = [m]; return [{'src': 'Client().ask("x")'}], dict(d, named=[], defaults=[m])
    d.update(named=[m], defaults=[]); src = [{'src': f'Client("{m}").ask("x")'}]
    if kind == 'named': return src, dict(d, pass2={'requests': []}, pass2_models=[], pass2_removed=['Client'], pass2_left=0)
    if kind == 'behind': return src, dict(d, pass2={'requests': [q(m2)]}, pass2_models=[m2], pass2_removed=['Client'], pass2_left=0)   # another default behind the name
    if kind == 'same': return src, dict(d, pass2={'requests': [q(m)]}, pass2_models=[m], pass2_removed=['Client'], pass2_left=0)
    if kind == 'stuck': return src, dict(d, pass2={'requests': [q(m)]}, pass2_models=[m], pass2_removed=[], pass2_left=1)
def plant(tag, seed, hits, flips):
    R = random.Random(seed); T = {}
    for k in (1, 2):
        o = f'{r}/out/planted-{tag}-{k}'
        if os.path.isdir(o) and os.path.realpath(o) == o: shutil.rmtree(o)      # made by an earlier run of this test
    for x in L:
        kind = R.choice(['none', 'none', 'default', 'fixed', 'named', 'behind', 'same', 'stuck']); pick = lambda: R.choice(HIT if hits and R.random() < .4 else NOT); m, m2 = pick(), pick(); flip = R.random() < flips
        one = {'none': set(), 'behind': {m, m2}}.get(kind, {m}); a = (kind, m, m2); b = a
        if flip: b = ('default', 'gpt-planted-other', '') 
        for k, z in ((1, a), (2, b)):
            B, rec = record(*z); o = f'{r}/out/planted-{tag}-{k}/{x["package"]}'; os.makedirs(o); json.dump(B, open(o + '/blocks.json', 'w')); json.dump(rec, open(o + '/record.json', 'w'))
        dflt = {'default': {m}, 'fixed': {m}, 'same': {m}, 'behind': {m2}}.get(kind, set()); T[x['package']] = (x['group'], one, dflt, flip)
    W = {}
    for g, wo in (('A', []), ('A', known), ('B', [])):
        t = [v for p, v in T.items() if v[0] == g and p not in wo]; s = [v for v in t if not v[3]]; hit = lambda S: bool(S & set(HIT))
        W[g, bool(wo)] = (sum(bool(v[1]) for v in s), sum(hit(v[1]) for v in s), sum(bool(v[2]) for v in s), sum(hit(v[2]) for v in s), sum(v[3] for v in t), sum(bool(v[1]) or v[3] for v in t))
    return W
def first(tag):
    o = subprocess.run([sys.executable, r + '/harness/state.py', DAY, '15000', f'planted-{tag}-1', f'planted-{tag}-2'], capture_output=True, text=True); W = {}; wo = False
    if o.returncode: return o.stderr[-900:], ''
    for l in o.stdout.split('\n'):
        if l.startswith('without the 19'): wo = True
        if m := re.match(r'PASSES (.).*?at least one (\d+); the same strings (\d+)', l): key = (m[1], wo and m[1] == 'A'); W[key] = (int(m[2]) - int(m[3]), int(m[2]))
        if m := re.match(r'HEADLINE (.): N (\d+) .*?; K (\d+) .*?default rows only: N (\d+), K (\d+)', l): W[key] = tuple(map(int, m.groups()[1:])) + W[key]
    return W, o.stdout
def second(tag):
    o = subprocess.run([sys.executable, r + '/tests/recount2.py', '--out', f'{r}/out/planted-{tag}-1', '--out2', f'{r}/out/planted-{tag}-2', '--day', DAY, '--pages', f'{r}/data/pages/{DAY}', '--tsv', f'{r}/out/planted-{tag}-1/recount2.tsv'], capture_output=True, text=True)
    if o.returncode: return o.stderr[-900:], ''
    W = {}
    for part in re.split(r'\n=== group ', o.stdout)[1:]:
        g = part[0]; n = [tuple(map(int, x)) for x in re.findall(r'\n  N = (\d+) .*?\n  K = (\d+) ', part)]; a = re.search(r'two passes: (\d+) answered in at least one, (\d+) the same', part)
        W[g, False] = n[0] + n[1] + (int(a[1]) - int(a[2]), int(a[1]))
        if g == 'A': W['A', True] = n[2]
    return W, o.stdout
def say(ok, n, x=''): global bad; bad += not ok; print('ok  ' if ok else 'BAD ', n, '' if ok else x)
for m in HIT: x = D[m.split('/')[-1]]; say(x['state'] == 'no longer answered' or x['state'] == 'a day to come' and x['shutdown'] <= '2027-01-14', f'planted name {m} is gone or stops by 14 January, by the page', x)
for tag, seed, hits, flips, h3 in (('mixed', 1, True, .02, 'held'), ('none-gone', 2, False, .02, 'held'), ('unstable', 3, True, .15, 'REFUTED')):
    W = plant(tag, seed, hits, flips)
    with ThreadPoolExecutor(2) as ex: (A, ta), (B, tb) = ex.map(lambda f: f(tag), (first, second))
    say(A == W, f'{tag}: the first counter gives the planted N, K, default N, default K, differs, answered', f'\n want {W}\n got  {A}')
    for k, v in W.items(): say(isinstance(B, dict) and B[k] == (v if k != ('A', True) else v[:2]), f'{tag}: the second counter, group {k}: {v}', f'got {B[k] if isinstance(B, dict) else B}')
    say(re.search(r'H3 .*: (.*)', ta)[1] == h3, f'{tag}: H3 is {h3}', ta[-900:])
    if not hits: say(W['A', False][1] == 0 and 'H1 (P at least 10 %): REFUTED' in ta, 'no model gone: K is 0 and H1 is refuted')
sys.exit(bool(bad))
