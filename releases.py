"""Every Friday: finds new albums that sound like the shop.
1. For each artist in the shop, asks ListenBrainz (open listening data) who its listeners also play. Kept in taste.json.
2. Gets every full album out in the last 90 days, and scores its artist by how many of the shop's artists lead to them.
   The album's genre is the one most of those shop artists are in.
3. Checks each on Apple's public catalog: a real full album, new, not a reissue, live album or compilation.
4. Plans the week, Friday to Thursday: 12 albums a day, ones that haven't been in the crate first.
new-releases.json holds what's been found and the days each was in; "cut" are ones the shop's owner turned down."""
import collections, datetime, json, re, sys, time, urllib.parse
import ai
from match import GENRES, Stop, alike, apple, fetch, load, plain, save

AGENT = {'User-Agent': 'record-list/1.0'}
DAYS, KEEP, NEAR = 90, 84, 40
MOST = 16        # albums of one genre in a week
SIMILAR = 'session_based_days_7500_session_300_contribution_5_threshold_10_limit_100_filter_True_skip_30'


def get(url, **q):
    return fetch(url + '?' + urllib.parse.urlencode(q), AGENT)


def lucene(t):
    return re.sub(r'([+\-&|!(){}\[\]^"~*?:\\/])', r'\\\1', t)


def learn(catalog):
    """taste.json: {shop artist: {"id", "genres", "near": [artist ids, closest first]}}"""
    taste, shop = load('taste.json', {}), {}
    for r in catalog:
        if not r.get('seasonOnly'): shop.setdefault(r['artist'], []).append(r)
    new = [a for a in shop if a not in taste]
    for n, artist in enumerate(new):
        r, entry = shop[artist][0], {'id': None, 'near': []}
        try:
            # Looked up by album too, so "Low" or "Air" is the right one.
            found = get('https://musicbrainz.org/ws/2/release-group', fmt='json', limit=5,
                        query=f'releasegroup:"{lucene(r["title"])}" AND artist:"{lucene(artist)}"').get('release-groups', [])
            time.sleep(1.1)
            for x in found:
                credit = x.get('artist-credit', [])
                if credit and x.get('score', 0) >= 80 and alike(credit[0]['artist']['name'], artist):
                    entry['id'] = credit[0]['artist']['id']
                    break
            if entry['id']:
                near = get('https://labs.api.listenbrainz.org/similar-artists/json', artist_mbids=entry['id'], algorithm=SIMILAR)
                entry['near'] = [x['artist_mbid'] for x in sorted(near, key=lambda x: -x.get('score', 0))[:NEAR]]
        except Stop as e:
            print('skipped for now:', artist, e)
            time.sleep(5)
            continue
        taste[artist] = entry
        if n % 25 == 24:
            save('taste.json', taste)
            print(n + 1, 'of', len(new), flush=True)
    for artist, rs in shop.items():
        if artist in taste: taste[artist]['genres'] = sorted({r['genre'] for r in rs})
    save('taste.json', taste)
    return taste


def candidates(taste):
    score, why, own = collections.defaultdict(lambda: collections.Counter()), collections.defaultdict(list), {}
    size = collections.Counter(g for e in taste.values() for g in e.get('genres', []))
    for artist, e in taste.items():
        for g in e.get('genres', []):
            if g not in GENRES: continue
            for rank, i in enumerate(e['near']):
                score[i][g] += (1 - rank / NEAR / 1.5) / len(e['genres'])
            if e['id']:
                score[e['id']][g] += 2
                own[e['id']] = artist
        for i in e['near']: why[i].append(artist)
    out = []
    for x in get('https://api.listenbrainz.org/1/explore/fresh-releases/', days=DAYS, past='true', future='false',
                 sort='release_date')['payload']['releases']:
        if x.get('release_group_primary_type') != 'Album' or x.get('release_group_secondary_type'): continue
        if len(x['artist_mbids']) > 3 or not x['artist_mbids'] or re.search(BAD, x['release_name'], re.I): continue
        best = max(x['artist_mbids'][:1], key=lambda i: sum(score[i].values()) if i in score else 0)
        if best not in score: continue
        s = score[best]
        out.append(dict(artist=x['artist_credit_name'], title=x['release_name'], date=x['release_date'], score=round(sum(s.values()), 2),
                        genre=s.most_common(1)[0][0], sure=round(s.most_common(1)[0][1] / sum(s.values()), 2),
                        inShop=best in own, like=why[best][:4]))
    seen = {}
    for x in sorted(out, key=lambda x: -x['score']): seen.setdefault((plain(x['artist']), plain(x['title'])), x)
    return list(seen.values())


