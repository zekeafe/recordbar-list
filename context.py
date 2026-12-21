#!/usr/bin/env python3
"""Extra "what kind of music is this" text for each record's embedding, from open data only:
  - Wikidata genres of the album, and of its artist (Wikidata is CC0)
  - the first two sentences of the album's English Wikipedia article (CC BY-SA; used only inside the embedding, never shown)
Only records with a Wikipedia match in wiki.json are covered. No MusicBrainz tags (those are non-commercial only).
Writes context.json {record id: {"g": [genres], "w": "intro"}}; records already done are skipped.
Run: python3 context.py [minutes at most, 60 if not given]
"""
import json, re, sys, time, urllib.parse, urllib.request, urllib.error
from urllib.parse import unquote

AGENT = {"Accept": "application/sparql-results+json", "User-Agent": "record-list/1.0 (album similarity; github.com/zekeafe/recordbar-list)"}
WP = "https://en.wikipedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"
OUT = "context.json"


def get(base, **p):
    url = base + "?" + urllib.parse.urlencode(dict(format="json", **p))
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 400: return {}
            time.sleep(5 * (n + 1))
        except Exception:
            time.sleep(5 * (n + 1))
    return {}


def chunks(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def intro(text):
    text = re.sub(r"\s*\([^()]*\)", "", text or "")       # drop bracketed pronunciations and dates
    text = re.sub(r"\s+", " ", text).strip()
    out = ""
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\"])", text):     # whole sentences, at most two, at most ~400 characters
        if out and (len(out) + len(sent) > 400 or out.count(". ") >= 1): break
        out = (out + " " + sent).strip()
    return out[:600]


def main():
    deadline = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 60)
    wiki = json.load(open("wiki.json"))
    try: have = json.load(open(OUT))
    except Exception: have = {}
    todo = [(i, unquote(v["url"].split("/wiki/", 1)[1]).replace("_", " ")) for i, v in wiki.items()
            if v.get("url") and "/wiki/" in v["url"] and i not in have]
    print(len(todo), "to do", flush=True)
    for batch in chunks(todo, 20):
        if time.time() > deadline: break
        d = get(WP, action="query", titles="|".join(t for _, t in batch), prop="extracts|pageprops", exintro=1,
                explaintext=1, exlimit=20, ppprop="wikibase_item", redirects=1)
        q = d.get("query", {})
        remap = {}
        for k in ("normalized", "redirects"):
            for m in q.get(k, []): remap[m["from"]] = m["to"]
        pages = {p.get("title"): p for p in q.get("pages", {}).values()}
        rec = {}
        for i, t in batch:
            for _ in range(3): t = remap.get(t, t)
            p = pages.get(t) or {}
            rec[i] = dict(w=intro(p.get("extract")), q=p.get("pageprops", {}).get("wikibase_item"))
        items = sorted({r["q"] for r in rec.values() if r["q"]})
        genres = {}
        if items:
            q = """SELECT ?x ?g ?ag WHERE { VALUES ?x { %s }
              OPTIONAL { ?x wdt:P136 ?gi . ?gi rdfs:label ?g FILTER(lang(?g) = "en") }
              OPTIONAL { ?x wdt:P175 ?a . ?a wdt:P136 ?agi . ?agi rdfs:label ?ag FILTER(lang(?ag) = "en") } }""" % " ".join("wd:" + i for i in items)
            d = get(SPARQL, query=q)
            for row in d.get("results", {}).get("bindings", []):
                x = row["x"]["value"].rsplit("/", 1)[1]
                e = genres.setdefault(x, ([], []))
                if "g" in row and row["g"]["value"] not in e[0]: e[0].append(row["g"]["value"])
                if "ag" in row and row["ag"]["value"] not in e[1]: e[1].append(row["ag"]["value"])
        for i, r in rec.items():
            own, art = genres.get(r["q"], ([], []))
            have[i] = dict(g=(own + [g for g in art if g not in own])[:6], w=r["w"])
        print(len(have), flush=True)
        if len(have) % 200 < 20: json.dump(have, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
    json.dump(have, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
    print(len(have), "done")


if __name__ == "__main__":
    main()
