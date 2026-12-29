#!/usr/bin/env python3
"""recount2.py   the second, independent counter of the study (plan: PLAN-15000.md, "a second program that reads
the raw records ... gets other counts").

It reads only raw inputs:
  out/PASS/NAME/record.json   the recorded HTTP requests (readme, docstring, pass2) and the declared defaults
  out/PASS/NAME/blocks.json   the README blocks, to see whether a string stands in the example
  data/start-list.tsv    groups and ranks
  the provider pages     saved on the counted day (--pages)
and prints the counts the headline needs, with the package names behind every number. One line per row goes to
data/recount2.tsv. Standard library only; no network; nothing else is written.

It does not import or read the first counter (harness/state.py, harness/days.py, data/result.tsv, ...).

Usage: recount2.py --out out/PASS [--out2 out/PASS2] [--pages DIR] [--day YYYY-MM-DD] [--rank N] [--tsv PATH]
"""
import argparse, ast, datetime as dt, glob, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)                       # .../counted
STOPS_BY = dt.date(2027, 1, 14)                     # the headline's "stops by 14 January 2027"
KNOWN_BEFORE = ['browser-use', 'openai-agents', 'apache-airflow-providers-google', 'deepeval', 'opik', 'langchain-openai',
                'exa-py', 'mem0ai', 'livekit-plugins-anthropic', 'google-adk', 'llama-index-embeddings-openai',
                'langchain-cohere', 'agent-framework-openai', 'azure-ai-projects', 'crewai', 'graphiti-core',
                'langchain-litellm', 'livekit-plugins-google', 'stirrup']   # PLAN-15000.md, "Known before"

