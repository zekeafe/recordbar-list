#!/usr/bin/env python3
"""Text embeddings for each record, for the app's "records like this" matching.

Reads catalog.json, builds a short description per record (genre, era, title,
staff note, Wikidata styles and Wikipedia intro from context.json, track titles, plus blurbs.json if present), embeds it with a small free
open-source model (all-MiniLM-L6-v2 via fastembed, runs on CPU), and writes:

  embeddings.bin   "LTRB", uint32 count, uint32 dim, int32 ids[count], int8 vectors[count*dim]
                   (each vector L2-normalised then scaled by 127, so a dot product / 16129 = cosine)
  embeddings.json  {"model":..., "dim":..., "hashes": {id: text hash}}  (only new or changed records are re-embedded)

Usage: python3 embed.py            (incremental)
       python3 embed.py --all      (re-embed everything)
"""
import json, struct, hashlib, sys, os, re
import numpy as np

MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-base-en-v1.5")
BIN, META = "embeddings.bin", "embeddings.json"

def clean(text, r):
    """Wikipedia intro without the artist's or album's name (same rule as the rest of the text)."""
    for name in (r.get("title"), r.get("artist")):
        for part in sorted({name, *(name or "").replace("/", " ").replace("&", " ").split(" and ")} - {None}, key=lambda p: (-len(p), p)):
            if part and len(part) > 2:
                text = re.sub(re.escape(part), "", text, flags=re.I)
    # The release-details boilerplate ("is the second studio album by ..., released on <date> by <label>") is the same for every
    # album and made unrelated records look alike, so cut it down to what kind of music and who made it.
    text = re.sub(r",?\s*(and\s+)?(was\s+)?(first\s+|later\s+)?(released|recorded)\b[^.]*\.", ".", text)
    text = re.sub(r"\b(this album|)\s*(is|was)\s+(the|a|an)\s+(\w+\s+){0,3}?(studio album|album|extended play|EP|soundtrack album|compilation album|live album|mixtape)\s+(by|from)\b", "A record by", text, flags=re.I)
    text = re.sub(r"\bthis album\b", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()

def strip_note(n, r):
    n = re.sub(r"\s*Start with .*$", "", n)
    for name in (r.get("title"), r.get("artist")):
        for part in sorted({name, *(name or "").replace("/", " ").replace("&", " ").split(" and ")} - {None}, key=lambda p: (-len(p), p)):
            if part and len(part) > 2:
                n = re.sub(re.escape(part), "", n, flags=re.I)
    n = re.sub(r"\s+'s?(?=\s)", "", n)
    n = re.sub(r"\s+", " ", n).strip()
    return n

YEAR = re.compile(r"\b(1[5-9]\d\d|20\d\d)s?\b")

def no_years(text):
    """Years and decades cut from free text: the era is said once, in the closing line, so it can't outweigh the sound."""
    text = YEAR.sub(" ", text or "")
    prep = r"(?:in|from|since|during|of|by|until|circa|around|between|and|to)"
    for _ in range(3):
        text = re.sub(r"\b" + prep + r"\s+(?=" + prep + r"\b|[,.;:)]|$)", " ", text)       # "formed in ," left behind where a year was
    text = re.sub(r"(^|\s)['\u2019]s\b", " ", text)                                      # "'s" left where a name was cut
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r"([,;])\s*(?=[,.;])", "", text)
    text = re.sub(r"\(\s*\)", "", text)
    text = re.sub(r"^[\s,.;]+", "", text)
    return re.sub(r"\s+", " ", text).strip()

def first_sentence(text, n=240):
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return (m.group(1) if m else text)[:n].strip()

def describe(r, blurbs, ctx={}, artists={}):
    """What the record sounds like, in the order that matters: the notes and styles lead, the era comes once and last.
    The album's own Wikipedia context and its artist's are merged field by field (an album entry that is empty used to hide the
    artist's styles and intro altogether, as `a or b` took the album's empty one)."""
    y = r.get("year")
    alb = ctx.get(str(r["id"])) or {}
    art = artists.get(r["artist"]) or {}
    parts = []
    if r.get("note"):
        parts.append(no_years(strip_note(r["note"], r)))
    styles = []
    for g in (alb.get("g") or []) + (art.get("g") or []):
        if g not in styles:
            styles.append(g)
    if styles:
        parts.append("Styles: " + ", ".join(styles[:6]) + ".")
    if alb.get("w"):
        parts.append(no_years(clean(alb["w"], r)))
    if art.get("w"):
        # the artist's own article: who they are and what scene they came from (one sentence; names and years cut)
        parts.append("The act: " + re.sub(r"^(the\s+)?(are|is|was|were)\s+", "", no_years(first_sentence(clean(art["w"], r))), flags=re.I))
    b = blurbs.get(str(r["id"]))
    if b:
        parts.append(b)
    tr = [re.sub(r"\s*[\(\[][^)\]]*(remaster|deluxe|edition|version|mix|live|bonus)[^)\]]*[\)\]]", "", t["title"], flags=re.I).strip() for t in r.get("tracks", [])[:6]]
    if tr:
        parts.append("Tracks: " + "; ".join(tr) + ".")
    era = f"{y // 10 * 10}s" if y else ""
    parts.append(f"{era} {r['genre']} record.".strip())
    return " ".join(p for p in parts if p)

def load_old():
    if not (os.path.exists(BIN) and os.path.exists(META)):
        return {}, {}
    meta = json.load(open(META))
    if meta.get("model") != MODEL:          # a different model: every vector must be redone
        return {}, {}
    raw = open(BIN, "rb").read()
    n, d = struct.unpack("<II", raw[4:12])
    ids = np.frombuffer(raw, "<i4", n, 12)
    vecs = np.frombuffer(raw, "i1", n * d, 12 + 4 * n).reshape(n, d)
    return {int(i): vecs[k] for k, i in enumerate(ids)}, meta.get("hashes", {})

def main():
    catalog = json.load(open("catalog.json"))
    blurbs = json.load(open("blurbs.json")) if os.path.exists("blurbs.json") else {}
    ctx = json.load(open("context.json")) if os.path.exists("context.json") else {}
    artists = json.load(open("artists.json")) if os.path.exists("artists.json") else {}
    old, oldh = ({}, {}) if "--all" in sys.argv else load_old()
    texts, hashes, todo = {}, {}, []
    for r in catalog:
        t = describe(r, blurbs, ctx, artists)
        h = hashlib.sha1(t.encode()).hexdigest()[:12]
        texts[r["id"]], hashes[str(r["id"])] = t, h
        if r["id"] not in old or oldh.get(str(r["id"])) != h:
            todo.append(r["id"])
    print(f"{len(catalog)} records, {len(todo)} to embed", flush=True)
    new = {}
    if todo:
        from fastembed import TextEmbedding
        m = TextEmbedding(MODEL)
        for i, v in zip(todo, m.embed([texts[i] for i in todo], batch_size=64)):
            v = v / np.linalg.norm(v)
            new[i] = np.round(v * 127).astype("i1")
    ids = [r["id"] for r in catalog]
    vecs = np.stack([new.get(i, old.get(i)) for i in ids])
    dim = vecs.shape[1]
    with open(BIN, "wb") as f:
        f.write(b"LTRB" + struct.pack("<II", len(ids), dim))
        f.write(np.array(ids, "<i4").tobytes())
        f.write(vecs.astype("i1").tobytes())
    json.dump({"model": MODEL, "dim": dim, "hashes": hashes}, open(META, "w"), separators=(",", ":"))
    print("wrote", BIN, os.path.getsize(BIN), "bytes")

if __name__ == "__main__":
    main()
