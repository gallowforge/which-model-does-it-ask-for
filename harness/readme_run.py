#!/usr/bin/env python3
"""readme_run.py NAME   inside the sandbox (no network). /lab/out/blocks.json -> /lab/out/record.json
Step 1  the README of the release, its Python blocks top to bottom, unchanged. Every request that carries a model counts.
Step 2  only if step 1 gave no model: the examples in the docstrings of the public names, one docstring after the other, until one gives a model.
Pass 2  if a recorded model stands as a literal in the example: the same example with these literals taken out.
Beside it, always: the defaults that the public signatures declare (look.py)."""
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server, fixed, env as E
NET = fixed.prove(); server.Recorder.ctx, server.Recorder.hosts = fixed.make_ca(), fixed.HOSTS; LOOK = []; fixed.names(LOOK)
LIMIT = 75; T0 = time.time(); DOCS = 100   # seconds: one run of an example; all docstrings together
open('/tmp/in', 'w').write('Hello\n' * 50)  # an example that asks the reader for a line gets this one
def go(blocks, without=(), limit=LIMIT):
    json.dump(blocks, open('/tmp/b.json', 'w')); srv, port, log = server.start(); tls = fixed.tls443(server.Recorder, server.ThreadingHTTPServer, server.Recorder.ctx); k0 = len(LOOK); e = E.environment(port, fixed.TRUST); t = time.time(); end = 'finished'
    p = subprocess.Popen(['/lab/env/bin/python', '-P', '/lab/harness/notebook.py', '/tmp/b.json', *without], env=e, cwd='/tmp', stdin=open('/tmp/in'), stdout=open('/tmp/out', 'w'), stderr=open('/tmp/err', 'w'))
    try: p.wait(limit)
    except subprocess.TimeoutExpired: end = 'time'; p.kill(); p.wait()
    srv.shutdown(); srv.server_close(); tls.shutdown(); tls.server_close(); s = open('/tmp/err', errors='replace').read(); o = open('/tmp/out', errors='replace').read()
    return {'end': end, 'seconds': round(time.time() - t, 1), 'requests': list(log)[:5000], 'lookups': LOOK[k0:][:500], 'marks': [l for l in s.split('\n') if l.startswith('@')], 'stderr_tail': s[-1500:], 'stdout_tail': o[-400:]}
def models(r):
    out = []
    for q in r['requests']:
        if re.search(r'[A-Za-z0-9]', q['model'] or '') and not q['refused'] and q['model'] not in out: out.append(q['model'])
    return out
def why(r):
    ref = sorted({q['host'] for q in r['requests'] if q['refused']}); f = [l.split(' ', 2)[2] for l in r['marks'] if l.startswith('@fail')]
    return '; '.join((['stopped at the time limit'] if r['end'] == 'time' else []) + ([f[0]] if f else []) + (['asked for another host: ' + ', '.join(ref[:4])] if ref else [])) or 'ran through, no request with a model'
B = json.load(open('/lab/out/blocks.json')); rec = {'blocks': len(B), 'source': None, 'models': [], 'reason': 'no Python block'}; use = None
try: r = subprocess.run(['/lab/env/bin/python', '-P', '/lab/harness/look.py', sys.argv[1]], env=E.environment(9, {}), cwd='/tmp', stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace', timeout=90)
except subprocess.TimeoutExpired: r = subprocess.CompletedProcess([], 1, '', 'signatures and docstrings not read within 90 seconds')   # the README still runs
L = json.load(open('/tmp/look.json')) if os.path.exists('/tmp/look.json') else {'errors': [r.stderr[-400:]], 'docs': [], 'declared': [], 'own': [], 'public': 0}
rec['look'] = {k: L[k] for k in ('own', 'public', 'errors', 'declared')}; rec['docstrings_with_examples'] = [d['object'] for d in L['docs']]
if B:
    one = go(B); rec['readme'] = one; rec['models'] = models(one); rec['reason'] = why(one)
    if rec['models']: rec['source'], use = 'README', B
if not rec['models']:
    t = time.time(); rec['doc_tries'] = []
    for d in L['docs']:
        if time.time() - t > DOCS: rec['doc_tries'].append(['time used up', '']); break
        x = go(d['blocks'], limit=30); m = models(x); rec['doc_tries'].append([d['object'], ', '.join(m) or why(x)[:160]])
        if m: rec.update(source='docstring of ' + d['object'], models=m, docstring=x); use = d['blocks']; break
if use:
    del rec['reason']; src = '\n'.join(b['src'] for b in use); lit = [m for m in rec['models'] if re.search(r'(?<![\w.-])' + re.escape(m) + r'(?![\w-]|\.\w)', src)]; rec['named'] = lit; rec['defaults'] = [m for m in rec['models'] if m not in lit]
    if lit:
        two = go(use, lit); rec['pass2'] = two; m2 = models(two); rec['pass2_models'] = m2; rec['pass2_removed'] = next((json.loads(l[9:]) for l in two['marks'] if l.startswith('@removed')), None)
        rec['pass2_left'] = sum(int(l.split()[1]) for l in two['marks'] if l.startswith('@left '))   # 0: the example no longer names the model anywhere
        rec['pass2_prints'] = sorted(set(E.NAMES.findall(two['stderr_tail'] + two['stdout_tail'])))[:5]
rec['net'] = dict(NET, after=fixed.prove()['interfaces'], lookups=LOOK[:2000], lookups_total=len(LOOK))   # every lookup of the whole run, the reading of the signatures included
rec['fixed_host'] = sorted({q['model'] for k in ('readme', 'docstring', 'pass2') for q in (rec.get(k) or {}).get('requests', []) if q.get('fixed_host') and q['model']})   # the models that reached the recorder under a provider's own name
json.dump(rec, open('/lab/out/record.json', 'w'), indent=1)
print(rec['source'], '| fixed host', rec['fixed_host'], '| named', rec.get('named'), '| default', rec.get('defaults'), '| taken out ->', rec.get('pass2_models'), '|', rec.get('reason', '')[:150], '| declared', sorted({x['default'] for x in L['declared']})[:6], L['errors'][:1])
