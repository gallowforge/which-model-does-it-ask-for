#!/usr/bin/env python3
"""recount_page.py   every number on the finished page, beside a second count from the raw records. Writes data/recount.tsv; ends with 1 if one differs.
It shares no code with harness/state.py, page/collect.py or tests/recount2.py and reads none of their results: only the requests in out/PASS/NAME/record.json, the README blocks,
the start list, the plan, the saved pages of the providers, and the words and drawings of page/public/index.html. The rules are those of PLAN-15000.md."""
import html, json, re, sys
from datetime import datetime
from fractions import Fraction
from pathlib import Path
R = Path(__file__).resolve().parent.parent; PAGES = R / "data/pages/2026-12-27"; COUNTED, END = 20261227, 20270114
plan = (R / "PLAN-15000.md").read_text(); PRE = re.search(r"dropped, also repeated: `([^`]+)`", plan)[1].split()
seen19 = set(re.search(r"run while the rule was built: ([^.]*)", plan)[1].replace("`", " ").replace(",", " ").split()) - {"(drawn", "by", "the", "hash", "of", "name)"}
def name(s):
    s = s.strip(); cut = True
    while cut:
        cut = False
        for p in PRE:
            for sep in "/:":
                if s.startswith(p + sep) and len(s) > len(p) + 1: s, cut = s[len(p) + 1:], True
    return s
def number(text):                                              # "Oct 23, 2026", "June 15, 2026" -> 20261023
    m = re.search(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})", text); return int(datetime.strptime(" ".join(m.groups()), "%b %d %Y").strftime("%Y%m%d")) if m else None
# ---- the providers' pages, read line by line
ends, moved = {}, {}
for line in (PAGES / "openai.md").read_text().splitlines():    # | **day** | `names` | state | replacement | announced |   or   | **day** | `names` | replacement |
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if line.startswith("|") and len(c) > 2 and number(c[0]) and "Earliest" not in c[0]:
        for i in re.findall(r"`([^`]+)`", c[1]): ends[i] = max(number(c[0]), ends.get(i, 0))
for line in (PAGES / "anthropic.md").read_text().splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) == 4 and c[0].startswith("claude") and c[1] in ("Retired", "Deprecated") and number(c[3]): ends[c[0]] = number(c[3])
    elif len(c) == 3 and number(c[0]) and re.fullmatch(r"`claude[^`]*`", c[1]): ends.setdefault(c[1].strip("`"), number(c[0]))        # the history: | day | `name` | replacement |
g = (PAGES / "google.md").read_text()
def google(i):
    """The row of a name: its shutdown day in words, and the model to which the page says that requests go on, if that is so on the counted day."""
    for row in re.findall(r"<tr>.*?</tr>", g, re.S):
        c = [re.sub(r"\s+", " ", x).strip() for x in re.findall(r"<t[dh]>(.*?)</t[dh]>", row, re.S)]
        if c and c[0] == f"`{i}`":
            on = re.search(r"rout\w+ (?:API requests )?to `([^`]+)`", c[3]); start = re.search(r"(?i)effective ([A-Z]\w+ \d+, \d{4})", c[3])
            return c[2], on[1] if on and (not start or number(start[1]) <= COUNTED) else ""
    return "", ""
def state(i):
    if i.startswith("gemini"): return "google", None
    d = ends.get(i); return ("gone" if d <= COUNTED else "soon" if d <= END else "later") if d else "none", d
