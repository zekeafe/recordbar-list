"""Finds each record's English Wikipedia article, for the record page's "Read on Wikipedia", from open data only.
A link is kept only when the album is the same one: same artist, same title (not a sequel or a "Vol. 2"), and a year
within one of ours. First by the Apple Music album ID on Wikidata, then by the album on MusicBrainz and its Wikidata link,
then by Wikidata's own albums of that title (an album, by that artist, from that year).
Never a title search on Wikipedia itself. wiki.json remembers what's been found and when each record was last looked up.
Run: python3 wiki.py [how many to look up] [minutes at most, 40 if not given]"""
import datetime, json, re, sys, time, unicodedata, urllib.parse
from match import in_order, load, save
from spotify import ask, lucene, MB

AGAIN = 60      # days before another try


def same_title(a, b):
    """Exactly the same title, give or take an edition in brackets, "&" for "and", accents and punctuation."""
    def norm(t):
        t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower().replace('&', 'and')
        t = re.sub(r'\s*[\(\[][^)\]]*(deluxe|remaster|edition|version|expanded|anniversary|bonus|mono|stereo|reissue|mix)[^)\]]*[\)\]]', '', t)
        t = re.sub(r'^the\s+', '', t)
        return re.sub(r'[^a-z0-9]', '', t)
    return bool(norm(a)) and norm(a) == norm(b)


def same_artist(a, b):
    def norm(t): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', (t or '').lower().replace('&', 'and')).encode('ascii', 'ignore').decode().removeprefix('the '))
    a, b = norm(a), norm(b)
    return bool(a and b) and (a == b or a in b or b in a)


def close_year(y, ours):
    return y is not None and abs(y - ours) <= 1


def by_apple(catalog):
    """{record id: article}: the Wikidata album with our Apple Music album ID, if its title, artist and year agree."""
    ids = {r['appleID']: r for r in catalog if r.get('appleID')}
    found, all_ = {}, list(ids)
    for i in range(0, len(all_), 80):
        q = '''SELECT ?a ?title ?artist ?date ?article WHERE {
          VALUES ?a { %s } ?x wdt:P2281 ?a .
          ?article schema:about ?x ; schema:isPartOf <https://en.wikipedia.org/> .
          OPTIONAL { ?x rdfs:label ?title FILTER(lang(?title) = "en") }
          OPTIONAL { ?x wdt:P175 ?p . ?p rdfs:label ?artist FILTER(lang(?artist) = "en") }
          OPTIONAL { ?x wdt:P577 ?date }
        }''' % ' '.join(f'"{a}"' for a in all_[i:i + 80])
        d = ask('https://query.wikidata.org/sparql', dict(query=q, format='json')) or {}
        rows = {}
        for b in d.get('results', {}).get('bindings', []):
            e = rows.setdefault(b['a']['value'], dict(articles=set(), titles=set(), artists=set(), years=set()))
            e['articles'].add(b['article']['value'])
            if 'title' in b: e['titles'].add(b['title']['value'])
            if 'artist' in b: e['artists'].add(b['artist']['value'])
            if 'date' in b: e['years'].add(int(b['date']['value'][:4].lstrip('+') or 0))
        for a, e in rows.items():
            r = ids[a]
            if len(e['articles']) == 1 and any(same_title(t, r['title']) for t in e['titles']) \
                    and any(same_artist(p, r['artist']) for p in e['artists']) and any(close_year(y, r['year']) for y in e['years']):
                found[r['id']] = e['articles'].pop()
        time.sleep(2)
    return found


