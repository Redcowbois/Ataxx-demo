"""In-memory game session management and Ataxx rule orchestration for the web API."""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
import logging
from pathlib import Path
import threading
import time
import traceback
from typing import Literal
import uuid

import numpy as np

import src.agents  # noqa: F401 - importing package populates AGENT_REGISTRY
from src.core.constants import PLAYER_1_NAME, PLAYER_2_NAME
from src.core.helpers import (
    MoveCoordinates,
    check_endgame,
    check_move_validity,
    execute_move,
    get_valid_moves,
    random_move,
)
from src.core.registry import AGENT_REGISTRY
from src.web.schemas import (
    BoardInfo,
    BotInfo,
    GameStateResponse,
    MoveRecord,
    ValidMoveItem,
)

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BOARDS_DIR = PROJECT_ROOT / "boards"
MAX_SESSIONS = 200
MIN_BOT_THINK_SECONDS = 0.3

BOT_METADATA: dict[str, tuple[str, str]] = {
    "random_agent": ("Random Bot", "Picks a random legal move every turn."),
    "greedy_corners_agent": (
        "Greedy Corners Bot",
        "1-ply heuristic maximizing disc advantage, corners, and limiting opponent mobility.",
    ),
    "mcts_agent": (
        "MCTS Bot",
        "Monte Carlo Tree Search prototype with heuristic-guided expansion.",
    ),
    "student_agent": (
        "Alpha-Beta Bot",
        "Bitmask move generator with iterative deepening alpha-beta pruning (~2s/move).",
    ),
}

BOT_DISPLAY_ORDER = [
    "random_agent",
    "greedy_corners_agent",
    "mcts_agent",
    "student_agent",
]


def _classify_move(move: MoveCoordinates) -> Literal["clone", "jump"]:
    dist = max(abs(move.row_dest - move.row_src), abs(move.col_dest - move.col_src))
    return "jump" if dist == 2 else "clone"


def _format_board_label(stem: str) -> str:
    return stem.replace("_", " ").title()


class GameNotFoundError(KeyError):
    """Raised when a requested game_id does not exist."""


class InvalidActionError(ValueError):
    """Raised when a client attempts an illegal move or out-of-turn action."""


class GameSession:
    """Encapsulates a single Human-vs-Bot Ataxx match."""

    def __init__(
        self,
        game_id: str,
        board_id: str,
        board: np.ndarray,
        bot_id: str,
        human_player: Literal[1, 2],
    ) -> None:
        self.game_id = game_id
        self.board_id = board_id
        self.board = board.astype(int, copy=True)
        self.board_size = int(self.board.shape[0])
        self.bot_id = bot_id
        self.human_player: Literal[1, 2] = human_player
        self.bot_player: Literal[1, 2] = 2 if human_player == 1 else 1

        bot_cls = AGENT_REGISTRY[bot_id]
        self.bot = bot_cls()
        if hasattr(self.bot, "verbose"):
            self.bot.verbose = 0

        self.current_player: Literal[1, 2] = 1
        self.move_count = 0
        self.move_limit = 3 * (self.board_size ** 2)
        self.status: Literal["in_progress", "finished"] = "in_progress"
        self.winner: Literal[0, 1, 2] | None = None
        self.last_move: MoveRecord | None = None
        self.notice: str | None = None
        self._lock = threading.Lock()

        self._check_initial_state()

    def _check_initial_state(self) -> None:
        is_end, s1, s2 = check_endgame(self.board)
        if is_end:
            self._finish_game(int(s1), int(s2))
            return

        if not get_valid_moves(self.board, 1):
            if not get_valid_moves(self.board, 2):
                self._finish_game(int(s1), int(s2))
                self.notice = "Neither player has any valid moves."
            else:
                self.current_player = 2
                self.notice = f"{PLAYER_1_NAME} had no valid moves and passed."

    def _finish_game(self, p1_score: int, p2_score: int) -> None:
        self.status = "finished"
        if p1_score > p2_score:
            self.winner = 1
        elif p2_score > p1_score:
            self.winner = 2
        else:
            self.winner = 0

    def _advance_turn_and_check_end(self) -> None:
        self.move_count += 1
        is_end, s1, s2 = check_endgame(self.board)
        if is_end or self.move_count >= self.move_limit:
            self._finish_game(int(s1), int(s2))
            return

        next_player: Literal[1, 2] = 2 if self.current_player == 1 else 1
        if get_valid_moves(self.board, next_player):
            self.current_player = next_player
            return

        # Next player has no legal moves; check whether current_player can still play
        if not get_valid_moves(self.board, self.current_player):
            self._finish_game(int(s1), int(s2))
            self.notice = "Neither player has any valid moves left."
            return

        passed_name = PLAYER_1_NAME if next_player == 1 else PLAYER_2_NAME
        self.move_count += 1
        if self.move_count >= self.move_limit:
            self._finish_game(int(s1), int(s2))
            return

        self.notice = f"{passed_name} had no valid moves and passed."

    def apply_human_move(self, src: tuple[int, int], dest: tuple[int, int]) -> GameStateResponse:
        with self._lock:
            if self.status != "in_progress":
                raise InvalidActionError("Game has already finished.")
            if self.current_player != self.human_player:
                raise InvalidActionError("It is currently the bot's turn.")

            move = MoveCoordinates(src=src, dest=dest)
            if not check_move_validity(self.board, move, self.human_player):
                raise InvalidActionError(
                    f"Illegal move from {src} to {dest} for player {self.human_player}."
                )

            self.notice = None
            execute_move(self.board, move, self.human_player)
            self.last_move = MoveRecord(
                player=self.human_player,
                src=src,
                dest=dest,
                move_type=_classify_move(move),
            )
            self._advance_turn_and_check_end()
            return self.to_response()

    def apply_bot_move(self) -> GameStateResponse:
        with self._lock:
            if self.status != "in_progress":
                raise InvalidActionError("Game has already finished.")
            if self.current_player != self.bot_player:
                raise InvalidActionError("It is currently the human player's turn.")

            self.notice = None
            started_at = time.monotonic()
            move: MoveCoordinates | None = None
            try:
                candidate = self.bot.step(
                    deepcopy(self.board),
                    self.bot_player,
                    self.human_player,
                )
                if candidate is not None and check_move_validity(
                    self.board, candidate, self.bot_player
                ):
                    move = candidate
                else:
                    logger.warning(
                        "Bot %s returned invalid move %r; falling back to random move.",
                        self.bot_id,
                        candidate,
                    )
            except Exception:
                logger.warning(
                    "Bot %s raised an exception; falling back to random move.\n%s",
                    self.bot_id,
                    traceback.format_exc(),
                )

            if move is None:
                move = random_move(self.board, self.bot_player)

            remaining = MIN_BOT_THINK_SECONDS - (time.monotonic() - started_at)
            if remaining > 0:
                time.sleep(remaining)

            if move is None:
                # Defensive fallback if board state had no moves for bot
                self._advance_turn_and_check_end()
                return self.to_response()

            execute_move(self.board, move, self.bot_player)
            self.last_move = MoveRecord(
                player=self.bot_player,
                src=move.get_src(),
                dest=move.get_dest(),
                move_type=_classify_move(move),
            )
            self._advance_turn_and_check_end()
            return self.to_response()

    def to_response(self) -> GameStateResponse:
        _, s1, s2 = check_endgame(self.board)
        p1_count = int(np.count_nonzero(self.board == 1))
        p2_count = int(np.count_nonzero(self.board == 2))

        valid_moves: list[ValidMoveItem] = []
        if self.status == "in_progress" and self.current_player == self.human_player:
            for m in get_valid_moves(self.board, self.human_player):
                valid_moves.append(
                    ValidMoveItem(
                        src=m.get_src(),
                        dest=m.get_dest(),
                        move_type=_classify_move(m),
                    )
                )

        return GameStateResponse(
            game_id=self.game_id,
            board=self.board.tolist(),
            board_size=self.board_size,
            board_id=self.board_id,
            bot_id=self.bot_id,
            human_player=self.human_player,
            bot_player=self.bot_player,
            current_player=self.current_player,
            move_count=self.move_count,
            move_limit=self.move_limit,
            piece_counts={"1": p1_count, "2": p2_count},
            scores={"1": int(s1), "2": int(s2)},
            status=self.status,
            winner=self.winner,
            last_move=self.last_move,
            notice=self.notice,
            valid_moves=valid_moves,
        )


