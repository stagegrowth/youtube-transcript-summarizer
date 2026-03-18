from __future__ import annotations

import json
import subprocess


def fetch_video_title(url: str) -> str | None:
    cmd = [
        "yt-dlp",
        "--dump-single-json",
        "--no-download",
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return None

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None

    title = data.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()
    return None
