"""Turns subtitle clues into time ranges to hide."""
from dataclasses import dataclass, field

from sceneai import lexicon
from sceneai.srt import Cue


@dataclass
class Scene:
    start_ms: int
    end_ms: int
    category: str
    score: int  # 0-100, how sure we are
    evidence: list[str] = field(default_factory=list)

    @property
    def severity(self) -> str:
        return "high" if self.score >= 75 else "medium" if self.score >= 50 else "low"


@dataclass
class Settings:
    pad_before_ms: int = 20_000   # sex scenes start before the first sound clue
    pad_after_ms: int = 10_000
    merge_gap_ms: int = 45_000    # clues closer than this belong to one scene
    min_score: int = 50           # below this a range is dropped
    min_score_by_category: dict = field(default_factory=lambda: {"sexual_activity": 65})
    min_scene_ms: int = 15_000


def find_scenes(cues: list[Cue], s: Settings | None = None) -> list[Scene]:
    s = s or Settings()
    hits: dict[str, list[tuple[int, int, int, str]]] = {}
    for c in cues:
        for cat, w, text in lexicon.clues(c.text):
            hits.setdefault(cat, []).append((c.start_ms, c.end_ms, w, text))

    scenes: list[Scene] = []
    for cat, items in hits.items():
        items.sort()
        group: list[tuple[int, int, int, str]] = []
        for it in items + [None]:
            if it is not None and (not group or it[0] - group[-1][1] <= s.merge_gap_ms):
                group.append(it)
                continue
            if group:
                scenes.append(_score(cat, group, s))
            group = [it] if it is not None else []

    kept = [sc for sc in scenes if sc.score >= max(s.min_score, s.min_score_by_category.get(sc.category, 0))]
    # sexual activity covers suggestive/nudity ranges it overlaps
    strong = [sc for sc in kept if sc.category == "sexual_activity"]
    kept = [sc for sc in kept if sc.category == "sexual_activity" or not any(
        sc.category in ("suggestive", "nudity") and sc.start_ms < x.end_ms and x.start_ms < sc.end_ms for x in strong)]
    return sorted(kept, key=lambda x: x.start_ms)


def _score(cat: str, group: list[tuple[int, int, int, str]], s: Settings) -> Scene:
    weights = sorted((g[2] for g in group), reverse=True)
    # strongest clue + diminishing support from the others, capped at 99
    score = min(99, weights[0] + sum(w * 0.25 for w in weights[1:4]))
    start = max(0, group[0][0] - s.pad_before_ms)
    end = group[-1][1] + s.pad_after_ms
    if end - start < s.min_scene_ms:
        end = start + s.min_scene_ms
    return Scene(start, end, cat, int(score), [g[3] for g in group][:8])
