# Subtitle AI (scene finder)

Finds likely sexual, suggestive and other unsuitable scenes from a film's **timed subtitles** and writes
a scene list (.mcf) that the TV app downloads automatically by title. It never touches the video.

## How it works
1. Get English hearing-impaired subtitles (they describe sounds: "[moaning]", "[bed creaking]").
2. Look for clues per category (see `sceneai/lexicon.py`), group nearby clues into one scene,
   pad it (20 s before, 10 s after), and score it.
3. Optional: a language model double-checks unclear scenes (set `SCENEAI_LLM_API_KEY`).
4. Publish: `lists/<id>.mcf` + `index.json` in the public scene-list repository.

## Use
```
pip install -e ".[dev]"
sceneai from-file --title "Movie Title" subtitles.srt --publish ../../ai-tv-guardian-scenes
SCENEAI_OPENSUBTITLES_KEY=... sceneai fetch --title "Movie Title" --year 2003 --publish ../../ai-tv-guardian-scenes
```

## Accuracy (be honest with parents)
- Works best when the subtitles describe sounds. Without that, sex scenes with only music give no clue.
- Clues find the middle of a scene; padding covers the start and end, so it hides a bit more than needed.
- Subtitle timing can differ from the streaming version by a few seconds (or more for a different cut).
- Every list should be checked by a person before it is trusted; parents can always add scenes on the TV.

## Sources and terms
OpenSubtitles free API: 5 downloads/day (20 with a free account); commercial use needs a paid plan.
Only scene times and categories are published, never subtitle text.
