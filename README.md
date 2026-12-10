# recordbar-list

The album list for the Little Tokyo Record Bar app.

- `catalog.json`: the list the app downloads. Only records with a full tracklist are in it.
- `catalog-pools.json` (optional): more records to add. The nightly job gets their tracklists from Apple's public catalog.
- `match.py`: finds each record's official videos on YouTube. Runs nightly (`.github/workflows/nightly.yml`), up to 100 searches.
- `state.json`: what has been searched so far.

The YouTube key is the repository secret `YOUTUBE_API_KEY`. Never put it in a file.
