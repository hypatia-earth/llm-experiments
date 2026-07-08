#!/usr/bin/env python3
"""Build viz/index.html: zoomable 4-corner confidence map of the split sentences."""
import json
import re
import statistics as st

import os
HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.dirname(HERE)
MODELS = ["opus", "fable", "haiku", "sonnet"]   # corner order: TL, TR, BR, BL

scores = json.load(open(f"{DIR}/outcome/scale_scores.json"))["matrix"]
splits = json.load(open(f"{DIR}/outcome/split_sentences.json"))

# ---- classify family from categorical vote patterns ----
def family(votes):
    v = votes
    if v.get("opus") == "NO" and v.get("fable") == "NO":  return "assistant-wit"
    if v.get("sonnet") == "YES" and v.get("fable") == "YES": return "anti-proverb"
    if v.get("haiku") == "YES" and v.get("fable") == "YES":  return "dev-parody"
    if v.get("opus") == "YES" and v.get("fable") == "YES":   return "erudition"
    return "other"

fam = {}
for e in splits["banked"]:
    fam[e["text"]] = family(e["votes"])
for e in splits["nearMisses"]:
    fam[e["text"]] = "near-miss"

# ---- language detection ----
def lang(t):
    if re.search(r"[äöüÄÖÜß]", t): return "de"
    if re.search(r"\b(der|die|das|ich|nicht|und|mit|für)\b", t, re.I): return "de"
    return "en"

# ---- distinctive keywords ----
STOP = set("""the a an of to in is are and or but for with that this it its it's i you he she we they
was were be been not no so on at by as if then than too very just from der die das ein eine und oder
aber ich du er sie es wir ihr nicht mit von zu im in am auf für ist sind war dass wenn nur noch man
mich dir den dem des auch beim nach bei hat had have has doth was""".split())

def toks(t):
    return [w for w in re.findall(r"[\wäöüßÄÖÜ']+", t.lower()) if w not in STOP and len(w) > 3]

freq = {}
for t in scores:
    for w in set(toks(t)):
        freq[w] = freq.get(w, 0) + 1

def keywords(t):
    ws = toks(t)
    if not ws: return t[:18], t[:30]
    ranked = sorted(set(ws), key=lambda w: (freq[w], -len(w)))
    kw1 = ranked[0]
    kw2 = ranked[1] if len(ranked) > 1 else None
    if kw2:  # restore textual order
        i1, i2 = ws.index(kw1), ws.index(kw2)
        if i1 > i2: kw1, kw2 = kw2, kw1
    l1 = f"…{ranked[0]}…"
    l2 = f"{kw1}…{kw2}" if kw2 else kw1
    if len(t) < 32: l2 = t
    return l1, l2

# ---- assemble ----
data = []
for t, per in scores.items():
    if not all(m in per and len(per[m]) == 3 for m in MODELS): continue
    l1, l2 = keywords(t)
    data.append({
        "text": t, "family": fam.get(t, "other"), "lang": lang(t),
        "scores": {m: per[m] for m in MODELS},
        "means": {m: round(st.mean(per[m]), 2) for m in MODELS},
        "l1": l1, "l2": l2,
    })
print(f"{len(data)} sentences")
from collections import Counter
print(Counter(d["family"] for d in data))

html = open(f"{HERE}/template.html").read().replace("__DATA__", json.dumps(data, ensure_ascii=False))
open(f"{HERE}/index.html", "w").write(html)
print("wrote viz/index.html")