BAD = (r'\b(live|deluxe|remaster|remix|anniversary|edition|best of|greatest hits|collection|anthology|soundtrack|score|'
       r'christmas|holiday|noel|xmas|demos?|sessions|outtakes|karaoke|tribute|instrumentals?|box set|expanded|reissue|unreleased|rarities|'
       r'bootleg|complete|b-sides|vol(ume)?\.? ?\d+)\b')
NOT_OURS = r'children|comedy|spoken|fitness|holiday|christmas|karaoke|opera'


def on_apple(x, today):
    time.sleep(3.1)
    for a in fetch('https://itunes.apple.com/search?' + urllib.parse.urlencode(
            dict(term=f"{x['artist']} {x['title']}", entity='album', limit=10, country='US'))).get('results', []):
        if not (alike(a.get('artistName'), x['artist']) and plain(a.get('collectionName', '')) == plain(x['title'])): continue
        out = datetime.date.fromisoformat(a['releaseDate'][:10])
        if not 0 <= (today - out).days <= DAYS + 7 or a.get('trackCount', 0) < 6: continue
        if re.search(NOT_OURS, a.get('primaryGenreName', ''), re.I) or re.search(BAD, a['collectionName'], re.I): continue
        return a


# What Apple calls music that belongs in each of our genres.
FITS = {'Jazz': 'jazz', 'Fusion': 'jazz|fusion', 'City pop': 'j-pop|pop|jazz', 'Soul': 'r&b|soul|neo', 'Funk': 'funk|soul|r&b|disco|afro',
        'Hip hop': 'hip-hop|rap', 'Bossa nova': 'mpb|bossa|latin|brazil|samba', 'Folk': 'folk|singer|americana|alternative',
        'Rock': 'rock|alternative|indie', 'Electronic': 'electro|dance|house|techno|ambient|downtempo', 'Dream pop': 'alternative|indie|rock|pop|shoegaze',
        'Ambient': 'ambient|electro|new age|classical', 'Trip hop': 'electro|downtempo|trip|ambient|alternative',
        'Pop': 'pop', 'Indie & alternative': 'alternative|indie|rock', 'Singer-songwriter': 'singer|folk|pop', 'Punk & new wave': 'rock|alternative|punk',
        'Disco & dance': 'dance|disco|electro|pop', 'R&B': 'r&b|soul', 'World & Celtic': 'world|celtic|folk|latin|african', 'Americana & country': 'country|americana|folk',
        'Reggae & dub': 'reggae', 'Latin & salsa': 'latin|salsa', 'Blues': 'blues', 'Brazilian': 'brazil|mpb|latin', 'Afrobeat & highlife': 'afro|world|african'}


def from_shop(catalog, today):
    """Second source: the newest albums of the shop's own artists, straight from Apple (no matching needed)."""
    shop = {}
    for r in catalog:
        if not r.get('seasonOnly') and r.get('appleID'): shop.setdefault(r['artist'], r)
    ids, out = {}, []
    rows = list(shop.values())
    for i in range(0, len(rows), 100):
        try:
            for a in fetch('https://itunes.apple.com/lookup?id=' + ','.join(r['appleID'] for r in rows[i:i + 100]) + '&country=us').get('results', []):
                ids[str(a['collectionId'])] = a.get('artistId')
        except Stop as e: print('Apple:', e)
    for r in rows:
        aid = ids.get(str(r['appleID']))
        if not aid: continue
        time.sleep(1.5)
        try:
            res = fetch(f'https://itunes.apple.com/lookup?id={aid}&entity=album&sort=recent&limit=6&country=us').get('results', [])
        except Stop as e:
            print('Apple:', e); time.sleep(30); continue
        for a in res:
            if a.get('wrapperType') != 'collection' or not a.get('releaseDate'): continue
            age = (today - datetime.date.fromisoformat(a['releaseDate'][:10])).days
            if not 0 <= age <= 60 or a.get('trackCount', 0) < 6: continue
            if re.search(NOT_OURS, a.get('primaryGenreName', ''), re.I) or re.search(BAD, a['collectionName'], re.I): continue
            out.append(dict(artist=a['artistName'], title=a['collectionName'], date=a['releaseDate'][:10], score=3.0, genre=r['genre'], sure=1.0,
                            inShop=True, like=[], appleID=str(a['collectionId']), appleGenre=a.get('primaryGenreName'),
                            artwork=a['artworkUrl100'].replace('100x100', '{w}x{h}')))
    return out


