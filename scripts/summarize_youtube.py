from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from yt_summary.batch import ProcessingResult  # noqa: E402
from yt_summary.cli import build_parser, collect_urls  # noqa: E402
from yt_summary.config import ensure_output_dirs, load_settings  # noqa: E402
from yt_summary.summarizer import (  # noqa: E402
    summarize_combined_summaries,
    summarize_transcript,
)
from yt_summary.transcript import TranscriptError, extract_video_id, get_transcript  # noqa: E402
from yt_summary.youtube import fetch_video_title  # noqa: E402


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    urls = collect_urls(args)

    settings = load_settings()
    ensure_output_dirs(settings)

    print("[INFO] YouTube transcript summarizer 시작")
    print(f"[INFO] 처리 대상 URL 수: {len(urls)}")
    print(f"[INFO] transcript 출력 디렉토리: {settings.transcript_output_dir}")
    print(f"[INFO] summary 출력 디렉토리: {settings.summary_output_dir}")

    results: list[ProcessingResult] = []

    for index, url in enumerate(urls, start=1):
        video_id = extract_video_id(url)
        result = ProcessingResult(url=url, video_id=video_id)
        results.append(result)

        print("")
        print("=" * 80)
        print(f"[INFO] ({index}/{len(urls)}) 처리 시작: {url}")
        print(f"[INFO] video_id: {video_id}")

        try:
            transcript_path, source = get_transcript(url, settings)
            result.transcript_path = transcript_path
            result.transcript_source = source
            print(f"[INFO] transcript 생성 성공 ({source}): {transcript_path}")
        except TranscriptError as exc:
            result.error_stage = exc.stage
            result.error_message = str(exc)
            print(f"[ERROR] transcript 생성 실패 [{exc.stage}]: {exc}")
            continue
        except Exception as exc:
            result.error_stage = "transcript"
            result.error_message = str(exc)
            print(f"[ERROR] transcript 생성 실패 [transcript]: {exc}")
            continue

        if args.skip_summary:
            result.success = True
            print("[INFO] --skip-summary 옵션으로 summary 생성을 건너뜁니다.")
            continue

        try:
            video_title = fetch_video_title(url)
            summary_path = summarize_transcript(
                transcript_path=result.transcript_path,
                settings=settings,
                video_id=video_id,
                video_title=video_title,
            )
            result.summary_path = summary_path
            result.success = True
            print(f"[INFO] summary 생성 성공: {summary_path}")
        except Exception as exc:
            result.error_stage = "summary"
            result.error_message = str(exc)
            print(f"[ERROR] summary 생성 실패 [summary]: {exc}")

    if args.combined and not args.skip_summary:
        successful_results = [item for item in results if item.success and item.summary_path]
        if successful_results:
            print("")
            print("=" * 80)
            print("[INFO] combined summary 생성 시작")
            try:
                combined_path = summarize_combined_summaries(
                    summary_paths=[item.summary_path for item in successful_results if item.summary_path],
                    transcript_paths=[
                        item.transcript_path for item in successful_results if item.transcript_path
                    ],
                    settings=settings,
                )
                print(f"[INFO] combined summary 생성 성공: {combined_path}")
            except Exception as exc:
                print(f"[ERROR] combined summary 생성 실패: {exc}")
        else:
            print("[WARN] 성공한 summary가 없어 combined summary를 생성하지 않습니다.")

    _print_final_summary(results, skip_summary=args.skip_summary)


def _print_final_summary(results: list[ProcessingResult], *, skip_summary: bool) -> None:
    success_count = sum(1 for item in results if item.success)
    failure_count = len(results) - success_count

    print("")
    print("=" * 80)
    print("[INFO] 최종 처리 결과")
    print(f"[INFO] 성공: {success_count}건")
    print(f"[INFO] 실패: {failure_count}건")

    for item in results:
        if item.success:
            summary_suffix = "summary 생략" if skip_summary else str(item.summary_path)
            print(
                "[OK] "
                f"video_id={item.video_id} "
                f"source={item.transcript_source} "
                f"transcript={item.transcript_path} "
                f"summary={summary_suffix}"
            )
            continue

        print(
            "[FAIL] "
            f"video_id={item.video_id} "
            f"stage={item.error_stage} "
            f"message={item.error_message}"
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("[ERROR] 사용자에 의해 중단되었습니다.", file=sys.stderr)
        raise SystemExit(130)
