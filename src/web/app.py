"""FastAPI application and HTTP endpoints for the Ataxx web app."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.web.schemas import (
    CreateGameRequest,
    GameStateResponse,
    MetaResponse,
    MoveRequest,
)
from src.web.service import (
    GameManager,
    GameNotFoundError,
    InvalidActionError,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_BASE_PATH = "/ataxx"


def _normalize_base_path(raw: str) -> str:
    """Normalize a URL prefix to '' (root) or '/segment' (leading slash, no trailing slash)."""
    stripped = raw.strip().strip("/")
    return f"/{stripped}" if stripped else ""


def _parse_cors_origins(raw: str | list[str] | None) -> list[str]:
    """Parse comma-separated CORS origins from env var or list."""
    if raw is None:
        raw = os.getenv("ATAXX_CORS_ORIGINS", "")
    if isinstance(raw, str):
        return [origin.strip() for origin in raw.split(",") if origin.strip()]
    return [origin.strip() for origin in raw if origin.strip()]


def create_app(
    manager: GameManager | None = None,
    base_path: str | None = None,
    cors_origins: str | list[str] | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application mounted under ``base_path``."""
    raw_prefix = (
        os.getenv("ATAXX_BASE_PATH", DEFAULT_BASE_PATH)
        if base_path is None
        else base_path
    )
    prefix = _normalize_base_path(raw_prefix)
    allowed_origins = _parse_cors_origins(cors_origins)

    app = FastAPI(
        title="Ataxx Interactive Web App",
        version="1.0.0",
        docs_url=f"{prefix}/docs",
        redoc_url=f"{prefix}/redoc",
        openapi_url=f"{prefix}/openapi.json",
    )
    if allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type"],
        )

    game_manager = manager or GameManager()
    app.state.game_manager = game_manager
    app.state.base_path = prefix
    app.state.cors_origins = allowed_origins

    api_router = APIRouter(prefix=f"{prefix}/api")

    @api_router.get("/health")
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @api_router.get("/meta", response_model=MetaResponse)
    def get_meta() -> MetaResponse:
        return MetaResponse(
            bots=game_manager.list_bots(),
            boards=game_manager.list_boards(),
        )

    @api_router.post("/games", response_model=GameStateResponse)
    def create_game(payload: CreateGameRequest) -> GameStateResponse:
        try:
            return game_manager.create_game(
                bot_id=payload.bot_id,
                board_id=payload.board_id,
                human_player=payload.human_player,
            )
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api_router.get("/games/{game_id}", response_model=GameStateResponse)
    def get_game(game_id: str) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return session.to_response()
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api_router.post("/games/{game_id}/move", response_model=GameStateResponse)
    def make_human_move(game_id: str, payload: MoveRequest) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return session.apply_human_move(src=payload.src, dest=payload.dest)
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api_router.post("/games/{game_id}/bot-move", response_model=GameStateResponse)
    async def make_bot_move(game_id: str) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return await asyncio.to_thread(session.apply_bot_move)
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    app.include_router(api_router)

    if prefix:
        @app.get("/", include_in_schema=False)
        def redirect_root() -> RedirectResponse:
            return RedirectResponse(url=f"{prefix}/", status_code=307)

        @app.get(prefix, include_in_schema=False)
        def redirect_base_slash() -> RedirectResponse:
            return RedirectResponse(url=f"{prefix}/", status_code=307)

    if STATIC_DIR.is_dir():
        mount_path = prefix or "/"
        app.mount(mount_path, StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app


app = create_app()
