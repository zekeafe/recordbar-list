#!/usr/bin/env python3
"""Builds the littletokyorecordbar.com website into docs/ from catalog.json.

    python3 site.py

Pages: the home page, one page per record at /r/<id>/ (what a shared link opens), privacy, terms, support, 404,
and the file that lets iPhones open /r/* links in the app. Nothing here needs a server: the 30-second preview is
fetched by the visitor's browser from Apple's public lookup.
"""
import html, json, os, shutil, urllib.parse
from pathlib import Path

DOMAIN = "littletokyorecordbar.com"
APP_ID = "9NPSYR95Q7.com.zeke.LittleTokyoRecordBar"     # team id + bundle id
APP_STORE = ""          # the App Store link, once the app is live; the button hides until then
OUT = Path("docs")
SUPPORT = "support@" + DOMAIN
ARTIST_SUFFIX = ""


def esc(s): return html.escape(str(s), quote=True)
def q(s): return urllib.parse.quote(s, safe="")


CSS = """
:root{--paper:#F4EDE0;--card:#FFFCF6;--ink:#1A1310;--dim:#6B5843;--brass:#B08D4A;--amber:#C8792A;--amberText:#A35A14;--lacquer:#1A1310;--bulb:#E9B45C;--hair:rgba(26,19,16,.12)}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 Inter,-apple-system,system-ui,sans-serif;-webkit-text-size-adjust:100%}
h1,h2,.serif{font-family:Fraunces,Georgia,serif}
a{color:var(--amberText)}
.wrap{max-width:560px;margin:0 auto;padding:18px 22px 40px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px}
.brand{display:flex;align-items:center;gap:8px;font:700 15px Fraunces,Georgia,serif;color:var(--ink);text-decoration:none}
.dot{width:22px;height:22px;border-radius:50%;background:radial-gradient(circle,var(--amber) 0 30%,#1A1310 32%)}
.pill{font-size:13px;font-weight:600;color:var(--ink);text-decoration:none;border:1px solid var(--ink);border-radius:999px;padding:6px 12px}
.from{margin:22px 0 0;font-size:14px;color:var(--dim)}
.sleeve{position:relative;margin:18px auto 0;width:min(346px,100%);aspect-ratio:346/300}
.disc{position:absolute;right:0;top:4.6%;width:78.6%;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,var(--amber) 0 17%,#1A1310 17.5% 19%,#241a15 19.5%);box-shadow:0 10px 24px rgba(26,19,16,.25);animation:spin 6s linear infinite}
.cover{position:absolute;left:0;top:0;width:86.7%;aspect-ratio:1;border-radius:4px;object-fit:cover;box-shadow:0 14px 30px rgba(26,19,16,.3);background:#d9cdb8}
@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){.disc{animation:none}}
h1{margin:22px 0 0;font-size:30px;line-height:1.1;font-weight:700}
.artist{margin:6px 0 0;font-size:17px;font-weight:500}
.meta{margin:4px 0 0;font-size:13px;color:var(--dim)}
.play{display:flex;align-items:center;gap:12px;width:100%;margin-top:18px;border:0;border-radius:14px;background:var(--lacquer);color:#F3EBDD;padding:12px 14px;font:inherit;text-align:left;min-height:56px;cursor:pointer}
.play .b{width:34px;height:34px;border-radius:50%;background:var(--brass);display:flex;align-items:center;justify-content:center;flex:none}
.play[hidden]{display:none}
.play small{display:block;font-size:12px;color:#cdbfae}
.note{margin-top:16px;background:var(--card);border:1px solid #e4d6c1;border-radius:12px;padding:14px 16px}
.note b{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#3F6E6A;margin-bottom:6px}
.note p{margin:0;font-size:14px;line-height:1.5}
.label{margin:22px 0 8px;font-size:13px;font-weight:600;color:var(--dim)}
.main{display:flex;justify-content:space-between;align-items:center;min-height:48px;padding:0 16px;border-radius:12px;background:var(--amber);color:var(--lacquer);text-decoration:none;font-weight:600;margin-bottom:10px}
.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.three a{min-height:44px;display:flex;align-items:center;justify-content:center;border-radius:10px;border:1px solid #cdbba3;color:var(--ink);text-decoration:none;font-size:13px;font-weight:500}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chips a{font-size:13px;padding:8px 12px;border-radius:999px;background:#e8dcc8;color:var(--ink);text-decoration:none}
.foot{margin-top:28px;border-top:1px solid var(--hair);padding-top:18px;text-align:center}
.foot p{margin:0 0 10px;font:19px Fraunces,Georgia,serif}
.foot small,.foot small a{font-size:12px;color:var(--dim)}
.store{display:inline-block;background:var(--lacquer);color:#fff;text-decoration:none;border-radius:10px;padding:10px 18px;font-size:14px;font-weight:600;margin-bottom:12px}
.tracks{background:var(--card);border:1px solid #e4d6c1;border-radius:12px;padding:6px 16px 10px}
.tracks h2{margin:12px 0 2px;font:600 11px Inter,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#3F6E6A}
.tracks ol{margin:0;padding-left:26px;color:var(--dim);font-size:14px}
.tracks li{border-bottom:1px solid var(--hair)}
.rw{display:flex;align-items:center;gap:8px;min-height:44px}
.tracks li:last-child{border-bottom:0}
.tracks .t{flex:1;min-width:0;color:var(--ink)}
.tracks time{flex:none;width:38px;text-align:right;font-size:13px;color:var(--dim);font-variant-numeric:tabular-nums}
.pb{flex:none;width:28px;height:28px;border-radius:50%;border:0;background:var(--brass);display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0}
.pb svg{fill:#1A1310}
.pb:disabled{background:#e1d6c3;cursor:default}
.pb:disabled svg{fill:#a89983}
li.on .t{color:var(--amberText);font-weight:700}
li.on::marker{color:var(--amberText)}
.doc h1{margin-top:28px}.doc h2{font-size:20px;margin:26px 0 6px}.doc p,.doc li{font-size:15px}
"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'


def head(title, desc, path, image=None):
    img = f'<meta property="og:image" content="{esc(image)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{esc(image)}">' if image else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta property="og:site_name" content="Little Tokyo Record Bar"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="https://{DOMAIN}{path}">{img}
<link rel="canonical" href="https://{DOMAIN}{path}">{FONTS}<link rel="stylesheet" href="/site.css"></head><body>'''


def top():
    return f'<div class="top"><a class="brand" href="/"><span class="dot"></span>Little Tokyo Record Bar</a>{"<a class=pill href=" + APP_STORE + ">Get the app</a>" if APP_STORE else ""}</div>'


def footer():
    store = f'<a class="store" href="{esc(APP_STORE)}">Download on the App Store</a><br>' if APP_STORE else ""
    return f'<div class="foot"><p>A fresh crate of records, every day.</p>{store}<small><a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/support/">Support</a></small></div>'


def art(r, size):
    a = r.get("artwork")
    return a.replace("{w}", str(size)).replace("{h}", str(size)) if a else None


def sides(tracks):
    """Side A and side B, split at the halfway point of the running time (same rule as the app)."""
    total = sum(t.get("seconds", 0) for t in tracks)
    a, b, elapsed = [], [], 0
    for k, t in enumerate(tracks):
        (a if elapsed < total / 2 - 1 else b).append(k)
        elapsed += t.get("seconds", 0)
    if not b and len(a) > 1:
        b.append(a.pop())
    return a, b


def tracklist(r):
    """The setlist: Side A and Side B, each song with a small play button for its 30-second preview."""
    tracks = r.get("tracks") or []
    if not tracks:
        return ""
    def mmss(sec): return f"{sec // 60}:{sec % 60:02d}"
    out = '<p class="label">Setlist</p><div class="tracks">'
    a, b = sides(tracks)
    for name, idx in (("Side A", a), ("Side B", b)):
        if not idx: continue
        out += f'<h2>{name}</h2><ol start="{idx[0] + 1}">'
        for k in idx:
            t = tracks[k]
            out += (f'<li><div class="rw"><span class="t">{esc(t["title"])}</span>'
                    f'<button type="button" class="pb" data-k="{k}" disabled aria-label="Play a 30 second preview of {esc(t["title"])}">'
                    f'<svg width="10" height="10" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 1l11 6-11 6z"/></svg></button>'
                    f'<time>{mmss(t.get("seconds", 0))}</time></div></li>')
        out += '</ol>'
    return out + '</div>'


def record_page(r):
    title, artist = r["title"], r["artist"]
    term = f'{artist} {title}'
    aid, sid = r.get("appleID"), r.get("spotifyID")
    apple = f"https://music.apple.com/us/album/{aid}" if aid else "https://music.apple.com/us/search?term=" + q(term)
    spot = f"https://open.spotify.com/album/{sid}" if sid else "https://open.spotify.com/search/" + q(term)
    yt = (r.get("youtubeID") or (r.get("youtubeSongs") or [None])[0])
    yurl = f"https://www.youtube.com/watch?v={yt}" if yt else "https://www.youtube.com/results?search_query=" + q(term + " full album")
    n = len(r.get("tracks") or [])
    meta = " · ".join(x for x in [str(r.get("year") or ""), r.get("genre") or "", f"{n} songs" if n else ""] if x)
    desc = f"{title} by {artist}. " + (r.get("note") or "Found at Little Tokyo Record Bar.")
    cover = art(r, 600)
    path = f"/r/{r['id']}/"
    first = (r.get("tracks") or [{}])[0].get("title", "")
    p = head(f"{title} · {artist} · Little Tokyo Record Bar", desc, path, cover)
    p += '<div class="wrap">' + top()
    p += '<p class="from">Someone pulled this one for you</p>'
    p += '<div class="sleeve"><div class="disc"></div>' + (f'<img class="cover" src="{esc(art(r, 600))}" alt="Cover of {esc(title)}" width="300" height="300">' if cover else '<div class="cover"></div>') + '</div>'
    p += f'<h1>{esc(title)}</h1><p class="artist">{esc(artist)}</p><p class="meta">{esc(meta)}</p>'
    if aid:
        p += f'<button class="play" id="play" hidden type="button" data-id="{esc(aid)}"><span class="b"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path id="ic" d="M2 1l11 6-11 6z" fill="#1A1310"/></svg></span><span><b id="pt">Play a preview</b><small id="ps">30 seconds</small></span></button><audio id="au" preload="none"></audio>'
    if r.get("note"):
        p += f'<div class="note"><b>From behind the counter</b><p>{esc(r["note"])}</p></div>'
    p += tracklist(r)
    p += '<p class="label">Listen to the whole album</p>'
    p += f'<div class="three"><a href="{esc(apple)}">Apple Music</a><a href="{esc(spot)}">Spotify</a><a href="{esc(yurl)}">YouTube</a></div>'
    p += '<p class="label">Own the record</p><div class="chips">'
    p += f'<a href="https://bandcamp.com/search?item_type=a&amp;q={q(term)}">Bandcamp</a><a href="https://www.discogs.com/search/?type=all&amp;format_exact=Vinyl&amp;q={q(term)}">Discogs</a></div>'
    p += footer() + '</div>'
    p += r"""<script>
