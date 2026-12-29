#!/usr/bin/env python3
"""state.py DAY N PASS [PASS2]   joins the records with the providers' days. Prints the counts, writes data/result-PASS.tsv. One line = one package and one model string.
PASS, PASS2: folders under out/ (count.py). With PASS2, a package that does not send the same strings in both passes is printed as 'differs' and leaves the headline, and H3 is judged.
where  example (stands in the package's own example), default (sent when no model is named, or when the name is taken out; a name that is still sent then counts as default only if the example no longer holds it anywhere, pass2_left 0), declared (the default in a public signature; read, not sent)
state  from data/days.tsv (days.py). gone: the provider's page gives a shutdown day that is not after DAY (for 'earliest possible' days: and the models page no longer lists it).  replaced: the page says requests go on to another model.  coming: a shutdown day after DAY.
       no day: the name is known to be a provider's, and its page gives no shutdown day.  other: not a name of the five providers; it has no state, but its package did send a request and counts in N. A name with a provider prefix (openai/..., openai:...) counts without it."""
import csv, glob, json, os, re, sys
from collections import Counter, defaultdict
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DAY = sys.argv[1] if len(sys.argv) > 1 else '2026-12-26'; 
tsv = lambda f: csv.DictReader(open(f), delimiter='\t', quoting=csv.QUOTE_NONE)
DT = r + '/data/days.tsv'; S = {x['id']: x for x in csv.DictReader((l for l in open(DT) if not l.startswith('#')), delimiter='\t')}   # written by days.py
KNOWN = re.compile(r'^(gpt-|chatgpt-|o[134]\b|text-embedding-|tts-1|whisper-1|dall-e-|omni-moderation|claude-|gemini-|gemma-|embed-|command|rerank-|mistral-|codestral|ministral|magistral|voxtral)')
strip = lambda m: re.sub(r'^(?:(?:openai|anthropic|gemini|google|google_genai|genai|google-gla|cohere|cohere_chat|mistral|mistralai|models|litellm)[/:])+(?=.)', '', m.strip())
def state(m):
    s = S.get(m)
    if not s: return ('no day' if KNOWN.match(m) else 'other'), ''
    rd = s['reroute_day']
    if s['answered_by'] and (rd == 'now, by the page' or rd and rd <= DAY): return 'replaced', rd
    if s['shutdown'] and s['shutdown'] <= DAY:
        if not s['earliest'] or s['still_listed'] == 'no': return 'gone', s['shutdown']
        return 'past earliest day, not confirmed', s['shutdown']
    if s['shutdown']: return 'coming', s['shutdown']
    return 'no day', ''
N = int(sys.argv[2]) if len(sys.argv) > 2 else 15000; L = {x['package']: x for x in tsv(r + '/data/start-list.tsv') if int(x['rank']) <= N}; out = []; reason = {}; T = Counter()
R1 = f'{r}/out/{sys.argv[3]}'; R2 = f'{r}/out/{sys.argv[4]}' if len(sys.argv) > 4 else None
def strings(f): d = json.load(open(f)); return {strip(m) for m in (d.get('models') or []) + (d.get('pass2_models') or [])}
for f in sorted(glob.glob(R1 + '/*/record.json')):
    n = f.split('/')[-2]
    if n not in L: continue
    d = json.load(open(f)); T['install'] += d.get('install_s', 0); T['run'] += d.get('run_s', 0); got = set(); FH = {strip(m) for m in d.get('fixed_host') or []}
    for w, ms in (('example', d.get('named') or []), ('default', (d.get('defaults') or []) + [m for m in d.get('pass2_models') or [] if m not in (d.get('named') or []) or d.get('pass2_left') == 0]), ('declared', [x['default'] for x in (d.get('look') or {}).get('declared', [])])):
        for m in dict.fromkeys(strip(m) for m in ms):
            if w == 'declared' and state(m)[0] == 'other' or (w, m) in got: continue
            if w == 'declared' and ('default', m) in got: continue
            got.add((w, m)); out.append((L[n]['group'], n, L[n]['version'], w, m, *state(m), d.get('source') or '', 'fixed host' if w != 'declared' and m in FH else ''))
    if not got: reason[n] = d.get('reason') or 'only names of other providers, or none'