def fits(x):
    """Artists in the shop are in. Others need enough of the shop's artists leading to them, or Apple agreeing on the genre."""
    if x['inShop'] or x['score'] >= 1.3: return True
    return x['score'] >= 0.5 and bool(re.search(FITS.get(x['genre'], '$^'), x['appleGenre'] or '', re.I))


def find(book, catalog, today, recent=None):
    """Adds new albums to the book. With recent, only those out in the last so many days (the nightly look between weekly plans)."""
    taste = learn(catalog)
    ours = {(plain(r['artist']), plain(r['title'])) for r in catalog if not r.get('released')}
    known = {(plain(a['artist']), plain(a['title'])) for a in book['albums'] + book['cut']}
    artists = {plain(a['artist']) for a in book['albums'] if not expired(a, today)}
    pool = [x for x in candidates(taste) if (plain(x['artist']), plain(x['title'])) not in ours | known and plain(x['artist']) not in artists]
    if recent: pool = [x for x in pool if (today - datetime.date.fromisoformat(x['date'])).days <= recent]
    print(len(taste), 'shop artists;', len(pool), 'albums to check')
    direct = [x for x in from_shop(catalog, today) if (plain(x['artist']), plain(x['title'])) not in ours | known
              and not (recent and (today - datetime.date.fromisoformat(x['date'])).days > recent)]
    print(len(direct), 'new albums by shop artists')
    tried, count, new = 0, collections.Counter(), []
    for x in pool:
        if tried >= (150 if recent else 500): break
        if count[x['genre']] >= MOST or plain(x['artist']) in artists: continue
        tried += 1
        try: a = on_apple(x, today)
        except Stop as e:
            print('Apple:', e)
            time.sleep(60)
            continue
        if not a: continue
        x = dict(x, artist=a['artistName'], title=a['collectionName'], date=a['releaseDate'][:10], appleID=str(a['collectionId']),
                 appleGenre=a.get('primaryGenreName'), artwork=a['artworkUrl100'].replace('100x100', '{w}x{h}'))
        if not fits(x) or any(b['appleID'] == x['appleID'] for b in book['albums'] + book['cut']): continue
        count[x['genre']] += 1
        artists.add(plain(x['artist']))
        new.append(x)
    seen = {x['appleID'] for x in new} | {b['appleID'] for b in book['albums'] + book['cut']}
    for x in sorted(direct, key=lambda x: x['date'], reverse=True):
        if x['appleID'] in seen or count[x['genre']] >= MOST * 2: continue
        seen.add(x['appleID']); count[x['genre']] += 1; new.append(x)
    add(book, new)
    return len(new)


def add(book, new):
    """Gives albums their songs and ids."""
    for i in range(0, len(new), 10):
        _, songs = apple([x['appleID'] for x in new[i:i + 10]])
        time.sleep(3.1)
        for x in new[i:i + 10]:
            if len(songs.get(x['appleID'], [])) < 5: continue
            top = max([8999] + [a['id'] for a in book['albums']])
            book['albums'].append(dict(id=top + 1, artist=x['artist'], title=x['title'], genre=x['genre'], date=x['date'], score=x['score'],
                                       appleID=x['appleID'], artwork=x['artwork'], tracks=songs[x['appleID']], days=[]))


def expired(a, today):
    return (today - datetime.date.fromisoformat(a['date'])).days > DAYS


