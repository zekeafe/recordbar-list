#!/usr/bin/env python3
"""Discogs styles and artist links for each record, for embed.py. Run by hand when you want a refresh (about monthly); not part of the nightly job.

Discogs publishes monthly data dumps (https://data.discogs.com/, CC0: free for commercial use). This reads two of them:
  discogs_<date>_masters.xml.gz   -> each record's fine styles ("Modal", "Boom Bap") and genres
  discogs_<date>_artists.xml.gz   -> an artist's members, groups and aliases
and writes discogs.json, only for records/artists in catalog.json:
  {"records": {"<id>": {"s": [styles], "g": [genres], "a": "<discogs artist id>"}},
   "links":   {"<discogs artist id>": ["<discogs artist id>", ...]}}     (members, groups, aliases; both directions)
Records are matched to a master by normalised artist + title (nearest year if several).

Usage: python3 discogs.py                      (downloads the latest dumps to a temp folder, ~1.1 GB, takes ~5 min)
       python3 discogs.py --masters M.xml.gz --artists A.xml.gz   (use files you already have)
"""
import gzip, json, os, re, sys, tempfile, unicodedata, urllib.request, collections
import xml.etree.ElementTree as ET

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").lower()
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"\(.*?\)|\[.*?\]", "", s)
    s = re.sub(r"^the ", "", s.strip())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def latest(kind):
    html = urllib.request.urlopen("https://data.discogs.com/?prefix=data/%d/" % __import__("datetime").date.today().year).read().decode()
    names = sorted(set(re.findall(r"discogs_\d{8}_%s\.xml\.gz" % kind, html)))
    if not names:
        sys.exit("no %s dump found" % kind)
    return names[-1]

def fetch(kind, dest):
    name = latest(kind)
    path = os.path.join(dest, name)
    url = "https://data.discogs.com/?download=data%%2F%s%%2F%s" % (name[8:12], name)
    print("downloading", name, flush=True)
    urllib.request.urlretrieve(url, path)
    return path

def main():
    catalog = json.load(open("catalog.json"))
    want = collections.defaultdict(list)
    for r in catalog:
        want[(norm(r["artist"]), norm(r["title"]))].append(r)
    tmp = tempfile.mkdtemp()
    masters = arg("--masters") or fetch("masters", tmp)
    artists = arg("--artists") or fetch("artists", tmp)
    best = {}      # record id -> (year gap, master dict)
    with gzip.open(masters, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != "master":
                continue
            title = norm(el.findtext("title"))
            year = int(el.findtext("year") or 0)
            for a in el.findall("artists/artist"):
                for r in want.get((norm(a.findtext("name")), title), []):
                    gap = abs(year - (r.get("year") or 0)) if year else 99
                    if r["id"] not in best or gap < best[r["id"]][0]:
                        best[r["id"]] = (gap, {"s": [s.text for s in el.findall("styles/style")],
                                               "g": [g.text for g in el.findall("genres/genre")], "a": a.findtext("id")})
            el.clear()
    ids = {m["a"] for _, m in best.values()}
    links = collections.defaultdict(set)
    with gzip.open(artists, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag != "artist":
                continue
            i = el.findtext("id")
            for tag in ("members", "groups", "aliases"):
                for n in el.findall(tag + "/name"):
                    if i in ids or n.get("id") in ids:
                        links[i].add(n.get("id")); links[n.get("id")].add(i)
            el.clear()
    out = {"records": {str(i): m for i, (_, m) in sorted(best.items())},
           "links": {a: sorted(v - {a}) for a, v in sorted(links.items()) if a in ids and v - {a}}}
    json.dump(out, open("discogs.json", "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"{len(best)} of {len(catalog)} records matched, {sum(1 for m in out['records'].values() if m['s'])} with styles, {len(out['links'])} artists with links")

if __name__ == "__main__":
    main()
