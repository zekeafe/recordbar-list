#!/usr/bin/env python3
"""Text embeddings for each record, for the app's "records like this" matching.

Reads catalog.json, builds a short description per record (genre, era, title,
staff note, Wikidata styles and Wikipedia intro from context.json, track titles, plus blurbs.json if present), embeds it with a small free
open-source model (all-MiniLM-L6-v2 via fastembed, runs on CPU), and writes:

  embeddings.bin   "LTRB", uint32 count, uint32 dim, int32 ids[count], int8 vectors[count*dim]
                   (each vector L2-normalised then scaled by 127, so a dot product / 16129 = cosine)
  embeddings.json  {"model":..., "dim":..., "hashes": {id: text hash}}  (only new or changed records are re-embedded)

Raw (unblended) vectors are cached in <out>.raw.bin (int8, same format as the .bin) / <out>.raw.json after every chunk of 256 records
(a crash resumes from there; the nightly run only embeds new or changed texts and re-blends everything from this cache).
A separate post-step blends each vector 80/20 with the mean vector of its near artists' records (near.json) and writes the int8 file.

Usage: python3 embed.py                      (incremental: only new or changed texts are embedded)
       python3 embed.py --all                (ignore the raw cache, re-embed everything)
       python3 embed.py --out embeddings.final1   (write <out>.bin/.json/.raw.* instead of embeddings.*)
       python3 embed.py --sample 600         (first N records only, for testing)
       python3 embed.py --blend-only --blend 0.3  (re-blend the cached raw vectors, no embedding)
       python3 embed.py --artist-intro       (put the artist's own Wikipedia intro back in as a fallback; off by default: it made an artist's
                                             records read alike and crowd out other artists)
       python3 embed.py --blend 0            (no blend)
       python3 embed.py --no-discogs         (skip the Discogs styles/links blend from discogs.json; --styles W / --links W change the weights)
"""
import json, struct, hashlib, sys, os, re
import numpy as np

MODEL = os.environ.get("EMBED_MODEL", "BAAI/bge-base-en-v1.5")
def arg(name, default=None, cast=str):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

OUT = arg("--out", "embeddings")
BIN, META = OUT + ".bin", OUT + ".json"
RAW, RAWMETA = OUT + ".raw.bin", OUT + ".raw.json"       # the unblended vectors, same format as the .bin
BLEND = arg("--blend", 0.2, float)       # weight of the near-artists' mean vector
STYLE_W = arg("--styles", 0.25, float)    # weight of the Discogs styles text vector (discogs.json), after the near blend
LINK_W = arg("--links", 0.15, float)     # weight of the mean vector of Discogs-linked artists (members, groups, aliases)
STYLECACHE = OUT + ".styles.npz"

