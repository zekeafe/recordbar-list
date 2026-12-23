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
body{overflow-x:clip;margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 Inter,-apple-system,system-ui,sans-serif;-webkit-text-size-adjust:100%}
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
.tracks li{padding:7px 0;border-bottom:1px solid var(--hair)}
.tracks li:last-child{border-bottom:0}
.tracks li span{display:inline-block;width:calc(100% - 46px);vertical-align:top;color:var(--ink)}
.tracks time{float:right;font-size:13px;color:var(--dim)}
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
            out += f'<li><span>{esc(t["title"])}</span><time>{mmss(t.get("seconds", 0))}</time></li>'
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
    if aid:
        p += """<script>
(function(){var b=document.getElementById('play');if(!b)return;var a=document.getElementById('au');
var ic=document.getElementById('ic'),pt=document.getElementById('pt'),ps=document.getElementById('ps'),name='';
var PLAY='M2 1l11 6-11 6z',PAUSE='M2 1h3.5v12H2zM8.500 1H12v12H8.500z';
function show(){var on=!a.paused&&!a.ended;ic.setAttribute('d',on?PAUSE:PLAY);pt.textContent=on?'Pause':'Play a preview';
ps.textContent=(name?'"'+name+'" \u00b7 ':'')+(on?'playing':'30 seconds');b.setAttribute('aria-label',on?'Pause the preview':'Play a 30 second preview')}
['play','pause','ended'].forEach(function(e){a.addEventListener(e,show)});
fetch('https://itunes.apple.com/lookup?entity=song&limit=3&id='+b.dataset.id).then(function(r){return r.json()}).then(function(d){
var s=(d.results||[]).filter(function(x){return x.wrapperType==='track'&&x.previewUrl})[0];if(!s)return;
a.src=s.previewUrl;name=s.trackName;b.hidden=false;show();
b.onclick=function(){if(a.paused){a.play()}else{a.pause()}}}).catch(function(){})})();
</script>"""
    return p + '</body></html>'


def home():
    p = head("Little Tokyo Record Bar", "A music app that feels like a Tokyo record bar. A fresh crate of records every day.", "/")
    p += '<div class="wrap">' + top()
    p += '<h1 style="font-size:44px;line-height:1.05;margin-top:48px">Dig a fresh crate every day.</h1>'
    p += '<p style="font-size:18px;color:var(--dim)">A music app that feels like a Tokyo record bar. Flick through twelve records a day across dozens of genres, drop the needle, and play full albums with Apple Music.</p>'
    p += '</div>' + crates_section() + (map_section() if SHOW_MAP else '') + '<div class="wrap" style="padding-top:0">' + footer() + '</div></body></html>'
    return p


