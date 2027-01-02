"""The web page: the same chart, drawn in the colours of the page, and under it a record for every package that sent a model. Nothing is fetched."""
import base64, html, re
from pathlib import Path
from urllib.parse import quote
import words as W
from draw import READ, draw, legend, long, short
from kit import render
from kit.figures import theme as T
esc = lambda s: html.escape(s, quote=False)
CSS = """
.post-head { padding-bottom: 26px; } .post-head h1 { margin-top: 18px; }
.sub { margin-top: 14px; color: var(--ink); font-size: clamp(19px, 2vw, 25px); font-weight: 500; line-height: 1.35; max-width: 36em; text-wrap: balance; }
.dated { margin-top: 18px; color: var(--muted); font-size: 14px; } .credit { margin-top: 14px; max-width: 76ch; }
.credit a, .notes a, .rec a { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; text-decoration-color: var(--line-3); }
.sheet { padding-top: 22px; } .sheet svg { display: block; width: 100%; height: auto; } .sheet > svg.n { display: none; }
.keys { display: flex; flex-wrap: wrap; gap: 6px 22px; margin: 18px 0 0; padding: 0; list-style: none; color: var(--ink); font-size: 14px; } .keys li { display: flex; align-items: center; gap: 8px; } .keys svg { flex: none; width: auto; height: 14px; }
.how { margin-top: 10px; font-size: 14px; max-width: 86ch; }
.notes { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 26px 40px; padding-top: 40px; font-size: 15.5px; } .notes h2 { font-size: 15.5px; font-weight: 600; color: var(--ink); margin: 0 0 6px; letter-spacing: 0; } .notes a { overflow-wrap: anywhere; }
.recs { padding-top: 54px; } .recs h2 { font-size: 22px; font-weight: 600; letter-spacing: -.015em; color: var(--ink); margin: 0 0 6px; } .recs h2 + p { margin-bottom: 18px; font-size: 15px; max-width: 76ch; } .recs h2 ~ h2 { margin-top: 44px; }
.r { border-top: 1px solid var(--line-2); } .r:last-of-type { border-bottom: 1px solid var(--line-2); }
.r summary { list-style: none; cursor: pointer; padding: 9px 0; display: grid; grid-template-columns: 14px minmax(250px, 1.1fr) minmax(0, 2fr); column-gap: 14px; align-items: center; } .r summary::-webkit-details-marker { display: none; }
.r summary:hover, .r[open] summary { background: var(--tint); box-shadow: -12px 0 0 var(--tint), 12px 0 0 var(--tint); }
.r summary svg { width: 14px; height: 14px; } .r summary b { color: var(--ink); font-weight: 600; font-size: 15px; } .r summary small { color: var(--muted); font-size: 13.5px; margin-left: 7px; }
.r code { font: 400 13px/1.5 var(--mono); font-feature-settings: "calt" 0; color: var(--ink); overflow-wrap: anywhere; } .r summary code + code { margin-left: 14px; }
.rec { padding: 6px 0 22px 28px; font-size: 14px; } .rec table { width: 100%; border-collapse: collapse; } .rec th { text-align: left; font-weight: 500; color: var(--muted); }
.rec th, .rec td { padding: 7px 16px 7px 0; border-bottom: 1px solid var(--line); vertical-align: top; } .rec td { color: var(--ink); } .rec td.hot { color: var(--k-alert); font-weight: 600; } .rec p { margin-top: 12px; }
.top nav a.cta { white-space: nowrap; }
@media (max-width: 860px) { .sheet > svg.w { display: none; } .sheet > svg.n { display: block; max-width: 520px; margin: 0 auto; } .r summary { grid-template-columns: 14px minmax(0, 1fr); row-gap: 3px; } .r summary > span:last-child { grid-column: 2; } .r summary code { display: block; } .r summary code + code { margin-left: 0; } }
@media (max-width: 620px) { .brand-role { display: none; } .rec { padding-left: 0; } .rec thead { display: none; } .rec tr { display: block; padding: 9px 0; border-bottom: 1px solid var(--line); } .rec td { display: block; padding: 1px 0; border: 0; } }
"""
def link(t): return re.sub(r"\{\{(\w+)\|(.*?)\}\}", lambda m: f'<a href="{W.LINKS[m[1]]}">{m[2]}</a>', esc(t))


def says(m):
    if m["state"] == "gone": return f'no longer answered since {short(m["day"])}'
    if m["state"] == "coming": return f'stops on {short(m["day"])}'
    return f'answered by {m["by"]}' if m["state"] == "replaced" else "no announced day" if m["state"] == "no day" else "not a name of the providers read"


def page_of(m, at):
    """The provider's page on which the state of a name was read."""
    if not m["source"]: return "not on the provider’s page"
    p = m["source"].split(":")[0].removesuffix(".md"); return f'<a href="{at[p]}">{ {"openai": "OpenAI", "anthropic": "Anthropic", "google": "Google", "google-changelog": "Google", "mistral": "Mistral", "cohere": "Cohere"}[p]}</a>'


