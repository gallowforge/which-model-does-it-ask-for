"""The chart, from data/chart.json. One drawing for a wide page (764 units) and one for a phone (343), in the kit's colours."""
import datetime as dt, math
from kit.figures.canvas import Canvas, text_width
import words as W

date = dt.date.fromisoformat
A0, A1 = dt.date(2026, 6, 1), dt.date(2027, 1, 31)
short = lambda d: f"{date(d).day} {date(d):%b %Y}"
long = lambda d: f"{date(d).day} {date(d):%B %Y}"
asked = lambda m: " + ".join(w for w in ("example", "default") if w in m["where"])


def square(c, x, y, s, kind):
    if kind == "gone": c.rect(x, y, s, s, "alert")
    elif kind == "stops":
        c.rect(x + .7, y + .7, s - 1.4, s - 1.4, "surface", stroke="alert", width=1.4); c.path(f"M{x + s:.2f} {y:.2f}V{y + s:.2f}H{x:.2f}Z", fill="alert")
    elif kind == "other": c.rect(x, y, s, s, "trace")
    else: c.rect(x + .5, y + .5, s - 1, s - 1, "surface", stroke="line2", width=.9)


def tiles(c, D, y, z, per, small_per):
    """One square for each of the packages: those that sent a model large, the others small."""
    N, W_ = D["numbers"], c.w; kinds = ["gone"] * N["gone"] + ["stops"] * N["stops"] + ["other"] * N["other"]
    gap = 3; s = (W_ - gap * (per - 1)) / per
    w = c.text(0, y + z["big"] * .8, str(N["all"]["n"]), z["big"], 600); c.text(w + 6, y + z["big"] * .76, f"of {N['a']} packages sent a model’s name", z["label"], 600); y += z["big"] + 5
    for i, k in enumerate(kinds): square(c, i % per * (s + gap), y + i // per * (s + gap), s, k)
    return y + math.ceil(len(kinds) / per) * (s + gap) - gap, s, gap


def silent(c, D, y, z, per):
    n = D["numbers"]["silent"]; gap = 2.4; s = (c.w - gap * (per - 1)) / per
    w = c.text(0, y + z["big"] * .8, str(n), z["big"], 600); c.text(w + 6, y + z["big"] * .76, W.SILENT, z["label"], 600); y += z["big"] + 4
    for i in range(n): square(c, i % per * (s + gap), y + i // per * (s + gap), s, "silent")
    return y + math.ceil(n / per) * (s + gap) - gap


def sign(c, x, y, provider, r=3.9):
    p = c.paint(fill="ink", stroke="surface")
    if provider == "openai": c.raw(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r + .5:.2f}" stroke-width="1.1" {p}/>')
    elif provider == "anthropic": c.raw(f'<rect x="{x - r:.2f}" y="{y - r:.2f}" width="{2 * r:.2f}" height="{2 * r:.2f}" stroke-width="1.1" {p}/>')
    else: raise ValueError(provider)


def draw(D, wide, mode="web"):
    c = Canvas(764 if wide else 343, mode); N = D["numbers"]; today, stop = date(D["day"]), date(D["stop"])
    z = {"small": 10.5, "label": 11.5, "big": 15, "mono": 9.6} if wide else {"small": 12, "label": 13, "big": 18, "mono": 11.6}
    A = [p for p in D["packages"] if p["group"] == "A"]; per = 32 if wide else 16; assert N["all"]["n"] == 32
    y, s, gap = tiles(c, D, 0, z, per, 0)
    if wide:                                              # each group says under its squares what it is
        x = 0; y += 15
        for k, a, b in (("gone", "no longer answered", ""), ("stops", "stop on", long(D["stop"])), ("other", "ask only for models without such a day", "")):
            w = c.text(x, y, str(N[k]), "big", 600, "alert" if k != "other" else "ink"); c.text(x + w + 5, y - .4, a, "small", 600)
            if b: c.text(x, y + 13, b, "small", 600)
            x += N[k] * (s + gap)
        y += 19
    else:
        y += 7
        for k, a in (("gone", "no longer answered"), ("stops", f"stop on {long(D['stop'])}"), ("other", "ask only for models without such a day")):
            square(c, 0, y + 2, 12, k); w = c.text(19, y + 12.6, str(N[k]), z["label"], 600, "alert" if k != "other" else "ink"); c.text(19 + w + 5, y + 12.6, a, z["label"], 500); y += 19
        y += 4
    y = silent(c, D, y + 6, z, 69 if wide else 23) + (20 if wide else 26)
    # ---- the calendar
    x0, x1 = (258, 534) if wide else (0, 338); X = lambda d: x0 + (d - A0).days / (A1 - A0).days * (x1 - x0); xt, xs = X(today), X(stop)
    if wide:
        c.text(0, y + 13, "Package, version", "small", color="muted"); c.text(190, y + 13, "asked as", "small", color="muted"); c.text(548, y + 13, "Model", "small", color="muted"); c.text(764, y + 13, "shutdown day", "small", color="muted", anchor="end")
    c.text(xt + 2, y, "counted 27 Dec" if today == dt.date(2026, 12, 27) else short(D["day"]), z["small"], 600, anchor="end"); c.text(min(xs - 4, c.w - text_width(f"{stop.day} {stop:%b}", z["small"], 600)), y, f"{stop.day} {stop:%b}", z["small"], 600, "alert")
    firsts = [dt.date(2026 + (5 + i) // 12, (5 + i) % 12 + 1, 1) for i in range(8)]; h0 = y + 16
    for a, b in zip(firsts, firsts[1:] + [A1]):
        c.text((X(a) + X(b)) / 2, y + 13 + (0 if wide else 2), f"{a:%b}", z["small"], color="muted", anchor="middle")
    y += 20 if wide else 24
    H = 17.4 if wide else 53
    def grid(a, b):
        for d in firsts: c.line(X(d), a, X(d), b, "line", .7)
        c.line(xs, a, xs, b, "alert", .9); c.line(xt, a, xt, b, "ink", 1.2)
    def row(p, m, first):
        nonlocal y
        c.line(0 if first else (190 if wide else 0), y, c.w, y, "line", .8); d = date(m["day"])
        if wide:
            t, mid = y + 12.4, y + H / 2; grid(y, y + H)
            if first: w = c.text(0, t, p["name"], "small", 600); c.text(w + 5, t, p["version"], "small", color="muted"); assert w + 5 + text_width(p["version"], 10.5) < 186, p["name"]
            c.text(190, t, asked(m).replace(" + ", ", ") if len(m["where"]) == 1 else "both", "small", color="muted")
            c.text(548, t - .2, m["model"], z["mono"], mono=True); c.text(764, t, short(m["day"]), "small", 500, anchor="end")
        else:
            mid = y + 43; c.text(0, y + 15, p["name"], z["label"], 600); c.text(c.w, y + 15, short(m["day"]), z["small"], 500, anchor="end")
            c.text(0, y + 30.5, m["model"], z["mono"], mono=True); c.text(c.w, y + 30.5, asked(m), z["small"], color="muted", anchor="end"); grid(y + 36, y + 50)
        if d <= today: c.rect(X(d), mid - 2.8, xt - X(d), 5.6, "alert")
        else: c.rect(xt, mid - 1.3, X(d) - xt, 2.6, "trace")
        sign(c, X(d), mid, m["provider"]); y += H
    def top(k):
        nonlocal y
        c.line(0, y, c.w, y, "ink", 1.3); w = c.text(0, y + z["big"] + 2, str(N[k]), z["big"], 600, "alert" if k != "other" else "ink")
        words = W.GROUPS[k].format(stop=long(D["stop"]))
        if not wide: words = {"gone": "ask for a model no longer answered", "stops": f"ask for one that stops on {long(D['stop'])}", "other": "ask only for models without such a day"}[k]
        c.text(w + 7, y + z["big"] + 1.4, words, z["label"], 600); y += z["big"] + 8
    for k in ("gone", "stops"):
        top(k); P = [p for p in A if p["kind"] == k]; assert len(P) == N[k]
        for p in sorted(P, key=lambda p: (min(m["day"] for m in p["models"] if m["hit"]), p["name"])):
            for i, m in enumerate(m for m in p["models"] if m["hit"]): row(p, m, i == 0)
        y += 5
    top("other"); y += 2 if wide else 0; x = 0; P = sorted((p for p in A if p["kind"] == "other"), key=lambda p: p["name"]); lead = 15.2 if wide else 18; y += 9 if wide else 17
    if wide:
        for p in P:
            M = p["models"]; name = text_width(p["name"], 10.5, 600); parts = [(m["model"], m["by"]) for m in M]
            size = lambda q: text_width(q[0], 9.6, 400, True) + (text_width(" → " + q[1], 9.6, 400, True) if q[1] else 0)
            w = name + 6 + size(parts[0])
            if x and x + w > c.w: x = 0; y += lead
            c.text(x, y, p["name"], "small", 600); x += name + 6
            for i, q in enumerate(parts):
                if i and x + size(q) > c.w: x = 14; y += lead
                v = c.text(x, y, q[0], z["mono"], mono=True)
                if q[1]: v += c.text(x + v, y, " → " + q[1], z["mono"], color="muted", mono=True)
                x += v + 9
            x += 9
    else:
        for p in P:
            c.text(0, y, p["name"], z["label"], 600); y += lead - 1
            for m in p["models"]:
                c.text(10, y, m["model"], z["mono"], mono=True)
                if m["by"]: y += lead - 3; c.text(20, y, "→ " + m["by"], z["mono"], color="muted", mono=True)
                y += lead - 2
            y += 6
        y -= 14
    y += 9; c.line(0, y, c.w, y, "ink", 1.3); c.h = y + 2
    bad = c.problems(); assert not bad, bad
    return c


def legend(mode="web"):
    """The signs, each as a small drawing with its words."""
    out = []
    def one(w, words, paint):
        q = Canvas(w, mode); q.h = 12; paint(q); out.append((q, words))
    one(24, "no longer answered since that day", lambda q: q.rect(0, 3.2, 24, 5.6, "alert")); one(24, "still answered until that day", lambda q: q.rect(0, 4.7, 24, 2.6, "trace"))
    one(12, "a day set by OpenAI", lambda q: sign(q, 6, 6, "openai")); one(12, "a day set by Anthropic", lambda q: sign(q, 6, 6, "anthropic"))
    return out
READ = ("Asked as: “example”, the model stands in the package’s own example; “default”, it was sent without being named there, as written or after the name was taken out. "
        "“→”: the provider answers with a newer model.")
