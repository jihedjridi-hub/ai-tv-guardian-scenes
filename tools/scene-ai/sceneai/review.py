"""Optional second opinion from a language model on unclear scenes.

Off unless SCENEAI_LLM_API_KEY is set. Provider-neutral interface; the built-in provider calls
Anthropic's Messages API. Only subtitle text near the scene is sent, never video.
"""
import json
import os
from typing import Protocol

import httpx

from sceneai.finder import Scene
from sceneai.srt import Cue


class Reviewer(Protocol):
    def review(self, title: str, scene: Scene, context: list[Cue]) -> Scene | None: ...


PROMPT = """You help parents hide unsuitable scenes from children. Below are subtitle lines (with
sound descriptions) around a time range in the film "{title}" that a keyword scan flagged as
possible "{category}". Decide if the range most likely shows {category} content a parent of a
young child would want hidden. Reply with JSON only:
{{"keep": true|false, "category": "<one of nudity, sexual_activity, suggestive, violence, gore, horror, drugs, language>", "severity": "low|medium|high"}}

Subtitles:
{lines}"""


class AnthropicReviewer:
    def __init__(self, api_key: str, model: str | None = None):
        self.api_key = api_key
        self.model = model or os.environ.get("SCENEAI_LLM_MODEL", "claude-sonnet-5-5")

    def review(self, title: str, scene: Scene, context: list[Cue]) -> Scene | None:
        lines = "\n".join(f"[{c.start_ms // 1000}s] {c.text}" for c in context)[:6000]
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": self.model, "max_tokens": 200,
                  "messages": [{"role": "user", "content": PROMPT.format(
                      title=title, category=scene.category, lines=lines)}]},
            timeout=60,
        )
        r.raise_for_status()
        text = "".join(b.get("text", "") for b in r.json().get("content", []))
        return apply_verdict(scene, text)


def apply_verdict(scene: Scene, text: str) -> Scene | None:
    """Applies the model's JSON verdict. Unreadable answers keep the scene (fail safe for children)."""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        v = json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        return scene
    if v.get("keep") is False:
        return None
    sev = {"low": 40, "medium": 65, "high": 90}.get(v.get("severity"), scene.score)
    return Scene(scene.start_ms, scene.end_ms, v.get("category") or scene.category, max(scene.score, sev),
                 scene.evidence + ["reviewed"])


def context_for(scene: Scene, cues: list[Cue], margin_ms: int = 30_000) -> list[Cue]:
    return [c for c in cues if scene.start_ms - margin_ms <= c.start_ms <= scene.end_ms + margin_ms]


def from_env() -> Reviewer | None:
    key = os.environ.get("SCENEAI_LLM_API_KEY")
    return AnthropicReviewer(key) if key else None