# ---- the raw requests
def sent(d, key): return [q["model"] for q in (d.get(key) or {}).get("requests", []) if not q.get("refused") and re.search(r"\w", q.get("model") or "")]
def whole(m, text): return re.search(r"(?<![\w.-])" + re.escape(m) + r"(?![\w-]|\.\w)", text) is not None
P = {}
for line in (R / "data/start-list.tsv").read_text().splitlines()[1:]:
    group, rank, n, version, day = line.split("\t")[:5]
    if group not in ("A", "B"): continue
    d, e = (json.loads((R / f"out/{p}/{n}/record.json").read_text()) for p in ("pass1", "pass2"))
    first = sent(d, "readme") or sent(d, "docstring"); second = sent(d, "pass2")
    text = "\n".join(b["src"] for b in json.loads((R / f"out/pass1/{n}/blocks.json").read_text())) if sent(d, "readme") else None
    stands = {m for m in first if (whole(m, text) if text is not None else m in d["named"])}       # the text of a docstring is not in the records; the recorder's own answer is taken for these
    free = {name(m) for m in first if m not in stands} | {name(m) for m in second if m not in stands or d["pass2_left"] == 0}
    other = {name(m) for m in (sent(e, "readme") or sent(e, "docstring")) + sent(e, "pass2")}
    P[n] = {"g": group, "version": version, "day": day, "sent": {name(m) for m in first}, "all": {name(m) for m in first + second}, "free": free, "named": {name(m) for m in stands}, "same": other == {name(m) for m in first + second}, "why": d.get("reason") or "", "mb": d.get("installed_mb")}
due = lambda M: {m for m in M if state(m)[0] in ("gone", "soon")}; dead = lambda M: {m for m in M if state(m)[0] == "gone"}
A = {n: p for n, p in P.items() if p["g"] == "A"}; S = {n: p for n, p in A.items() if p["all"]}; X = {n: p for n, p in P.items() if p["g"] == "B" and p["all"]}
def percent(k, n): return f"{float(round(Fraction(1000 * k, n) + Fraction(1, 10**9))) / 10:.1f}"
hit = [n for n in S if due(S[n]["all"])]; new = [n for n in S if n not in seen19]; free = [n for n in S if S[n]["free"]]; kin = {"litellm", "litellm-core", "unclecode-litellm"}
quiet = [p for n, p in A.items() if n not in S]; noex = sum(p["why"].startswith("no Python block") for p in quiet); noin = sum(p["why"].startswith("install failed") or p["why"].startswith("larger than 5 GB") for p in quiet)
# ---- what the page says
page = (R / "page/public/index.html").read_text(); main = re.search(r"<main.*?</main>", page, re.S)[0]; wide, phone = (re.search(rf"<svg[^>]*class=\"{c}\".*?</svg>", main, re.S)[0] for c in "wn")
plain = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).replace(" ,", ",").replace(" .", ".")
notes = plain(re.sub(r"<svg.*?</svg>", "", main, flags=re.S)); texts = lambda svg: [html.unescape(t) for t in re.findall(r"<text[^>]*>(.*?)</text>", svg)]
rows = []; ok = lambda a, b: str(a) == str(b)
def check(what, pattern, *mine, inside=notes):
    m = re.search(pattern, inside); got = m.groups() if m else ("not found",) * len(mine)
    for i, (a, b) in enumerate(zip(got, mine, strict=True)): rows.append((what + (f" ({i + 1})" if len(mine) > 1 else ""), a, b))
