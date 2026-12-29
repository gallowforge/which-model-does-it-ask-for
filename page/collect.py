#!/usr/bin/env python3
"""collect.py   reads the records of both passes and the days of the providers' pages: data/chart.json, everything that the page says in numbers or names.
No number is typed: the plan's own bars (10 %, one in four, 95 %, 30 packages, 14 January 2027) are named here once, and judged here."""
import csv, json, re
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent; DAY, STOP = "2026-12-27", "2027-01-14"; BAR = {"share": 10, "sends": 25, "same": 95, "least": 30}
tsv = lambda f: list(csv.DictReader((l for l in open(R / f) if not l.startswith("#")), delimiter="\t", quoting=csv.QUOTE_NONE))
days = {d["id"]: d for d in tsv("data/days.tsv")}; listed = [x for x in tsv("data/start-list.tsv") if x["group"] in "AB"]
rows = [r for r in tsv("data/result-pass1.tsv") if r["where"] != "declared"]
record = lambda n, p: json.loads((R / f"out/{p}/{n}/record.json").read_text())
plan = (R / "PLAN-15000.md").read_text(); KNOWN = re.findall(r"`([a-z0-9-]+)`", re.search(r"19 packages of group A run while the rule was built: (.*?)\. The predictions", plan, re.S)[1])
strings = lambda d: sorted({*(d.get("models") or []), *(d.get("pass2_models") or [])})
def why(d):
    r = d.get("reason") or ""
    return "none" if r.startswith("no Python block") else "not installed" if r.startswith(("install failed", "larger than")) else "sent none"
def hit(r): return r["state"] == "gone" or r["state"] == "coming" and r["day"] <= STOP
packages, silent, same = [], {"A": Counter(), "B": Counter()}, Counter()
for x in sorted(listed, key=lambda x: int(x["rank"])):
    n, g = x["package"], x["group"]; mine = [r for r in rows if r["package"] == n]; one, two = record(n, "pass1"), record(n, "pass2")
    if not mine:
        assert not strings(one) and not strings(two), n; silent[g][why(one)] += 1; continue
    same[g] += strings(one) == strings(two)
    models = {}
    for r in mine:
        d = days.get(r["model"], {})
        m = models.setdefault(r["model"], {"model": r["model"], "where": [], "state": r["state"], "day": r["day"], "hit": hit(r), "provider": d.get("provider", ""), "by": d.get("answered_by", "") if r["state"] == "replaced" else "", "source": d.get("source", "")})
        m["where"].append(r["where"])
    for m in models.values(): m["as_written"] = any(re.sub(r"^.*[/:]", "", s) == m["model"] for s in one["models"])
    M = sorted(models.values(), key=lambda m: (not m["hit"], m["day"] or "9", m["model"])); hits = [m for m in M if m["hit"]]
    packages.append({"name": n, "group": g, "rank": int(x["rank"]), "version": x["version"], "released": x["uploaded"], "from": one["source"], "known": n in KNOWN, "models": M,
                     "kind": "gone" if any(m["state"] == "gone" for m in hits) else "stops" if hits else "other", "as_written": any(m["as_written"] for m in hits)})
assert len(KNOWN) == 19
def head(P): n, k = len(P), sum(p["kind"] != "other" for p in P); return {"n": n, "k": k, "share": f"{100 * k / n:.1f}"}
A = [p for p in packages if p["group"] == "A"]; B = [p for p in packages if p["group"] == "B"]; size = Counter(x["group"] for x in listed)
nameless = [p for p in A if any("default" in m["where"] for m in p["models"])]; nk = sum(any("default" in m["where"] and m["hit"] for m in p["models"]) for p in nameless)
kin = [p["name"] for p in A if "litellm" in p["name"] and p["name"] in ("litellm", "litellm-core", "unclecode-litellm")]
N = {"list": 15000, "a": size["A"], "b": size["B"], "all": head(A), "gone": sum(p["kind"] == "gone" for p in A), "stops": sum(p["kind"] == "stops" for p in A), "other": sum(p["kind"] == "other" for p in A),
     "new": head([p for p in A if not p["known"]]), "known": len(KNOWN), "extra": head(B), "nameless": {"n": len(nameless), "k": nk, "share": f"{100 * nk / len(nameless):.1f}"},
     "silent": size["A"] - len(A), "no_example": silent["A"]["none"], "not_installed": silent["A"]["not installed"], "sent_none": silent["A"]["sent none"], "sends": f"{100 * len(A) / size['A']:.1f}", "same": same["A"],
     "kin": len(kin), "one_kin": head([p for p in A if p["name"] not in kin[1:]]), "as_written": sum(p["kind"] != "other" and p["as_written"] for p in A), "rerouted": sum(p["kind"] == "other" and any(m["by"] for m in p["models"]) for p in A)}
held = {"share": 100 * N["all"]["k"] >= BAR["share"] * N["all"]["n"], "sends": 100 * len(A) >= BAR["sends"] * size["A"], "same": 100 * same["A"] >= BAR["same"] * len(A), "least": len(A) >= BAR["least"]}
assert N["silent"] == sum(silent["A"].values()) and all(p["kind"] == "other" or next(m for m in p["models"] if m["hit"]) for p in A)
(R / "data/chart.json").write_text(json.dumps({"day": DAY, "stop": STOP, "bars": BAR, "held": held, "numbers": N, "kin": kin, "packages": packages}, indent=1) + "\n")
print(json.dumps(N), held)
