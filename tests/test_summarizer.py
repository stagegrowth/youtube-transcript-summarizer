from yt_summary.summarizer import _trim_text


def test_trim_text_limits_length() -> None:
    assert _trim_text("abcdef", 4) == "abcd"


def test_trim_text_keeps_full_text_when_limit_disabled() -> None:
    assert _trim_text("abcdef", 0) == "abcdef"
