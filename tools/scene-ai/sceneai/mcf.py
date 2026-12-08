"""Writes scene lists in MovieContentFilter format (read by the TV app)."""
from sceneai.finder import Scene


def ts(ms: int) -> str:
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def write(title: str, scenes: list[Scene], duration_ms: int | None = None, source: str = "subtitle-ai") -> str:
    out = ["WEBVTT MovieContentFilter 1.1.0", "", "NOTE", f"TITLE {title}"]
    if duration_ms:
        out.append(f"DURATION {ts(duration_ms)}")
    out.append(f"SOURCE {source}")
    out.append("")
    for sc in sorted(scenes, key=lambda x: x.start_ms):
        out += [f"{ts(sc.start_ms)} --> {ts(sc.end_ms)}", f"{sc.category}={sc.severity}", ""]
    return "\n".join(out)
