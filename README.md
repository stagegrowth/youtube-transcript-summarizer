# youtube-transcript-summarizer

YouTube URL 하나 이상을 입력하면 transcript와 summary를 자동으로 생성하는 Python 3.11 기반 도구다. 먼저 `yt-dlp`로 자막 또는 자동 자막을 시도하고, 자막이 없으면 오디오를 내려받아 OpenAI API로 전사한 뒤 요약까지 생성한다.

## 프로젝트 소개

- 입력: 단일 URL, 여러 URL, 또는 URL 목록 파일
- transcript 저장: `output/transcripts/<video_id>.txt`
- 개별 summary 저장: `output/summaries/<video_id>.md`
- 통합 summary 저장: `output/summaries/combined_summary.md`
- 자막이 없는 영상도 오디오 전사 fallback으로 처리
- 일부 URL이 실패해도 나머지 URL은 계속 처리

## 동작 방식

1. 입력받은 YouTube URL마다 `video_id`를 식별한다.
2. `yt-dlp`로 자막과 자동 자막 다운로드를 시도한다.
3. 자막이 있으면 VTT를 정리해서 transcript txt를 저장한다.
4. 자막이 없으면 오디오를 `output/audio/`에 다운로드한다.
5. OpenAI Audio Transcription API로 오디오를 전사한다.
6. transcript를 청크 단위로 나눠 OpenAI API로 요약한다.
7. 영상별 markdown summary를 저장한다.
8. `--combined` 옵션이 있으면 성공한 transcript들을 기반으로 통합 summary를 추가 생성한다.

## 요구사항

- Python 3.11
- `ffmpeg`
- `yt-dlp`
- OpenAI API Key

## 설치

가상환경이 이미 있다면 활성화한 뒤 의존성을 설치한다.

```bash
python3.11 -m pip install -e .
```

또는 기본 설치만 원하면:

```bash
python3.11 -m pip install yt-dlp openai python-dotenv
```

## ffmpeg 설치 방법

`yt-dlp`의 오디오 추출에는 `ffmpeg`가 사실상 필요하다.

Ubuntu / Debian:

```bash
sudo apt-get update
sudo apt-get install -y ffmpeg
```

macOS(Homebrew):

```bash
brew install ffmpeg
```

설치 확인:

```bash
ffmpeg -version
```

## yt-dlp 관련 주의사항

- YouTube 영상에 자막이나 자동 자막이 전혀 없을 수 있다.
- 이 경우 이 프로젝트는 오디오 다운로드 후 전사 fallback을 사용한다.
- 환경에 따라 `yt-dlp` 실행 중 JS runtime 관련 경고가 출력될 수 있다.
- `yt-dlp`와 YouTube 측 변경으로 일부 영상 다운로드가 실패할 수 있다.
- 오디오 추출 품질과 속도는 네트워크 상태와 시스템 환경에 영향을 받는다.

## .env 설정 방법

프로젝트 루트에 `.env` 파일을 만들고 아래 값을 설정한다.

```dotenv
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
OPENAI_TRANSCRIPTION_MODEL=whisper-1
SUMMARY_MAX_CHARS_PER_CHUNK=12000
SUMMARY_DIRECT_THRESHOLD_CHARS=8000
COMBINED_SUMMARY_MAX_CHARS=20000
TRANSCRIPTION_AUDIO_BITRATE=64K
```

설명:

- `OPENAI_API_KEY`: 필수. 전사 fallback 및 summary 생성에 사용
- `OPENAI_MODEL`: summary 생성 모델
- `OPENAI_TRANSCRIPTION_MODEL`: 오디오 전사 모델
- `SUMMARY_MAX_CHARS_PER_CHUNK`: 긴 transcript를 나눌 최대 문자 수
- `SUMMARY_DIRECT_THRESHOLD_CHARS`: 이 길이 이하면 청크 요약 없이 1회 요약
- `COMBINED_SUMMARY_MAX_CHARS`: combined summary에 넣을 개별 summary 최대 문자 수
- `TRANSCRIPTION_AUDIO_BITRATE`: 전사용 mp3 비트레이트. 낮출수록 파일 크기와 비용 부담 완화

## 실행 방법

기본 실행 파일:

```bash
python scripts/summarize_youtube.py <URL ...>
```

### 단일 URL 실행 예시

```bash
python scripts/summarize_youtube.py "https://www.youtube.com/watch?v=HB1x5r1dNVw"
```

### 여러 URL 실행 예시

```bash
python scripts/summarize_youtube.py \
  "https://www.youtube.com/watch?v=HB1x5r1dNVw" \
  "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

### 파일 입력 예시

`urls.txt`

```text
https://www.youtube.com/watch?v=HB1x5r1dNVw
https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

실행:

```bash
python scripts/summarize_youtube.py --input urls.txt
```

### combined summary 예시

```bash
python scripts/summarize_youtube.py --input urls.txt --combined
```

### summary 생략 예시

```bash
python scripts/summarize_youtube.py --input urls.txt --skip-summary
```

## 출력 파일 구조

```text
output/
  audio/
  transcripts/
    <video_id>.txt
  summaries/
    <video_id>.md
    combined_summary.md
```

## 로그와 실패 처리

- 콘솔에 URL별 진행 상황을 단계별로 출력한다.
- 자막 없음, 오디오 다운로드 실패, 전사 실패, 요약 실패를 구분해 출력한다.
- 한 URL이 실패해도 전체 배치는 중단하지 않는다.
- 마지막에 성공/실패 결과를 요약해 출력한다.

## 현재 제한사항

- 매우 긴 영상은 오디오 파일 크기와 전사 비용이 커질 수 있다.
- OpenAI Audio Transcription API의 입력 파일 제한을 초과하는 매우 큰 오디오는 추가 분할 로직이 필요할 수 있다.
- 자막 품질이나 자동 자막 품질이 낮으면 요약 품질도 영향을 받는다.
- `yt-dlp` 또는 YouTube 정책 변경으로 일부 영상은 다운로드 자체가 막힐 수 있다.
- 현재 summary 포맷은 실사용 중심의 고정 markdown 템플릿이며, 품질보다 end-to-end 동작 완성을 우선한다.
- 비용 절감을 위해 combined summary는 transcript 원문이 아니라 개별 summary 문서를 다시 요약한다.

## 빠른 실행 체크리스트

1. `ffmpeg` 설치
2. `.env`에 `OPENAI_API_KEY` 설정
3. 의존성 설치
4. 아래 명령 실행

```bash
python scripts/summarize_youtube.py "https://www.youtube.com/watch?v=HB1x5r1dNVw"
```
