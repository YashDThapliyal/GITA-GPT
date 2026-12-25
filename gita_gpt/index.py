"""Building and opening the local Chroma index of verses."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import chromadb

from gita_gpt.config import Settings
from gita_gpt.verses import Verse

BATCH_SIZE = 100
DISTANCE_SPACE = "cosine"


def verse_id(verse: Verse) -> str:
    return f"bg-{verse.reference}"


def verse_metadata(verse: Verse) -> dict[str, str | int]:
    return {
        "chapter": verse.chapter,
        "chapter_title": verse.chapter_title,
        "verse": verse.verse,
        "reference": verse.reference,
    }


def open_collection(settings: Settings, embedding_function: Any | None = None) -> Any:
    """Open (creating if needed) the persistent verse collection.

    Without an explicit embedding function Chroma uses its bundled
    all-MiniLM-L6-v2 ONNX model, which it downloads on first use.
    """
    client = chromadb.PersistentClient(
        path=str(settings.chroma_path),
        settings=chromadb.Settings(anonymized_telemetry=False),
    )
    options: dict[str, Any] = {
        "name": settings.collection_name,
        "configuration": {"hnsw": {"space": DISTANCE_SPACE}},
    }
    if embedding_function is not None:
        options["embedding_function"] = embedding_function
    return client.get_or_create_collection(**options)


def build_index(collection: Any, verses: Sequence[Verse], batch_size: int = BATCH_SIZE) -> int:
    """Make the collection hold exactly these verses. Safe to re-run."""
    current_ids = {verse_id(verse) for verse in verses}
    stale_ids = sorted(set(collection.get(include=[])["ids"]) - current_ids)
    if stale_ids:
        collection.delete(ids=stale_ids)
    for start in range(0, len(verses), batch_size):
        batch = verses[start : start + batch_size]
        collection.upsert(
            ids=[verse_id(verse) for verse in batch],
            documents=[verse.text for verse in batch],
            metadatas=[verse_metadata(verse) for verse in batch],
        )
    return len(verses)


def ensure_index(collection: Any, verses: Sequence[Verse]) -> bool:
    """Build the index unless it already holds every verse. Returns True if built."""
    if collection.count() == len(verses):
        return False
    build_index(collection, verses)
    return True