def plan(book, start):
    """Seven days from start, 12 albums each. The newer an album, the sooner and the more often it is in: out under 3 days it is in 5 days
    of the week, under a week 3, under three weeks 2, older 1 (the ones that have been in the crate least first). No album twice in a day."""
    for a in book['albums']: a['days'] = [d for d in a['days'] if d < str(start)]
    age = lambda a: (start - datetime.date.fromisoformat(a['date'])).days
    live = sorted((a for a in book['albums'] if not expired(a, start)), key=lambda a: (max(a['days'], default=''), -a['score']))
    count, week, extra = collections.Counter(), [], []
    for a in live:
        (week if count[a['genre']] < MOST else extra).append(a)
        count[a['genre']] += 1
    week = week + extra
    fresh = sorted((a for a in week if age(a) < 21), key=lambda a: (a['date'], a['score']), reverse=True)
    rest = [a for a in week if age(a) >= 21]
    times = lambda a: 5 if age(a) < 3 else 3 if age(a) < 7 else 2
    days = [str(start + datetime.timedelta(n)) for n in range(7)]
    placed = {d: [] for d in days}
    def put(a, soonest):
        open_days = [d for d in days if a not in placed[d] and len(placed[d]) < 12]
        if not open_days: return False
        placed[min(open_days, key=(lambda d: d) if soonest else (lambda d: (len(placed[d]), d)))].append(a)
        return True
    for a in fresh: put(a, True)                      # the newest come in on the first days
    for n in range(1, 5):
        for a in fresh:
            if times(a) > n: put(a, False)
    for a in rest: put(a, False)
    for d in days:
        for a in sorted(rest + fresh, key=lambda a: (len(a['days']), -len(a['date']), a['id'])):    # short of 12: bring back the least shown
            if len(placed[d]) >= 12: break
            if a not in placed[d]: placed[d].append(a)
        for a in placed[d]: a['days'].append(d)
    print(len({a['id'] for d in days for a in placed[d]}), 'albums this week,', len([a for a in fresh if age(a) < 7]), 'out in the last 7 days')


def squeeze(book, new, today):
    """New albums in the middle of a week: in on each day left (up to 4), each taking the place of the oldest album of that day."""
    left = sorted({d for a in book['albums'] for d in a['days'] if d >= str(today)})
    for a in sorted(new, key=lambda a: a['date'], reverse=True):
        for d in left[:4]:
            day = [b for b in book['albums'] if d in b['days'] and b is not a]
            if len(day) >= 12:
                old = min(day, key=lambda b: (b['date'], b['id']))
                old['days'].remove(d)
            a['days'].append(d)
        print('added mid-week:', a['artist'], '-', a['title'])


def publish(book, catalog, today):
    """Into catalog.json. Past ones stay on the list, out of the crates, for people who saved them.
    Anything that looks AI-made or a fake upload is taken out first (ai.py)."""
    for why in ai.audit(book, catalog).items(): print('left out:', *why)
    by = {r['id']: r for r in catalog}
    for a in book['albums']:
        r = by.setdefault(a['id'], dict(id=a['id']))
        r.update(artist=a['artist'], title=a['title'], year=int(a['date'][:4]), genre=a['genre'], note='', tracks=a['tracks'], appleID=a['appleID'],
                 artwork=a['artwork'], seasonOnly=True, released=a['date'], newOn=[d for d in a['days'] if d >= str(today - datetime.timedelta(14))])
    save('catalog.json', list(by.values()))


def main():
    """python3 releases.py [plan]: "plan" lays out a new week without looking for albums."""
    today = datetime.date.today()
    catalog, book = load('catalog.json', []), load('new-releases.json', {'cut': [], 'albums': []})
    if 'due' in sys.argv:
        # GitHub starts the nightly run at uneven hours, so "Friday" can be missed: plan again when the last plan is over instead.
        last = max((d for a in book['albums'] for d in a['days']), default='')
        if last > str(today):
            # The week is planned. Still look for albums out in the last 10 days and put the new ones into the days that are left.
            before = {a['id'] for a in book['albums']}
            find(book, catalog, today, recent=10)
            squeeze(book, [a for a in book['albums'] if a['id'] not in before], today)
            save('new-releases.json', book)
            publish(book, catalog, today)
            return
    if 'plan' not in sys.argv: find(book, catalog, today)
    for why in ai.audit(book, catalog).items(): print('left out:', *why)      # before planning, so no day is short
    plan(book, today)
    save('new-releases.json', book)
    publish(book, catalog, today)


if __name__ == '__main__':
    main()
