"""Fetches hearing-impaired English subtitles from the OpenSubtitles REST API.

Needs SCENEAI_OPENSUBTITLES_KEY (free developer key) and, for 20 downloads/day instead of 5,
SCENEAI_OPENSUBTITLES_USER / SCENEAI_OPENSUBTITLES_PASSWORD. Commercial use needs a paid plan.
Subtitle text is used only to find scene times and is not republished.
"""
import os

import httpx

API = "https://api.opensubtitles.com/api/v1"


class OpenSubtitles:
    def __init__(self, api_key: str, user: str | None = None, password: str | None = None):
        self.h = {"Api-Key": api_key, "User-Agent": "AITVGuardian v0.1", "Accept": "application/json"}
        self.token = None
        if user and password:
            r = httpx.post(f"{API}/login", headers=self.h, json={"username": user, "password": password}, timeout=30)
            r.raise_for_status()
            self.token = r.json()["token"]

    def _headers(self):
        return {**self.h, **({"Authorization": f"Bearer {self.token}"} if self.token else {})}

    def search(self, title: str, year: int | None = None, language: str = "en",
               imdb_id: str | None = None) -> list[dict]:
        params = {"languages": language, "hearing_impaired": "include"}
        if imdb_id:
            params["imdb_id"] = imdb_id.lower().removeprefix("tt").lstrip("0")
        else:
            params.update({"query": title.lower(), "type": "movie"})
            if year:
                params["year"] = str(year)
        # The API redirects (301) unless parameters are sorted and lowercase.
        params = dict(sorted(params.items()))
        r = httpx.get(f"{API}/subtitles", headers=self._headers(), params=params, timeout=30,
                      follow_redirects=True)
        r.raise_for_status()
        items = r.json().get("data", [])
        # hearing-impaired first, then most downloaded
        items.sort(key=lambda d: (not d["attributes"].get("hearing_impaired"),
                                  -d["attributes"].get("download_count", 0)))
        return items

    def download(self, file_id: int) -> str:
        r = httpx.post(f"{API}/download", headers=self._headers(), json={"file_id": file_id}, timeout=30,
                       follow_redirects=True)
        r.raise_for_status()
        link = r.json()["link"]
        return httpx.get(link, timeout=60, follow_redirects=True).text


def from_env() -> OpenSubtitles | None:
    key = os.environ.get("SCENEAI_OPENSUBTITLES_KEY")
    if not key:
        return None
    return OpenSubtitles(key, os.environ.get("SCENEAI_OPENSUBTITLES_USER"),
                         os.environ.get("SCENEAI_OPENSUBTITLES_PASSWORD"))
