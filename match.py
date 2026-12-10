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
    todo, ready, waiting = [], [], 0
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
        for k in ('appleID', 'artwork', 'tier'):
            if p.get(k): r[k] = p[k]
        ids.add(r['id'])
        twins.append(r)
        ready.append(r)
        if not r['tracks'] and r.get('appleID'): todo.append(r)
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
                print('check the appleID:', r['id'], r['artist'], '-', r['title'], '| Apple has:',
                      a.get('artistName'), '-', a.get('collectionName'))
        time.sleep(3.2)         # Apple allows about 20 a minute
    for r in ready:
        if r['tracks']: catalog.append(r)
        else: waiting += 1
    return waiting


def featured(catalog, day):
    """The app's Featured crate for a day (the same shuffle as DailyCrate.swift)."""
    seed = 2166136261
    b = f'crate{day.year}-{day.month}-{day.day}'.encode('utf-16-le')
    for i in range(0, len(b), 2): seed = ((seed ^ (b[i] | b[i + 1] << 8)) * 16777619) & 0xffffffff
    x, p = seed % 2147483646 + 1, list(catalog)
    for i in range(len(p) - 1, 0, -1):
        x = x * 16807 % 2147483647
        j = int(x / 2147483647 * (i + 1))
        p[i], p[j] = p[j], p[i]
    return p[:12]


def in_order(catalog):
    """What to search first: the coming week's Featured crates, then everything else."""
    soon = [r for n in range(8) for r in featured(catalog, datetime.date.today() + datetime.timedelta(n))]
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
