from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from openai import OpenAI

from yt_summary.config import Settings


class TranscriptError(RuntimeError):
    def __init__(self, stage: str, message: str) -> None:
        super().__init__(message)
        self.stage = stage


def extract_video_id(url: str) -> str:
    parsed = urlparse(url)

    if parsed.netloc in {"youtu.be"}:
        return parsed.path.lstrip("/")

    if "youtube.com" in parsed.netloc:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]

        path_parts = [part for part in parsed.path.split("/") if part]
        if len(path_parts) >= 2 and path_parts[0] in {"shorts", "live"}:
            return path_parts[1]

    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", url)
    return safe[:80]


def download_subtitle_transcript(
    url: str,
    *,
    video_id: str,
    transcript_output_dir: Path,
) -> Path | None:
    transcript_output_dir.mkdir(parents=True, exist_ok=True)
    output_template = transcript_output_dir / "%(id)s.%(ext)s"

    cmd = [
        "yt-dlp",
        "--skip-download",
        "--write-auto-sub",
        "--write-sub",
        "--sub-langs",
        "all,-live_chat",
        "--convert-subs",
        "vtt",
        "--output",
        str(output_template),
        url,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"[INFO] 자막 추출 시도: {video_id}")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())

    subtitle_candidates = sorted(transcript_output_dir.glob(f"{video_id}*.vtt"))
    if result.returncode != 0:
        if subtitle_candidates:
            print("[WARN] yt-dlp가 경고와 함께 종료되었지만 자막 파일이 존재합니다.")
        else:
            print("[WARN] 자막 다운로드 명령이 실패했습니다. 전사 fallback을 시도합니다.")
            return None

    if not subtitle_candidates:
        print("[WARN] 자막 또는 자동 자막을 찾지 못했습니다. 전사 fallback을 시도합니다.")
        return None

    subtitle_file = _pick_preferred_subtitle(subtitle_candidates)
    raw_text = subtitle_file.read_text(encoding="utf-8", errors="ignore")
    cleaned_text = _clean_vtt_text(raw_text)
    if not cleaned_text:
        print("[WARN] 자막 파일은 있으나 내용이 비어 있습니다. 전사 fallback을 시도합니다.")
        return None

    txt_path = transcript_output_dir / f"{video_id}.txt"
    txt_path.write_text(cleaned_text, encoding="utf-8")
    print(f"[INFO] 자막 기반 transcript 저장 완료: {txt_path}")
    return txt_path


def download_audio(
    url: str,
    *,
    video_id: str,
    audio_output_dir: Path,
    settings: Settings,
) -> Path:
    audio_output_dir.mkdir(parents=True, exist_ok=True)
    output_template = audio_output_dir / f"{video_id}.%(ext)s"

    cmd = [
        "yt-dlp",
        "--no-playlist",
        "-f",
        "bestaudio/best",
        "--extract-audio",
        "--audio-format",
        "mp3",
        "--postprocessor-args",
        f"ffmpeg:-ac 1 -ar 16000 -b:a {settings.transcription_audio_bitrate}",
        "--output",
        str(output_template),
        url,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(f"[INFO] 오디오 다운로드 시도: {video_id}")
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())

    if result.returncode != 0:
        raise TranscriptError(
            "audio_download",
            f"오디오 다운로드 실패: {result.stderr.strip() or result.stdout.strip()}",
        )

    candidates = sorted(audio_output_dir.glob(f"{video_id}.*"))
    for candidate in candidates:
        if candidate.is_file() and candidate.suffix.lower() in {
            ".mp3",
            ".m4a",
            ".webm",
            ".opus",
            ".wav",
        }:
            print(f"[INFO] 오디오 다운로드 완료: {candidate}")
            return candidate

    raise TranscriptError("audio_download", "다운로드된 오디오 파일을 찾지 못했습니다.")


def transcribe_audio(
    audio_path: Path,
    *,
    video_id: str,
    transcript_output_dir: Path,
    settings: Settings,
) -> Path:
    if not settings.openai_api_key:
        raise TranscriptError(
            "transcription",
            "OPENAI_API_KEY가 설정되지 않아 오디오 전사를 수행할 수 없습니다.",
        )

    transcript_output_dir.mkdir(parents=True, exist_ok=True)
    client = OpenAI(api_key=settings.openai_api_key)
    print(f"[INFO] OpenAI 전사 시작: {audio_path}")
    with audio_path.open("rb") as audio_file:
        response = client.audio.transcriptions.create(
            model=settings.openai_transcription_model,
            file=audio_file,
        )

    text = _extract_transcription_text(response)
    if not text:
        raise TranscriptError("transcription", "전사 결과가 비어 있습니다.")

    txt_path = transcript_output_dir / f"{video_id}.txt"
    txt_path.write_text(text.strip(), encoding="utf-8")
    print(f"[INFO] 전사 기반 transcript 저장 완료: {txt_path}")
    return txt_path


def get_transcript(url: str, settings: Settings) -> tuple[Path, str]:
    video_id = extract_video_id(url)

    subtitle_path = download_subtitle_transcript(
        url,
        video_id=video_id,
        transcript_output_dir=settings.transcript_output_dir,
    )
    if subtitle_path is not None:
        return subtitle_path, "subtitle"

    audio_path = download_audio(
        url,
        video_id=video_id,
        audio_output_dir=settings.audio_output_dir,
        settings=settings,
    )
    transcript_path = transcribe_audio(
        audio_path,
        video_id=video_id,
        transcript_output_dir=settings.transcript_output_dir,
        settings=settings,
    )
    return transcript_path, "transcription"


def _pick_preferred_subtitle(candidates: list[Path]) -> Path:
    priorities = [
        ".ko.",
        ".ko-kr.",
        ".kr.",
        ".en.",
        ".en-us.",
    ]
    lowered = [(candidate, candidate.name.lower()) for candidate in candidates]
    for priority in priorities:
        for candidate, name in lowered:
            if priority in name:
                return candidate
    return candidates[0]


def _clean_vtt_text(vtt_text: str) -> str:
    cleaned: list[str] = []

    for line in vtt_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped == "WEBVTT":
            continue
        if stripped.startswith(("Kind:", "Language:", "NOTE")):
            continue
        if "-->" in stripped:
            continue
        if stripped.isdigit():
            continue

        stripped = re.sub(r"<[^>]+>", "", stripped)
        stripped = stripped.replace("&nbsp;", " ").replace("&amp;", "&").strip()
        if not stripped:
            continue
        if cleaned and cleaned[-1] == stripped:
            continue
        cleaned.append(stripped)

    return "\n".join(cleaned).strip()


def _extract_transcription_text(response: object) -> str:
    text = getattr(response, "text", None)
    if isinstance(text, str):
        return text.strip()

    if isinstance(response, dict):
        raw_text = response.get("text")
        if isinstance(raw_text, str):
            return raw_text.strip()

    return ""
