"""Core game rules, constants, agent registry, and world engine."""

from .constants import (
    AGENT_NOT_FOUND_MSG,
    MAX_BOARD_SIZE,
    MIN_BOARD_SIZE,
    OBSTACLE_COLOR,
    PLAYER_1_COLOR,
    PLAYER_1_ID,
    PLAYER_1_NAME,
    PLAYER_2_COLOR,
    PLAYER_2_ID,
    PLAYER_2_NAME,
)
from .helpers import (
    MoveCoordinates,
    check_endgame,
    check_move_validity,
    count_disc_count_change,
    execute_move,
    get_directions,
    get_two_tile_directions,
    get_valid_moves,
    random_move,
)
from .registry import AGENT_REGISTRY, register_agent
from .world import World

__all__ = [
    "AGENT_NOT_FOUND_MSG",
    "AGENT_REGISTRY",
    "MAX_BOARD_SIZE",
    "MIN_BOARD_SIZE",
    "MoveCoordinates",
    "OBSTACLE_COLOR",
    "PLAYER_1_COLOR",
    "PLAYER_1_ID",
    "PLAYER_1_NAME",
    "PLAYER_2_COLOR",
    "PLAYER_2_ID",
    "PLAYER_2_NAME",
    "World",
    "check_endgame",
    "check_move_validity",
    "count_disc_count_change",
    "execute_move",
    "get_directions",
    "get_two_tile_directions",
    "get_valid_moves",
    "random_move",
    "register_agent",
]