bar = lambda p: re.search(p, plan)[1]; same = sum(p["same"] for p in S.values()); share = percent(len(hit), len(S)); known = sum(n in A for n in seen19)
check("headline: packages that send, and gone or stopping", r"Of (\d+) popular Python packages .*?, (\d+) ask", len(S), len(hit))
check("sent, of all in the group, percent", r"to send a model: (\d+) of (\d+) did, ([\d.]+)%", len(S), len(A), percent(len(S), len(A)))
check("bar of the share, and the share", r"at least (\d+)% ask for a model that is gone or about to stop \(([\d.]+)%\)", bar(r"H1: P is at least (\d+) %"), share)
check("bar of the second pass, same, of", r"at least (\d+)% of them \((\d+) of (\d+)\)", bar(r"at least (\d+) % of the packages that"), same, len(S))
check("known before; without them", r"(\d+) packages had already been run .*? it is (\d+) of (\d+), ([\d.]+)%", known, sum(n in new for n in hit), len(new), percent(sum(n in new for n in hit), len(new)))
check("no model named: packages, due, headline", r"(\d+) packages sent a model that their example .*? For (\d+) of them .*? among the (\d+) for this", len(free), sum(bool(due(S[n]["free"])) for n in free), len(hit))
check("the one there for its default alone", r"One package, ([\w-]+), is among", *[n for n in hit if not due(S[n]["sent"])])
check("length of the list; the group", r"From the ([\d,]+) most downloaded packages on PyPI, all (\d+)", f'{int(bar(r"The ([0-9,]+) most downloaded").replace(",", "")):,}', len(A))
check("close to the bar", r"(\d+) is close to the (\d+) that the plan", len(S), bar(r"fewer than (\d+) packages of group A"))
one = [n for n in S if n not in kin - {"litellm"}]
check("the relatives", r"all (\w+) are among the (\d+); counted as one, it is (\d+) of (\d+)", {3: "three"}[sum(n in hit for n in kin)], len(hit), sum(n in hit for n in one), len(one))
check("without a request, and why", r"about the (\d+) packages without a request: (\d+) have no Python example on PyPI, (\d+) failed to install or were over (\d+) GB, and the examples of (\d+) sent none", len(quiet), noex, noin, bar(r"over (\d+) GB installed"), len(quiet) - noex - noin)
check("only an extra: packages, sent, due", r"optional extra \((\d+) packages\), (\d+) sent a model, and (\d+) of", sum(p["g"] == "B" for p in P.values()), len(X), sum(bool(due(p["all"])) for p in X.values()))
check("headings of the lists", r"The (\d+) packages, one by one", len(S)); check("headings of the lists", r"Counted apart: (\d+) packages", len(X))
check("the plan's bar, one in", r"one package in (\w+) to send", re.search(r"H2: at least one in (\w+)", plan)[1])
gone = [n for n in hit if dead(S[n]["all"])]; soon = [n for n in hit if n not in gone]
iso = lambda n: f"{n // 10000}-{n // 100 % 100:02}-{n % 100:02}"; say = lambda n: f"{n % 100} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[n // 100 % 100 - 1]} {n // 10000}"
for which, svg in (("wide", wide), ("phone", phone)):
    T = texts(svg); j = " | ".join(T)
    check(f"{which} drawing: sent, of", r"^(\d+) \| of (\d+) packages", len(S), len(A), inside=j); check(f"{which} drawing: without a request", r"(\d+) \| gave no request", len(quiet), inside=j)
    for label, mine in ((r"(\d+) \| no longer answered", len(gone)), (r"(\d+) \| stop on", len(soon)), (r"(\d+) \| ask only for models without such a day", len(S) - len(hit)), (r"(\d+) \| ask for a model (?:that its provider )?no longer answer", len(gone)), (r"(\d+) \| ask for (?:a model|one) that stops on", len(soon))): check(f"{which} drawing: {label[8:40]}", label, mine, inside=j)
    fills = re.findall(r'<rect x="[^"]+" y="[^"]+" width="([\d.]+)" height="\1" rx="0"( stroke-width="[\d.]+")? style="([^"]+)"', svg); sq = lambda f, big: sum(f in s and (float(w) > 15) == big for w, _, s in fills)
    rows.append((f"{which} drawing: orange squares", sq("fill:var(--k-alert)", True), len(gone))); rows.append((f"{which} drawing: half squares", sq("stroke:var(--k-alert)", True), len(soon))); rows.append((f"{which} drawing: grey squares", sq("fill:var(--k-trace)", True), len(S) - len(hit)))
    rows.append((f"{which} drawing: empty squares", sq("stroke:var(--k-line2)", False), len(quiet)))
    B = [(float(w), float(x)) for x, w in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="(?:5\.6|2\.6)"', svg)]                      # the bars: their length in days, by the scale of the drawing
    days = lambda n: datetime.strptime(str(n), "%Y%m%d").toordinal(); unit = ((534 - 258) if which == "wide" else 338) / (days(20270131) - days(20260601))
    lines = [(n, m) for n in sorted(hit) for m in sorted(due(S[n]["all"]))]; rows.append((f"{which} drawing: rows", len(B), len(lines)))
    rows.append((f"{which} drawing: bars, days long", sorted(round(w / unit) for w, _ in B), sorted(abs(days(COUNTED) - days(state(m)[1])) for _, m in lines)))
    if which == "wide":
        i = 0
        for t in range(len(T)):                                  # package, version, how, model, day: a second model of a package has no name before it
            if T[t] in ("example", "default", "both"):
                if not re.fullmatch(r"\d+ \w{3} \d{4}", T[t - 1]) and T[t - 2] in S: cur = T[t - 2]; rows.append((f"{cur}: version", T[t - 1], S[cur]["version"]))
                m = T[t + 1]; mine = "both" if m in S[cur]["free"] and m in S[cur]["named"] else "default" if m in S[cur]["free"] else "example" if m in S[cur]["named"] else "never sent"; i += 1
                rows.append((f"{cur}, {m}: how", T[t], mine)); rows.append((f"{cur}, {m}: day", T[t + 2], say(state(m)[1]) if state(m)[1] else "none"))
        rows.append(("wide drawing: rows read", i, len(lines)))
# ---- every record below the chart
n_model = 0
for n, rec in re.findall(r'<details class="r" id="([^"]+)">(.*?)</details>', main, re.S):
    p = P[n]; t = [[plain(c).strip() for c in re.findall(r"<td.*?</td>", r)] for r in re.findall(r"<tr><td>.*?</tr>", rec)]; rows.append((f"record of {n}: models", sorted(r[0] for r in t), sorted(p["all"])))
    rows.append((f"record of {n}: version", re.search(r"<small>(.*?)</small>", rec)[1], p["version"])); rows.append((f"record of {n}: released", re.search(r"Released on (.*?)\.", rec)[1], say(int(p["day"].replace("-", "")))))
    for r in t:
        s, d = state(r[0]); n_model += 1
        if s == "google":
            day, on = google(r[0]); when = number(day) if number(day) else None
            rows.append((f"record of {n}: {r[0]}", r[2], f"answered by {on}" if on else "stops on " + say(when) if when and when > COUNTED else "no announced day" if not when else "past its day"))
        else: rows.append((f"record of {n}: {r[0]}", r[2], {"gone": f"no longer answered since {say(d or 0) if d else ''}", "none": "no announced day"}.get(s, f"stops on {say(d) if d else ''}")))
rows.append(("records: packages", len(re.findall('<details class="r"', main)), len(S) + len(X))); rows.append(("records: models", n_model, sum(len(p["all"]) for p in [*S.values(), *X.values()])))
bad = [r for r in rows if not ok(r[1], r[2])]
# ---- no number of the notes is left out: after all that was checked, only days and the names of things may hold digits
prose = plain("".join(re.findall(r'<header.*?</header>|<section class="wrap notes".*?</section>', main, re.S))); left = re.sub(r"\d+ (January|December) \d{4}", "", prose); told = {str(x) for r in rows for x in [r[1]]}
stray = [x for x in re.findall(r"\d[\d.,]*\d|\d", left) if x not in told]
(R / "data/recount.tsv").write_text("what\ton the page\tcounted again\tthe same\n" + "".join(f"{a}\t{b}\t{c}\t{'yes' if ok(b, c) else 'NO'}\n" for a, b, c in rows))
for r in bad: print("DIFFERS", r)
print(len(rows), "values compared,", len(rows) - len(bad), "the same,", len(bad), "differ; numbers in the words that no comparison covers:", stray); sys.exit(bool(bad or stray))
