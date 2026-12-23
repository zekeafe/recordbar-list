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
@font-face{font-family:Fraunces;font-style:normal;font-weight:500 700;font-display:swap;src:url(/fonts/fraunces-latin.woff2) format("woff2")}
@font-face{font-family:Inter;font-style:normal;font-weight:400 600;font-display:swap;src:url(/fonts/inter-latin.woff2) format("woff2")}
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
.foot .legal{margin:14px 0 0;font:11px/1.5 Inter,-apple-system,system-ui,sans-serif;color:var(--dim)}
.draft{background:#f3e3c3;border:1px solid #d9b977;border-radius:10px;padding:10px 14px;font-size:14px}
.soon{display:inline-block;margin:6px 0 0;font-size:13px;font-weight:600;color:var(--ink);border:1px solid var(--ink);border-radius:999px;padding:6px 14px}
.doc h1{margin-top:28px}.doc h2{font-size:20px;margin:26px 0 6px}.doc p,.doc li{font-size:15px}
"""

FONTS = '<link rel="preload" href="/fonts/fraunces-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>'


def head(title, desc, path, image=None):
    img = f'<meta property="og:image" content="{esc(image)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{esc(image)}">' if image else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta property="og:site_name" content="Little Tokyo Record Bar"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="https://{DOMAIN}{path}">{img}
<link rel="canonical" href="https://{DOMAIN}{path}">{FONTS}<link rel="stylesheet" href="/site.css"></head><body>'''


def top():
    return f'<div class="top"><a class="brand" href="/"><span class="dot"></span>Little Tokyo Record Bar</a>{"<a class=pill href=" + APP_STORE + ">Get the app</a>" if APP_STORE else ""}</div>'


LEGAL = ('<p class="legal">Little Tokyo Record Bar is an independent project and is not affiliated with, sponsored or endorsed by '
         'Apple, Spotify, Google or YouTube, Bandcamp or Discogs. Apple Music and iTunes are trademarks of Apple Inc. Spotify is a trademark of Spotify AB. '
         'YouTube is a trademark of Google LLC. Bandcamp and Discogs are trademarks of their owners. Album artwork, titles and 30-second previews '
         'come from Apple and belong to their respective owners; we do not host any music.</p>')


def footer():
    store = f'<a class="store" href="{esc(APP_STORE)}">Download on the App Store</a><br>' if APP_STORE else ""
    return f'<div class="foot"><p>A fresh crate of records, every day.</p>{store}<small><a href="/privacy/">Privacy</a> · <a href="/terms/">Terms</a> · <a href="/support/">Support</a></small>{LEGAL}</div>'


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
    p += '<p>' + (f'<a class="store" href="{esc(APP_STORE)}">Download on the App Store</a>' if APP_STORE else '<span class="soon">Coming soon to iPhone</span>') + '</p>'
    p += '<div class="sleeve" style="margin-top:36px;aspect-ratio:1;width:min(300px,100%)"><div class="disc" style="right:auto;left:0;width:100%;top:0"></div></div>'
    p += footer() + '</div></body></html>'
    return p


def doc(title, body, path):
    return head(f"{title} · Little Tokyo Record Bar", title, path) + f'<div class="wrap doc">{top()}<h1>{esc(title)}</h1>{body}{footer()}</div></body></html>'


DRAFT = '<p class="draft"><b>Draft.</b> This page is a working draft and has not been reviewed by a lawyer. It will be replaced before the app launches.</p>'
OPERATOR = "[operator name to be added once the company is formed]"

PRIVACY = f"""
{DRAFT}
<p><i>Last updated December 2026.</i></p>
<p>Little Tokyo Record Bar is a music discovery project run by {OPERATOR}. The iPhone app is not available yet ("coming soon"). This page covers this website, and says in advance what the app is planned to do.</p>
<h2>This website</h2>
<p>We do not use cookies, analytics, advertising or tracking scripts on this site, and we do not ask you to create an account. The site is hosted by GitHub Pages, which, like any web host, receives your IP address and browser details when you load a page and may keep server logs under <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHub's privacy statement</a>. Fonts are served from this site, not from Google.</p>
<p>On a record page, when the preview button is available, your browser contacts Apple (itunes.apple.com) to look up a 30-second preview and plays it from Apple's servers; album covers also load from Apple's servers. Apple therefore receives your IP address and the album you are viewing, under <a href="https://www.apple.com/legal/privacy/">Apple's privacy policy</a>. Links to Apple Music, Spotify, YouTube, Bandcamp and Discogs take you to those services, which have their own policies.</p>
<h2>Email</h2>
<p>If you write to <a href="mailto:{SUPPORT}">{SUPPORT}</a>, your message is forwarded through an email-forwarding service to the person running the project, and we keep it only as long as needed to reply.</p>
<h2>The app (planned)</h2>
<p>The app is designed so that your shelf, the records you set aside, your taste signals and your setup choices stay on your device, and may back up to your own iCloud. Playing full albums will use your Apple Music subscription through Apple's MusicKit, covered by Apple's privacy policy. Sign-in is planned to use a passkey. We will update this page with exact details before the app is released.</p>
<h2>Your requests</h2>
<p>To ask a question or request deletion of anything we hold about you, email <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p>
<p><i>[Lawyer to review: applicable privacy laws, children's privacy, retention, international visitors.]</i></p>"""

TERMS = f"""
{DRAFT}
<p><i>Last updated December 2026.</i></p>
<p>These terms cover use of this website, run by {OPERATOR} ("we"). The Little Tokyo Record Bar iPhone app is not released yet; separate terms will apply to it.</p>
<h2>What this site is</h2>
<p>A place to look at records chosen by us and to follow links to listen to or buy them. We do not host or sell music. Artwork, titles and previews come from Apple and belong to their owners. Playing full albums requires your own subscription to a service such as Apple Music.</p>
<h2>Third-party services and trademarks</h2>
<p>We are independent and are not affiliated with, sponsored or endorsed by Apple, Spotify, Google or YouTube, Bandcamp or Discogs. Their names and logos are trademarks of their owners. Links to those services are provided for convenience; we are not responsible for their content, availability or terms.</p>
<h2>Our content</h2>
<p>The design, text and curation on this site belong to us. You may share links to it. Don't copy the site or its catalogue in bulk or try to disrupt it. [Lawyer to review: IP wording.]</p>
<h2>Copyright and takedown</h2>
<p>If you own rights in something shown here and want it changed or removed, email <a href="mailto:{SUPPORT}">{SUPPORT}</a> with what it is, where it appears and how to reach you, and we will respond promptly. [Lawyer to review: DMCA agent and notice procedure.]</p>
<h2>No warranty and limit of liability</h2>
<p>The site is provided "as is", without warranties, and links can change or stop working. [Lawyer to draft: limit of liability.]</p>
<h2>Governing law</h2>
<p>[Lawyer to confirm: these terms are intended to be governed by the laws of the Commonwealth of Massachusetts, USA.]</p>
<h2>Changes</h2>
<p>We may update these terms; continuing to use the site means you accept the update.</p>
<h2>Contact</h2>
<p><a href="mailto:{SUPPORT}">{SUPPORT}</a></p>"""

SUPPORT_BODY = f"""
<p>Something not working, or a record that should be in the shop? Write to <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p>
<h2>The app</h2><p>The iPhone app is coming soon and is not on the App Store yet.</p>
<h2>Full albums won't play</h2><p>Once the app is out, you'll need an active Apple Music subscription and permission for the app to use Apple Music (Settings, Privacy &amp; Security, Media &amp; Apple Music). Without one the app will play 30-second previews.</p>
<h2>Deleting your data</h2><p>Email us from the address you signed in with and we'll remove what we hold about you.</p>"""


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
    (OUT / "fonts").mkdir()
    for f in Path("static/fonts").glob("*.woff2"): shutil.copy(f, OUT / "fonts" / f.name)
    shutil.copy("static/fonts/OFL-NOTE.txt", OUT / "fonts" / "LICENSE.txt")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: https://{DOMAIN}/sitemap.xml\n")
    urls = ["/", "/support/", "/privacy/", "/terms/"]
    n = 0
    for r in json.load(open("catalog.json")):
        if r.get("held") or not r.get("tracks"): continue
        d = OUT / "r" / str(r["id"]); d.mkdir(parents=True)
        (d / "index.html").write_text(record_page(r)); n += 1
        urls.append(f"/r/{r['id']}/")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"<url><loc>https://{DOMAIN}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    print(f"site: {n} record pages")


if __name__ == "__main__":
    main()
