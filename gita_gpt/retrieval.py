"""Semantic search over the verse index."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

PERCENT = 100
SIMILARITY_DECIMALS = 1


@dataclass(frozen=True, slots=True)
class RetrievedVerse:
    """A verse returned by a search, with how closely it matched."""

    chapter: int
    chapter_title: str
    verse: str
    reference: str
    text: str
    similarity: float


def similarity_from_distance(distance: float) -> float:
    """Convert a cosine distance into a 0-100 similarity percentage."""
    similarity = min(1.0, max(0.0, 1.0 - distance))
    return round(similarity * PERCENT, SIMILARITY_DECIMALS)


def _first_row(result: Mapping[str, Any], key: str) -> list[Any]:
    rows = result.get(key)
    if rows is None or len(rows) == 0 or rows[0] is None:
        return []
    return list(rows[0])


def _to_retrieved(text: str, metadata: Mapping[str, Any], distance: float) -> RetrievedVerse:
    return RetrievedVerse(
        chapter=int(metadata.get("chapter", 0)),
        chapter_title=str(metadata.get("chapter_title", "")),
        verse=str(metadata.get("verse", "")),
        reference=str(metadata.get("reference", "")),
        text=text,
        similarity=similarity_from_distance(float(distance)),
    )


def search(collection: Any, query: str, limit: int) -> tuple[RetrievedVerse, ...]:
    """Return the verses closest in meaning to the query, best first."""
    result = collection.query(
        query_texts=[query],
        n_results=limit,
        include=["documents", "metadatas", "distances"],
    )
    rows = zip(
        _first_row(result, "documents"),
        _first_row(result, "metadatas"),
        _first_row(result, "distances"),
        strict=True,
    )
    return tuple(_to_retrieved(text, metadata, distance) for text, metadata, distance in rows)
