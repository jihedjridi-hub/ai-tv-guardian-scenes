"""Makes scene lists for titles.txt entries that are not in index.json yet."""
import json
import sys
from pathlib import Path

from sceneai import opensubtitles, pipeline, review

ROOT = Path(__file__).resolve().parent.parent
MAX_PER_RUN = int(sys.argv[1]) if len(sys.argv) > 1 else 5


def wanted():
    for line in (ROOT / "titles.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        title = parts[0]
        year = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        aliases = [a.strip() for a in parts[2].split(";") if a.strip()] if len(parts) > 2 else []
        imdb = parts[3] if len(parts) > 3 and parts[3].startswith("tt") else None
        yield title, year, aliases, imdb


def main() -> int:
    client = opensubtitles.from_env()
    if client is None:
        print("SCENEAI_OPENSUBTITLES_KEY secret is missing", file=sys.stderr)
        return 2
    idx_path = ROOT / "index.json"
    done = set(json.loads(idx_path.read_text())["titles"]) if idx_path.exists() else set()
    reviewer = review.from_env()
    made = 0
    for title, year, aliases, imdb in wanted():
        if pipeline.title_key(title) in done or made >= MAX_PER_RUN:
            continue
        try:
            # try the main title, then the other names, then without the year
            items = client.search(title, imdb_id=imdb) if imdb else []
            for q, y in ([] if items else [(title, year)] + [(a, year) for a in aliases] + [(title, None)]):
                items = client.search(q, y)
                if items:
                    break
            if not items:
                print(f"SKIP {title}: no subtitles found")
                continue
            text = client.download(items[0]["attributes"]["files"][0]["file_id"])
            res = pipeline.build(title, text, reviewer)
            pipeline.publish(res, ROOT, aliases)
            made += 1
            print(f"OK   {title}: {len(res.scenes)} scenes, hearing-impaired: {res.sdh}")
            for sc in res.scenes:
                print(f"       {pipeline.mcf.ts(sc.start_ms)} - {pipeline.mcf.ts(sc.end_ms)} "
                      f"{sc.category} ({sc.score}) {', '.join(sc.evidence[:3])}")
        except Exception as e:  # keep going with the next title
            print(f"FAIL {title}: {e}")
    print(f"Made {made} new lists")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
