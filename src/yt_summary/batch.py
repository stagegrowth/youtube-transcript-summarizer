from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class ProcessingResult:
    url: str
    video_id: str
    transcript_path: Path | None = None
    summary_path: Path | None = None
    success: bool = False
    transcript_source: str | None = None
    error_stage: str | None = None
    error_message: str | None = None
