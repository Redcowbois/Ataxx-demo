"""Pydantic request and response models for the Ataxx web API."""

from typing import Literal
from pydantic import BaseModel, Field


class BotInfo(BaseModel):
    id: str
    label: str
    description: str


class BoardInfo(BaseModel):
    id: str
    label: str
    filename: str


class MetaResponse(BaseModel):
    bots: list[BotInfo]
    boards: list[BoardInfo]


class CreateGameRequest(BaseModel):
    bot_id: str = Field(..., description="Registered agent ID (e.g. 'greedy_corners_agent')")
    board_id: str = Field(default="empty_7x7", description="Board file stem from boards/")
    human_player: Literal[1, 2] = Field(default=1, description="1 for Blue (first), 2 for Brown (second)")


class MoveRequest(BaseModel):
    src: tuple[int, int]
    dest: tuple[int, int]


class MoveRecord(BaseModel):
    player: int
    src: tuple[int, int]
    dest: tuple[int, int]
    move_type: Literal["clone", "jump"]


class ValidMoveItem(BaseModel):
    src: tuple[int, int]
    dest: tuple[int, int]
    move_type: Literal["clone", "jump"]


class GameStateResponse(BaseModel):
    game_id: str
    board: list[list[int]]
    board_size: int
    board_id: str
    bot_id: str
    human_player: int
    bot_player: int
    current_player: int
    move_count: int
    move_limit: int
    piece_counts: dict[str, int]
    scores: dict[str, int]
    status: Literal["in_progress", "finished"]
    winner: Literal[0, 1, 2] | None
    last_move: MoveRecord | None
    notice: str | None
    valid_moves: list[ValidMoveItem]
