"""Wiring up the things the API needs: the verse index and the chat model."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from gita_gpt.config import Settings
from gita_gpt.index import ensure_index, open_collection
from gita_gpt.llm import ChatModel, create_chat_model
from gita_gpt.verses import load_verses

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Dependencies:
    """External collaborators. Either may be None when unavailable."""

    collection: Any | None
    chat: ChatModel | None


def _open_index(settings: Settings, embedding_function: Any | None) -> Any | None:
    try:
        verses = load_verses(settings.data_path)
        collection = open_collection(settings, embedding_function)
        if ensure_index(collection, verses):
            logger.info("Indexed %d verses into %s", len(verses), settings.chroma_path)
        return collection
    except Exception:
        # Startup boundary: keep serving the UI and report the outage via /api/health.
        logger.exception("Could not open the verse index at %s", settings.chroma_path)
        return None


def build_dependencies(settings: Settings, embedding_function: Any | None = None) -> Dependencies:
    """Open the index (building it on first run) and create the chat model."""
    chat = create_chat_model(settings)
    if chat is None:
        logger.warning("GROQ_API_KEY is not set; questions cannot be answered until it is")
    return Dependencies(collection=_open_index(settings, embedding_function), chat=chat)
