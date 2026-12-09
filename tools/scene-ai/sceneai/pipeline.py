"""Subtitles in, scene list out."""
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from sceneai import lexicon, mcf, srt
from sceneai.finder import Scene, Settings, find_scenes
from sceneai.review import Reviewer, context_for


@dataclass
class Result:
    title: str
    scenes: list[Scene]
    sdh: bool
    duration_ms: int
    mcf_text: str


def title_key(title: str) -> str:
    """Same rules as the TV app's TitleKey and the backend's title_key."""
    t = unicodedata.normalize("NFKD", title)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = re.sub(r"[^\w\s]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def build(title: str, subtitle_text: str, reviewer: Reviewer | None = None,
          settings: Settings | None = None) -> Result:
    cues = srt.parse(subtitle_text)
    if not cues:
        raise ValueError("No subtitle lines found")
    scenes = find_scenes(cues, settings)
    if reviewer:
        reviewed = []
        for sc in scenes:
            r = reviewer.review(title, sc, context_for(sc, cues)) if sc.score < 85 else sc
            if r:
                reviewed.append(r)
        scenes = reviewed
    duration = cues[-1].end_ms
    return Result(title, scenes, lexicon.looks_like_sdh([c.text for c in cues]), duration,
                  mcf.write(title, scenes, duration))


def publish(result: Result, out_dir: Path, aliases: list[str] | None = None) -> Path:
    """Writes lists/<hash>.mcf and updates index.json (title_key -> file) for the TV app.

    aliases: other names the streaming app may show (translated titles); they point to the same list.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "lists").mkdir(exist_ok=True)
    key = title_key(result.title)
    name = hashlib.sha256(key.encode()).hexdigest()[:16] + ".mcf"
    path = out_dir / "lists" / name
    path.write_text(result.mcf_text, encoding="utf-8")
    idx_path = out_dir / "index.json"
    idx = json.loads(idx_path.read_text()) if idx_path.exists() else {"version": 1, "titles": {}}
    entry = {"title": result.title, "file": f"lists/{name}", "scenes": len(result.scenes),
             "source": "subtitle-ai", "sdh": result.sdh}
    idx["titles"][key] = entry
    for a in aliases or []:
        if title_key(a) and title_key(a) != key:
            idx["titles"][title_key(a)] = {**entry, "alias_of": result.title}
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return path
