"""Finds each record's album on Spotify, for links, from open data (no Spotify account): Wikidata, then MusicBrainz.
spotify.json remembers what's been found ("id") and when each record was last looked up ("on").
Starts with the records in the shop soonest. Run: python3 spotify.py [how many to look up on MusicBrainz]"""
import collections, datetime, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from match import alike, in_order, load, plain, save

AGENT = {'User-Agent': 'record-list/1.0', 'Accept': 'application/json'}
AGAIN = 60      # days before another try
MB = 'https://musicbrainz.org/ws/2/'


def ask(url, data=None, tries=5):
    for n in range(tries):
        try:
            body = urllib.parse.urlencode(data).encode() if data else None
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=AGENT), timeout=60) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return {}
            time.sleep(4 * (n + 1))
        except (OSError, ValueError):
            time.sleep(4 * (n + 1))
    return None      # it's down or busy: try again another day


def wikidata(catalog):
    """Exact: the Wikidata album with the same Apple Music album ID."""
    ids = {r['appleID']: r for r in catalog if r.get('appleID')}
    found, all_ = {}, list(ids)
    for i in range(0, len(all_), 100):
        q = 'SELECT ?a ?s WHERE { VALUES ?a { %s } ?x wdt:P2281 ?a ; wdt:P2205 ?s . }' % ' '.join(f'"{a}"' for a in all_[i:i + 100])
        d = ask('https://query.wikidata.org/sparql', dict(query=q, format='json')) or {}
        by = collections.defaultdict(set)
        for b in d.get('results', {}).get('bindings', []): by[b['a']['value']].add(b['s']['value'])
        for a, s in by.items():
            if len(s) == 1: found[ids[a]['id']] = s.pop()
        time.sleep(2)
    return found


def lucene(t):
    return re.sub(r'([+\-&|!(){}\[\]^"~*?:\\/])', r'\\\1', t)


def musicbrainz(r):
    """(asked, id): the edition closest to ours of the album with the same title and artist."""
    d = ask(MB + 'release-group?' + urllib.parse.urlencode(dict(fmt='json', limit=5,
            query=f'releasegroup:"{lucene(r["title"])}" AND artist:"{lucene(r["artist"])}"')))
    time.sleep(1.2)
    if d is None: return False, None
    for g in d.get('release-groups', []):
        names = [c['name'] for c in g.get('artist-credit', []) if isinstance(c, dict)]
        if g.get('score', 0) < 80 or not alike(g.get('title'), r['title']) or not any(alike(n, r['artist']) for n in names + [' '.join(names)]): continue
        if g.get('primary-type') == 'Single' or 'Remix' in g.get('secondary-types', []): continue
        e = ask(MB + 'release?' + urllib.parse.urlencode({'release-group': g['id'], 'inc': 'url-rels media', 'fmt': 'json', 'limit': 100}))
        time.sleep(1.2)
        if e is None: return False, None
        best = []
        for x in e.get('releases', []):
            count = sum(m.get('track-count', 0) for m in x.get('media', []))
            for u in x.get('relations', []):
                m = re.search(r'open\.spotify\.com/album/(\w+)', u.get('url', {}).get('resource', ''))
                if m and not u.get('ended'): best.append((plain(x['title']) != plain(r['title']), abs(count - len(r['tracks'])), m[1]))
        if best and min(best)[1] <= max(3, len(r['tracks']) // 3): return True, min(best)[2]
        return True, None
    return True, None


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    catalog, seen, today = load('catalog.json', []), load('spotify.json', {}), datetime.date.today()
    for i, s in wikidata(catalog).items():
        seen.setdefault(str(i), {}).update(id=s, by='wikidata')
    asked, busy, stop = 0, 0, time.time() + 25 * 60      # so a slow night doesn't hold up the rest
    for r in in_order(catalog):
        e = seen.setdefault(str(r['id']), {})
        if e.get('id') or asked >= limit or busy >= 5 or time.time() > stop: continue
        if e.get('on') and (today - datetime.date.fromisoformat(e['on'])).days < AGAIN: continue
        ok, s = musicbrainz(r)
        asked += 1
        busy = 0 if ok else busy + 1
        if ok: e['on'] = str(today)
        if s: e.update(id=s, by='musicbrainz')
        if asked % 25 == 0:
            save('spotify.json', seen)
            print(asked, sum(bool(x.get('id')) for x in seen.values()), flush=True)
    save('spotify.json', {k: v for k, v in seen.items() if v})
    catalog = load('catalog.json', [])
    for r in catalog:
        s = seen.get(str(r['id']), {}).get('id')
        if s: r['spotifyID'] = s
    save('catalog.json', catalog)
    print(f'{asked} looked up; {sum(bool(r.get("spotifyID")) for r in catalog)} of {len(catalog)} have a Spotify link')


if __name__ == '__main__':
    main()
