"""HTTP routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, JSONResponse

from gita_gpt.api_errors import DATABASE_UNAVAILABLE, NOT_CONFIGURED, ApiError, classify_error
from gita_gpt.dependencies import Dependencies
from gita_gpt.schemas import HealthResponse, QueryRequest, QueryResponse
from gita_gpt.service import answer_question

logger = logging.getLogger(__name__)
router = APIRouter()


def error_response(error: ApiError) -> JSONResponse:
    return JSONResponse(status_code=error.status_code, content={"detail": error.to_detail()})


def _count_verses(deps: Dependencies) -> int:
    if deps.collection is None:
        return 0
    try:
        return int(deps.collection.count())
    except Exception:
        logger.exception("Could not count indexed verses")
        return 0


@router.get("/", include_in_schema=False)
def home(request: Request) -> FileResponse:
    return FileResponse(request.app.state.settings.static_dir / "index.html")


@router.get("/api/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    deps: Dependencies = request.app.state.deps
    verses_indexed = _count_verses(deps)
    ready = verses_indexed > 0 and deps.chat is not None
    return HealthResponse(
        status="ok" if ready else "degraded",
        index_ready=verses_indexed > 0,
        verses_indexed=verses_indexed,
        llm_configured=deps.chat is not None,
    )


@router.post("/api/query", response_model=QueryResponse)
def query(payload: QueryRequest, request: Request) -> QueryResponse | JSONResponse:
    deps: Dependencies = request.app.state.deps
    if deps.collection is None:
        return error_response(DATABASE_UNAVAILABLE)
    if deps.chat is None:
        return error_response(NOT_CONFIGURED)
    try:
        answer = answer_question(
            payload.query, payload.num_verses, collection=deps.collection, chat=deps.chat
        )
    except Exception as error:
        # API boundary: log the real cause, return only a safe classified error.
        logger.exception("Query failed")
        return error_response(classify_error(error))
    return QueryResponse.from_answer(answer)
