# recordbar-list

The album list for the Little Tokyo Record Bar app.

- `catalog.json`: the list the app downloads. Only records with a full tracklist are in it.
- `catalog-pools.json` (optional): more records to add. The nightly job gets their tracklists from Apple's public catalog.
- `match.py`: finds each record's official videos on YouTube. Runs nightly (`.github/workflows/nightly.yml`), up to 100 searches.
- `heldback.json`: records in `catalog-pools.json` that can't be added yet, and why; and records taken out of the shop by hand, which stay in `catalog.json` with a `held` reason (so shelves keep them) until the mark is deleted.
- `new-releases.json`: new albums found by `releases.py` each Friday; `taste.json` is the artists similar to the shop's.
- `spotify.json`: each record's album on Spotify, found by `spotify.py`.
- `popularity.json`: each song's listen count from ListenBrainz (null when unmatched), found by `popularity.py` (new records only, nightly).
- `wiki.json`: each record's English Wikipedia article, found by `wiki.py` (Wikidata by Apple Music ID, then MusicBrainz), only when artist, title and year agree.
- `state.json`: what has been searched so far.

The YouTube key is the repository secret `YOUTUBE_API_KEY`. Never put it in a file.

Records with `seasons` go in that season's crate; `seasonOnly` ones appear nowhere else. The search starts with the records
in the shop today, front to back, so `match.py` repeats the app's picks (DailyCrate.swift). Change both together.

`embed.py` writes `embeddings.bin` (+ `embeddings.json`): one small vector per record from its genre, era, artist, title, note and track titles (and `blurbs.json` if it exists), made with the free all-MiniLM-L6-v2 model. The app downloads it and finds similar records on the phone. Format: `LTRB`, uint32 count, uint32 dim, int32 ids, int8 vectors (unit length x127). Only new or changed records are re-embedded each night.