MAP_CSS = """
.hero{max-width:560px;margin:0 auto;padding:18px 22px 0}
.mapsec{background:#1A1310;color:#F3E6CF;margin-top:44px;padding:40px 0 0}
.mapsec .in{max-width:1100px;margin:0 auto;padding:0 22px}
.mapsec h2{margin:0 0 8px;font-size:34px;line-height:1.1;color:#F3E6CF}
.mapsec p{margin:0 0 18px;color:#cdbfae;max-width:620px}
.mapbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.mapbar input{flex:1 1 220px;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid #5a4030;background:#2a1d16;color:#F3E6CF;font:inherit}
.mapbar button{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid #B08D4A;background:transparent;color:#E9B45C;font:inherit;cursor:pointer}
.mapbox{position:relative;height:min(72vh,680px);min-height:420px;border-radius:16px;overflow:hidden;background:#120c09;border:1px solid #3a2a20}
#mapc{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:grab}
.maptip{position:absolute;pointer-events:none;background:#000d;border:1px solid #5a4030;padding:6px 9px;border-radius:8px;font-size:13px;display:none;max-width:260px;z-index:2}
.mapcard{position:absolute;z-index:3;display:none;background:rgba(26,19,16,.96);border:1px solid #5a4030;border-radius:14px;overflow:auto;right:12px;top:12px;bottom:12px;width:306px}
.mapcard .mp-h{display:flex;gap:12px;align-items:flex-start;padding:12px;position:relative}
.mapcard img{width:72px;height:72px;border-radius:4px;background:#2a1d16;object-fit:cover;flex:none}
.mapcard .mp-t{min-width:0;padding-right:26px}.mapcard b{display:block;font-size:14px;line-height:1.25}.mapcard small{color:#cdbfae;font-size:12px;display:block}
.mapcard .mp-t a{display:inline-block;margin-top:6px;color:#E9B45C;font-weight:600;font-size:14px}
.mapcard .x{position:absolute;right:0;top:0;background:none;border:0;color:#cdbfae;font-size:22px;cursor:pointer;min-width:44px;min-height:44px}
.mapcard .mp-back{background:none;border:0;color:#E9B45C;font:inherit;font-size:13px;padding:0 12px 6px;cursor:pointer;min-height:36px}
.mapcard .mp-l{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#a99679;padding:6px 12px;border-top:1px solid #3a2a20}
.mapcard .mp-r{display:block;width:100%;text-align:left;background:none;border:0;border-top:1px solid #2e211a;color:#F3E6CF;font:inherit;padding:8px 12px;cursor:pointer;min-height:48px}
.mapcard .mp-r:hover{background:#2a1d16}
.mapcard .mp-d{float:left;width:11px;height:11px;border-radius:50%;margin:4px 10px 0 0;border:1px solid rgba(243,230,207,.35)}
.mapcard .mp-bar{display:block;height:3px;background:#3a2a20;border-radius:2px;margin-top:6px}.mapcard .mp-bar i{display:block;height:100%;background:#E9B45C;border-radius:2px}
.mapcard .mp-k{display:block;text-transform:none;letter-spacing:0;font-size:11px;color:#8c7a62;margin-top:2px}
.maplevel{position:absolute;left:12px;top:12px;z-index:2;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#E9B45C;background:rgba(26,19,16,.85);border:1px solid #5a4030;border-radius:999px;padding:5px 10px;pointer-events:none}
@media(max-width:700px){.mapcard{left:0;right:0;bottom:0;top:auto;width:auto;height:46%;border-radius:14px 14px 0 0}.mapbox{height:min(86vh,760px)}}
.mapchips{display:flex;flex-wrap:wrap;gap:6px;padding:14px 0 6px}
.mapchips span{font-size:12px;padding:6px 10px;border-radius:999px;border:1px solid;cursor:pointer;user-select:none;min-height:32px;display:inline-flex;align-items:center}
.mapchips span.off{opacity:.3}
#mapres button{display:block;width:100%;text-align:left;min-height:44px;padding:8px 12px;border:0;border-bottom:1px solid #3a2a20;background:#2a1d16;color:#F3E6CF;font:inherit;cursor:pointer}
.crates{max-width:1100px;margin:44px auto 0;padding:0 22px}
@media(max-width:700px){.cdots{width:100%}.cdots button{flex:1 1 0;width:auto!important;min-width:0}}
.chead{display:flex;justify-content:center;text-align:center;max-width:var(--side,440px);margin:0 auto -6px;min-height:0;position:relative;z-index:6}.chead>div:first-child{text-align:center}.ceye{font:700 11px/1 Inter,system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:var(--amberText);margin-bottom:6px}
.crates .cname{margin:0;font-size:28px;line-height:1.15;white-space:nowrap;overflow:hidden}.cfresh{white-space:nowrap;font-size:14px;color:var(--dim);margin-top:6px}
.cdots{display:flex;gap:2px}.cdots button{width:32px;height:44px;background:none;border:0;padding:0;cursor:pointer;position:relative}
.cdots button:after{content:"";position:absolute;left:50%;top:50%;width:8px;height:8px;margin:-4px 0 0 -4px;border-radius:50%;background:#cdbba3}
.cdots button.on:after{background:var(--teal,#3F6E6A);width:12px;margin-left:-6px;border-radius:4px}
.cstage{position:relative;width:100vw;max-width:100vw;margin-left:calc(50% - 50vw);overflow:hidden;touch-action:none;will-change:contents;user-select:none;-webkit-user-select:none;outline:none;margin-top:6px;cursor:grab}
.cstage.drag{cursor:grabbing}
.crate{position:absolute;left:50%;top:0;width:var(--side);margin-left:calc(var(--side) / -2);height:100%;perspective:1500px;will-change:transform,opacity}
.cshelf{display:flex;gap:10px;justify-content:center;padding:14px 12px 0;border-bottom:8px solid #C99A5B;box-shadow:0 5px 8px -4px rgba(26,19,16,.3);margin-top:14px;background:linear-gradient(#0000 55%,rgba(255,255,255,.35))}
.cshelf a{flex:0 1 96px;display:block;line-height:0}.cshelf img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:2px 2px 0 0;box-shadow:0 -1px 6px rgba(26,19,16,.18);background:#cdbfa8;transition:transform .2s}.cshelf a:hover img{transform:translateY(-4px)}
.cs{position:absolute;left:0;top:var(--head,150px);width:var(--side);height:var(--side);transform-origin:50% 100%;cursor:pointer;outline:none;will-change:transform,opacity;backface-visibility:hidden}
.cs .cov{position:absolute;inset:0;z-index:1;background:#cdbfa8;border-radius:3px;box-shadow:0 14px 26px rgba(26,19,16,.28);overflow:hidden}
.cs .dim{position:absolute;inset:0;z-index:2;background:#000;opacity:0;border-radius:3px;pointer-events:none}
.cs .cov img{width:100%;height:100%;object-fit:cover;display:block;-webkit-user-drag:none}
.cs .vin{position:absolute;left:3%;top:3%;width:94%;height:94%;border-radius:50%;background:repeating-radial-gradient(circle,#0c0807 0 3px,#1f1612 3px 5px);transition:transform .4s cubic-bezier(.3,.9,.3,1)}
.cs .vin span{position:absolute;left:35%;top:35%;width:30%;height:30%;border-radius:50%;background:var(--amber)}
.cs.out .vin{transform:translateX(34%)}
.cs.out .cov{box-shadow:0 22px 34px rgba(26,19,16,.34)}
.ctab{position:absolute;top:-21px;left:18%;z-index:0;background:var(--brass);color:var(--lacquer);font:600 10px Inter,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;padding:5px 10px 4px;border-radius:6px 6px 0 0}
.cs:nth-child(3n+1) .ctab{left:48%}.cs:nth-child(3n+2) .ctab{left:8%}
.cinfo{display:grid;grid-template-columns:1fr auto;gap:2px 12px;max-width:440px;margin:14px auto 0}
.cinfo>b{font:700 24px/1.2 Fraunces,Georgia,serif;grid-column:1/3;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.cinfo>span{color:var(--dim);font-size:15px;margin-top:2px;grid-column:1/3;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.cinfo em{font-style:normal;color:var(--dim);font-size:13px;align-self:end}
.cseg{grid-column:1/3;display:flex;gap:4px;margin:8px 0 14px}.cseg i{flex:1;height:3px;border-radius:2px;background:#d8cbb4}.cseg i.on{background:var(--teal,#3F6E6A)}
.cinfo .cnow{grid-column:1/3;color:var(--dim);font-size:13px;line-height:1.3;min-height:17px;margin-top:10px}
/*clink below*/
.ccta{grid-column:1/3;display:none;margin-top:10px;background:var(--lacquer);color:#F3E6CF;border-radius:14px;padding:16px 18px}
.cinfo.open .ccta{display:block}
.ccta b{font:700 18px Fraunces,Georgia,serif;display:block;color:var(--bulb)}.ccta p{margin:6px 0 12px;font-size:14px;line-height:1.45;color:#d8c7ab}
.cstore{display:inline-block;background:var(--bulb);color:var(--lacquer);font-weight:700;text-decoration:none;border-radius:999px;padding:11px 18px;min-height:44px;line-height:22px;font-size:14px}
.csoon{display:inline-block;border:1px solid var(--brass);color:var(--bulb);border-radius:999px;padding:10px 16px;font-size:13px}
.crow{grid-column:1/3;display:flex;gap:10px;margin-top:16px}
.cbtn,.clink{flex:1 1 0;display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:48px;padding:0 16px;border-radius:999px;font:600 15px/1 Inter,system-ui,sans-serif;text-decoration:none;cursor:pointer;white-space:nowrap;transition:background .15s,color .15s}
.cbtn{border:2px solid var(--lacquer);background:var(--lacquer);color:#F3EBDD}.cbtn:hover{background:#3a2c24}
.clink{border:2px solid var(--lacquer);background:transparent;color:var(--lacquer)}.clink:hover{background:rgba(26,19,16,.07)}
.chint{text-align:center;color:var(--dim);font-size:13px;line-height:1.5;max-width:440px;margin:22px auto 0}
.mapnote{font-size:12px;color:#a99679;padding:6px 0 28px}
.mapsec + .wrap{padding-top:0}
"""



