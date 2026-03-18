from __future__ import annotations

from pathlib import Path


def format_summary_markdown(
    *,
    title: str,
    three_line_summary: list[str],
    key_points: list[str],
    detailed_summary: str,
    transcript_path: Path,
) -> str:
    summary_lines = [line.strip() for line in three_line_summary if line.strip()]
    while len(summary_lines) < 3:
        summary_lines.append("요약 생성 결과가 충분하지 않아 추가 내용을 생략합니다.")

    key_point_lines = [point.strip() for point in key_points if point.strip()]
    if not key_point_lines:
        key_point_lines = ["핵심 포인트를 추출하지 못했습니다."]

    detail = detailed_summary.strip() or "상세 요약을 생성하지 못했습니다."

    lines = [
        f"# {title}",
        "",
        "## 3줄 요약",
        *(f"- {line}" for line in summary_lines[:3]),
        "",
        "## 핵심 포인트",
        *(f"- {point}" for point in key_point_lines),
        "",
        "## 상세 요약",
        detail,
        "",
        "## 원문 transcript 파일 경로",
        f"`{transcript_path}`",
        "",
    ]
    return "\n".join(lines)


def format_combined_summary_markdown(
    *,
    title: str,
    overview: str,
    video_sections: list[tuple[str, str]],
    transcript_paths: list[Path],
) -> str:
    lines = [
        f"# {title}",
        "",
        "## 전체 요약",
        overview.strip() or "통합 요약을 생성하지 못했습니다.",
        "",
        "## 영상별 요약",
    ]

    if video_sections:
        for video_title, content in video_sections:
            lines.extend(
                [
                    f"### {video_title}",
                    content.strip() or "요약 결과가 비어 있습니다.",
                    "",
                ]
            )
    else:
        lines.extend(["- 개별 요약 결과가 없습니다.", ""])

    lines.extend(["## 원문 transcript 파일", *(f"- `{path}`" for path in transcript_paths), ""])
    return "\n".join(lines)
