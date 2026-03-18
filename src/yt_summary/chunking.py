from __future__ import annotations


def split_text_into_chunks(text: str, max_chars: int) -> list[str]:
    stripped_text = text.strip()
    if not stripped_text:
        return []

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than 0")

    paragraphs = [part.strip() for part in stripped_text.split("\n\n") if part.strip()]
    chunks: list[str] = []
    current_parts: list[str] = []
    current_length = 0

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current_parts:
                chunks.append("\n\n".join(current_parts))
                current_parts = []
                current_length = 0

            chunks.extend(_split_large_paragraph(paragraph, max_chars))
            continue

        separator_length = 2 if current_parts else 0
        next_length = current_length + separator_length + len(paragraph)
        if next_length <= max_chars:
            current_parts.append(paragraph)
            current_length = next_length
            continue

        chunks.append("\n\n".join(current_parts))
        current_parts = [paragraph]
        current_length = len(paragraph)

    if current_parts:
        chunks.append("\n\n".join(current_parts))

    return chunks


def _split_large_paragraph(paragraph: str, max_chars: int) -> list[str]:
    lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
    if len(lines) > 1:
        return _split_by_units(lines, max_chars, separator="\n")

    words = paragraph.split()
    if words:
        return _split_by_units(words, max_chars, separator=" ")

    return [paragraph[:max_chars]]


def _split_by_units(units: list[str], max_chars: int, separator: str) -> list[str]:
    chunks: list[str] = []
    current_units: list[str] = []
    current_length = 0

    for unit in units:
        separator_length = len(separator) if current_units else 0
        next_length = current_length + separator_length + len(unit)
        if next_length <= max_chars:
            current_units.append(unit)
            current_length = next_length
            continue

        if current_units:
            chunks.append(separator.join(current_units))
            current_units = []
            current_length = 0

        while len(unit) > max_chars:
            chunks.append(unit[:max_chars])
            unit = unit[max_chars:]

        if unit:
            current_units = [unit]
            current_length = len(unit)

    if current_units:
        chunks.append(separator.join(current_units))

    return chunks
