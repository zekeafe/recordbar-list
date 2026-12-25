"""Measures each song's own tempo and loudness from its 30-second Apple Music preview, so the app's radio stations can
judge a song by how it actually sounds and not by its album's genre.

    python3 audio.py [minutes]

Writes audio.json: { "<record id>": [ [bpm, loudness_db, onsets_per_sec] or null for each track, in tracklist order ] }.
Free to run: Apple's public lookup + previews, ffmpeg and librosa on the runner. Safe to stop at any time; it picks up where it left off."""
import concurrent.futures, json, os, subprocess, sys, tempfile, threading, time, unicodedata, urllib.request, urllib.parse

OUT = "audio.json"
START = time.time()
BUDGET = float(sys.argv[1]) * 60 if len(sys.argv) > 1 else 600


def norm(s):
    s = unicodedata.normalize("NFKD", s).lower()
    return "".join(ch for ch in s if ch.isalnum())


ERRORS = {}      # what went wrong, counted, so a run that can't work says why


def fail(why):
    ERRORS[why] = ERRORS.get(why, 0) + 1
    if ERRORS[why] <= 3:
        print("problem:", why, flush=True)


def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "recordbar-audio"}), timeout=30) as r:
                return r.read()
        except Exception as e:
            fail("download %s: %s" % (url.split("/")[2], e))
            time.sleep(2 + 3 * k)
    return None


def measure(data):
    import librosa, numpy as np
    with tempfile.TemporaryDirectory() as d:
        src, wav = os.path.join(d, "p.m4a"), os.path.join(d, "p.wav")
        open(src, "wb").write(data)
        done = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "22050", wav], capture_output=True, text=True, timeout=60)
        if done.returncode != 0:
            fail("ffmpeg: " + done.stderr.strip()[:200])
            return None
        y, sr = librosa.load(wav, sr=22050, mono=True)
    if len(y) < sr * 5:
        return None
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo = float(np.atleast_1d(librosa.beat.beat_track(onset_envelope=env, sr=sr)[0])[0])
    while tempo > 170: tempo /= 2          # fold the double and half time guesses into one range
    while tempo < 65: tempo *= 2
    rms = float(np.sqrt(np.mean(y ** 2)))
    db = 20 * np.log10(max(rms, 1e-6))
    onsets = librosa.onset.onset_detect(onset_envelope=env, sr=sr)
    return [round(tempo), round(float(db), 1), round(len(onsets) / (len(y) / sr), 2)]


def album(rec):
    """One record's songs measured: (id, row), where row is None if it should be tried again another night."""
    rid = str(rec["id"])
    raw = get("https://itunes.apple.com/lookup?id=%s&entity=song&country=us" % urllib.parse.quote(str(rec["appleID"])))
    if raw is None:
        return rid, None          # no answer: try again another night, don't count it as done
    try:
        songs = [t for t in json.loads(raw)["results"] if t.get("wrapperType") == "track" and t.get("previewUrl")]
    except Exception as e:
        fail("lookup answer: %s" % e)
        return rid, None
    if not songs:
        return rid, [None] * len(rec["tracks"])      # Apple really has no previews for it
    row = []
    for i, t in enumerate(rec["tracks"]):
        # Match by title, else by position when the lengths agree.
        m = next((s for s in songs if norm(s["trackName"]) == norm(t["title"])), None)
        if not m and len(songs) == len(rec["tracks"]):
            m = next((s for s in songs if s.get("trackNumber") == i + 1), None)
        data = get(m["previewUrl"]) if m else None
        try:
            row.append(measure(data) if data else None)
        except Exception as e:
            fail("measuring: %s: %s" % (type(e).__name__, e))
            row.append(None)
    return rid, (row if any(row) else None)


def save(done):
    json.dump(done, open(OUT + ".tmp", "w"), separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)


def main():
    cat = json.load(open("catalog.json"))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = [r for r in cat if str(r["id"]) not in done and not r.get("held") and r.get("appleID") and r.get("tracks")]
    # What the sound-filtered stations actually play goes first (a record in a station's genre list is worth more the fewer
    # measured records that station has), then the better-known records within that. The rest keep their order.
    guards = {
        "Slow jams": {"R&B", "Soul", "Jazz-funk & boogie"}, "Back porch": {"Americana & country", "Folk"},
        "Kissa": {"Jazz", "Ambient", "Trip hop", "Blues", "Soundtracks & library", "Fusion", "Classical & modern classical", "R&B"},
        "Sunday": {"Soul", "Gospel", "Singer-songwriter", "Americana & country", "Blues", "Jazz"},
        "Skate": {"Punk & new wave", "Rock", "Hip hop"}, "Dance": {"Disco & dance", "Jazz-funk & boogie", "Funk", "Afrobeat & highlife", "City pop", "Electronic"},
        "Workout": {"Hip hop", "Rock", "Electronic", "Punk & new wave", "Funk", "Disco & dance"},
        "Cleaning": {"Soul", "Funk", "Disco & dance", "Pop", "Rock"}, "Cookout": {"Soul", "Funk", "R&B", "Hip hop", "Jazz-funk & boogie", "Disco & dance", "Reggae & dub"},
        "Morning": {"Bossa nova", "Folk", "Ambient", "Brazilian", "Dream pop", "Classical & modern classical", "World & Celtic", "Jazz"},
        "Dinner": {"Jazz", "Soul", "Brazilian", "Bossa nova", "Latin & salsa", "Fusion", "Blues", "World & Celtic"},
    }
    measured = {}
    for r in cat:
        if str(r["id"]) in done:
            for st, g in guards.items():
                if r.get("genre") in g: measured[st] = measured.get(st, 0) + 1
    pop = json.load(open("popularity.json")) if os.path.exists("popularity.json") else {}

    def fame(r):
        return max([x for x in pop.get(str(r["id"]), []) if x] or [0])

    def need(r):
        return sum(1.0 / (1 + measured.get(st, 0)) for st, g in guards.items() if r.get("genre") in g)
    try: fresh = {a.get("id") for a in json.load(open("new-releases.json")).get("albums", []) if isinstance(a, dict)}
    except Exception: fresh = set()
    # The New Releases crate and its radio come first (their records are the least measured), then what the stations play.
    todo.sort(key=lambda r: (r["id"] not in fresh, -round(need(r) * 1000), -fame(r)))
    n = tried = 0
    workers = 4          # the runner's four cores
    # A hard stop, whatever hangs: the run saves what it has and ends.
    threading.Timer(BUDGET + 900, lambda: (save(done), os._exit(0))).start()
    with concurrent.futures.ProcessPoolExecutor(workers) as pool:
        pending, it = set(), iter(todo)
        while True:
            while len(pending) < workers * 2 and time.time() - START < BUDGET:
                rec = next(it, None)
                if rec is None: break
                pending.add(pool.submit(album, rec))
            if not pending: break
            finished, pending = concurrent.futures.wait(pending, timeout=120, return_when=concurrent.futures.FIRST_COMPLETED)
            for f in finished:
                tried += 1
                try: rid, row = f.result()
                except Exception as e:
                    fail("album: %s: %s" % (type(e).__name__, e))
                    continue
                if row is None:
                    if tried >= 12 and n == 0:
                        print("stopping: the first %d records measured nothing" % tried, ERRORS)
                        save(done)
                        os._exit(1)
                    continue
                done[rid] = row
                n += 1
                if n % 20 == 0: save(done)
    save(done)
    print("albums measured this run:", n, "tried:", tried, "total:", len(done), "problems:", ERRORS)


if __name__ == "__main__":
    main()
