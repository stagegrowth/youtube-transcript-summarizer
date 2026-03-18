from yt_summary.chunking import split_text_into_chunks


def test_split_text_into_chunks_preserves_all_content() -> None:
    text = "첫 문단입니다.\n\n둘째 문단입니다.\n한 줄이 더 있습니다.\n\n셋째 문단입니다."
    chunks = split_text_into_chunks(text, max_chars=20)

    assert chunks
    assert all(len(chunk) <= 20 for chunk in chunks)
    rebuilt = "\n\n".join(chunks)
    assert "첫 문단입니다." in rebuilt
    assert "셋째 문단입니다." in rebuilt


def test_split_text_into_chunks_handles_long_single_line() -> None:
    text = "a" * 45
    chunks = split_text_into_chunks(text, max_chars=10)

    assert len(chunks) == 5
    assert chunks[0] == "a" * 10
    assert chunks[-1] == "a" * 5
