"""The question-answering use case: retrieve verses, answer, suggest follow-ups."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from gita_gpt.llm import ChatModel
from gita_gpt.prompts import build_answer_messages, build_related_messages, parse_related_questions
from gita_gpt.retrieval import RetrievedVerse, search

logger = logging.getLogger(__name__)

ANSWER_TEMPERATURE = 0.5
ANSWER_MAX_TOKENS = 2048
RELATED_TEMPERATURE = 0.7
# Token budgets leave headroom for reasoning models, which think before they answer.
RELATED_MAX_TOKENS = 1024


@dataclass(frozen=True, slots=True)
class Answer:
    query: str
    ai_response: str
    verses: tuple[RetrievedVerse, ...]
    related_questions: tuple[str, ...]


def suggest_related_questions(query: str, answer: str, chat: ChatModel) -> tuple[str, ...]:
    """Ask for follow-up questions. They are optional, so failures yield none."""
    try:
        reply = chat.complete(
            build_related_messages(query, answer),
            temperature=RELATED_TEMPERATURE,
            max_tokens=RELATED_MAX_TOKENS,
        )
    except Exception:
        logger.warning("Could not generate related questions", exc_info=True)
        return ()
    return parse_related_questions(reply)


def answer_question(query: str, num_verses: int, *, collection: Any, chat: ChatModel) -> Answer:
    """Answer the query from the most relevant verses."""
    verses = search(collection, query, num_verses)
    ai_response = chat.complete(
        build_answer_messages(query, verses),
        temperature=ANSWER_TEMPERATURE,
        max_tokens=ANSWER_MAX_TOKENS,
    )
    return Answer(
        query=query,
        ai_response=ai_response,
        verses=verses,
        related_questions=suggest_related_questions(query, ai_response, chat),
    )
