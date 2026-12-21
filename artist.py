#!/usr/bin/env python3
"""For records with no album article, find the ARTIST's English Wikipedia article and Wikidata genres, for the embedding text.
Artist -> MusicBrainz artist (exact name, top score; core data, CC0) -> its Wikidata link -> Wikipedia intro + Wikidata genres.
An article is kept only if its intro reads like a musician or group. Writes artists.json {artist name: {"g": [...], "w": intro}}
(an entry with no "w" means looked up, nothing usable). Same licences as context.py; used inside embeddings only.
Run: python3 artist.py [minutes at most, 60 if not given]
"""
import json, re, sys, time, unicodedata, urllib.parse
import json as _j
from context import get, chunks, intro, WP, SPARQL

MB = "https://musicbrainz.org/ws/2/"
OUT = "artists.json"
MUSICIAN = re.compile(r"\b(band|singer|musician|rapper|composer|duo|group|producer|vocalist|songwriter|guitarist|pianist|trio|quartet|ensemble|orchestra|DJ|saxophonist|trumpeter|drummer|bassist|artist|rock|jazz|soul|folk)\b", re.I)


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^the ", "", t))


def wikidata_of(names):
    """{artist name: Wikidata id}: items whose English label is exactly the name and that are a musician or a musical group.
    A name with more than one such item is skipped, never guessed."""
    vals = " ".join('"%s"@en' % n.replace("\\", "").replace('"', "") for n in names)
    sp = """SELECT ?n ?x WHERE { VALUES ?n { %s } ?x rdfs:label ?n .
      { ?x wdt:P31 wd:Q5 ; wdt:P106 ?o . ?o wdt:P279* wd:Q639669 } UNION { ?x wdt:P31 ?c . ?c wdt:P279* wd:Q215380 } }""" % vals
    found = {}
    for row in get(SPARQL, query=sp).get("results", {}).get("bindings", []):
        found.setdefault(row["n"]["value"], set()).add(row["x"]["value"].rsplit("/", 1)[1])
    return {n: next(iter(q)) for n, q in found.items() if len(q) == 1}


def main():
    deadline = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 60)
    wiki = json.load(open("wiki.json"))
    cat = json.load(open("catalog.json"))
    try: have = json.load(open(OUT))
    except Exception: have = {}
    todo = sorted({r["artist"] for r in cat if not (wiki.get(str(r["id"])) or {}).get("url")} - set(have))
    print(len(todo), "artists to do", flush=True)
    for batch in chunks(todo, 20):
        if time.time() > deadline: break
        qs = wikidata_of(batch)
        info = {}
        if qs:
            sp = """SELECT ?x ?t ?g WHERE { VALUES ?x { %s }
              OPTIONAL { ?art schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }
              OPTIONAL { ?x wdt:P136 ?gi . ?gi rdfs:label ?g FILTER(lang(?g) = "en") } }""" % " ".join("wd:" + q for q in set(qs.values()))
            for row in get(SPARQL, query=sp).get("results", {}).get("bindings", []):
                x = row["x"]["value"].rsplit("/", 1)[1]
                e = info.setdefault(x, dict(t=None, g=[]))
                if "t" in row: e["t"] = row["t"]["value"]
                if "g" in row and row["g"]["value"] not in e["g"]: e["g"].append(row["g"]["value"])
        titles = sorted({e["t"] for e in info.values() if e["t"]})
        text = {}
        if titles:
            d = get(WP, action="query", titles="|".join(titles), prop="extracts", exintro=1, explaintext=1, exlimit=20, redirects=1)
            q = d.get("query", {})
            remap = {m["from"]: m["to"] for k in ("normalized", "redirects") for m in q.get(k, [])}
            pages = {p.get("title"): intro(p.get("extract")) for p in q.get("pages", {}).values()}
            for t in titles:
                t2 = t
                for _ in range(3): t2 = remap.get(t2, t2)
                text[t] = pages.get(t2, "")
        for a in batch:
            e = info.get(qs.get(a), {})
            w = text.get(e.get("t"), "")
            have[a] = dict(g=e.get("g", [])[:6], w=w) if (w and MUSICIAN.search(w[:300])) or e.get("g") else {}
        print(len(have), flush=True)
        json.dump(have, open(OUT, "w"), separators=(",", ":"), ensure_ascii=False)
    print(len(have), "done")


if __name__ == "__main__":
    main()
