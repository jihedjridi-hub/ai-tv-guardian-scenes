"""Clues in subtitles that a scene may need hiding.

Hearing-impaired (SDH) subtitles describe sounds in brackets, e.g. "[moaning]", "(breathing heavily)".
Those are the strongest clues, because sex scenes often have little dialogue. Dialogue phrases are
weaker clues. Each clue has a category and a weight (0-100). Weights were set by hand and must be
tuned against marked test films (see README: accuracy).
"""
import re

# (category, weight, pattern) — patterns match inside sound descriptions [..] / (..)
SOUND_CLUES: list[tuple[str, int, str]] = [
    ("sexual_activity", 90, r"\b(moan|moaning|moans|groan(s|ing)? (of )?pleasure|orgasm|climax(es|ing)?)\b"),
    # panting / heavy breathing also happens when running or scared: needs a second clue to count
    ("sexual_activity", 60, r"\b(panting|pants|breathing heavily|heavy breathing)\b"),
    ("sexual_activity", 80, r"\bgasping (in )?pleasure\b"),
    ("sexual_activity", 85, r"\b(bed (creaking|squeaking|creaks|squeaks)|headboard (banging|thumping))\b"),
    ("sexual_activity", 90, r"\b(having sex|sex noises|sexual (moaning|noises))\b"),
    ("suggestive", 55, r"\b(kissing|kisses|passionate(ly)? kiss|making out|smooch(ing)?)\b"),
    ("suggestive", 45, r"\b(sighs? (contentedly|with pleasure)|giggl(es|ing) (flirtatiously|seductively))\b"),
    ("suggestive", 50, r"\b(zipper|unzips?|unbuttoning|clothes rustling|undress(es|ing)?)\b"),
    ("nudity", 60, r"\b(naked|nude|topless)\b"),
    ("violence", 60, r"\b(gunshots?|gunfire|punch(es|ing)?|stabb(ed|ing)|screaming in pain|bones? crack(s|ing)?)\b"),
    ("horror", 50, r"\b(screams?|screaming|shrieks?|growl(s|ing)?)\b"),
]

# Phrases in spoken lines (weaker; need support from other clues to trigger)
DIALOGUE_CLUES: list[tuple[str, int, str]] = [
    ("sexual_activity", 45, r"\b(have sex|sleep with (me|you|him|her)|make love|in bed with)\b"),
    ("suggestive", 35, r"\b(take (it|your clothes|your shirt|this) off|get undressed|kiss me|you look so (hot|sexy)|sexy)\b"),
    ("nudity", 40, r"\b(you'?re naked|get naked|no clothes)\b"),
    ("drugs", 40, r"\b(cocaine|heroin|get high|smoke (a )?joint|snort)\b"),
]

_SOUND = re.compile(r"[\[\(]([^\]\)]{2,80})[\]\)]")
_COMPILED_SOUND = [(c, w, re.compile(p, re.I)) for c, w, p in SOUND_CLUES]
_COMPILED_DIALOGUE = [(c, w, re.compile(p, re.I)) for c, w, p in DIALOGUE_CLUES]


def clues(text: str) -> list[tuple[str, int, str]]:
    """Returns (category, weight, matched text) for one subtitle line."""
    found: list[tuple[str, int, str]] = []
    sounds = _SOUND.findall(text)
    for s in sounds:
        for cat, w, rx in _COMPILED_SOUND:
            if m := rx.search(s):
                found.append((cat, w, m.group(0)))
    spoken = _SOUND.sub(" ", text)
    for cat, w, rx in _COMPILED_DIALOGUE:
        if m := rx.search(spoken):
            found.append((cat, w, m.group(0)))
    return found


def looks_like_sdh(cues_text: list[str]) -> bool:
    """True when the file describes sounds (needed for good results)."""
    tagged = sum(1 for t in cues_text if _SOUND.search(t))
    return len(cues_text) > 0 and tagged / len(cues_text) >= 0.03
