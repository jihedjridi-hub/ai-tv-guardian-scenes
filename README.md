# AI TV Guardian – scene lists

Public scene lists used by the AI TV Guardian TV app. Each list says **when** a film has scenes a
parent may want hidden (sexual, suggestive, violence…) and nothing else: no subtitles, no video.

- `index.json` – title → list file (titles are normalised: lowercase, no punctuation)
- `lists/*.mcf` – scene lists in [MovieContentFilter](https://www.moviecontentfilter.com/specification) format
- `titles.txt` – films to process; add a line and the workflow makes the list

Lists are made automatically from hearing-impaired subtitles and can be wrong: scenes with only
music may be missed and times can be a few seconds off. Parents can add scenes on the TV.
