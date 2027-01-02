"""The page, from data/chart.json: page/build [--data FILE] [--out FOLDER]. One sheet for print and one web page. No number is typed in the words."""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; KIT = Path(os.environ["PAPER_KIT"]); sys.path[:0] = [str(KIT), str(HERE)]
import cards, web, words as W
from draw import READ, draw, legend, long
from kit.source import tool
ap = argparse.ArgumentParser(); ap.add_argument("--data", default=str(HERE.parent / "data/chart.json")); ap.add_argument("--out", default=str(HERE / "public")); a = ap.parse_args()
OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True); work = HERE / "work"; work.mkdir(exist_ok=True)
D = json.loads(Path(a.data).read_text()); N = D["numbers"]; held = D["held"]
assert (held["share"], held["sends"], held["same"], held["least"]) == (True, False, True, True), "the words about the predictions no longer fit"
only = [p["name"] for p in D["packages"] if p["group"] == "A" and p["kind"] != "other" and not p["as_written"]]; assert len(only) == 1 and N["as_written"] == N["all"]["k"] - 1
assert len(D["kin"]) == 3 and all(p["kind"] != "other" for p in D["packages"] if p["name"] in D["kin"])
V = N | {"list": f'{N["list"]:,}', "stop": long(D["stop"]), "day": long(D["day"]), "only": only[0], "kin_names": "{}, {} and {}".format(*sorted(D["kin"])), "kin": {3: "three"}[N["kin"]],
         "bar_share": D["bars"]["share"], "bar_same": D["bars"]["same"], "bar_least": D["bars"]["least"]}
def fill(t): return re.sub(r"\x01(.*?)\x02", r"{{\1}}", t.replace("{{", "\x01").replace("}}", "\x02").format(**V))
SUB, ABOUT, CREDIT, NOTES = fill(W.SUB), fill(W.ABOUT), (W.CREDIT[0], fill(W.CREDIT[1])), [(h, fill(t)) for h, t in W.NOTES]
bare = lambda t: re.sub(r"\{\{\w+\|(.*?)\}\}", r"\1", t); plainly = " ".join([W.TITLE, SUB, *(f"{h} {bare(t)}" for h, t in [CREDIT, *NOTES])]); count = len(plainly.split()); print(count, "words"); assert count <= W.LIMIT
(work / "words.txt").write_text(plainly + "\n")
def typ(t):
    t = re.sub(r"([#$@<>\\*_])", r"\\\1", t)
    return re.sub(r"\{\{(\w+)\|(.*?)\}\}", lambda m: f'#link("{W.LINKS[m[1]]}")[#underline(offset: 1.5pt, stroke: .4pt)[{m[2]}]]', t)
c = draw(D, True, "print"); (work / "chart.svg").write_text(c.svg()); alt = f'{SUB} {N["silent"]} of {N["a"]} packages {W.SILENT}.'
keys = []
for i, (q, words) in enumerate(legend("print")): (work / f"key{i}.svg").write_text(q.svg()); keys.append(f'#box(baseline: 1.5pt, image("key{i}.svg", height: 8.4pt)) #h(1pt) {words}')
block = lambda n: f'#block(breakable: false, below: 6.5pt)[#text(weight: 600, fill: rgb("#0b0e13"))[{n[0]}.] {typ(n[1])}]'
M, PW = 30, 595.28; y, m, d = map(int, W.DATE.split("-"))
(work / "sheet.typ").write_text(f'''#set document(title: {json.dumps(W.TITLE)}, author: "Ali Husain", description: {json.dumps(alt)}, date: datetime(year: {y}, month: {m}, day: {d}))
#set page(paper: "a4", margin: (x: {M}pt, top: 26pt, bottom: 22pt))
#set text(font: "Geist", size: 7.7pt, fill: rgb("#36404d"), lang: "en", hyphenate: false)
#set par(leading: 3.3pt, spacing: 4.6pt, justify: false)
#show link: set text(fill: rgb("#0b0e13"))
#block(below: 9pt, {{text(size: 22pt, weight: 600, fill: rgb("#0b0e13"), tracking: -0.028em)[#title[#text(size: 22pt, weight: 600)[{W.TITLE}]]]}})
#block(below: 9pt, text(size: 11pt, weight: 500, fill: rgb("#0b0e13"))[{typ(SUB)}])
#block(below: 13pt)[{typ(CREDIT[1])}]
#image("chart.svg", width: 100%, alt: {json.dumps(alt)})
#v(2pt)
#block(below: 3.5pt)[{" #h(9pt) ".join(keys)}]
#block(below: 12pt)[{typ(READ)}]
#grid(columns: (1fr, 1fr, 1.1fr), column-gutter: 16pt, {", ".join("[" + " ".join(block(NOTES[i]) for i in col) + "]" for col in W.COLUMNS)})
#place(bottom, text(size: 7.2pt, fill: rgb("#5a6370"))[Ali Husain · gallowforge.dev · {W.DATE_LONG} · {W.STATE} · {W.VERSION}])
''')
pdf = OUT / f"{W.SLUG}.pdf"
subprocess.run([tool("typst"), "compile", "--ignore-system-fonts", "--font-path", str(KIT / "fonts/print"), "--creation-timestamp", "1798502400", str(work / "sheet.typ"), str(pdf)], check=True)
from pypdf import PdfReader
pages = len(PdfReader(pdf).pages); print("pages", pages, "chart height", round(c.h * (PW - 2 * M) / c.w), "pt"); assert pages == 1
cards.write(OUT, work, D, KIT); web.write(OUT, D, SUB, ABOUT, CREDIT, NOTES, KIT, alt)