# The record map is built but hidden from the home page for now. Set True to bring it back (it also builds neighbours.json, ~8 min).
SHOW_MAP = False


def build_crates():
    """docs/crates.json: the app's crates for yesterday, today and the next two days, as {date: [{name, ids}]}. They come from match.py,
    which repeats the picks in the app's DailyCrate.swift, so the home page shows what the app does that day. Featured and the 13 crates every phone starts with. The page picks the day on the visitor's own clock."""
    import datetime, match
    cat = [r for r in json.load(open("catalog.json")) if not r.get("held")]
    today = datetime.date.today()
    shop = match.crates(cat, today + datetime.timedelta(2))
    days = {}
    for day, lists in shop.items():
        if day < today - datetime.timedelta(1): continue
        genre_lists = lists[len(lists) - len(match.GENRES):]
        head = lists[:len(lists) - len(match.GENRES)]
        # Holiday/Winter and New Releases crates exist in the app but are left off the website for now
        names = ["Featured"]
        head = head[:1]
        crates = [{"name": n, "ids": ids} for n, ids in zip(names, head)]
        crates += [{"name": g, "ids": ids} for g, ids in zip(match.GENRES[:13], genre_lists[:13]) if ids]
        # a last crate that points to the rest of the genres: one record from each genre the home page leaves out
        extra = [ids[0] for ids in genre_lists[13:] if ids]
        if extra: crates.append({"name": f"{len(extra)} more genres in the app", "ids": extra, "end": 1})
        days[day.isoformat()] = crates
    (OUT / "crates.json").write_text(json.dumps(days, separators=(",", ":")))