def tidy(t):
    """What stripping a name leaves behind: a lone possessive ("'s ,"), doubled or leading punctuation, empty brackets."""
    t = re.sub(r"(^|\s)['\u2019]s?(?=[\s,.;:)!?]|$)", " ", t)
    t = re.sub(r"\(\s*\)", "", t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    t = re.sub(r"([,;])(\s*[,;])+", r"\1", t)
    t = re.sub(r"([,;])\s*(?=[.!?])", "", t)
    t = re.sub(r"^[\s,.;:]+", "", t)
    t = re.sub(r"\b(of|by|with|and|from|to|for|in|on|the|a|an)\s*(?=[,.;])", "", t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    return re.sub(r"\s+", " ", t).strip()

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
    return tidy(text)

def strip_note(n, r):
    n = re.sub(r"\s*Start with .*$", "", n)
    for name in (r.get("title"), r.get("artist")):
        for part in sorted({name, *(name or "").replace("/", " ").replace("&", " ").split(" and ")} - {None}, key=lambda p: (-len(p), p)):
            if part and len(part) > 2:
                n = re.sub(re.escape(part), "", n, flags=re.I)
    return tidy(n)

def describe(r, blurbs, ctx={}, artists={}):
    y = r.get("year")
    era = f"{y // 10 * 10}s " if y else ""
    # No title either: titles pulled in look-alikes by wording ("Midnights" by Taylor Swift and Katy Perry's "Teenage Dream" came up
    # next to Midnight Marauders). Without it, 83% of a record's ten nearest are its own genre (was 72%).
    # No artist name: with it, a record's neighbours were 20% the same artist (and look-alike names like Fugees and Fugazi).
    # Without it they group by kind of music, era, notes and songs; "more by this artist" uses the artist field, not the vectors.
    parts = [f"{era}{r['genre']} album from {y}." if y else f"{r['genre']} album."]
    if r.get("note"):
        parts.append(strip_note(r["note"], r))
    # album and artist context merged field by field: the album's non-empty styles / intro win, else the artist's
    # (an empty album entry {"g": [], "w": ""} used to hide the artist's, as `a or b` took the empty one)
    alb, art = ctx.get(str(r["id"])) or {}, artists.get(r["artist"]) or {}
    g, w = alb.get("g") or art.get("g"), alb.get("w") or (art.get("w") if "--artist-intro" in sys.argv else None)
    if g:
        parts.append("Styles: " + ", ".join(g[:5]) + ".")
    if w:
        parts.append(clean(w, r))
    b = blurbs.get(str(r["id"]))
    if b:
        parts.append(b)
    return " ".join(parts)

def load_raw():
    """Cached raw (unblended) unit vectors and the text hashes they were made from."""
    if not (os.path.exists(RAW) and os.path.exists(RAWMETA)):
        return {}, {}
    meta = json.load(open(RAWMETA))
    if meta.get("model") != MODEL:          # a different model: every vector must be redone
        return {}, {}
    blob = open(RAW, "rb").read()
    n, d = struct.unpack("<II", blob[4:12])
    ids = np.frombuffer(blob, "<i4", n, 12)
    vecs = np.frombuffer(blob, "i1", n * d, 12 + 4 * n).reshape(n, d).astype("f4")
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    return {int(i): vecs[k] for k, i in enumerate(ids)}, meta["hashes"]

def save_raw(raw, hashes):
    ids = list(raw)
    vecs = np.stack([np.round(raw[i] * 127).astype("i1") for i in ids])
    with open(RAW, "wb") as f:                                      # the vectors first, then the meta that vouches for them
        f.write(b"LTRB" + struct.pack("<II", len(ids), vecs.shape[1]))
        f.write(np.array(ids, "<i4").tobytes())
        f.write(vecs.tobytes())
    json.dump({"model": MODEL, "hashes": {str(i): hashes[str(i)] for i in ids}}, open(RAWMETA, "w"), separators=(",", ":"))

def blend(catalog, raw, weight, near):
    """Each vector pulled `weight` of the way toward the mean of its near artists' records (each near artist counts once, as the
    mean of its records; the artist's own records are left out). An artist with no near list, or none of whose near artists are in the
    catalog, keeps its vector. Re-normalised after."""
    if weight <= 0:
        return dict(raw)
    by_artist = {}
    for r in catalog:
        by_artist.setdefault(r["artist"], []).append(raw[r["id"]])
    centre = {a: np.mean(v, axis=0) for a, v in by_artist.items()}
    out, used = {}, 0
    for r in catalog:
        v = raw[r["id"]]
        cs = [centre[a] for a in near.get(r["artist"], []) if a in centre and a != r["artist"]]
        if cs:
            v = (1 - weight) * v + weight * np.mean(cs, axis=0)
            v = v / np.linalg.norm(v)
            used += 1
        out[r["id"]] = v
    print(f"blended {used} of {len(catalog)} records ({weight:.0%} toward near artists)", flush=True)
    return out

def discogs_blend(catalog, vecs, d, model):
    """After the near-artist blend: nudge each vector toward its Discogs styles (embedded as text, e.g. "Modal, Jazz music") and toward
    the records of artists linked to it on Discogs (same band, side projects, aliases). Tested 2026-12-24: sharper sub-genres
    (Kind of Blue -> Blue Train, Abbey Road -> Kinks/Beach Boys); styles above ~20% were thought to hurt era accuracy; a Dec 25 retest at 25% (links 15%) kept classics intact and fixed off-sound neighbours for newer artists."""
    rec = d["records"]
    texts = {i: ", ".join(rec[str(i)]["s"] + rec[str(i)]["g"]) + " music" for i in vecs if str(i) in rec and rec[str(i)]["s"]}
    cache = dict(np.load(STYLECACHE, allow_pickle=True)["c"].item()) if os.path.exists(STYLECACHE) else {}
    todo = sorted({t for t in texts.values() if t not in cache})
    if todo:
        from fastembed import TextEmbedding
        for t, v in zip(todo, TextEmbedding(model).embed(todo, batch_size=64)):
            cache[t] = (v / np.linalg.norm(v)).astype("f4")
        np.savez(STYLECACHE, c=np.array(cache, dtype=object))
    cent = {}
    by_artist = {}
    for r in catalog:
        a = rec.get(str(r["id"]), {}).get("a")
        if a:
            by_artist.setdefault(a, []).append(vecs[r["id"]])
    cent = {a: np.mean(v, axis=0) for a, v in by_artist.items()}
    out, ns, nl = {}, 0, 0
    for r in catalog:
        i = r["id"]
        v = vecs[i]
        if i in texts and STYLE_W > 0:
            v = (1 - STYLE_W) * v + STYLE_W * cache[texts[i]]
            v = v / np.linalg.norm(v); ns += 1
        a = rec.get(str(i), {}).get("a")
        cs = [cent[b] for b in (x["id"] for x in d["links"].get(a, [])) if b in cent and b != a] if a else []
        if cs and LINK_W > 0:
            v = (1 - LINK_W) * v + LINK_W * np.mean(cs, axis=0)
            v = v / np.linalg.norm(v); nl += 1
        out[i] = v
    print(f"discogs: styles on {ns} records ({STYLE_W:.0%}), artist links on {nl} ({LINK_W:.0%})", flush=True)
    return out

def main():
    import time
    catalog = json.load(open("catalog.json"))
    if "--sample" in sys.argv:
        catalog = catalog[:arg("--sample", cast=int)]
    blurbs = json.load(open("blurbs.json")) if os.path.exists("blurbs.json") else {}
    ctx = json.load(open("context.json")) if os.path.exists("context.json") else {}
    artists = json.load(open("artists.json")) if os.path.exists("artists.json") else {}
    near = json.load(open(arg("--near", "near.json"))) if BLEND > 0 else {}
    raw, rawh = ({}, {}) if "--all" in sys.argv else load_raw()
    texts, hashes, todo = {}, {}, []
    for r in catalog:
        t = describe(r, blurbs, ctx, artists)
        h = hashlib.sha1(t.encode()).hexdigest()[:12]
        texts[r["id"]], hashes[str(r["id"])] = t, h
        if "--blend-only" not in sys.argv and (r["id"] not in raw or rawh.get(str(r["id"])) != h):
            todo.append(r["id"])
    print(f"{len(catalog)} records, {len(todo)} to embed", flush=True)
    if todo:
        from fastembed import TextEmbedding
        m = TextEmbedding(MODEL)
        t0, CH = time.time(), 256
        for k in range(0, len(todo), CH):
            ch = todo[k:k + CH]
            for i, v in zip(ch, m.embed([texts[i] for i in ch], batch_size=64)):
                raw[i] = (v / np.linalg.norm(v)).astype("f4")
            allh = {**rawh, **hashes}
            save_raw(raw, allh)
            rawh = allh
            done = k + len(ch)
            print(f"embedded {done}/{len(todo)} ({done * 100 // len(todo)}%) {time.time() - t0:.0f}s", flush=True)
    elif "--blend-only" not in sys.argv:
        save_raw(raw, {**rawh, **hashes})
    catalog = [r for r in catalog if r["id"] in raw]
    final = blend(catalog, raw, BLEND, near)
    if os.path.exists("discogs.json") and "--no-discogs" not in sys.argv:
        final = discogs_blend(catalog, final, json.load(open("discogs.json")), MODEL)
    ids = [r["id"] for r in catalog]
    vecs = np.stack([np.round(final[i] * 127).astype("i1") for i in ids])
    dim = vecs.shape[1]
    with open(BIN, "wb") as f:
        f.write(b"LTRB" + struct.pack("<II", len(ids), dim))
        f.write(np.array(ids, "<i4").tobytes())
        f.write(vecs.astype("i1").tobytes())
    json.dump({"model": MODEL, "dim": dim, "hashes": hashes, "blend": {"weight": BLEND, "with": "mean of near artists' records (near.json)"}, "discogs": {"styles": STYLE_W, "links": LINK_W} if os.path.exists("discogs.json") and "--no-discogs" not in sys.argv else None}, open(META, "w"), separators=(",", ":"))
    print("wrote", BIN, os.path.getsize(BIN), "bytes")

if __name__ == "__main__":
    main()
