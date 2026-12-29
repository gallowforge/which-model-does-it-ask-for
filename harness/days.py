#!/usr/bin/env python3
"""days.py [--fetch] [--day YYYY-MM-DD] [--pages DIR]   the shutdown-day table, read by rule from the providers' own pages. No day is typed by hand.

--fetch  saves the pages of today under data/pages/DAY/ with FETCHED.txt (address, time, sha256). Without it, DIR is read as it is.
Reading. Every table on a page is read, pipe tables and HTML tables alike. A table counts if its header has a column for the model (a header with 'model' or
'api', or 'agent', not 'replacement', 'alternative', 'price') and a column for the end (a header with 'shutdown' or 'retirement'). A 'deprecation' column alone gives no day.
Identifiers are the words in backticks of the model cell, else its words that look like identifiers. The day is the date in the end cell; 'Not sooner than D' is kept as not_before.
Reroutes. A sentence that says requests to X (automatically) route to Y, with 'Effective D' in it, or a changelog line under a dated heading.
Earliest possible. If a page says its days are the earliest possible, a past day counts as 'no longer answered' only if the provider's model page of the same day
no longer names the identifier in a table row that is not marked 'Shut down'; else the state is 'past earliest day, still listed'.
Writes data/days.tsv and prints how it differs from the pilot's table, which was typed by hand."""
import csv, datetime, hashlib, html, os, re, sys, time, urllib.request
from html.parser import HTMLParser
r = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = sys.argv[1:]
DAY = A[A.index('--day') + 1] if '--day' in A else time.strftime('%Y-%m-%d')
PAGES = {'openai': 'https://developers.openai.com/api/docs/deprecations.md', 'anthropic': 'https://platform.claude.com/docs/en/about-claude/model-deprecations.md',
         'google': 'https://ai.google.dev/gemini-api/docs/deprecations.md.txt', 'google-changelog': 'https://ai.google.dev/gemini-api/docs/changelog.md.txt',
         'google-models': 'https://ai.google.dev/gemini-api/docs/models.md.txt', 'cohere': 'https://docs.cohere.com/docs/deprecations.md',
         'mistral': 'https://docs.mistral.ai/models.md'}
D = A[A.index('--pages') + 1] if '--pages' in A else f'{r}/data/pages/{DAY}'
if '--fetch' in A:
    os.makedirs(D, exist_ok=True); log = []
    for k, u in PAGES.items():
        b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) page-reader'}), timeout=40).read()
        open(f'{D}/{k}.md', 'wb').write(b); log.append(f'{k}\t{u}\t{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}\t{hashlib.sha256(b).hexdigest()}\t{len(b)}')
    open(f'{D}/FETCHED.txt', 'w').write('\n'.join(log) + '\n')