def build_map():
    """Writes docs/map.json: every record that has a dot on the app's record map (Resources/recordmap.json, copied here as
    recordmap.json), as [id, artist, title, genre#, x, y, has page, apple id, year]. Records newer than the snapshot are put
    next to another record by the same artist or album that has a dot; ones with neither are left off."""
    m = json.load(open("recordmap.json"))
    pos = {i: (x, y) for i, x, y in zip(m["ids"], m["x"], m["y"])}
    cat = [r for r in json.load(open("catalog.json")) if not r.get("held")]
    byartist = {}
    for r in cat:
        if r["id"] in pos: byartist.setdefault(r["artist"], []).append(pos[r["id"]])
    genres = sorted({r["genre"] for r in cat})
    gi = {g: n for n, g in enumerate(genres)}
    out = []
    for r in cat:
        p = pos.get(r["id"])
        if p is None:
            near = byartist.get(r["artist"])
            if not near: continue
            jx = ((r["id"] * 2654435761) & 0xFFFF) / 65536 * 12 - 6; jy = ((r["id"] * 40503) & 0xFFFF) / 65536 * 12 - 6
            p = (sum(a for a, _ in near) / len(near) + jx, sum(b for _, b in near) / len(near) + jy)
        out.append([r["id"], r["artist"], r["title"], gi[r["genre"]], round(p[0] / 1000, 4), round(p[1] / 1000, 4),
                    1 if r.get("tracks") else 0, r.get("appleID") or "", r.get("year") or ""])
    import similar
    for row_, z_ in zip(out, similar.depth([r_[0] for r_ in out], [(r_[4], r_[5]) for r_ in out])): row_.append(z_)
    build_crates()
    (OUT / "map.json").write_text(json.dumps({"genres": genres, "r": out}, ensure_ascii=False, separators=(",", ":")))
    print(f"site: map with {len(out)} dots")
    pre, suf = "https://is1-ssl.mzstatic.com/image/thumb/", "/{w}x{h}bb.jpg"
    art = {r["id"]: r["artwork"] for r in cat if r.get("artwork")}
    cov = [(art[r[0]][len(pre):-len(suf)] if art.get(r[0], "").startswith(pre) and art[r[0]].endswith(suf) else "") for r in out]
    (OUT / "art.json").write_text(json.dumps(cov, separators=(",", ":")))
    if SHOW_MAP: build_neighbours(out)
    shutil.copy("map.js", OUT / "map.js"); shutil.copy("crates.js", OUT / "crates.js")