class GameManager:
    """Discovers bots/boards and tracks active web game sessions."""

    def __init__(self, boards_dir: Path = BOARDS_DIR, max_sessions: int = MAX_SESSIONS) -> None:
        self.boards_dir = boards_dir
        self.max_sessions = max_sessions
        self._sessions: OrderedDict[str, GameSession] = OrderedDict()
        self._lock = threading.Lock()

    def list_bots(self) -> list[BotInfo]:
        bot_ids = [name for name in AGENT_REGISTRY.keys() if name != "human_agent"]
        ordered = [b for b in BOT_DISPLAY_ORDER if b in bot_ids]
        extras = sorted(b for b in bot_ids if b not in BOT_DISPLAY_ORDER)

        result: list[BotInfo] = []
        for bot_id in ordered + extras:
            label, desc = BOT_METADATA.get(
                bot_id, (bot_id.replace("_", " ").title(), "Registered Ataxx agent.")
            )
            result.append(BotInfo(id=bot_id, label=label, description=desc))
        return result

    def list_boards(self) -> list[BoardInfo]:
        if not self.boards_dir.is_dir():
            return []
        files = sorted(self.boards_dir.glob("*.csv"), key=lambda p: (p.stem != "empty_7x7", p.stem))
        return [
            BoardInfo(id=f.stem, label=_format_board_label(f.stem), filename=f.name)
            for f in files
        ]

    def _load_board(self, board_id: str) -> np.ndarray:
        board_map = {b.id: self.boards_dir / b.filename for b in self.list_boards()}
        if board_id not in board_map:
            raise InvalidActionError(f"Unknown board '{board_id}'.")
        return np.loadtxt(board_map[board_id], dtype=int, delimiter=",")

    def create_game(
        self,
        bot_id: str,
        board_id: str = "empty_7x7",
        human_player: Literal[1, 2] = 1,
    ) -> GameStateResponse:
        available_bots = {b.id for b in self.list_bots()}
        if bot_id not in available_bots:
            raise InvalidActionError(f"Unknown or unsupported bot '{bot_id}'.")

        board = self._load_board(board_id)
        game_id = uuid.uuid4().hex
        session = GameSession(
            game_id=game_id,
            board_id=board_id,
            board=board,
            bot_id=bot_id,
            human_player=human_player,
        )

        with self._lock:
            self._sessions[game_id] = session
            while len(self._sessions) > self.max_sessions:
                self._sessions.popitem(last=False)

        return session.to_response()

    def get_session(self, game_id: str) -> GameSession:
        with self._lock:
            session = self._sessions.get(game_id)
            if session is None:
                raise GameNotFoundError(f"Game '{game_id}' not found.")
            self._sessions.move_to_end(game_id)
            return session
