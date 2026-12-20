"""FastAPI application and HTTP endpoints for the Ataxx web app."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException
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


def create_app(manager: GameManager | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title="Ataxx Interactive Web App", version="1.0.0")
    game_manager = manager or GameManager()
    app.state.game_manager = game_manager

    @app.get("/api/meta", response_model=MetaResponse)
    def get_meta() -> MetaResponse:
        return MetaResponse(
            bots=game_manager.list_bots(),
            boards=game_manager.list_boards(),
        )

    @app.post("/api/games", response_model=GameStateResponse)
    def create_game(payload: CreateGameRequest) -> GameStateResponse:
        try:
            return game_manager.create_game(
                bot_id=payload.bot_id,
                board_id=payload.board_id,
                human_player=payload.human_player,
            )
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/games/{game_id}", response_model=GameStateResponse)
    def get_game(game_id: str) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return session.to_response()
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/move", response_model=GameStateResponse)
    def make_human_move(game_id: str, payload: MoveRequest) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return session.apply_human_move(src=payload.src, dest=payload.dest)
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/bot-move", response_model=GameStateResponse)
    async def make_bot_move(game_id: str) -> GameStateResponse:
        try:
            session = game_manager.get_session(game_id)
            return await asyncio.to_thread(session.apply_bot_move)
        except GameNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except InvalidActionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if STATIC_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app


app = create_app()
