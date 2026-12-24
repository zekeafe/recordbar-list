"""Keeps AI-made and fake-upload albums out of New Releases.
An album is turned away when any of these is true:
  1. Its artist or label is on ai-blocklist.json (known AI acts, and labels that dump fake albums under real names).
  2. The same album title is out under more than one artist in the same list, 
     (a template: the same "Ten Songs for You" under the Brothers Johnson, Teddy Pendergrass and Tavares).
  3. It came straight from Apple's catalog and MusicBrainz, where people log real releases, has no such album by that artist.
  4. Its artist put out many full albums in the last 90 days (a flood is not a band).
python3 ai.py audit: checks everything in new-releases.json, takes out what fails and leaves a report in ai-report.json."""
import collections, datetime, json, os, re, sys, time, urllib.parse
from match import Stop, alike, fetch, load, plain, save

AGENT = {'User-Agent': 'record-list/1.0'}
FLOOD = 6
down = [0]      # MusicBrainz failures in a row; after 3 it isn't asked again this run


def blocklist():
    return load('ai-blocklist.json', {'artists': [], 'labels': []})


def label(copyright):
    """"℗ 2026 Traffic music" -> "traffic music"."""
    text = re.sub(r'[℗©]|\b(19|20)\d\d\b|\ball rights reserved\b|\bllc\b|\binc\b|[.,]', ' ', copyright or '', flags=re.I)
    return ' '.join(text.lower().split())


def lucene(t):
    return re.sub(r'([+\-&|!(){}\[\]^"~*?:\\/])', r'\\\1', t)


def on_musicbrainz(artist, title):
    """True if MusicBrainz lists an album by this artist with this title; None if it couldn't be asked."""
    if down[0] >= 3 or os.environ.get('NO_MB'): return None
    q = f'releasegroup:"{lucene(title)}" AND artist:"{lucene(artist)}"'
    try:
        found = fetch('https://musicbrainz.org/ws/2/release-group?' + urllib.parse.urlencode(dict(fmt='json', limit=5, query=q)), AGENT).get('release-groups', [])
    except Stop as e:
        print('MusicBrainz:', e)
        down[0] += 1
        return None
    down[0] = 0
    time.sleep(1.1)
    for x in found:
        credit = x.get('artist-credit', [])
        if x.get('score', 0) >= 80 and credit and alike(credit[0]['artist']['name'], artist) and plain(x.get('title', '')) == plain(title):
            return True
    return False


def reasons(albums, labels, direct):
    """{album id: why} for the albums that fail. labels: {id: label}; direct: ids that came from Apple with no outside check."""
    bl, out = blocklist(), {}
    names = {plain(a) for a in bl['artists']}
    by_title = collections.defaultdict(set)
    for a in albums:
        by_title[plain(a['title'])].add(plain(a['artist']))
    flood = collections.Counter(plain(a['artist']) for a in albums)
    for a in albums:
        lab = labels.get(a['id'], '')
        if plain(a['artist']) in names: out[a['id']] = 'known AI act'
        elif lab and any(b in lab for b in bl['labels']): out[a['id']] = f'label {lab}'
        elif len(by_title[plain(a['title'])]) > 1: out[a['id']] = 'same title under several artists'
        elif flood[plain(a['artist'])] >= FLOOD: out[a['id']] = 'a flood of albums'
        elif a['id'] in direct and not a.get('checked') and on_musicbrainz(a['artist'], a['title']) is False: out[a['id']] = 'not on MusicBrainz'
    return out


def apple_labels(ids):
    got = {}
    for i in range(0, len(ids), 100):
        for a in fetch('https://itunes.apple.com/lookup?id=' + ','.join(ids[i:i + 100]) + '&country=us').get('results', []):
            got[str(a['collectionId'])] = label(a.get('copyright'))
    return got


def audit(book, catalog):
    """Takes failing albums out of the book (into "cut", so they never come back) and out of the crates. Returns the report."""
    albums = list(book['albums'])      # all of them, so repeated titles and floods show up across the list
    have = apple_labels([a['appleID'] for a in albums])
    labels = {a['id']: have.get(a['appleID'], '') for a in albums}
    direct = {a['id'] for a in albums if a.get('score') == 3.0 or a.get('direct')}
    bad = reasons(albums, labels, direct)
    by = {r['id']: r for r in catalog}
    for a in albums:
        if a['id'] not in bad: a['checked'] = down[0] < 3 or a.get('checked', False)      # checked against MusicBrainz, unless it was unreachable
    for a in list(book['albums']):
        if a['id'] in bad:
            book['albums'].remove(a)
            book['cut'].append(dict(artist=a['artist'], title=a['title'], appleID=a['appleID'], why=bad[a['id']]))
            if a['id'] in by: by[a['id']].pop('newOn', None)
    return {f"{a['artist']} - {a['title']}": bad[a['id']] for a in albums if a['id'] in bad}


if __name__ == '__main__':
    book, catalog = load('new-releases.json', {'cut': [], 'albums': []}), load('catalog.json', [])
    report = audit(book, catalog)
    for k, v in report.items(): print(v, '|', k)
    print(len(report), 'out;', len(book['albums']), 'left')
    if 'dry' not in sys.argv:
        save('new-releases.json', book)
        save('catalog.json', catalog)
        save('ai-report.json', report)