def write(out, D, sub, about, credit, notes, kit, alt):
    fetched = (Path(__file__).resolve().parent.parent / "data/pages" / D["day"] / "FETCHED.txt").read_text().splitlines()
    at = {l.split("\t")[0]: re.sub(r"\.md(\.txt)?$", "", l.split("\t")[1]) for l in fetched}
    from draw import square
    from kit.figures.canvas import Canvas
    def tile(k): q = Canvas(14, "web"); q.h = 14; square(q, 0, 0, 14, k); return q.svg(' aria-hidden="true"')
    def rec(p):
        rows = "".join(f'<tr><td><code>{esc(m["model"])}</code></td><td>{" and ".join({"example": "named in the example", "default": "sent without being named"}[w] for w in dict.fromkeys(m["where"]))}</td>'
                       f'<td{" class=hot" if m["hit"] else ""}>{esc(says(m))}</td><td>{page_of(m, at)}</td></tr>' for m in p["models"])
        source = "the README on PyPI" if p["from"] == "README" else f'the {p["from"].split(" of ")[0]} of <code>{esc(p["from"].split(" of ")[1])}</code>'
        return (f'<details class="r" id="{p["name"]}"><summary>{tile(p["kind"])}<span><b>{esc(p["name"])}</b><small>{esc(p["version"])}</small></span><span>{" ".join(f"<code>{esc(m["model"])}</code>" for m in p["models"][:3])}{" …" if len(p["models"]) > 3 else ""}</span></summary>'
                f'<div class="rec"><table><thead><tr><th scope="col">Model</th><th scope="col">How it was asked for</th><th scope="col">State on {long(D["day"])}</th><th scope="col">Read on the page of</th></tr></thead><tbody>{rows}</tbody></table>'
                f'<p>Released on {short(p["released"])}. The example is from {source}.{" Already run while the method was built." if p["known"] else ""}</p></div></details>')
    order = lambda g: sorted((p for p in D["packages"] if p["group"] == g), key=lambda p: (["gone", "stops", "other"].index(p["kind"]), p["name"])); N = D["numbers"]
    keys = "".join(f'<li>{q.svg(" aria-hidden=\"true\"")}{esc(w)}</li>' for q, w in legend())
    body = (f'<header class="wrap post-head"><p class="sect-no">Reference chart</p><h1>{W.TITLE}</h1><p class="sub">{esc(sub)}</p><p class="dated"><time datetime="{W.DATE}">{W.DATE_LONG}</time> · {W.VERSION}</p><p class="credit">{link(credit[1])}</p></header>'
            f'<section class="wrap" aria-label="The chart"><div class="sheet" role="img" aria-label="{html.escape(alt)} The packages and their models are listed below.">{draw(D, True).svg(" class=\"w\"")}{draw(D, False).svg(" class=\"n\"")}</div><ul class="keys">{keys}</ul><p class="how">{esc(READ)}</p></section>'
            f'<section class="wrap notes" aria-label="Notes">' + "".join(f"<div><h2>{h}</h2><p>{link(t)}</p></div>" for h, t in notes) + "</section>"
            f'<section class="wrap recs" aria-label="The records"><h2>The {N["all"]["n"]} packages, one by one</h2><p>Open a row for every model that the package asked for.</p>{"".join(rec(p) for p in order("A"))}'
            f'<h2>Counted apart: {N["extra"]["n"]} packages that need the SDK only as an extra</h2><p>They are not in the chart and not in its numbers.</p>{"".join(rec(p) for p in order("B"))}</section>')
    t = (kit / "templates/paper.html").read_text(); top, rest = t.split('<main id="main">'); page = top + '<main id="main">' + body + "</main>" + rest.split("</main>")[1]
    face = lambda f: base64.b64encode((kit / "fonts/web" / f).read_bytes()).decode()
    fonts = "".join(f'@font-face{{font-family:"{n}";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{face(f)}) format("woff2")}}' for n, w, f in (("Geist", "100 900", "geist.woff2"), ("JetBrains Mono", "400 500", "jetbrains-mono.woff2")))
    light = re.search(r'light = \((.*?)\+ T\.css_tokens\(T\.WEB_LIGHT\)\)', (kit / "kit/render.py").read_text(), re.S)[1]; light = "".join(re.findall(r'"([^"]*)"', light)) + T.css_tokens(T.WEB_LIGHT)
    css = (kit / "templates/paper.css").read_text().replace("/*DARK*/", T.css_tokens(T.DARK)).replace("/*LIGHTPAGE*/", light) + CSS
    js = (kit / "templates/paper.js").read_text().split("  // A small label beside a mark")[0] + "})();"
    keep = {"TITLE": W.TITLE, "AUTHOR": "Ali Husain", "LEDE": esc(about), "HOME": "https://gallowforge.dev/", "ROLE": "Software engineer and product designer", "ROBOTS": "", "SOCIAL": "", "FAVICON": quote(render.FAVICON), "FONTS": fonts, "CSS": css,
            "STATUS": f'<div class="status"><p class="wrap" role="note"><i aria-hidden="true"></i><b>{W.STATE}</b></p></div>', "PDF": W.SLUG + ".pdf", "FOOT": f"Ali Husain · Gallowforge · {W.DATE_LONG}", "JS": js}
    page = re.sub(r"\$([A-Z]+)\$", lambda k: keep[k[1]], page).replace('<div class="read" aria-hidden="true"><i></i></div>', "")
    (out / "index.html").write_text(page)
