from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI

from yt_summary.chunking import split_text_into_chunks
from yt_summary.config import Settings
from yt_summary.formatter import (
    format_combined_summary_markdown,
    format_summary_markdown,
)


def summarize_transcript(
    *,
    transcript_path: Path,
    settings: Settings,
    video_id: str,
    video_title: str | None = None,
) -> Path:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY가 설정되지 않아 summary를 생성할 수 없습니다.")

    transcript_text = transcript_path.read_text(encoding="utf-8").strip()
    if not transcript_text:
        raise ValueError(f"Transcript 내용이 비어 있습니다: {transcript_path}")

    client = OpenAI(api_key=settings.openai_api_key)
    chunks = split_text_into_chunks(
        transcript_text,
        settings.summary_max_chars_per_chunk,
    )
    if len(transcript_text) <= settings.summary_direct_threshold_chars or len(chunks) <= 1:
        final_summary = _build_direct_summary(
            client=client,
            model=settings.openai_model,
            video_id=video_id,
            video_title=video_title or video_id,
            transcript_text=transcript_text,
        )
    else:
        chunk_summaries = [
            _summarize_chunk(client, settings.openai_model, chunk, index + 1, len(chunks))
            for index, chunk in enumerate(chunks)
        ]

        final_summary = _build_final_summary(
            client=client,
            model=settings.openai_model,
            video_id=video_id,
            video_title=video_title or video_id,
            chunk_summaries=chunk_summaries,
        )

    markdown = format_summary_markdown(
        title=final_summary["title"],
        three_line_summary=final_summary["three_line_summary"],
        key_points=final_summary["key_points"],
        detailed_summary=final_summary["detailed_summary"],
        transcript_path=transcript_path,
    )

    output_path = settings.summary_output_dir / f"{video_id}.md"
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def summarize_combined_summaries(
    *,
    summary_paths: list[Path],
    transcript_paths: list[Path],
    settings: Settings,
) -> Path:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY가 설정되지 않아 combined summary를 생성할 수 없습니다.")
    if not summary_paths:
        raise ValueError("combined summary를 생성할 summary가 없습니다.")

    client = OpenAI(api_key=settings.openai_api_key)
    summary_documents = [
        _trim_text(
            f"[video_id={summary_path.stem}]\n{summary_path.read_text(encoding='utf-8').strip()}",
            settings.combined_summary_max_chars,
        )
        for summary_path in summary_paths
    ]

    prompt = """
다음은 여러 YouTube 영상의 개별 summary 문서들이다.
JSON 객체 하나만 반환하라.
필수 키:
- overview: 문자열
- sections: 배열, 각 항목은 {"title": 문자열, "summary": 문자열}

overview는 전체를 관통하는 통합 요약이다.
sections는 영상별 핵심 또는 공통 주제를 자연스럽게 정리한다.
모든 응답은 한국어로 작성하라.
"""
    payload = "\n\n".join(doc for doc in summary_documents if doc.strip())
    result = _responses_text(client, settings.openai_model, prompt, payload)
    data = _parse_json(result)

    video_sections: list[tuple[str, str]] = []
    for section in data.get("sections", []):
        if not isinstance(section, dict):
            continue
        title = str(section.get("title", "")).strip() or "제목 없음"
        summary = str(section.get("summary", "")).strip()
        video_sections.append((title, summary))

    markdown = format_combined_summary_markdown(
        title="Combined Summary",
        overview=str(data.get("overview", "")).strip(),
        video_sections=video_sections,
        transcript_paths=transcript_paths,
    )

    output_path = settings.summary_output_dir / "combined_summary.md"
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def _build_direct_summary(
    *,
    client: OpenAI,
    model: str,
    video_id: str,
    video_title: str,
    transcript_text: str,
) -> dict[str, object]:
    prompt = f"""
다음 YouTube transcript 원문을 바로 요약하라.
JSON 객체 하나만 반환하라.
필수 키:
- title: 문자열
- three_line_summary: 문자열 배열 3개
- key_points: 문자열 배열 3개 이상
- detailed_summary: 문자열

제목은 영상 제목이 없으면 "{video_title}" 또는 "{video_id}"를 바탕으로 자연스럽게 작성하라.
모든 응답은 한국어로 작성하라.
"""
    result = _responses_text(client, model, prompt, transcript_text)
    data = _parse_json(result)

    return {
        "title": str(data.get("title", "")).strip() or video_title,
        "three_line_summary": _coerce_str_list(data.get("three_line_summary"), minimum=3),
        "key_points": _coerce_str_list(data.get("key_points"), minimum=3),
        "detailed_summary": str(data.get("detailed_summary", "")).strip(),
    }


def _summarize_chunk(
    client: OpenAI,
    model: str,
    chunk_text: str,
    chunk_index: int,
    chunk_total: int,
) -> str:
    prompt = f"""
다음 transcript 청크를 한국어로 요약하라.
현재 청크: {chunk_index}/{chunk_total}
형식:
- 3문장 이내 핵심 요약
- 주요 포인트 3~6개
- 뒤 단계에서 합칠 수 있도록 맥락 보존
"""
    return _responses_text(client, model, prompt, chunk_text)


def _build_final_summary(
    *,
    client: OpenAI,
    model: str,
    video_id: str,
    video_title: str,
    chunk_summaries: list[str],
) -> dict[str, object]:
    prompt = f"""
다음은 YouTube transcript 청크 요약들이다.
JSON 객체 하나만 반환하라.
필수 키:
- title: 문자열
- three_line_summary: 문자열 배열 3개
- key_points: 문자열 배열 3개 이상
- detailed_summary: 문자열

제목은 영상 제목이 없으면 "{video_title}" 또는 "{video_id}"를 바탕으로 자연스럽게 작성하라.
모든 응답은 한국어로 작성하라.
"""
    payload = "\n\n".join(chunk_summaries)
    result = _responses_text(client, model, prompt, payload)
    data = _parse_json(result)

    return {
        "title": str(data.get("title", "")).strip() or video_title,
        "three_line_summary": _coerce_str_list(data.get("three_line_summary"), minimum=3),
        "key_points": _coerce_str_list(data.get("key_points"), minimum=3),
        "detailed_summary": str(data.get("detailed_summary", "")).strip(),
    }


def _responses_text(client: OpenAI, model: str, instructions: str, content: str) -> str:
    response = client.responses.create(
        model=model,
        input=f"{instructions.strip()}\n\n{content}",
    )
    text = getattr(response, "output_text", "").strip()
    if not text:
        raise RuntimeError("OpenAI 응답에서 텍스트를 받지 못했습니다.")
    return text


def _parse_json(text: str) -> dict[str, object]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.startswith("json"):
            stripped = stripped[4:].strip()

    try:
        data = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"JSON 파싱에 실패했습니다: {text}") from exc

    if not isinstance(data, dict):
        raise RuntimeError(f"예상한 JSON 객체가 아닙니다: {text}")
    return data


def _coerce_str_list(value: object, minimum: int) -> list[str]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
    else:
        items = []

    while len(items) < minimum:
        items.append("요약 항목을 충분히 생성하지 못했습니다.")
    return items


def _trim_text(text: str, max_chars: int) -> str:
    if max_chars <= 0:
        return text
    return text[:max_chars]