csv.writer(open(f'{r}/data/result-{sys.argv[3]}.tsv', 'w'), delimiter='\t', lineterminator='\n').writerows([('group', 'package', 'version', 'where', 'model', 'state', 'day', 'source', 'host'), *out])
for g in ('A', 'B'):
    done = [n for n in L if L[n]['group'] == g and os.path.exists(f'{R1}/{n}/record.json')]
    if not done: continue
    by = defaultdict(set)
    for x in out:
        if x[0] == g: by[x[1]].add((x[3], x[4], x[5], x[6]))
    say = lambda w, t: sorted(n for n in by if any(a in w and t(c, y) for a, _, c, y in by[n])); al = ('example', 'default', 'declared'); jan = lambda c, y: c == 'coming' and y <= '2027-01-14'
    print(f'group {g}: {sum(v["group"] == g for v in L.values())} packages, {len(done)} tried, {len(by)} name or send a model;', {w: len(say((w,), lambda *_: True)) for w in al})
    for t, q in (('gone', lambda c, y: c == 'gone'), ('stops by 14 Jan 2027', jan), ('gone or by 14 Jan', lambda c, y: c == 'gone' or jan(c, y)), ('a later day', lambda c, y: c == 'coming' and y > '2027-01-14'), ('replaced', lambda c, y: c == 'replaced')): print(f'  {t}: any {len(say(al, q))} {say(al, q)}; without a name {len(say(al[1:], q))}; example {len(say(al[:1], q))}')
KNOWN19 = set(re.findall(r'`([a-z0-9-]+)`', re.search(r'19 packages of group A run while the rule was built: (.*?)\. The predictions', open(r + '/PLAN-15000.md').read(), re.S)[1])); assert len(KNOWN19) == 19
for g, WITHOUT in (('A', set()), ('A', KNOWN19), ('B', set())):   # the headline of the plan
    ends = [n for n in L if L[n]['group'] == g and n not in WITHOUT]; differs = set()
    if WITHOUT: print('without the 19 known before:')
    if R2:
        two = {n: (strings(f'{R1}/{n}/record.json'), strings(f'{R2}/{n}/record.json')) for n in ends if all(os.path.exists(f'{q}/{n}/record.json') for q in (R1, R2))}
        gave = [n for n in two if any(two[n])]; differs = {n for n in gave if two[n][0] != two[n][1]}; same = len(gave) - len(differs)
        print(f'PASSES {g}: in both {len(two)} of {len(ends)}; answered in at least one {len(gave)}; the same strings {same} = {100 * same / max(len(gave), 1):.1f} %; differs: {sorted(differs)}')
        if g == 'A' and not WITHOUT: print('H3 (group A, at least 95 % the same):', 'NOT TESTED, a pass is not complete' if len(two) < len(ends) else 'held' if gave and same >= 0.95 * len(gave) else 'REFUTED')
    rows = [x for x in out if x[0] == g and x[1] not in differs | WITHOUT and x[3] in ('example', 'default')]; n = sorted({x[1] for x in rows})
    bad = lambda R: sorted({x[1] for x in R if x[5] == 'gone' or x[5] == 'coming' and x[6] <= '2027-01-14'})
    k = bad(rows); kd = bad([x for x in rows if x[3] == 'default']); nd = sorted({x[1] for x in rows if x[3] == 'default'})
    if g == 'A' and not WITHOUT: print(f'H1 (P at least 10 %): {"no N" if not n else "held" if 10 * len(k) >= len(n) else "REFUTED"}; H2 (N at least one in four of {len(ends)}): {"held" if 4 * len(n) >= len(ends) else "REFUTED"}; at least 30 that send: {len(n) >= 30}')
    print(f'HEADLINE {g}: N {len(n)} {n}; K {len(k)} {k}; P {100 * len(k) / len(n) if n else 0:.0f} %; default rows only: N {len(nd)}, K {len(kd)} {kd}; under a fixed host: {sorted({x[1] for x in rows if x[8]})}')
print('seconds', dict(T)); print('no answer:'); [print('  ', n, '|', reason[n][:130]) for n in reason]
