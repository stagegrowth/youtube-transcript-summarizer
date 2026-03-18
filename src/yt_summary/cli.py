from __future__ import annotations

import argparse
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="YouTube URL로 transcript와 summary를 생성합니다."
    )
    parser.add_argument(
        "urls",
        nargs="*",
        help="하나 이상의 YouTube URL",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="URL 목록 파일 경로. 한 줄에 하나의 URL을 넣습니다.",
    )
    parser.add_argument(
        "--combined",
        action="store_true",
        help="여러 transcript를 기반으로 combined summary를 생성합니다.",
    )
    parser.add_argument(
        "--skip-summary",
        action="store_true",
        help="summary 생성 단계를 건너뜁니다.",
    )
    return parser


def collect_urls(args: argparse.Namespace) -> list[str]:
    urls = list(args.urls)
    if args.input:
        file_urls = [
            line.strip()
            for line in args.input.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        urls.extend(file_urls)

    unique_urls: list[str] = []
    seen: set[str] = set()
    for url in urls:
        if url in seen:
            continue
        seen.add(url)
        unique_urls.append(url)

    if not unique_urls:
        raise SystemExit("처리할 URL이 없습니다. URL 인자 또는 --input 파일을 지정하세요.")

    return unique_urls
