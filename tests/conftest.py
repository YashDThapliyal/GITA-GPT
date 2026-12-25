"""Shared fixtures and test doubles."""

from __future__ import annotations

import re
import zlib
from pathlib import Path

import pytest
from chromadb import Documents, EmbeddingFunction, Embeddings

from gita_gpt.config import Settings, load_settings
from gita_gpt.index import build_index, open_collection
from gita_gpt.verses import load_verses

EMBEDDING_SIZE = 64

SAMPLE_CSV = """chapter_number,chapter_title,chapter_verse,translation
Chapter 1,Arjun Vishad Yog,1.1,"The king asked about his sons on the battlefield."
Chapter 1,Arjun Vishad Yog,1.4 – 1.6,"Many warriors stand in their ranks,  wielding mighty bows."
Chapter 2,Sankhya Yog,2.47,"Perform your duty without attachment to the fruits of your actions."
Chapter 6,Dhyan Yog,6.5,"Lift yourself by your own mind, which can be a friend or an enemy."
"""


def _embed(text: str) -> list[float]:
    vector = [0.0] * EMBEDDING_SIZE
    for token in re.findall(r"[a-z]+", text.lower()):
        vector[zlib.crc32(token.encode()) % EMBEDDING_SIZE] += 1.0
    if not any(vector):
        vector[0] = 1.0
    return vector


class HashEmbedding(EmbeddingFunction[Documents]):
    """Deterministic bag-of-words embedding so tests need no model download."""

    def __init__(self) -> None:
        pass

    def __call__(self, input: Documents) -> Embeddings:
        return [_embed(text) for text in input]

    @staticmethod
    def name() -> str:
        return "hash-test"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config: dict) -> HashEmbedding:
        return HashEmbedding()


class FakeChat:
    """Chat model double that replays scripted replies and records calls."""

    def __init__(self, replies: list[str | Exception]) -> None:
        self._replies = tuple(replies)
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages, *, temperature: float, max_tokens: int) -> str:
        self.calls.append(list(messages))
        reply = self._replies[len(self.calls) - 1]
        if isinstance(reply, Exception):
            raise reply
        return reply


class FakeCollection:
    """Minimal stand-in for a Chroma collection."""

    def __init__(
        self, result: dict | None = None, count: int = 0, ids: tuple[str, ...] = ()
    ) -> None:
        self._result = result or {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        self._count = count
        self._ids = tuple(ids)
        self.deleted: list[list[str]] = []
        self.upserts: list[dict] = []
        self.queries: list[dict] = []

    def count(self) -> int:
        return self._count

    def get(self, *, include=None) -> dict:
        return {"ids": list(self._ids)}

    def delete(self, *, ids) -> None:
        self.deleted.append(list(ids))

    def upsert(self, *, ids, documents, metadatas) -> None:
        self.upserts.append({"ids": ids, "documents": documents, "metadatas": metadatas})
        self._count += len(ids)

    def query(self, *, query_texts, n_results, include=None) -> dict:
        self.queries.append({"query_texts": query_texts, "n_results": n_results})
        return self._result


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    path = tmp_path / "verses.csv"
    path.write_text(SAMPLE_CSV, encoding="utf-8")
    return path


@pytest.fixture
def settings(tmp_path: Path, sample_csv: Path) -> Settings:
    return load_settings(
        {
            "GROQ_API_KEY": "test-key",
            "GITA_DATA_PATH": str(sample_csv),
            "CHROMA_PATH": str(tmp_path / "chroma"),
        }
    )


@pytest.fixture
def indexed_collection(settings: Settings):
    collection = open_collection(settings, HashEmbedding())
    build_index(collection, load_verses(settings.data_path))
    return collection
