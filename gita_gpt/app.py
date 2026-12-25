"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from gita_gpt import __version__
from gita_gpt.api_errors import INVALID_REQUEST
from gita_gpt.config import Settings, load_settings
from gita_gpt.dependencies import Dependencies, build_dependencies
from gita_gpt.routes import error_response, router


async def _invalid_request(_request: Request, _error: Exception) -> JSONResponse:
    return error_response(INVALID_REQUEST)


def create_app(settings: Settings | None = None, deps: Dependencies | None = None) -> FastAPI:
    """Create the app. Pass deps to inject collaborators (used by tests)."""
    resolved = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.deps = deps if deps is not None else build_dependencies(resolved)
        yield

    app = FastAPI(title="GITA-GPT API", version=__version__, lifespan=lifespan)
    app.state.settings = resolved
    if resolved.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(resolved.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.mount("/static", StaticFiles(directory=resolved.static_dir), name="static")
    app.include_router(router)
    return app
