"""Two small pictures from the same data: social.png, 1200 by 630, for a link that is shared, and list.svg, 343 wide, for a list of works."""
import subprocess
import words as W
from draw import long, square
from kit.figures.canvas import Canvas
from kit.source import tool


def social(D):
    N, c, M = D["numbers"], Canvas(1200, "print"), 56; c.h = 630
    c.rect(0, 0, 1200, 630, "surface"); c.text(M, 108, W.TITLE, 66, 600)
    n = c.text(M, 236, str(N["all"]["k"]), 104, 600, "alert")
    c.text(M + n + 22, 188, f'of the {N["all"]["n"]} packages that sent a model’s name ask for one', 32, 600); c.text(M + n + 22, 230, f'that is gone or about to stop. {N["a"]} were tried.', 32, 600)
    kinds = ["gone"] * N["gone"] + ["stops"] * N["stops"] + ["other"] * N["other"]; per = 16; gap = 9; s = (1200 - 2 * M - gap * (per - 1)) / per
    for i, k in enumerate(kinds): square(c, M + i % per * (s + gap), 276 + i // per * (s + gap), s, k)
    y = 276 + 2 * (s + gap) + 36; x = M
    for k, t in (("gone", "no longer answered"), ("stops", f'stop on {long(D["stop"])}'), ("other", "without such a day")):
        square(c, x, y - 24, 28, k); x += 40; x += c.text(x, y, f"{N[k]} {t}", 27, 500) + 34
    c.text(M, 594, W.STATE, 24, 500, "muted"); c.text(1200 - M, 594, "gallowforge.dev", 24, 500, "muted", "end")
    return c


def small(D):
    N, c = D["numbers"], Canvas(343, "web"); y = 0
    c.text(0, 11, f'{N["all"]["n"]} packages whose example sends a model’s name', 12, color="muted"); y = 20
    kinds = ["gone"] * N["gone"] + ["stops"] * N["stops"] + ["other"] * N["other"]; per, gap = 16, 3; s = (343 - gap * (per - 1)) / per
    for i, k in enumerate(kinds): square(c, i % per * (s + gap), y + i // per * (s + gap), s, k)
    y += 2 * (s + gap) + 6
    for k, t in (("gone", "ask for a model no longer answered"), ("stops", f'ask for one that stops on {long(D["stop"])}'), ("other", "ask only for models without such a day")):
        c.line(0, y, 343, y, "line"); w = c.text(0, y + 19, str(N[k]), "big", 600, "alert" if k != "other" else "ink"); c.text(w + 7, y + 18.4, t, 12, 600); y += 27
    c.line(0, y, 343, y, "line"); c.h = y + 1
    return c


def write(out, work, D, kit):
    s, n = social(D), small(D); assert not s.problems() + n.problems(), s.problems() + n.problems()
    (work / "social.svg").write_text(s.svg()); (work / "social.typ").write_text('#set page(width: 1200pt, height: 630pt, margin: 0pt)\n#image("social.svg", width: 1200pt)')
    subprocess.run([tool("typst"), "compile", "--ignore-system-fonts", "--font-path", str(kit / "fonts/print"), "--ppi", "72", str(work / "social.typ"), str(out / "social.png")], check=True)
    (out / "list.svg").write_text(n.svg(' class="n"') + "\n")