# ---------------------------------------------------------------- dates
MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
DATE = re.compile(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?, (20\d\d)\b|\b(20\d\d)-(\d\d)-(\d\d)\b')


def dates(text):
    out = []
    for m in DATE.finditer(text or ''):
        try:
            out.append(dt.date(int(m[3]), MONTHS[m[1].lower()], int(m[2])) if m[1] else dt.date(int(m[4]), int(m[5]), int(m[6])))
        except ValueError:
            pass
    return out


TICK = re.compile(r'`([^`\s]+)`')
cells = lambda line: [c.strip() for c in line.strip().strip('|').split('|')]

# ---------------------------------------------------------------- provider pages
# An entry: identifier -> list of facts {provider, page, line, kind, day, earliest, routed, route_day, text}
#   kind 'shutdown'  a shutdown (retirement) day stands in the same table row as the identifier
#   kind 'none'      the identifier stands in a row, without a shutdown day
# Only table rows are read: the rule wants identifier and day "together (same table row or line)", and a
# search of the pages found no prose line outside a table that holds an identifier with its own shutdown day.
FACTS = {}
NEAR = {}       # identifier -> (day, evidence): a day that stands NEAR the identifier but not on its line (not used for states)


def add(ident, **k):
    FACTS.setdefault(ident, []).append(k)


def read_openai(path, name):
    L = open(path, encoding='utf-8').read().split('\n'); header = None
    for i, line in enumerate(L, 1):
        if not line.lstrip().startswith('|'):
            header = None if line.strip() else header; continue
        c = cells(line)
        if any('Shutdown date' in x for x in c):
            header = c if any('Affected model' in x for x in c) else None   # the feature/endpoint table is not about models
            continue
        if header is None or set(''.join(c)) <= set('-: '):
            continue
        day_cell, what = c[0], re.sub(r'<a [^>]*></a>', '', c[1]).strip()
        if not what.startswith('`'):            # 'Fine-tuning on `ada`', 'New fine-tuning training on `davinci-002`', APIs, headers
            continue
        d = dates(day_cell); est = 'estimate' in day_cell.lower() or 'earliest' in day_cell.lower()
        for ident in TICK.findall(what):
            if ident.startswith('/'):
                continue
            add(ident, provider='OpenAI', page=name, line=i, kind='shutdown' if d else 'none', day=d[0] if d else None,
                earliest=est, routed=False, route_day=None, text=line.strip()[:200])


def read_anthropic(path, name):
    L = open(path, encoding='utf-8').read().split('\n'); mode = None; section = []
    for i, line in enumerate(L, 1):
        if line.startswith('#'):
            section = [i]
        if not line.lstrip().startswith('|'):
            m = re.search(r'This retirement includes `([^`]+)`', line)
            if m and section:
                NEAR.setdefault(m[1], []).append(('retirement day of the table in the same section', '%s:%d' % (name, i)))
            mode = None if line.strip() else mode; continue
        c = cells(line)
        if c[0] == 'API model name':
            mode = 'status'; continue
        if c[0] == 'Retirement date':
            mode = 'history'; continue
        if mode is None or set(''.join(c)) <= set('-: '):
            continue
        if mode == 'status':
            ident, state, when = c[0].strip('`'), c[1], c[3]
            firm = not re.search(r'not sooner|to be announced', when, re.I)
            d = dates(when) if firm else []
            add(ident, provider='Anthropic', page=name, line=i, kind='shutdown' if d else 'none', day=d[0] if d else None,
                earliest=False, routed=False, route_day=None, text=line.strip()[:200])
        else:
            d = dates(c[0])
            for ident in TICK.findall(c[1]):
                add(ident, provider='Anthropic', page=name, line=i, kind='shutdown' if d else 'none', day=d[0] if d else None,
                    earliest=False, routed=False, route_day=None, text=line.strip()[:200])
    # the NEAR day of "This retirement includes X": the retirement day of the table just above it
    for ident, lst in list(NEAR.items()):
        for why, ev in lst:
            if not ev.startswith(name):
                continue
            n = int(ev.split(':')[1])
            for j in range(n - 1, 0, -1):
                if L[j - 1].startswith('#'):
                    break
                if L[j - 1].lstrip().startswith('|') and dates(cells(L[j - 1])[0]):
                    NEAR[ident] = [(dates(cells(L[j - 1])[0])[0], '%s:%d via %s:%d' % (name, n, name, j))]
                    break


def read_cohere(path, name):
    L = open(path, encoding='utf-8').read().split('\n'); mode = None; retire_day = None
    for i, line in enumerate(L, 1):
        if line.startswith('#'):
            retire_day = None
        m = re.search(r'the following models will be (retired|shut down)', line, re.I)
        if m:
            d = dates(line); retire_day = (d[0], i) if d else None
        elif retire_day and line.strip() and not line.startswith('* '):
            retire_day = None     # the list under the retirement line ends here (the alternatives list below is not retired)
        if retire_day and line.startswith('* ') and TICK.search(line):
            for ident in TICK.findall(line):
                NEAR.setdefault(ident, []).append((retire_day[0], '%s:%d under %s:%d' % (name, i, name, retire_day[1])))
            # and the identifier stands in the list, without a day on its line
            for ident in TICK.findall(line):
                add(ident, provider='Cohere', page=name, line=i, kind='none', day=None, earliest=False, routed=False,
                    route_day=None, text=line.strip()[:200])
            continue
        if line.lstrip().startswith('* ') and TICK.search(line) and re.search(r'Deprecated Models', '\n'.join(L[max(0, i - 8):i])):
            for ident in TICK.findall(line):
                add(ident, provider='Cohere', page=name, line=i, kind='none', day=None, earliest=False, routed=False,
                    route_day=None, text=line.strip()[:200])
            continue
        if not line.lstrip().startswith('|'):
            mode = None if line.strip() else mode; continue
        c = cells(line)
        if 'Shutdown Date' in c[0]:
            mode = 'shutdown'; continue
        if 'Deprecation Date' in c[0]:
            mode = 'deprecation'; continue     # 'deprecated' at Cohere: closed to new users, still answered
        if mode is None or set(''.join(c)) <= set('-: '):
            continue
        d = dates(c[0]) if mode == 'shutdown' else []
        for ident in TICK.findall(c[1]):
            add(ident, provider='Cohere', page=name, line=i, kind='shutdown' if d else 'none', day=d[0] if d else None,
                earliest=False, routed=False, route_day=None, text=line.strip()[:200])


def read_mistral(pages):
    flat = os.path.join(pages, 'mistral-flat.txt'); md = next((q for q in (os.path.join(pages, 'mistral.md'), os.path.join(pages, 'mistral-deprecation.md')) if os.path.exists(q)), '')
    path = flat if os.path.exists(flat) else md if os.path.exists(md) else None
    if not path:
        return None
    name = os.path.basename(path); L = open(path, encoding='utf-8').read().split('\n'); head = None
    for i, line in enumerate(L, 1):
        c = cells(line)
        if len(c) < 5:
            continue
        if c[0] == 'Model' and 'Retirement' in c:
            head = {k: n for n, k in enumerate(c)}; continue
        if head is None or set(''.join(c)) <= set('-: '):
            continue
        d = dates(c[head['Retirement']])
        for ident in re.split(r'[\s,]+', c[head['API']].replace('`', '')):
            if re.search(r'[a-z]', ident):
                add(ident, provider='Mistral', page=name, line=i, kind='shutdown' if d else 'none', day=d[0] if d else None,
                    earliest=False, routed=False, route_day=None, text=line.strip()[:200])
    return name


def google_row(ident, page, line, shut, repl, fetched, text):
    d = dates(shut)
    routed, rday, dated = False, None, False
    r = repl or ''
    if re.search(r'requests to `%s`[^)]*\broute' % re.escape(ident), r) or ('automatically routes' in r and '`%s`' % ident in r):
        routed = True
        m = re.search(r'[Ee]ffective ([A-Z][a-z]+ \d{1,2}, 20\d\d)', r)
        rday = dates(m[1])[0] if m else fetched     # "the endpoint is not shutting down and automatically routes": as of the page's day
        dated = bool(m)
    add(ident, provider='Google', page=page, line=line, kind='shutdown' if d else 'none', day=d[0] if d else None,
        earliest=True, routed=routed, route_day=rday, route_dated=dated, text=text[:200])


def read_google(pages, fetched):
    """google.md is the page (HTML tables inside Markdown). google-flat.txt is the same tables one row per line;
    it is read as a cross-check, and its rows are used only where google.md has none."""
    path = os.path.join(pages, 'google.md'); seen = {}
    if os.path.exists(path):
        L = open(path, encoding='utf-8').read().split('\n'); i = 0
        while i < len(L):
            if L[i].strip() == '<tr>':
                j = i
                while j < len(L) and L[j].strip() != '</tr>':
                    j += 1
                body = '\n'.join(L[i + 1:j])
                cs = [html.unescape(re.sub(r'\s+', ' ', x)).strip() for x in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', body, re.S)]
                if len(cs) >= 3 and cs[0] not in ('Model', 'Agent'):
                    ids = TICK.findall(cs[0])
                    if ids:
                        ident = ids[0]
                        seen.setdefault(ident, []).append((cs[2], i + 1))
                        google_row(ident, 'google.md', i + 1, cs[2], cs[3] if len(cs) > 3 else '', fetched, ' | '.join(cs))
                i = j + 1
            else:
                i += 1
    flat = os.path.join(pages, 'google-flat.txt'); diff = []
    if os.path.exists(flat):
        for n, line in enumerate(open(flat, encoding='utf-8').read().split('\n'), 1):
            c = [x.strip() for x in line.split('|')]
            if len(c) < 3 or c[0] in ('Model', 'Agent') or not TICK.search(c[0]):
                continue
            ident = TICK.findall(c[0])[0]
            if ident not in seen:
                google_row(ident, 'google-flat.txt', n, c[2], c[3] if len(c) > 3 else '', fetched, line)
                diff.append('%s only in google-flat.txt:%d' % (ident, n))
            elif dates(c[2])[:1] not in [dates(s)[:1] for s, _ in seen[ident]]:
                diff.append('%s: google-flat.txt:%d says %r, google.md says %r' % (ident, n, c[2], [s for s, _ in seen[ident]]))
    return diff


def changelog_notes(pages):
    """Lines of the Gemini release notes that say a model 'has been / is / are now shut down'. Notes only: by the plan
    a past Google day is confirmed by the model list of the day (google-models.md), not by the release notes."""
    path = os.path.join(pages, 'google-changelog.md'); out = {}
    if not os.path.exists(path):
        return out
    L = open(path, encoding='utf-8').read().split('\n')
    for i, line in enumerate(L, 1):
        if re.search(r'(has been|is|are now|were|now) \[?shut down', line):
            for k in range(i, min(len(L), i + 8) + 1):
                if k > i and (L[k - 1].startswith('*') or L[k - 1].startswith('#')):
                    break
                for ident in TICK.findall(L[k - 1]):
                    out.setdefault(ident, 'google-changelog.md:%d' % k)
    return out


# ---------------------------------------------------------------- which provider a string belongs to
PREFIXES = ('openai', 'anthropic', 'google', 'gemini', 'models', 'cohere', 'cohere_chat', 'mistral', 'mistralai', 'google_genai', 'genai', 'google-gla', 'litellm')
RESELLERS = ('azure', 'azure_ai', 'bedrock', 'vertex_ai', 'vertex', 'sagemaker', 'openrouter', 'together', 'groq', 'ollama', 'fireworks', 'deepinfra')
FAMILY = [('OpenAI', r'^(gpt-|gpt\d|o\d(\b|-)|text-embedding-(ada|3)|tts-|whisper|dall-e|chatgpt|davinci|babbage|curie|ada$|omni-moderation|text-moderation|computer-use|sora|codex)'),
          ('Anthropic', r'^claude'),
          ('Google', r'^(gemini|gemma|imagen|veo|lyria|genie|learnlm|text-embedding-00|embedding-|aqa$|deep-research|antigravity)'),
          ('Cohere', r'^(command|embed-|rerank-|c4ai|aya|parse-)'),
          ('Mistral', r'^(mistral|open-mistral|open-mixtral|open-codestral|codestral|pixtral|ministral|magistral|devstral|voxtral|mathstral|labs-)')]


def strip(model):
    """'openai/gpt-4o', 'openai:gpt-4o', 'models/gemini-x' count as the name without the prefix. A reseller prefix stays."""
    s = model.strip()
    while True:
        m = re.match(r'^([A-Za-z_-]+)[/:](.+)$', s)
        if m and m[1].lower() in PREFIXES:
            s = m[2]; continue
        return s


def provider_of(ident):
    if ident in FACTS:
        return FACTS[ident][0]['provider']
    m = re.match(r'^([A-Za-z_]+)[/:.]', ident)
    if m and m[1].lower() in RESELLERS + ('anthropic', 'amazon', 'meta', 'us', 'eu'):
        return None                       # a cloud reseller's name ('azure/...', 'anthropic.claude-...' on Bedrock)
    for p, rx in FAMILY:
        if re.match(rx, ident):
            return p
    return None


def state_of(ident, day, models_page, cl):
    """(state, shutdown day or '', evidence, note)"""
    f = FACTS.get(ident, [])
    prov = provider_of(ident)
    if prov is None:
        return 'other provider', '', '', ''
    ev = ';'.join(sorted({'%s:%d' % (x['page'], x['line']) for x in f})) or '-'
    note = []
    routed = [x for x in f if x.get('routed') and x['route_day'] and x['route_day'] <= day]
    shut = [x for x in f if x['kind'] == 'shutdown']
    firm = shut
    if prov != 'Google' and any(not x['earliest'] for x in shut):
        firm = [x for x in shut if not x['earliest']]          # OpenAI: a firm row wins over an 'Earliest estimate' row
    sday = max((x['day'] for x in firm), default=None)   # plan: two days for one name, the later one
    if sday:
        ev = ';'.join(sorted({'%s:%d' % (x['page'], x['line']) for x in firm if x['day'] == sday}))
    if routed:
        r = min(routed, key=lambda x: x['route_day'])
        if not r.get('route_dated'):
            note.append('routing stated without a day; taken as of the page fetch day')
        return 'answered by another model', sday.isoformat() if sday else '', '%s:%d' % (r['page'], r['line']), '; '.join(note)
    if sday and sday <= day:
        earliest = any(x['earliest'] for x in firm if x['day'] == sday)
        if earliest and prov == 'Google':
            # plan: gone if no table row of the models page names it, rows marked 'Shut down' aside
            left = None if models_page is None else ' '.join(t for t in re.findall(r'<tr\b.*?</tr>', models_page, re.S | re.I) if not re.search(r'\(shut\s*down\)', t, re.I))
            if left is not None and not re.search(r'`%s`' % re.escape(ident), left):
                return 'no longer answered', sday.isoformat(), ev + ';google-models.md (not named)', ''
            if ident in cl:
                note.append('release notes say shut down: ' + cl[ident])
            return 'past earliest day, not confirmed', sday.isoformat(), ev, '; '.join(note)
        if earliest:
            note.append('the only day is an earliest estimate')
        return 'no longer answered', sday.isoformat(), ev, '; '.join(note)
    if sday:
        return 'a day to come', sday.isoformat(), ev, ''
    near = [(d, e) for d, e in NEAR.get(ident, []) if not isinstance(d, str)]
    if near:                                  # plan: a sentence or a dated list that names the model counts like a table row
        d, e = min(near); return ('no longer answered' if d <= day else 'a day to come'), d.isoformat(), e, 'day from a sentence or a dated list'
    if ident in cl:
        note.append('release notes say shut down (not a deprecations-page row): ' + cl[ident])
    if ident in NEAR:
        note.append('a day stands near it, not on its line: ' + ', '.join('%s %s' % (d if isinstance(d, str) else d.isoformat(), e) for d, e in NEAR[ident]))
    return 'no announced day', '', ev, '; '.join(note)


# ---------------------------------------------------------------- the records
def has_text(s):
    return isinstance(s, str) and re.search(r'[A-Za-z0-9]', s) is not None


def literals(blocks):
    """Every string constant of the example (f-string parts included); for a block that does not parse, quoted strings."""
    out = set()
    for b in blocks:
        src = b.get('src', '')
        try:
            t = ast.parse(src)
            out.update(n.value for n in ast.walk(t) if isinstance(n, ast.Constant) and isinstance(n.value, str))
        except (SyntaxError, ValueError):
            out.update(m[1] for m in re.finditer(r'"([^"\n]*)"', src)); out.update(m[1] for m in re.finditer(r"'([^'\n]*)'", src))
    return out


def stands(model, text):
    """plan (27 December): the string stands in the text of the example as a whole name, not as a part of a longer one"""
    i = text.find(model)
    while i >= 0:
        before, after = text[i - 1:i], text[i + len(model):i + len(model) + 2]
        w = lambda c: c.isalnum() or c == '_'
        if not (before and (w(before) or before in '.-')) and not (after and (w(after[0]) or after[0] == '-' or after[0] == '.' and len(after) > 1 and w(after[1]))):
            return True
        i = text.find(model, i + 1)
    return False


def sent(reqs):
    """the model strings of the requests that were answered (not refused), in order, once each"""
    out = []
    for q in reqs or []:
        if q.get('refused'):
            continue
        if has_text(q.get('model')) and q['model'] not in out:
            out.append(q['model'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--out2')
    ap.add_argument('--pages', default=os.path.join(STUDY, '..', 'data', 'schedule', 'pages'))
    ap.add_argument('--day', default='2026-12-26')
    ap.add_argument('--rank', type=int, default=15000)
    ap.add_argument('--tsv', default=os.path.join(STUDY, 'data', 'recount2.tsv'))
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.day); pages = os.path.normpath(a.pages)
    fx = os.path.join(pages, 'FETCHED.txt')
    fetched = dt.date.fromisoformat(re.search(r'(\d{4}-\d\d-\d\d)', open(fx).read())[1]) if os.path.exists(fx) else day

    missing = []
    for fname, fn in (('openai.md' if os.path.exists(os.path.join(pages, 'openai.md')) and not os.path.exists(os.path.join(pages, 'openai2.md')) else 'openai2.md', read_openai), ('anthropic.md', read_anthropic), ('cohere.md', read_cohere)):
        p = os.path.join(pages, fname)
        if os.path.exists(p):
            fn(p, fname)
        else:
            missing.append(fname)
    if read_mistral(pages) is None:
        missing.append('mistral-flat.txt / mistral-deprecation.md')
    if missing: sys.exit('pages missing: ' + ', '.join(missing))
    gdiff = read_google(pages, fetched)
    cl = changelog_notes(pages)
    gm = os.path.join(pages, 'google-models.md')
    models_page = open(gm, encoding='utf-8').read() if os.path.exists(gm) else None

    # start list
    group, rank = {}, {}
    for line in open(os.path.join(STUDY, 'data', 'start-list.tsv'), encoding='utf-8').read().split('\n')[1:]:
        c = line.split('\t')
        if len(c) < 3:
            continue
        group[c[2]] = c[0]; rank[c[2]] = int(c[1])
    listed = {g: sorted(p for p in group if group[p] == g and rank[p] <= a.rank) for g in ('A', 'B')}

    rows, tried, problems, nomodel, outside = [], {'A': [], 'B': []}, [], {'A': [], 'B': []}, []
    for f in sorted(glob.glob(os.path.join(a.out, '*', 'record.json'))):
        name = os.path.basename(os.path.dirname(f))
        g = group.get(name)
        if g not in ('A', 'B'):
            outside.append('%s (%s)' % (name, g or 'not in the start list')); continue
        if rank[name] > a.rank:
            continue
        rec = json.load(open(f, encoding='utf-8'))
        tried[g].append(name)
        src = rec.get('source') or ''
        my = []        # (where, model, kind)
        p1 = []
        if src == 'README':
            blocks = json.load(open(os.path.join(os.path.dirname(f), 'blocks.json'), encoding='utf-8'))
            lits = '\n'.join(b['src'] for b in blocks)
            p1 = sent(rec.get('readme', {}).get('requests'))
            for m in p1:
                my.append(('README', m, 'example' if stands(m, lits) else 'default'))
        elif src.startswith('docstring of '):
            # The one place a summary field is used: the docstring blocks are not saved, so whether the string
            # stands in that example can only be taken from rec['named'] (the producer's literal test on those
            # blocks), with rec['pass2_removed'] non-empty showing that pass 2 did find and take it out.
            p1 = sent(rec.get('docstring', {}).get('requests'))
            named = set(rec.get('named') or [])
            for m in p1:
                my.append((src, m, 'example' if m in named else 'default'))
            if named and not rec.get('pass2_removed'):
                problems.append('%s: named %s but pass 2 removed nothing' % (name, sorted(named)))
        # pass 2: sent after the name was taken out -> default
        p2 = sent(rec.get('pass2', {}).get('requests')) if 'pass2' in rec else []
        for m in p2:
            if any(m == mm and k == 'example' for _, mm, k in my) and rec.get('pass2_left') != 0:
                problems.append('%s: %r still stands in the example after pass 2 took it out; not a default' % (name, m)); continue
            my.append(('pass 2 (name taken out), ' + (src or '?'), m, 'default'))
            if any(m == mm and k == 'example' for _, mm, k in my):
                problems.append('%s: %r still sent after it was taken out' % (name, m))
        # anything sent by a run that is not the source run (should not happen)
        if src != 'README' and sent(rec.get('readme', {}).get('requests')):
            problems.append('%s: README run sent %s but source is %r' % (name, sent(rec['readme']['requests']), src))
        for k in ('readme', 'docstring', 'pass2'):
            if len((rec.get(k) or {}).get('requests') or []) >= 5000:
                problems.append('%s: %s holds 5000 requests, the cap of readme_run.py; later requests are not recorded' % (name, k))
        # a request that was answered but gave no model string: shown, so that a place the recorder does not read cannot go unseen
        for q in sorted({(q['method'], q['path'][:120]) for k in ('readme', 'docstring', 'pass2') for q in (rec.get(k) or {}).get('requests') or []
                         if not q.get('refused') and not q.get('model') and q['path'] != '/litellm-map.json'}):
            problems.append('%s: answered, no model read: %s %s' % (name, *q))
        # cross-check against the summary fields
        ex = [m for w, m, k in my if k == 'example']; de = [m for w, m, k in my if k == 'default' and not w.startswith('pass 2')]
        for label, mine, theirs in (('models', p1, rec.get('models') or []), ('named', ex, rec.get('named')),
                                    ('defaults', de, rec.get('defaults')), ('pass2_models', p2, rec.get('pass2_models'))):
            if theirs is None and not mine:
                continue
            if set(mine) != set(theirs or []):
                problems.append('%s: raw requests give %s=%s, record summary says %s' % (name, label, sorted(mine), sorted(theirs or [])))
        if not my:
            nomodel[g].append('%s (%s)' % (name, (rec.get('reason') or 'no request with a model')[:90]))
        seen = set()
        # marked by the host each raw request carries, not by the producer's own flag
        fixed = {q['model'] for k in ('readme', 'docstring', 'pass2') for q in (rec.get(k) or {}).get('requests') or []
                 if q.get('model') and not q.get('refused') and q['host'].split(':')[0] not in ('127.0.0.1', 'localhost')}
        if fixed != set(rec.get('fixed_host') or []):
            problems.append('%s: fixed host by raw requests %s, record says %s' % (name, sorted(fixed), rec.get('fixed_host')))
        for where, m, kind in my:
            ident = strip(m)
            if not has_text(ident) or (kind, ident, where) in seen:
                continue
            seen.add((kind, ident, where))
            st, d, ev, note = state_of(ident, day, models_page, cl)
            rows.append(dict(group=g, package=name, where=where, kind=kind, model=ident, raw=m, state=st, day=d, ev=ev, note=note, host='fixed host' if m in fixed else ''))
        dec = {}
        for x in rec.get('look', {}).get('declared') or []:
            if has_text(x.get('default')):
                dec.setdefault(strip(x['default']), []).append('%s(%s)' % (x['object'], x['parameter']))
        for ident, where in dec.items():
            st, d, ev, note = state_of(ident, day, models_page, cl)
            rows.append(dict(group=g, package=name, where=', '.join(where[:3]) + (' +%d' % (len(where) - 3) if len(where) > 3 else ''),
                             kind='declared', model=ident, raw=ident, state=st, day=d, ev=ev, note=note))

    # ------------------------------------------------------------ TSV
    with open(a.tsv, 'w', encoding='utf-8') as out:
        out.write('group\tpackage\twhere\tmodel\tstate\tday\tevidence\thost\n')
        for r in rows:
            ev = r['ev'] + (' (%s)' % r['note'] if r['note'] else '') + ('' if r['raw'] == r['model'] else ' (sent as %s)' % r['raw'])
            out.write('\t'.join([r['group'], r['package'], '%s: %s' % (r['kind'], r['where']), r['model'], r['state'], r['day'], ev, r.get('host', '')]) + '\n')

    # ------------------------------------------------------------ counts
    def hit(r, strict=False):
        # The headline: 'no longer answered' on the day, or a shutdown day still to come by STOPS_BY. A row that is
        # 'past earliest day, not confirmed' (Google, no model list) or 'answered by another model' also carries a
        # past day, but the plan says it is not counted as gone; so only these two states count, strict or not.
        if r['state'] == 'no longer answered':
            return True
        return r['state'] == 'a day to come' and bool(r['day']) and dt.date.fromisoformat(r['day']) <= STOPS_BY

    # two passes: which packages sent other strings on the second day (raw requests of both)
    def raw(folder, name):
        r = json.load(open(os.path.join(folder, name, 'record.json'), encoding='utf-8')); src = r.get('source') or ''
        first = 'readme' if src == 'README' else 'docstring'
        return frozenset(strip(m) for key in (first, 'pass2') for m in sent((r.get(key) or {}).get('requests')))
    unstable, both = {'A': [], 'B': []}, {'A': [], 'B': []}
    if a.out2:
        for g in 'AB':
            for p in tried[g]:
                if not os.path.exists(os.path.join(a.out2, p, 'record.json')):
                    continue
                x, y = raw(a.out, p), raw(a.out2, p)
                if x or y:
                    both[g].append(p)
                    if x != y:
                        unstable[g].append(p)

    def head(g, kinds, exclude=()):
        exclude = set(exclude) | set(unstable[g])
        rr = [r for r in rows if r['group'] == g and r['kind'] in kinds and r['package'] not in exclude]
        n = sorted({r['package'] for r in rr})
        k = sorted({r['package'] for r in rr if hit(r)})
        ks = sorted({r['package'] for r in rr if hit(r, True)})
        return n, k, ks, rr

    P = lambda k, n: '%.1f %%' % (100.0 * len(k) / len(n)) if n else 'n/a'
    w = sys.stdout.write
    w('recount2  counted day %s  stops by %s  rank <= %d  pages %s (fetched %s)\n' % (day, STOPS_BY, a.rank, pages, fetched))
    w('google-models.md: %s\n' % ('present' if models_page is not None else
                                  "ABSENT - a past Google day (an 'earliest possible' day) stays 'past earliest day, not confirmed'"))
    if missing:
        w('pages missing: %s\n' % ', '.join(missing))
    if gdiff:
        w('google.md vs google-flat.txt: %s\n' % '; '.join(gdiff))
    w('identifiers read from the pages: %d\n' % len(FACTS))
    for g in ('A', 'B'):
        w('\n=== group %s ===\n' % g)
        w('in the start list (rank <= %d): %d\n' % (a.rank, len(listed[g])))
        w('packages tried (have record.json): %d  %s\n' % (len(tried[g]), ', '.join(sorted(tried[g]))))
        w('not tried yet: %d\n' % (len(listed[g]) - len(tried[g])))
        if a.out2:
            ok = len(both[g]) - len(unstable[g])
            w('two passes: %d answered in at least one, %d the same strings (%s); differs: %s\n' % (len(both[g]), ok, '%.1f %%' % (100.0 * ok / len(both[g])) if both[g] else 'n/a', ', '.join(unstable[g]) or 'none'))
        w('no request with a model: %d  %s\n' % (len(nomodel[g]), '; '.join(nomodel[g])))
        for label, kinds, ex in (('example or default', ('example', 'default'), ()), ("default only (the runs that name no model)", ('default',), ()),
                                 ('example or default, without the 19 known before', ('example', 'default'), KNOWN_BEFORE)):
            n, k, ks, rr = head(g, kinds, ex)
            w('\n[%s]\n' % label)
            w('  N = %d  %s\n' % (len(n), ', '.join(n)))
            w("  K = %d  P = %s  %s   (only 'no longer answered' or 'a day to come' by %s; not routed, not unconfirmed)\n"
              % (len(k), P(k, n), ', '.join(k), STOPS_BY))
            w('  under a fixed host: %s\n' % (', '.join(sorted({r['package'] for r in rr if r.get('host')})) or 'none'))
        w('\nrows (example / default):\n')
        for r in rows:
            if r['group'] == g and r['kind'] != 'declared':
                w('  %-30s %-8s %-28s %-34s %-10s %s  (%s)%s\n' % (r['package'], r['kind'], r['model'], r['state'], r['day'] or '-', r['ev'],
                                                                  r['where'], ('  [%s]' % r['note']) if r['note'] else ''))
        w('declared (never in the headline):\n')
        for r in rows:
            if r['group'] == g and r['kind'] == 'declared':
                w('  %-30s %-28s %-34s %-10s %s%s\n' % (r['package'], r['model'], r['state'], r['day'] or '-', r['ev'],
                                                       ('  [%s]' % r['note']) if r['note'] else ''))
        others = sorted({'%s: %s' % (r['package'], r['model']) for r in rows if r['group'] == g and r['state'] == 'other provider'})
        w('other provider (listed, not judged): %s\n' % (', '.join(others) or 'none'))
    if outside:
        w('\nrecords left out (not group A or B): %s\n' % ', '.join(outside))
    w('\nraw requests vs record summary, and other record problems: %s\n' % ('none' if not problems else ''))
    for p in problems:
        w('  - %s\n' % p)
    w('\nrows written: %d -> %s\n' % (len(rows), a.tsv))


if __name__ == '__main__':
    main()
