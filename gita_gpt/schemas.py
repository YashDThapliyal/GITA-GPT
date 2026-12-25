"""Request and response shapes for the HTTP API."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from gita_gpt.service import Answer

MAX_QUERY_LENGTH = 500
MIN_VERSES = 1
MAX_VERSES = 10
DEFAULT_VERSES = 3

Query = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUERY_LENGTH)
]


class QueryRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    query: Query
    num_verses: int = Field(default=DEFAULT_VERSES, ge=MIN_VERSES, le=MAX_VERSES)


class VerseOut(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

    chapter: int
    chapter_title: str
    verse: str
    reference: str
    text: str
    similarity: float


class QueryResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    query: str
    ai_response: str
    verses: list[VerseOut]
    related_questions: list[str]

    @classmethod
    def from_answer(cls, answer: Answer) -> QueryResponse:
        return cls(
            query=answer.query,
            ai_response=answer.ai_response,
            verses=[VerseOut.model_validate(verse) for verse in answer.verses],
            related_questions=list(answer.related_questions),
        )


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    index_ready: bool
    verses_indexed: int
    llm_configured: bool
