"""Measures each song's own tempo and loudness from its 30-second Apple Music preview, so the app's radio stations can
judge a song by how it actually sounds and not by its album's genre.

    python3 audio.py [minutes]

Writes audio.json: { "<record id>": [ [bpm, loudness_db, onsets_per_sec] or null for each track, in tracklist order ] }.
Free to run: Apple's public lookup + previews, ffmpeg and librosa on the runner. Safe to stop at any time; it picks up where it left off."""
import json, os, subprocess, sys, tempfile, time, unicodedata, urllib.request, urllib.parse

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
        done = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "22050", wav], capture_output=True, text=True)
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


def main():
    cat = json.load(open("catalog.json"))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    n = tried = 0
    for rec in cat:
        if time.time() - START > BUDGET:
            break
        rid = str(rec["id"])
        if rid in done or rec.get("held") or not rec.get("appleID") or not rec.get("tracks"):
            continue
        raw = get("https://itunes.apple.com/lookup?id=%s&entity=song&country=us" % urllib.parse.quote(str(rec["appleID"])))
        if raw is None:
            tried += 1
            continue          # no answer: try again another night, don't count it as done
        try:
            songs = [t for t in json.loads(raw)["results"] if t.get("wrapperType") == "track" and t.get("previewUrl")]
        except Exception as e:
            fail("lookup answer: %s" % e)
            continue
        if not songs:
            done[rid] = [None] * len(rec["tracks"])      # Apple really has no previews for it
            continue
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
        tried += 1
        if not any(row):
            # Nothing could be measured on this record: not done, so it's tried again, and a run where nothing works stops early.
            if tried >= 12 and n == 0:
                print("stopping: the first %d records measured nothing" % tried, ERRORS)
                sys.exit(1)
            continue
        done[rid] = row
        n += 1
        if n % 10 == 0:
            json.dump(done, open(OUT, "w"), separators=(",", ":"))
    json.dump(done, open(OUT, "w"), separators=(",", ":"))
    print("albums measured this run:", n, "tried:", tried, "total:", len(done), "problems:", ERRORS)


main()
