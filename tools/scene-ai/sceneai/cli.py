"""Command line:

  sceneai from-file --title "Movie" subs.srt [--publish OUT_DIR]
  sceneai fetch --title "Movie" --year 2003 [--publish OUT_DIR]     (needs OpenSubtitles key)
"""
import argparse
import sys
from pathlib import Path

from sceneai import opensubtitles, pipeline, review


def _report(res: pipeline.Result) -> None:
    print(f"{res.title}: {len(res.scenes)} scenes, hearing-impaired subtitles: {'yes' if res.sdh else 'NO (weak results)'}",
          file=sys.stderr)
    for sc in res.scenes:
        print(f"  {pipeline.mcf.ts(sc.start_ms)} - {pipeline.mcf.ts(sc.end_ms)}  {sc.category} ({sc.score}) "
              f"clues: {', '.join(sc.evidence[:4])}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sceneai")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("from-file")
    f.add_argument("subtitle")
    f.add_argument("--title", required=True)
    f.add_argument("--publish")
    g = sub.add_parser("fetch")
    g.add_argument("--title", required=True)
    g.add_argument("--year", type=int)
    g.add_argument("--publish")
    a = ap.parse_args(argv)

    if a.cmd == "from-file":
        text = Path(a.subtitle).read_text(encoding="utf-8", errors="replace")
    else:
        client = opensubtitles.from_env()
        if client is None:
            print("Set SCENEAI_OPENSUBTITLES_KEY first", file=sys.stderr)
            return 2
        items = client.search(a.title, a.year)
        if not items:
            print("No subtitles found", file=sys.stderr)
            return 1
        text = client.download(items[0]["attributes"]["files"][0]["file_id"])

    res = pipeline.build(a.title, text, review.from_env())
    _report(res)
    if a.publish:
        print(f"Wrote {pipeline.publish(res, Path(a.publish))}", file=sys.stderr)
    else:
        print(res.mcf_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