(function(){
var b=document.getElementById('play');if(!b)return;var a=document.getElementById('au');
var ic=document.getElementById('ic'),pt=document.getElementById('pt'),ps=document.getElementById('ps');
var PLAY='M2 1l11 6-11 6z',PAUSE='M2 1h3.5v12H2zM8.500 1H12v12H8.500z';
var rows=[].slice.call(document.querySelectorAll('.pb')),prev={},cur=-1,names={};
var PP='M2 1l11 6-11 6z';
rows.forEach(function(r){names[r.dataset.k]=r.closest('li').querySelector('.t').textContent});
function norm(x){return x.toLowerCase().replace(/\(.*?\)|\[.*?\]/g,'').replace(/[^a-z0-9]+/g,' ').trim()}
function show(){var on=!a.paused&&!a.ended;ic.setAttribute('d',on?PAUSE:PLAY);pt.textContent=on?'Pause':'Play a preview';
var k=cur>=0?cur:first();ps.textContent=(k>=0&&names[k]?'"'+names[k]+'" \u00b7 ':'')+(on?'playing':'30 seconds');
b.setAttribute('aria-label',on?'Pause the preview':'Play a 30 second preview');
rows.forEach(function(r){var m=+r.dataset.k===cur,p=r.querySelector('path');r.closest('li').classList.toggle('on',m);p.setAttribute('d',m&&on?PAUSE:PLAY);r.setAttribute('aria-pressed',m&&on)})}
function first(){for(var i=0;i<rows.length;i++){if(prev[rows[i].dataset.k])return+rows[i].dataset.k}return -1}
function tap(k){if(!prev[k])return;if(cur===k){if(a.paused){a.play()}else{a.pause()}return}cur=k;a.src=prev[k];a.play();show()}
['play','pause','ended'].forEach(function(e){a.addEventListener(e,show)});
fetch('https://itunes.apple.com/lookup?entity=song&limit=200&id='+b.dataset.id).then(function(r){return r.json()}).then(function(d){
var ts=(d.results||[]).filter(function(x){return x.wrapperType==='track'&&x.previewUrl});
ts.sort(function(x,y){return (x.discNumber||1)-(y.discNumber||1)||(x.trackNumber||0)-(y.trackNumber||0)});
var by={};ts.forEach(function(x){by[norm(x.trackName)]=x.previewUrl});
rows.forEach(function(r,i){var k=r.dataset.k,u=by[norm(names[k])];
if(!u&&ts.length===rows.length&&ts[+k]&&norm(ts[+k].trackName)===norm(names[k]))u=ts[+k].previewUrl;
if(u){prev[k]=u;r.disabled=false;r.onclick=function(){tap(+k)}}});
if(first()<0){if(ts.length){var f=ts[0];prev[-1]=f.previewUrl;names[-1]=f.trackName;b.hidden=false;cur=-1;b.onclick=function(){if(!a.src){a.src=prev[-1]}if(a.paused){a.play()}else{a.pause()}};show()}return}
b.hidden=false;b.onclick=function(){if(cur<0){tap(first())}else{tap(cur)}};show()}).catch(function(){})})();
</script>"""
    return p + '</body></html>'


def home():
    p = head("Little Tokyo Record Bar", "A music app that feels like a Tokyo record bar. A fresh crate of records every day.", "/")
    p += '<div class="wrap">' + top()
    p += '<h1 style="font-size:44px;line-height:1.05;margin-top:48px">Dig a fresh crate every day.</h1>'
    p += '<p style="font-size:18px;color:var(--dim)">A music app that feels like a Tokyo record bar. Flick through twelve records a day across dozens of genres, drop the needle, and play full albums with Apple Music.</p>'
    p += '<div class="sleeve" style="margin-top:36px;aspect-ratio:1;width:min(300px,100%)"><div class="disc" style="right:auto;left:0;width:100%;top:0"></div></div>'
    p += footer() + '</div></body></html>'
    return p


def doc(title, body, path):
    return head(f"{title} · Little Tokyo Record Bar", title, path) + f'<div class="wrap doc">{top()}<h1>{esc(title)}</h1>{body}{footer()}</div></body></html>'


PRIVACY = f"""
<p><i>Draft for review. Last updated December 2026.</i></p>
<p>Little Tokyo Record Bar ("the app") is a music discovery app for iPhone. This page says what it keeps and why.</p>
<h2>What stays on your phone</h2>
<p>Your shelf, the records you set aside, your taste signals (what you save, play, flip and share, used to choose the records the owner holds for you) and your setup choices stay on your device. Your shelf may back up to your own iCloud.</p>
<h2>Music</h2>
<p>When you play full albums, the app uses your Apple Music subscription through Apple's MusicKit; Apple's privacy policy covers that. Previews and album art come from Apple. YouTube videos play inside the app using YouTube's player, which is covered by Google's policies. When you open a record in Spotify, Bandcamp, Discogs or YouTube you leave this app.</p>
<h2>Accounts</h2>
<p>If you sign in, it is with a passkey. We store only what's needed to recognise your account.</p>
<h2>This website</h2>
<p>The record pages load fonts from Google Fonts and a 30-second preview from Apple. We don't run ads or sell your data, and we don't use advertising trackers.</p>
<h2>Contact</h2>
<p>Questions or requests to delete your data: <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p>"""

TERMS = f"""
<p><i>Draft for review. Last updated December 2026.</i></p>
<p>By using Little Tokyo Record Bar you agree to these terms.</p>
<h2>The service</h2>
<p>The app helps you discover music. Playing full albums needs your own Apple Music subscription. Music, artwork and trademarks belong to their owners; we link to them and don't host the music.</p>
<h2>Use</h2>
<p>Use the app lawfully and don't try to disrupt it or copy its catalogue in bulk.</p>
<h2>No warranty</h2>
<p>The app is provided as is. Links to other services can change or stop working, and we aren't responsible for those services.</p>
<h2>Changes</h2>
<p>We may update these terms; continuing to use the app means you accept the update.</p>
<h2>Contact</h2>
<p><a href="mailto:{SUPPORT}">{SUPPORT}</a></p>"""

SUPPORT_BODY = f"""
<p>Something not working, or a record that should be in the shop? Write to <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p>
<h2>Full albums won't play</h2><p>You need an active Apple Music subscription and permission for the app to use Apple Music (Settings, Privacy &amp; Security, Media &amp; Apple Music). Without one the app plays 30-second previews.</p>
<h2>Deleting your data</h2><p>Email us from the address you signed in with and we'll remove your account.</p>"""


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / ".well-known").mkdir(parents=True)
    (OUT / ".nojekyll").write_text("")
    (OUT / "site.css").write_text(CSS)
    (OUT / "CNAME").write_text(DOMAIN + "\n")
    aasa = {"applinks": {"details": [{"appIDs": [APP_ID], "components": [{"/": "/r/*"}]}]}}
    (OUT / ".well-known" / "apple-app-site-association").write_text(json.dumps(aasa))
    (OUT / "apple-app-site-association").write_text(json.dumps(aasa))
    (OUT / "index.html").write_text(home())
    for name, body, path in (("Privacy policy", PRIVACY, "privacy"), ("Terms", TERMS, "terms"), ("Support", SUPPORT_BODY, "support")):
        (OUT / path).mkdir(); (OUT / path / "index.html").write_text(doc(name, body, f"/{path}/"))
    (OUT / "404.html").write_text(doc("Record not found", '<p>That page isn\'t on the shelf. <a href="/">Back to the shop</a>.</p>', "/404.html"))
    n = 0
    for r in json.load(open("catalog.json")):
        if r.get("held") or not r.get("tracks"): continue
        d = OUT / "r" / str(r["id"]); d.mkdir(parents=True)
        (d / "index.html").write_text(record_page(r)); n += 1
    print(f"site: {n} record pages")


if __name__ == "__main__":
    main()
