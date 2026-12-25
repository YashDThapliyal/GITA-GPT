"""Loading the verse dataset: one record per verse (or verse range)."""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from gita_gpt.exceptions import DataError

REQUIRED_COLUMNS = ("chapter_title", "chapter_verse", "translation")
RANGE_DASH = "–"
MAX_RANGE_PARTS = 2
_REFERENCE = re.compile(r"^(\d+)\.(\d+)$")
_RANGE_SEPARATOR = re.compile(r"\s*[-–—]\s*")


@dataclass(frozen=True, slots=True)
class Verse:
    """A single translated verse, or a short range translated together."""

    chapter: int
    chapter_title: str
    verse: str
    reference: str
    text: str


def parse_reference(raw: str) -> tuple[int, str, str]:
    """Split "2.47" or "1.4 – 1.6" into (chapter, verse label, reference)."""
    parts = _RANGE_SEPARATOR.split(raw.strip())
    matches = [match for match in map(_REFERENCE.match, parts) if match]
    if len(parts) > MAX_RANGE_PARTS or len(matches) != len(parts):
        raise DataError(f"Invalid verse reference: {raw!r}")
    chapters = {int(match.group(1)) for match in matches}
    if len(chapters) != 1:
        raise DataError(f"Verse range spans chapters: {raw!r}")
    chapter = next(iter(chapters))
    numbers = [match.group(2) for match in matches]
    reference = RANGE_DASH.join(f"{chapter}.{number}" for number in numbers)
    return chapter, RANGE_DASH.join(numbers), reference


def _to_verse(row: dict[str, str], line: int) -> Verse:
    text = " ".join((row.get("translation") or "").split())
    if not text:
        raise DataError(f"line {line}: empty translation")
    try:
        chapter, verse, reference = parse_reference(row.get("chapter_verse") or "")
    except DataError as exc:
        raise DataError(f"line {line}: {exc}") from exc
    return Verse(
        chapter=chapter,
        chapter_title=(row.get("chapter_title") or "").strip(),
        verse=verse,
        reference=reference,
        text=text,
    )


def _read_rows(path: Path) -> tuple[Verse, ...]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or ())]
        if missing:
            raise DataError(f"{path.name} is missing columns: {', '.join(missing)}")
        return tuple(_to_verse(row, line) for line, row in enumerate(reader, start=2))


def load_verses(path: Path) -> tuple[Verse, ...]:
    """Read and validate every verse in the CSV at `path`."""
    try:
        verses = _read_rows(path)
    except (OSError, UnicodeDecodeError) as exc:
        raise DataError(f"Could not read verse data at {path}: {exc}") from exc
    if not verses:
        raise DataError(f"No verses found in {path}")
    counts = Counter(verse.reference for verse in verses)
    duplicates = sorted(reference for reference, count in counts.items() if count > 1)
    if duplicates:
        raise DataError(f"Duplicate verse references: {', '.join(duplicates)}")
    return verses
