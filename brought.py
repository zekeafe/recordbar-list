"""Runs every night before match.py.
Reads the records people brought in to the app (the app's public iCloud database, record type BroughtIn) and adds each
new album to catalog-pools.json, so match.py gives it a tracklist and it joins the shop's pools; embed.py then embeds it,
so radio and "Also worth pulling" can use it. brought.json remembers what happened to each album.
Needs the repository secret CLOUDKIT_API_TOKEN (CloudKit Dashboard > API Access > API Token, for the public database).
Set CLOUDKIT_ENV=development to test; it's production otherwise."""
import json, os, re, urllib.error, urllib.parse, urllib.request

os.chdir(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ.get('CLOUDKIT_API_TOKEN', '').strip()
ENV = os.environ.get('CLOUDKIT_ENV', 'production').strip() or 'production'
CONTAINER = 'iCloud.com.zeke.LittleTokyoRecordBar'

# Apple Music's genre words in the shop's, in order (same table as OwnRecords.genre in the app). No match: not added.
GENRES = [
    ('hip-hop', 'Hip hop'), ('rap', 'Hip hop'), ('trip hop', 'Trip hop'), ('reggae', 'Reggae & dub'), ('dub', 'Reggae & dub'),
    ('afro', 'Afrobeat & highlife'), ('salsa', 'Latin & salsa'), ('latin', 'Latin & salsa'), ('bossa', 'Bossa nova'),
    ('mpb', 'Brazilian'), ('brazil', 'Brazilian'), ('samba', 'Brazilian'), ('city pop', 'City pop'), ('j-pop', 'City pop'),
    ('fusion', 'Fusion'), ('jazz', 'Jazz'), ('blues', 'Blues'), ('gospel', 'Gospel'), ('soundtrack', 'Soundtracks & library'),
    ('funk', 'Funk'), ('disco', 'Disco & dance'), ('r&b', 'R&B'), ('soul', 'Soul'), ('ambient', 'Ambient'),
    ('dream pop', 'Dream pop'), ('shoegaze', 'Dream pop'), ('electronic', 'Electronic'), ('dance', 'Disco & dance'),
    ('house', 'Electronic'), ('psychedelic', 'Psych & krautrock'), ('krautrock', 'Psych & krautrock'),
    ('singer/songwriter', 'Singer-songwriter'), ('folk', 'Folk'), ('country', 'Americana & country'),
    ('americana', 'Americana & country'), ('punk', 'Punk & new wave'), ('new wave', 'Punk & new wave'),
    ('indie', 'Indie & alternative'), ('classical', 'Classical & modern classical'), ('celtic', 'World & Celtic'),
    ('world', 'World & Celtic'), ('rock', 'Rock'), ('alternative', 'Indie & alternative'), ('pop', 'Pop')]
XMAS = re.compile(r'christmas|holiday|xmas|noel|navidad|santa|winter wonderland|mistletoe|yule|sleigh', re.I)


def load(name, default):
    return json.load(open(name, encoding='utf-8')) if os.path.exists(name) else default


def save(name, data):
    with open(name + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(name + '.tmp', name)


def submissions():
    url = f'https://api.apple-cloudkit.com/database/1/{CONTAINER}/{ENV}/public/records/query?ckAPIToken={TOKEN}'
    marker, out = None, []
    while True:
        body = {'query': {'recordType': 'BroughtIn'}, 'resultsLimit': 200}
        if marker: body['continuationMarker'] = marker
        req = urllib.request.Request(url, json.dumps(body).encode(), {'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        for rec in d.get('records', []):
            f = {k: v.get('value') for k, v in rec.get('fields', {}).items()}
            if f.get('appleID'): out.append(f)
        marker = d.get('continuationMarker')
        if not marker: return out


def shop_genre(name):
    text = (name or '').lower()
    shop = {g for _, g in GENRES}
    if name in shop: return name
    return next((g for k, g in GENRES if k in text), None)


def main():
    if not TOKEN:
        print('no CLOUDKIT_API_TOKEN secret yet; nothing to do')
        return
    try:
        found = submissions()
    except (urllib.error.URLError, OSError, ValueError) as e:
        print('could not read CloudKit:', e)
        return
    state = load('brought.json', {})
    catalog, pools = load('catalog.json', []), load('catalog-pools.json', [])
    have = {str(r.get('appleID')) for r in catalog + pools if r.get('appleID')}
    next_id = max(r['id'] for r in catalog + pools) + 1
    added = 0
    for f in found:
        apple = str(f['appleID'])
        if not apple.isdigit() or apple in state: continue
        if apple in have:
            state[apple] = {'result': 'already in the shop'}
            continue
        genre = shop_genre(f.get('genre'))
        title = str(f.get('title') or '')[:200]
        if not genre or not title or not f.get('artist'):
            state[apple] = {'result': 'held', 'why': f'no shop genre for "{f.get("genre")}"', 'artist': f.get('artist'), 'title': title}
            continue
        if XMAS.search(title):
            state[apple] = {'result': 'held', 'why': 'holiday record: add by hand with seasons', 'artist': f.get('artist'), 'title': title}
            continue
        entry = {'id': next_id, 'artist': str(f['artist'])[:200], 'title': title, 'year': int(f.get('year') or 0), 'genre': genre,
                 'note': '', 'tracks': [], 'appleID': apple, 'tier': 'd', 'brought': True}
        if f.get('artwork'): entry['artwork'] = f['artwork']
        pools.append(entry)
        state[apple] = {'result': 'added', 'id': next_id, 'artist': entry['artist'], 'title': title, 'genre': genre}
        next_id += 1
        added += 1
    print(f'{len(found)} brought in, {added} new')
    save('brought.json', state)
    if added: save('catalog-pools.json', pools)


main()
