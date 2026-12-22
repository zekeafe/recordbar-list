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
    p += '<div class="sleeve" style="margin-top:36px;aspect-ratio:1;width:min(300px,100%)"><div class="disc" style="right:auto;left:0;width:100%;top:0"></div></div>'
    p += '</div>' + map_section() + '<div class="wrap" style="padding-top:0">' + footer() + '</div></body></html>'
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
.mapcard{position:absolute;left:12px;bottom:12px;right:12px;max-width:380px;background:rgba(26,19,16,.95);border:1px solid #5a4030;border-radius:14px;padding:12px;display:none;gap:12px;align-items:center;z-index:3}
.mapcard img{width:72px;height:72px;border-radius:4px;background:#2a1d16;object-fit:cover;flex:none}
.mapcard b{display:block;font-size:15px}.mapcard small{color:#cdbfae;font-size:12px}
.mapcard a{display:inline-block;margin-top:6px;color:#E9B45C;font-weight:600;font-size:14px}
.mapcard .x{position:absolute;right:6px;top:2px;background:none;border:0;color:#cdbfae;font-size:20px;cursor:pointer;min-width:44px;min-height:44px}
.mapchips{display:flex;flex-wrap:wrap;gap:6px;padding:14px 0 6px}
.mapchips span{font-size:12px;padding:6px 10px;border-radius:999px;border:1px solid;cursor:pointer;user-select:none;min-height:32px;display:inline-flex;align-items:center}
.mapchips span.off{opacity:.3}
#mapres button{display:block;width:100%;text-align:left;min-height:44px;padding:8px 12px;border:0;border-bottom:1px solid #3a2a20;background:#2a1d16;color:#F3E6CF;font:inherit;cursor:pointer}
.mapnote{font-size:12px;color:#a99679;padding:6px 0 28px}
.mapsec + .wrap{padding-top:0}
"""

MAP_JS = """
(function(){
var cv=document.getElementById('mapc'),ctx=cv.getContext('2d'),tip=document.getElementById('maptip'),card=document.getElementById('mapcard');
var R=[],G=[],on=[],view={s:1,x:0,y:0},sel=-1,hov=-1,dpr=Math.min(2,window.devicePixelRatio||1),W=0,H=0,near=[],gpos=[];
var pal=['#4e9be0','#e0763a','#59c06a','#e04f5f','#a07ad8','#c8a24a','#3cc5c5','#e07ab8','#9bd24a','#d8d84a','#7a8fe0','#d89a6a','#6ad8a8','#c06a6a','#8ab0c8','#b08ad8','#e8c85a','#5ab08a','#d86a9a','#88a0a0','#c88840','#6a9ad8','#a8c860','#d85a40','#8a70b0','#58b8d0','#d0a0c0','#a0b858','#e09050','#70c0a0','#c0c0c0'];
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function sx(x){return view.x+x*view.s}function sy(y){return view.y+y*view.s}
function fit(){var m=24;view.s=Math.min(W,H)-m*2;view.x=(W-view.s)/2;view.y=(H-view.s)/2}
function size(){var b=cv.getBoundingClientRect();W=b.width;H=b.height;cv.width=W*dpr;cv.height=H*dpr;fit();draw()}
function lab(t,x,y,c){ctx.lineWidth=4;ctx.strokeStyle='#120c09';ctx.strokeText(t,x,y);ctx.fillStyle=c;ctx.fillText(t,x,y)}
function draw(){ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
 var r=Math.max(1.5,Math.min(7,view.s/330)),isn={};for(var k=0;k<near.length;k++)isn[near[k]]=1;
 var dim=sel>=0;
 for(var g=0;g<G.length;g++){if(!on[g])continue;ctx.fillStyle=pal[g%pal.length];ctx.globalAlpha=dim?.22:.85;ctx.beginPath();
  for(var i=0;i<R.length;i++){var p=R[i];if(p[3]!==g||isn[i]||i===sel)continue;var x=sx(p[4]),y=sy(p[5]);if(x<-8||y<-8||x>W+8||y>H+8)continue;ctx.moveTo(x+r,y);ctx.arc(x,y,r,0,6.2832)}ctx.fill()}
 ctx.globalAlpha=1;
 if(sel>=0){var s=R[sel];ctx.strokeStyle='#E9B45C';ctx.globalAlpha=.5;ctx.lineWidth=1;
  for(var k=0;k<near.length;k++){var q=R[near[k]];ctx.beginPath();ctx.moveTo(sx(s[4]),sy(s[5]));ctx.lineTo(sx(q[4]),sy(q[5]));ctx.stroke()}
  ctx.globalAlpha=1;for(var k=0;k<near.length;k++){var q=R[near[k]];ctx.fillStyle=pal[q[3]%pal.length];ctx.beginPath();ctx.arc(sx(q[4]),sy(q[5]),r+1.5,0,6.2832);ctx.fill()}
  ctx.strokeStyle='#E9B45C';ctx.lineWidth=2;ctx.beginPath();ctx.arc(sx(s[4]),sy(s[5]),r+5,0,6.2832);ctx.stroke()}
 if(hov>=0){ctx.strokeStyle='#fff';ctx.lineWidth=2;ctx.beginPath();ctx.arc(sx(R[hov][4]),sy(R[hov][5]),r+3,0,6.2832);ctx.stroke()}
 ctx.textAlign='center';ctx.font='700 12px Inter,system-ui,sans-serif';
 for(var g=0;g<G.length;g++){if(on[g]&&view.s<2600)lab(G[g].toUpperCase(),sx(gpos[g][0]),sy(gpos[g][1]),pal[g%pal.length])}
 if(sel>=0){ctx.font='12px Inter,system-ui,sans-serif';for(var k=0;k<near.length;k++){var q=R[near[k]];lab(q[1],sx(q[4]),sy(q[5])-r-6,'#F3E6CF')}lab(R[sel][1],sx(R[sel][4]),sy(R[sel][5])-r-10,'#E9B45C')}
}
function pick(mx,my){var b=-1,bd=1e9,lim=Math.max(8,Math.min(7,view.s/330)+5);lim*=lim;for(var i=0;i<R.length;i++){var p=R[i];if(!on[p[3]])continue;var dx=sx(p[4])-mx,dy=sy(p[5])-my,d=dx*dx+dy*dy;if(d<lim&&d<bd){bd=d;b=i}}return b}
function select(i,zoom){sel=i;near=[];
 if(i<0){card.style.display='none';draw();return}
 var s=R[i],ds=[];for(var j=0;j<R.length;j++){if(j===i||!on[R[j][3]])continue;var dx=R[j][4]-s[4],dy=R[j][5]-s[5];ds.push([dx*dx+dy*dy,j])}
 ds.sort(function(a,b){return a[0]-b[0]});near=ds.slice(0,12).map(function(a){return a[1]});
 var link=s[6]?'/r/'+s[0]+'/':(s[7]?'https://music.apple.com/album/'+s[7]:'');
 card.style.display='flex';
 card.innerHTML='<button class="x" aria-label="Close">\\u00d7</button><img alt="" id="mapart"><div><b>'+esc(s[1])+'</b><small>'+esc(s[2])+'<br>'+esc(G[s[3]])+(s[8]?' \\u00b7 '+s[8]:'')+'</small>'+(link?'<br><a href="'+link+'">'+(s[6]?'Open this record':'Open in Apple Music')+'</a>':'')+'</div>';
 card.querySelector('.x').onclick=function(){select(-1)};
 if(s[7])fetch('https://itunes.apple.com/lookup?id='+s[7]).then(function(r){return r.json()}).then(function(d){var a=d.results&&d.results[0];if(a&&sel===i)document.getElementById('mapart').src=a.artworkUrl100.replace('100x100','200x200')}).catch(function(){});
 if(zoom){view.s=Math.max(view.s,3200);view.x=W/2-s[4]*view.s;view.y=H/2-s[5]*view.s}
 draw()}
var ptr={},drag=null,pinch=null;
cv.addEventListener('pointerdown',function(e){cv.setPointerCapture(e.pointerId);ptr[e.pointerId]=[e.clientX,e.clientY];var n=Object.keys(ptr).length;
 if(n===1)drag={x:e.clientX,y:e.clientY,vx:view.x,vy:view.y,m:false};else if(n===2){var k=Object.keys(ptr),a=ptr[k[0]],b=ptr[k[1]];pinch={d:Math.hypot(a[0]-b[0],a[1]-b[1]),s:view.s,x:view.x,y:view.y};drag=null}});
cv.addEventListener('pointermove',function(e){var b=cv.getBoundingClientRect(),mx=e.clientX-b.left,my=e.clientY-b.top;
 if(ptr[e.pointerId])ptr[e.pointerId]=[e.clientX,e.clientY];
 if(pinch){var k=Object.keys(ptr);if(k.length<2)return;var a=ptr[k[0]],c=ptr[k[1]],d=Math.hypot(a[0]-c[0],a[1]-c[1]),cx=(a[0]+c[0])/2-b.left,cy=(a[1]+c[1])/2-b.top,ns=Math.min(60000,Math.max(300,pinch.s*d/pinch.d)),f=ns/pinch.s;view.x=cx-(cx-pinch.x)*f;view.y=cy-(cy-pinch.y)*f;view.s=ns;draw();return}
 if(drag){var dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.m=true;if(drag.m){view.x=drag.vx+dx;view.y=drag.vy+dy;cv.style.cursor='grabbing';draw()}return}
 if(e.pointerType==='mouse'){var h=pick(mx,my);if(h!==hov){hov=h;draw()}
  if(h>=0){var p=R[h];tip.style.display='block';tip.innerHTML='<b>'+esc(p[1])+'</b><br>'+esc(p[2])+'<br><small>'+esc(G[p[3]])+'</small>';tip.style.left=Math.min(mx+14,W-270)+'px';tip.style.top=(my+14)+'px'}else tip.style.display='none'}});
function up(e){var b=cv.getBoundingClientRect();cv.style.cursor='grab';
 if(drag&&!drag.m&&ptr[e.pointerId]){select(pick(e.clientX-b.left,e.clientY-b.top))}
 delete ptr[e.pointerId];if(Object.keys(ptr).length<2)pinch=null;if(!Object.keys(ptr).length)drag=null}
cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
cv.addEventListener('wheel',function(e){e.preventDefault();var b=cv.getBoundingClientRect(),mx=e.clientX-b.left,my=e.clientY-b.top,s=Math.min(60000,Math.max(300,view.s*Math.exp(-e.deltaY*.0015))),k=s/view.s;view.x=mx-(mx-view.x)*k;view.y=my-(my-view.y)*k;view.s=s;draw()},{passive:false});
document.getElementById('mapreset').onclick=function(){select(-1);fit();draw()};
var qi=document.getElementById('mapq'),res=document.getElementById('mapres');
qi.oninput=function(){var q=qi.value.toLowerCase().trim();if(q.length<2){res.style.display='none';return}
 var m=[];for(var i=0;i<R.length&&m.length<8;i++)if((R[i][1]+' '+R[i][2]).toLowerCase().indexOf(q)>-1)m.push(i);
 res.innerHTML=m.map(function(i){return '<button data-i="'+i+'">'+esc(R[i][1])+' \\u2014 '+esc(R[i][2])+'</button>'}).join('');res.style.display=m.length?'block':'none';
 Array.prototype.forEach.call(res.children,function(b){b.onclick=function(){select(+b.dataset.i,true);res.style.display='none'}})};
addEventListener('resize',size);
fetch('/map.json').then(function(r){return r.json()}).then(function(d){G=d.genres;R=d.r;
 var by={};R.forEach(function(p){(by[p[3]]=by[p[3]]||[]).push(p)});
 G.forEach(function(n,g){on[g]=true;var a=(by[g]||[]).map(function(p){return p[4]}).sort(function(a,b){return a-b}),b=(by[g]||[]).map(function(p){return p[5]}).sort(function(a,b){return a-b}),h=a.length>>1;gpos[g]=[a[h]||0,b[h]||0]});
 var ch=document.getElementById('mapchips');G.forEach(function(n,g){var c=document.createElement('span');c.textContent=n;c.style.color=pal[g%pal.length];c.style.borderColor=pal[g%pal.length];
  c.onclick=function(e){if(e.shiftKey){G.forEach(function(_,k){on[k]=k===g});Array.prototype.forEach.call(ch.children,function(x){x.classList.toggle('off',x!==c)})}else{on[g]=!on[g];c.classList.toggle('off',!on[g])}select(-1);draw()};ch.appendChild(c)});
 document.getElementById('mapcount').textContent=R.length.toLocaleString('en-US')+' records';size()});
})();
"""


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
    (OUT / "map.json").write_text(json.dumps({"genres": genres, "r": out}, ensure_ascii=False, separators=(",", ":")))
    print(f"site: map with {len(out)} dots")


def map_section():
    return ('<section class="mapsec"><div class="in"><h2 class="serif">The record map</h2>'
            '<p>Every record in the shop, laid out by how alike they sound and feel. Records that sit close together go well together. Tap a dot to see what\'s nearby, or search for something you love.</p>'
            '<div class="mapbar"><input id="mapq" type="search" placeholder="Search an artist or album" aria-label="Search the map" autocomplete="off"><button id="mapreset" type="button">Reset view</button></div>'
            '<div id="mapres" style="display:none;margin-bottom:10px"></div>'
            '<div class="mapbox"><canvas id="mapc" aria-label="Map of every record in the shop"></canvas><div class="maptip" id="maptip"></div><div class="mapcard" id="mapcard"></div></div>'
            '<div class="mapchips" id="mapchips"></div>'
            '<div class="mapnote"><span id="mapcount"></span> · Drag to move, scroll or pinch to zoom. Tap a genre to hide it, shift-tap to show only that one.</div>'
            f'</div><script>{MAP_JS}</script></section>')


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