MON = {m: i for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split(), 1)}
def dates(s):
    out = [datetime.date(int(y), MON[m[:3].lower()], int(d)).isoformat() for m, d, y in re.findall(r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*)\.? (\d{1,2}),? (20\d\d)', s)]
    return out + re.findall(r'\b(20\d\d-\d\d-\d\d)\b', s)
IDW = re.compile(r'^[a-z][a-z0-9]*(?:[-.][a-z0-9]+)+$')
def ids(cell):
    cell = re.sub(r'<a [^>]*>(?:</a>)?', '', cell).strip()
    if '`' in cell and not cell.startswith(('`', '[`')): return []        # 'Fine-tuning on `ada`' is about a feature, not the model
    t = [w for w in re.findall(r'`([^`\s]+)`', cell) if not w.startswith('/')]
    return t or [] if '`' in cell else [w for w in re.split(r'[\s,;/()]+', re.sub(r'<[^>]+>', ' ', cell)) if IDW.match(w)]
class T(HTMLParser):  # HTML tables: rows of cells, with the line on which each row begins
    def __init__(s): super().__init__(); s.tables, s.cell, s.row = [], None, None
    def handle_starttag(s, t, a):
        if t == 'table': s.tables.append([])
        elif t == 'tr' and s.tables: s.row = [s.getpos()[0], []]
        elif t in ('td', 'th') and s.row is not None: s.cell = []
        elif t == 'code' and s.cell is not None: s.cell.append('`')
    def handle_endtag(s, t):
        if t in ('td', 'th') and s.cell is not None: s.row[1].append(' '.join(''.join(s.cell).split())); s.cell = None
        elif t == 'code' and s.cell is not None: s.cell.append('`')
        elif t == 'tr' and s.row is not None and s.tables: s.tables[-1].append(s.row); s.row = None
    def handle_data(s, d):
        if s.cell is not None: s.cell.append(d)
def tables(text):
    L = text.split('\n'); cur = []
    for i, l in enumerate(L + [''], 1):
        if l.lstrip().startswith('|'):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            if all(re.fullmatch(r':?-{2,}:?', x) or not x for x in c):     # a separator: the row above heads a new table
                if len(cur) > 1: yield cur[:-1]
                cur = cur[-1:]
            else: cur.append([i, c])
        elif cur: yield cur; cur = []
    p = T(); p.feed(text); yield from (t for t in p.tables if t)
def cols(h):
    h = [x.lower() for x in h]; bad = ('replacement', 'alternative', 'price', 'recommended', 'release', 'notice')
    m = next((i for i, x in enumerate(h) if x.startswith('api') and not any(b in x for b in bad)), None)
    m = m if m is not None else next((i for i, x in enumerate(h) if ('model' in x or x == 'agent') and not any(b in x for b in bad)), None)
    e = next((i for i, x in enumerate(h) if 'shutdown' in x or 'retirement' in x), None); return m, e
row = {}; occ = []; text = {k: open(f'{D}/{k}.md', errors='replace').read() for k in PAGES if os.path.exists(f'{D}/{k}.md')}
for prov, t in text.items():
    if prov in ('google-changelog', 'google-models'): continue
    for tab in tables(t):
        m, e = cols(tab[0][1])
        if m is None or e is None: continue
        tick = any('`' in c[m] for _, c in tab[1:] if len(c) > m)      # where a table writes its names in backticks, bare words are not names
        for line, c in tab[1:]:
            if len(c) <= max(m, e) or tick and '`' not in c[m]: continue
            d = dates(c[e]); nb = dates(c[e]) if re.search(r'not sooner than', c[e], re.I) else []
            for i in ids(c[m]):
                if d and not nb: occ.append((prov, line, d[0]))
                x = row.setdefault(i, {'id': i, 'provider': prov, 'shutdown': '', 'not_before': '', 'answered_by': '', 'reroute_day': '', 'source': ''})
                if nb: x['not_before'] = nb[0]
                elif d and d[0] > x['shutdown']: x['shutdown'], x['source'] = d[0], f'{prov}.md:{line}'   # two days for one name: the later one
                x['source'] = x['source'] or f'{prov}.md:{line}'
    L = t.split('\n')
    for n, l in enumerate(L, 1):   # 'This retirement includes `X`, ...': X gets the day of the nearest table row above
        for a in re.findall(r'(?:retirement|shutdown) includes `([\w.\-]+)`', l):
            up = [o for o in occ if o[0] == prov and o[1] < n]
            if up and a not in row:
                b = max(up, key=lambda o: o[1]); row[a] = {'id': a, 'provider': prov, 'shutdown': b[2], 'not_before': '', 'answered_by': '', 'reroute_day': '', 'source': f'{prov}.md:{n} (day of line {b[1]})'}
        e = re.search(r'Effective (\w+ \d{1,2})(?:st|nd|rd|th)?, (20\d\d), the following models will be (?:retired|shut down)', l)
        if e:            # a list of models under such a sentence
            d = dates(f'{e[1]}, {e[2]}')[0]
            for k in range(n, min(n + 20, len(L))):
                if L[k].strip() and not L[k].lstrip().startswith(('*', '-')): break
                for i in re.findall(r'`([^`\s]+)`', L[k]):
                    row.setdefault(i, {'id': i, 'provider': prov, 'shutdown': d, 'not_before': '', 'answered_by': '', 'reroute_day': '', 'source': f'{prov}.md:{k + 1}'})
    flat = re.sub(r'\n(?:> ?)?', ' ', re.sub(r'<[^>]+>', ' ', t)); flat = re.sub(r'\[(`[^`]+`)\]\([^)]*\)', r'\1', flat)
    RA = r'requests to `([\w.\-]+)`[^`]{0,80}?route to (?:the replacement model, )?`([\w.\-]+)`'
    RB = r'`([\w.\-]+)`[^`]{0,260}?automatically routes (?:API )?requests to `([\w.\-]+)`'
    for pat in (RA, RB):
        for g in re.finditer(pat, flat):
            if g[1] not in row or g[1] == g[2]: continue
            near = flat[max(0, g.start() - 45):g.end()]; ef = re.search(r'Effective (\w+ \d{1,2}, 20\d\d)', near, re.I)
            x = row[g[1]]; x['answered_by'] = x['answered_by'] or g[2]
            if ef: x['reroute_day'] = dates(ef[1])[0]
            elif 'not shutting down' in near and not x['reroute_day']: x['reroute_day'] = 'now, by the page'
if 'google-changelog' in text:   # 'requests to X are automatically routed to Y' in a section headed by a day
    t = text['google-changelog']; pos = 0
    for part in re.split(r'(?m)^(?=## )', t):
        head = (dates(part.split('\n', 1)[0]) or [None])[0] if part.startswith('## ') else None
        for g in re.finditer(r'requests\s+to\s+`([\w.\-]+)`\s+are\s+automatically\s+routed\s+to\s+`([\w.\-]+)`', part):
            x = row.get(g[1])
            if x and head and x['reroute_day'] in ('', 'now, by the page') and x['answered_by'] in ('', g[2]):
                x.update(answered_by=g[2], reroute_day=head); x['source'] += f'; google-changelog.md:{t[:pos + g.start()].count(chr(10)) + 1}'
        pos += len(part)
earliest = {p for p, t in text.items() if re.search(r'earliest\s+possible', re.sub(r'[*>\s]+', ' ', t), re.I)}
listed = set()   # identifiers in a row of the models page that is not marked 'Shut down'
if 'google-models' in text:
    q = T(); q.feed(text['google-models'])
    for tab in q.tables:
        for _, c in tab:
            if not re.search(r'shut\s*down', ' '.join(c), re.I): listed.update(re.findall(r'`([^`\s]+)`', ' '.join(c)))
for x in row.values():
    x['earliest'] = 'yes' if x['provider'] in earliest else ''
    x['still_listed'] = ('yes' if x['id'] in listed else 'no') if x['earliest'] and listed else ''
    rd = x['reroute_day']
    if x['answered_by'] and (rd == 'now, by the page' or rd and rd <= DAY): s = 'answered by another model'
    elif x['shutdown'] and x['shutdown'] <= DAY: s = 'no longer answered' if not x['earliest'] else 'no longer answered' if x['still_listed'] == 'no' else 'past earliest day, still listed' if x['still_listed'] == 'yes' else 'past earliest day, not confirmed'
    elif x['shutdown']: s = 'a day to come'
    else: s = 'no announced day'
    x['state'] = s
F = ['id', 'provider', 'state', 'shutdown', 'not_before', 'answered_by', 'reroute_day', 'earliest', 'still_listed', 'source']
with open(f'{r}/data/days.tsv', 'w') as f:
    f.write(f'# read {DAY} from {D}\n'); w = csv.DictWriter(f, F, delimiter='\t', lineterminator='\n'); w.writeheader(); w.writerows(sorted(row.values(), key=lambda x: (x['provider'], x['id'])))
from collections import Counter
print(len(row), 'identifiers;', dict(Counter(x['provider'] for x in row.values())), dict(Counter(x['state'] for x in row.values())))
old = os.path.dirname(r) + '/data/schedule/schedule-quoted.tsv'
if os.path.exists(old):
    H = {x['id']: x for x in csv.DictReader(open(old), delimiter='\t', quoting=csv.QUOTE_NONE)}; diff = []
    for i, h in H.items():
        x = row.get(i)
        if not x: diff.append(f'only in the hand table: {i} {h["date"]} {h["behaviour"]}')
        elif (h['date'] or '') != x['shutdown'] and not (h['behaviour'] == 'rerouted' and x['answered_by']): diff.append(f'differs: {i} hand {h["date"]!r} {h["behaviour"]}, read {x["shutdown"]!r} {x["state"]}')
    print(len(H), 'in the hand table;', len(diff), 'differences'); [print('  ' + d) for d in diff[:60]]
