from pathlib import Path

from yt_summary.formatter import (
    format_combined_summary_markdown,
    format_summary_markdown,
)


def test_format_summary_markdown_contains_required_sections() -> None:
    markdown = format_summary_markdown(
        title="테스트 제목",
        three_line_summary=["하나", "둘", "셋"],
        key_points=["포인트1", "포인트2"],
        detailed_summary="상세 내용",
        transcript_path=Path("output/transcripts/test.txt"),
    )

    assert "# 테스트 제목" in markdown
    assert "## 3줄 요약" in markdown
    assert "## 핵심 포인트" in markdown
    assert "## 상세 요약" in markdown
    assert "## 원문 transcript 파일 경로" in markdown


def test_format_combined_summary_markdown_contains_sections() -> None:
    markdown = format_combined_summary_markdown(
        title="Combined Summary",
        overview="전체 개요",
        video_sections=[("영상 1", "요약 1"), ("영상 2", "요약 2")],
        transcript_paths=[Path("output/transcripts/a.txt")],
    )

    assert "## 전체 요약" in markdown
    assert "### 영상 1" in markdown
    assert "## 원문 transcript 파일" in markdown