def article(wikidata_id):
    d = ask('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(dict(action='wbgetentities', ids=wikidata_id, props='sitelinks/urls', sitefilter='enwiki', format='json')))
    time.sleep(0.5)
    if d is None: return False, None
    return True, (d.get('entities', {}).get(wikidata_id, {}).get('sitelinks', {}).get('enwiki') or {}).get('url')


def by_musicbrainz(r):
    """(asked, article): the MusicBrainz album with exactly our title and artist and a year within one, and its Wikidata."""
    d = ask(MB + 'release-group?' + urllib.parse.urlencode(dict(fmt='json', limit=5,
            query=f'releasegroup:"{lucene(r["title"])}" AND artist:"{lucene(r["artist"])}"')))
    time.sleep(1.2)
    if d is None: return False, None
    for g in d.get('release-groups', []):
        names = [c['name'] for c in g.get('artist-credit', []) if isinstance(c, dict)]
        year = int(g['first-release-date'][:4]) if g.get('first-release-date', '')[:4].isdigit() else None
        if not same_title(g.get('title'), r['title']) or not any(same_artist(n, r['artist']) for n in names + [' '.join(names)]): continue
        if g.get('primary-type') != 'Album' or not close_year(year, r['year']): continue
        e = ask(MB + f'release-group/{g["id"]}?' + urllib.parse.urlencode(dict(inc='url-rels', fmt='json')))
        time.sleep(1.2)
        if e is None: return False, None
        for u in e.get('relations', []):
            m = re.search(r'wikidata\.org/wiki/(Q\d+)', u.get('url', {}).get('resource', ''))
            if m: return article(m[1])
        return True, None
    return True, None


ALBUMS = {'Q482994', 'Q208569', 'Q209939', 'Q222910', 'Q169930', 'Q4176708', 'Q24672043', 'Q1242743', 'Q59191021'}


def by_wikidata(r):
    """(asked, article): a Wikidata item that is an album, with exactly our title, by our artist, from within a year of ours."""
    d = ask('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(dict(action='wbsearchentities', search=r['title'],
            language='en', type='item', limit=12, format='json')))
    time.sleep(0.5)
    if d is None: return False, None
    ids = [x['id'] for x in d.get('search', []) if same_title(x.get('label'), r['title'])
           or any(same_title(a, r['title']) for a in x.get('aliases', []))]
    if not ids: return True, None
    e = ask('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(dict(action='wbgetentities', ids='|'.join(ids[:10]),
            props='claims|sitelinks/urls', sitefilter='enwiki', format='json')))
    time.sleep(0.5)
    if e is None: return False, None
    hits = []
    for q, x in e.get('entities', {}).items():
        c = x.get('claims', {})
        def values(p): return [v.get('mainsnak', {}).get('datavalue', {}).get('value') for v in c.get(p, [])]
        kinds = {v.get('id') for v in values('P31') if isinstance(v, dict)}
        years = [int(v['time'][1:5]) for v in values('P577') if isinstance(v, dict) and v.get('time', '')[1:5].isdigit()]
        url = (x.get('sitelinks', {}).get('enwiki') or {}).get('url')
        if not url or not kinds & ALBUMS or not any(close_year(y, r['year']) for y in years): continue
        people = [v.get('id') for v in values('P175') if isinstance(v, dict)]
        if not people: continue
        n = ask('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode(dict(action='wbgetentities', ids='|'.join(people[:5]),
                props='labels|aliases', languages='en', format='json')))
        time.sleep(0.5)
        if n is None: return False, None
        names = [l['value'] for p in n.get('entities', {}).values() for l in [p.get('labels', {}).get('en', {})] + p.get('aliases', {}).get('en', []) if l]
        if any(same_artist(name, r['artist']) for name in names): hits.append(url)
    return True, (hits[0] if len(set(hits)) == 1 else None)


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    catalog, seen, today = load('catalog.json', []), load('wiki.json', {}), datetime.date.today()
    for i, a in by_apple(catalog).items():
        seen.setdefault(str(i), {}).update(url=a, by='wikidata')
    asked, busy, stop = 0, 0, time.time() + (int(sys.argv[2]) if len(sys.argv) > 2 else 40) * 60
    for r in in_order(catalog):
        e = seen.setdefault(str(r['id']), {})
        if e.get('url') or asked >= limit or busy >= 5 or time.time() > stop: continue
        if e.get('on') and (today - datetime.date.fromisoformat(e['on'])).days < AGAIN: continue
        ok, a = by_musicbrainz(r)
        how = 'musicbrainz'
        if ok and not a: (ok, a), how = by_wikidata(r), 'wikidata search'
        asked += 1
        busy = 0 if ok else busy + 1
        if ok: e['on'] = str(today)
        if a: e.update(url=a, by=how)
        if asked % 25 == 0:
            save('wiki.json', seen)
            print(asked, sum(bool(x.get('url')) for x in seen.values()), flush=True)
    save('wiki.json', {k: v for k, v in seen.items() if v})
    catalog = load('catalog.json', [])
    for r in catalog:
        a = seen.get(str(r['id']), {}).get('url')
        if a: r['wiki'] = a
        else: r.pop('wiki', None)
    save('catalog.json', catalog)
    print(f'{asked} looked up; {sum(bool(r.get("wiki")) for r in catalog)} of {len(catalog)} have a Wikipedia article')


if __name__ == '__main__':
    main()
