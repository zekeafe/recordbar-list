"""Runs every night on GitHub.
1. Adds records from catalog-pools.json to catalog.json, getting tracklists from Apple's public catalog.
2. Checks that matched YouTube videos still play.
3. Spends up to 100 YouTube searches finding official videos for the rest.
The app reads catalog.json. state.json remembers what has been searched. The key comes from YOUTUBE_API_KEY."""
import datetime, html, json, os, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

os.chdir(os.path.dirname(os.path.abspath(__file__)))
KEY = os.environ.get('YOUTUBE_API_KEY', '').strip()
SEARCHES = int(os.environ.get('SEARCHES', '100'))
used = 0


class Stop(Exception):
    pass


def load(name, default):
    return json.load(open(name, encoding='utf-8')) if os.path.exists(name) else default


def save(name, data):
    with open(name + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(name + '.tmp', name)


def fetch(url, headers={}):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 2:
                try: why = json.load(e)['error']['message']
                except Exception: why = ''
                raise Stop(f'error {e.code} {re.sub("<.*?>", "", why)[:150]}')
        except (OSError, ValueError):
            if attempt == 2: raise Stop('no connection')
        time.sleep(5 * (attempt + 1))


def youtube(path, **q):
    if not KEY: raise Stop('no YOUTUBE_API_KEY secret yet')
    return fetch(f'https://www.googleapis.com/youtube/v3/{path}?' + urllib.parse.urlencode(q), {'X-goog-api-key': KEY})


def plain(t):
    t = unicodedata.normalize('NFKD', html.unescape(t).lower()).replace('&', 'and')
    return re.sub(r'[^a-z0-9぀-ヿ一-鿿]', '', t)


def short(t):
    """A song's name without "(Remastered 2006)" and the like."""
    return re.sub(r'\s*[\(\[][^)\]]*(remaster|mono|stereo|version|edition)[^)\]]*[\)\]]|\s+-\s+.*remaster.*$', '', t, flags=re.I)


def alike(a, b):
    a, b = plain(a or ''), plain(b or '')
    return bool(a and b) and (a in b or b in a)


# ---- 1. Records and tracklists

def same(a, b):
    """The same album, even if one list says "Velvet Underground" and the other "The Velvet Underground & Nico"."""
    x, y = plain(a['artist']), plain(b['artist'])
    t, u = plain(re.sub(r'^the ', '', a['title'], flags=re.I)), plain(re.sub(r'^the ', '', b['title'], flags=re.I))
    return t == u and x and y and (x in y or y in x)


def apple(ids):
    """Apple's albums and their songs, for up to 15 album IDs at once."""
    d = fetch('https://itunes.apple.com/lookup?' + urllib.parse.urlencode(
        dict(id=','.join(ids), entity='song', limit=200, country='US'))).get('results', [])
    albums = {str(x['collectionId']): x for x in d if x.get('wrapperType') == 'collection'}
    songs = {}
    for x in d:
        if x.get('kind') == 'song' and x.get('trackTimeMillis'):
            songs.setdefault(str(x['collectionId']), []).append(x)
    return albums, {k: [{'title': x['trackName'], 'seconds': round(x['trackTimeMillis'] / 1000)}
                        for x in sorted(v, key=lambda x: (x.get('discNumber', 1), x.get('trackNumber', 0)))]
                    for k, v in songs.items()}


def add_pool(catalog):
    by_title = {}
    for r in catalog: by_title.setdefault(plain(re.sub(r'^the ', '', r['title'], flags=re.I)), []).append(r)
    ids = {r['id'] for r in catalog}
    todo, ready, waiting, held = [], [], 0, []
    for p in load('catalog-pools.json', []):
        twins = by_title.setdefault(plain(re.sub(r'^the ', '', p['title'], flags=re.I)), [])
        have = next((r for r in twins if same(r, p)), None)
        if have:
            # Already in the list, with its own tracklist. Its appleID could be another edition, so that's left out.
            for k in ('artwork', 'tier'):
                if p.get(k) and not have.get(k): have[k] = p[k]
            continue
        if p['id'] in ids:
            print('skipped, id already used:', p['id'], p['title'])
            continue
        r = {'id': p['id'], 'artist': p['artist'], 'title': p['title'], 'year': p['year'], 'genre': p['genre'],
             'note': p.get('note') or '', 'tracks': p.get('tracks') or []}
        for k in ('appleID', 'artwork', 'tier', 'seasons', 'seasonOnly'):
            if p.get(k): r[k] = p[k]
        ids.add(r['id'])
        twins.append(r)
        ready.append(r)
        if not r['tracks'] and r.get('appleID'): todo.append(r)
    why = {}
    for i in range(0, len(todo), 15):
        batch = todo[i:i + 15]
        try:
            albums, songs = apple([r['appleID'] for r in batch])
        except Stop as e:
            print('tracklists stopped:', e)
            break
        for r in batch:
            a = albums.get(r['appleID'], {})
            if alike(a.get('collectionName'), r['title']) and alike(a.get('artistName'), r['artist']):
                r['tracks'] = songs.get(r['appleID'], [])
            else:
                why[r['id']] = f"Apple has: {a.get('artistName')} - {a.get('collectionName')}" if a else 'Apple has no such album ID'
        time.sleep(3.2)         # Apple allows about 20 a minute
    for r in ready:
        if r['tracks']: catalog.append(r)
        else:
            waiting += 1
            held.append(dict(id=r['id'], artist=r['artist'], title=r['title'], genre=r['genre'], appleID=r.get('appleID'),
                             reason=why.get(r['id'], 'Apple returned no songs (or was not asked yet)')))
    # Records taken out of the shop by hand (their songs are another album's, say). They stay in catalog.json, marked
    # "held", so a shelf or Set aside that has one keeps it; the app leaves them out of the crates. Delete the mark to bring one back.
    held += [dict(id=r['id'], artist=r['artist'], title=r['title'], genre=r['genre'], appleID=r.get('appleID'), reason=r['held'])
             for r in catalog if r.get('held')]
    save('heldback.json', held)
    return waiting


GENRES = ['Jazz', 'City pop', 'Fusion', 'Soul', 'Funk', 'Hip hop', 'Bossa nova',
          'Folk', 'Rock', 'Electronic', 'Ambient', 'Dream pop', 'Trip hop',
          # December 2026: new genres, at the end so the others keep their picks. Off in the app until someone turns them on.
          'Reggae & dub', 'Afrobeat & highlife', 'Latin & salsa', 'Brazilian', 'Blues',
          'Soundtracks & library', 'Psych & krautrock', 'Gospel', 'Jazz-funk & boogie',
          # December 19: broader genres, off in the app until turned on
          'Americana & country', 'Pop', 'Indie & alternative', 'Singer-songwriter', 'Punk & new wave',
          'Disco & dance', 'R&B', 'Classical & modern classical', 'World & Celtic']


def mix(x):
    h = (x + 0x9E3779B9) & 0xffffffff
    h = ((h ^ h >> 16) * 0x85EBCA6B) & 0xffffffff
    h = ((h ^ h >> 13) * 0xC2B2AE35) & 0xffffffff
    return h ^ h >> 16


def season(day):
    md = (day.month, day.day)
    if (11, 27) <= md <= (12, 25): return 'holiday'
    if md >= (12, 26) or md[0] <= 2: return 'winter'


def new_releases(catalog, day):
    """The records in New Releases on a day: the newest day's on the list by then, up to two weeks back."""
    dated = [(datetime.date.fromisoformat(d), r['id']) for r in catalog for d in r.get('newOn') or []]
    dated = [(d, i) for d, i in dated if 0 <= (day - d).days < 14]
    last = max((d for d, _ in dated), default=None)
    return [i for d, i in dated if d == last]


def crates(catalog, until):
    """The app's crates, day by day: {date: [[ids], ...]} in shop order. The same picks as DailyCrate.swift."""
    def pick(n, ids, d, salt, rank):
        base = mix(mix(d) ^ salt)
        return sorted(ids, key=lambda i: (rank(i), mix(base ^ i), i))[:n]
    tier = {r['id']: r.get('tier') or 'd' for r in catalog}

    def pick_mixed(n, ids, d, salt, rank):
        """A genre crate: about 4 classics, 6 deeper cuts and 2 well-known, best ranked of each; a record that's had its turn lately
        (rank 1,000,000 or more) never fills a place for its kind. Whatever's short comes from the rest. Same as pickMixed in DailyCrate.swift."""
        base = mix(mix(d) ^ salt)
        ordered = sorted(ids, key=lambda i: (rank(i), mix(base ^ i), i))
        want, chosen = {'c': 4, 'd': 6, 'w': 2}, set()
        for i in ordered:
            if rank(i) < 1000000 and want.get(tier[i], 0) > 0:
                want[tier[i]] -= 1
                chosen.add(i)
        for i in ordered:
            if len(chosen) < n: chosen.add(i)
        return [i for i in ordered if i in chosen][:n]
    place = {r['id']: GENRES.index(r['genre']) if r['genre'] in GENRES else 99 for r in catalog}

    def by_genre(list_): return sorted(list_, key=lambda i: place[i])
    ids = [r['id'] for r in catalog if not r.get('seasonOnly')]
    genre = {g: [r['id'] for r in catalog if r['genre'] == g and not r.get('seasonOnly')] for g in GENRES}
    seen_on, featured_on, featured_times, times, out = {}, {}, {}, {}, {}
    season_on, season_times = {}, {}
    epoch, day = datetime.date(1970, 1, 1), datetime.date(2026, 12, 10)
    while day <= until:
        d = (day - epoch).days

        def fresh(i):
            away = d - seen_on[i] if i in seen_on else 99
            late = away == 1 or (i in featured_on and d - featured_on[i] <= len(ids) // 12 // 2)
            return (1000000 if late else 0) + featured_times.get(i, 0) * 10 + max(0, 4 - away)
        featured = pick(12, ids, d, 1, fresh)
        taken = set(featured)
        taken |= set(pick(5, [i for i in ids if i not in taken], d, 2, lambda i: 0))
        today = [by_genre(featured)]
        name = season(day)
        if name:
            of_season = [r['id'] for r in catalog if name in r.get('seasons', [])]
            wait = max(1, len(of_season) // 12 // 2)

            def seasonal(i):
                late = seen_on.get(i) == d - 1 or (i in season_on and d - season_on[i] <= wait)
                return (1000000 if late else 0) + season_times.get(i, 0)
            list_ = pick(12, [i for i in of_season if i not in taken], d, 50, seasonal)
            if list_: today.append(by_genre(list_))
            for i in list_:
                season_on[i] = d
                season_times[i] = season_times.get(i, 0) + 1
            taken |= set(list_)
        new = new_releases(catalog, day)
        if new: today.append(by_genre(new))
        for k, g in enumerate(GENRES):
            wait = max(1, len(genre[g]) // 12 // 2)

            def turn(i):
                if i in seen_on and d - seen_on[i] <= wait: return 1000000 - (d - seen_on[i])
                return times.get(i, 0)
            today.append(pick_mixed(12, [i for i in genre[g] if i not in taken], d, 100 + k, turn))
        for i in featured:
            featured_on[i] = d
            featured_times[i] = featured_times.get(i, 0) + 1
        for c in today:
            for i in c:
                seen_on[i] = d
                times[i] = times.get(i, 0) + 1
        out[day] = today
        day += datetime.timedelta(1)
    return out


def in_order(catalog):
    """What to search first: the shop from front to back (Featured, the season, New Releases, then the genres) for today,
    then the next day and so on for two weeks, then everything else."""
    today = datetime.date.today()
    by_id = {r['id']: r for r in catalog}
    soon = [by_id[i] for day, shop in crates(catalog, today + datetime.timedelta(14)).items() if day >= today
            for crate in shop for i in crate]
    return list({r['id']: r for r in soon + catalog}.values())


# ---- 2 and 3. YouTube

def details(ids):
    out = {}
    ids = sorted(set(ids))
    for i in range(0, len(ids), 50):
        for v in youtube('videos', part='contentDetails,status,snippet', id=','.join(ids[i:i + 50]), maxResults=50).get('items', []):
            c, s = v['contentDetails'], v['snippet']
            m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', c.get('duration', ''))
            area = c.get('regionRestriction', {})
            out[v['id']] = dict(
                title=html.unescape(s['title']), channel=s['channelTitle'], about=s.get('description', '')[:400],
                seconds=sum(int(a or 0) * b for a, b in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0,
                plays=bool(v['status'].get('embeddable')) and 'US' not in area.get('blocked', [])
                      and ('allowed' not in area or 'US' in area['allowed']))
    return out


def search(q, kind, count):
    global used
    if used >= SEARCHES: raise Stop('reached the nightly number of searches')
    used += 1
    found = youtube('search', part='snippet', type=kind, maxResults=count, q=q).get('items', [])
    videos = [i['id']['videoId'] for i in found if i['id'].get('videoId')]
    lists = [i['id']['playlistId'] for i in found if i['id'].get('playlistId')]

    def songs(pid):
        try:
            return [i['contentDetails']['videoId'] for i in
                    youtube('playlistItems', part='contentDetails', playlistId=pid, maxResults=50).get('items', [])]
        except Stop:
            return []       # a deleted or private playlist
    with ThreadPoolExecutor(6) as ex:
        for ids in ex.map(songs, lists): videos += ids
    return videos


LIVE = re.compile(r'\blive\b|demo|karaoke|remix', re.I)


def pick(record, track, pool):
    """The official video for a song: right name, about the right length, on the artist's own or YouTube's "Topic" channel."""
    best = None
    names = {plain(track['title']), plain(short(track['title']))} - {''}
    for i, v in pool.items():
        if not v['plays'] or not (v['channel'].endswith(' - Topic') or plain(record['artist']) in plain(v['channel'])): continue
        b = plain(v['title'])
        if not any(a == b or a == plain(short(v['title'])) or (len(a) > 3 and a in b) for a in names): continue
        if LIVE.search(v['title']) and not LIVE.search(track['title']): continue
        album = plain(re.sub(r'\(.*?\)', '', record['title'])) in plain(v['about'])
        artist = plain(record['artist'].split(' & ')[0])[:8]
        if not album and artist not in plain(v['channel']): continue
        off = abs(v['seconds'] - track['seconds'])
        if off > (20 if album else 8): continue
        score = (album, v['channel'].endswith(' - Topic'), -off)
        if best is None or score > best[0]: best = (score, i)
    return best and best[1]


def fill(record, entry, videos):
    pool = details(videos)
    entry['songs'] = [have or pick(record, t, pool) for have, t in zip(entry['songs'], record['tracks'])]


def publish(record, entry):
    if len(record['tracks']) > 1 and all(entry['songs']) and not record.get('youtubeSongs'):
        record['youtubeSongs'] = list(entry['songs'])
        return True


def check(catalog, state):
    """Drop videos that were taken down, so the next search replaces them."""
    ids = [i for r in catalog for i in r.get('youtubeSongs', [])]
    if not ids: return
    good = {i for i, v in details(ids).items() if v['plays']}
    bad = set(ids) - good
    if len(bad) > len(set(ids)) * 0.2:
        print('too many missing videos to be true, leaving them alone:', len(bad))
        return
    for r in catalog:
        if bad & set(r.get('youtubeSongs', [])):
            e = state.setdefault(str(r['id']), {})
            e['songs'] = [None if i in bad else i for i in r.pop('youtubeSongs')]
            e['tried'] = []
            e.setdefault('searched', True)
            print('lost a video:', r['artist'], '-', r['title'])


def main():
    catalog, state, new = load('catalog.json', []), load('state.json', {}), []
    waiting = add_pool(catalog)
    save('catalog.json', catalog)
    for r in catalog:
        e = state.setdefault(str(r['id']), {})
        if r.get('youtubeSongs') and len(r['youtubeSongs']) == len(r['tracks']):
            e['songs'] = list(r['youtubeSongs'])
        elif len(e.get('songs', [])) != len(r['tracks']):
            e['songs'] = [None] * len(r['tracks'])
            e['tried'] = []
        e.setdefault('tried', [])
    why = 'nothing left to search'
    try:
        check(catalog, state)
        for r in in_order(catalog):                     # every record once
            e = state[str(r['id'])]
            if e.get('searched') or all(e['songs']): continue
            fill(r, e, search(f"{r['artist']} {r['title']} full album", 'video,playlist', 20))
            e['searched'] = True
            if publish(r, e): new.append(f"{r['artist']} - {r['title']}")
            save('state.json', state); save('catalog.json', catalog)
        for r in sorted(catalog, key=lambda r: state[str(r['id'])]['songs'].count(None)):   # then the missing songs
            e = state[str(r['id'])]
            if len(r['tracks']) < 2: continue
            for k, t in enumerate(r['tracks']):
                if e['songs'][k] or k in e['tried']: continue
                fill(r, e, search(f"{r['artist']} {short(t['title'])}", 'video', 10))
                e['tried'].append(k)
                if publish(r, e): new.append(f"{r['artist']} - {r['title']}")
                save('state.json', state); save('catalog.json', catalog)
    except Stop as e:
        why = str(e)
    for r in catalog: publish(r, state[str(r['id'])])
    save('state.json', state)
    save('catalog.json', catalog)
    on = sum(bool(r.get('youtubeSongs') or r.get('youtubeID')) for r in catalog)
    print(f"{datetime.date.today()}: {used} searches, stopped: {why}. {len(new)} new records on YouTube. "
          f"{on} of {len(catalog)} play in the app. {waiting} waiting for a tracklist.")
    for x in new: print('  +', x)


if __name__ == '__main__':
    main()
