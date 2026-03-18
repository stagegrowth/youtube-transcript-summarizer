from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"


@dataclass(slots=True)
class Settings:
    openai_api_key: str | None
    openai_model: str
    openai_transcription_model: str
    summary_max_chars_per_chunk: int
    summary_direct_threshold_chars: int
    combined_summary_max_chars: int
    transcription_audio_bitrate: str
    transcript_output_dir: Path
    summary_output_dir: Path
    audio_output_dir: Path


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    settings = Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        openai_transcription_model=os.getenv(
            "OPENAI_TRANSCRIPTION_MODEL",
            "whisper-1",
        ),
        summary_max_chars_per_chunk=int(
            os.getenv("SUMMARY_MAX_CHARS_PER_CHUNK", "12000")
        ),
        summary_direct_threshold_chars=int(
            os.getenv("SUMMARY_DIRECT_THRESHOLD_CHARS", "8000")
        ),
        combined_summary_max_chars=int(
            os.getenv("COMBINED_SUMMARY_MAX_CHARS", "20000")
        ),
        transcription_audio_bitrate=os.getenv(
            "TRANSCRIPTION_AUDIO_BITRATE",
            "64K",
        ),
        transcript_output_dir=Path(
            os.getenv(
                "TRANSCRIPT_OUTPUT_DIR",
                str(DEFAULT_OUTPUT_DIR / "transcripts"),
            )
        ),
        summary_output_dir=Path(
            os.getenv(
                "SUMMARY_OUTPUT_DIR",
                str(DEFAULT_OUTPUT_DIR / "summaries"),
            )
        ),
        audio_output_dir=Path(
            os.getenv(
                "AUDIO_OUTPUT_DIR",
                str(DEFAULT_OUTPUT_DIR / "audio"),
            )
        ),
    )
    return settings


def ensure_output_dirs(settings: Settings) -> None:
    settings.transcript_output_dir.mkdir(parents=True, exist_ok=True)
    settings.summary_output_dir.mkdir(parents=True, exist_ok=True)
    settings.audio_output_dir.mkdir(parents=True, exist_ok=True)