def build_neighbours(out, keep=20):
    """docs/neighbours.json: for each dot (same order as map.json) its closest records, best first, as a flat [dot index, strength 15-100, ...]
    list, ranked the way the app's "Also worth pulling" row is (similar.py). Needs numpy, embeddings.bin and near.json; without
    them the map falls back to the closest dots on the map."""
    try:
        import similar
    except Exception as e:
        print("site: no neighbours (" + str(e) + ")"); return
    dot = {r[0]: k for k, r in enumerate(out)}
    ids = [r[0] for r in out]
    import multiprocessing as mp
    with mp.get_context("fork").Pool() as pool:
        found = pool.map(similar.neighbours_for, ids, chunksize=50)
    res = []
    for lst in found:
        lst = [(i, s) for i, s in lst if i in dot]
        flat = []
        if lst:
            hi, lo = lst[0][1], lst[-1][1]
            for i, s in lst:      # how close, 15 (the last on the list) to 100 (the best), for fading and line weight
                flat += [dot[i], int(round(15 + 85 * (s - lo) / (hi - lo))) if hi > lo else 100]
        res.append(flat)
    (OUT / "neighbours.json").write_text(json.dumps(res, separators=(",", ":")))
    print(f"site: neighbours for {sum(1 for r in res if r)} dots")


def crates_section():
    return (f'<section class="crates" id="crates" data-store="{esc(APP_STORE)}"><div class="chead"><div><div class="ceye">Today\'s crate</div><h2 class="serif cname">Today\'s crates</h2><div class="cfresh"></div></div></div>'
            '<div class="cstage" tabindex="0" aria-label="Today\'s crates. Up and down flips through the records, left and right changes crate."></div>'
            '<div class="cinfo"></div><p class="chint">Swipe or scroll up and down to flip through a crate, left and right for the next one. Tap a record to pull it out.</p>'
            '<script src="/crates.js" defer></script></section>')


def map_section():
    return ('<section class="mapsec"><div class="in"><h2 class="serif">The record map</h2>'
            '<p>A map of the records in the bar, laid out by how alike they sound and feel. Records that sit close together go well together. Tap a dot to see its closest records and the connections between them. Zoom in: genres, then artists, then records, then album art.</p>'
            '<div class="mapbar"><input id="mapq" type="search" placeholder="Search an artist or album" aria-label="Search the map" autocomplete="off"><button id="mapreset" type="button">Reset view</button></div>'
            '<div id="mapres" style="display:none;margin-bottom:10px"></div>'
            '<div class="mapbox"><canvas id="mapc" aria-label="Map of every record in the shop"></canvas><div class="maptip" id="maptip"></div><div class="maplevel" id="maplevel">Genres</div><div class="mapcard" id="mapcard"></div></div>'
            '<div class="mapchips" id="mapchips"></div>'
            '<div class="mapnote"><span id="mapcount"></span> in the bar · Drag to move, scroll or pinch to zoom. Tap a genre to hide it, shift-tap to show only that one.</div>'
            '</div><script src="/map.js" defer></script></section>')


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
    (OUT / "site.css").write_text(CSS + MAP_CSS)
    (OUT / "CNAME").write_text(DOMAIN + "\n")
    aasa = {"applinks": {"details": [{"appIDs": [APP_ID], "components": [{"/": "/r/*"}]}]}}
    (OUT / ".well-known" / "apple-app-site-association").write_text(json.dumps(aasa))
    (OUT / "apple-app-site-association").write_text(json.dumps(aasa))
    (OUT / "index.html").write_text(home())
    for name, body, path in (("Privacy policy", PRIVACY, "privacy"), ("Terms", TERMS, "terms"), ("Support", SUPPORT_BODY, "support")):
        (OUT / path).mkdir(); (OUT / path / "index.html").write_text(doc(name, body, f"/{path}/"))
    (OUT / "404.html").write_text(doc("Record not found", '<p>That page isn\'t on the shelf. <a href="/">Back to the shop</a>.</p>', "/404.html"))
    build_map()
    n = 0
    for r in json.load(open("catalog.json")):
        if r.get("held") or not r.get("tracks"): continue
        d = OUT / "r" / str(r["id"]); d.mkdir(parents=True)
        (d / "index.html").write_text(record_page(r)); n += 1
    print(f"site: {n} record pages")


if __name__ == "__main__":
    main()
