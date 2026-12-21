"""Automated API and gameplay tests for the FastAPI Ataxx web backend."""

from __future__ import annotations

import time

import numpy as np
import pytest
from fastapi.testclient import TestClient

from src.web.app import create_app
from src.web.service import GameManager, GameSession


@pytest.fixture
def client() -> TestClient:
    app = create_app(GameManager())
    return TestClient(app)


def test_serves_static_index_under_ataxx_subpath(client: TestClient) -> None:
    # Visiting /ataxx without trailing slash redirects cleanly to /ataxx/
    redir = client.get("/ataxx", follow_redirects=False)
    assert redir.status_code == 307
    assert redir.headers["location"] == "/ataxx/"

    res = client.get("/ataxx/")
    assert res.status_code == 200
    assert "Ataxx" in res.text
    assert 'href="styles.css"' in res.text
    assert 'href="favicon.svg"' in res.text
    assert 'href="COMP424_Report.pdf"' in res.text
    assert 'src="config.js"' in res.text
    assert 'src="app.js"' in res.text

    assert client.get("/ataxx/styles.css").status_code == 200
    assert client.get("/ataxx/favicon.svg").status_code == 200
    assert client.get("/ataxx/COMP424_Report.pdf").status_code == 200
    assert client.get("/ataxx/config.js").status_code == 200
    assert client.get("/ataxx/app.js").status_code == 200


def test_cors_headers_when_origins_configured() -> None:
    origin = "https://example.github.io"
    app = create_app(GameManager(), cors_origins=[origin])
    cors_client = TestClient(app)

    preflight = cors_client.options(
        "/ataxx/api/games",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == origin

    meta_res = cors_client.get("/ataxx/api/meta", headers={"Origin": origin})
    assert meta_res.status_code == 200
    assert meta_res.headers.get("access-control-allow-origin") == origin


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/ataxx/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_meta_lists_bots_and_boards(client: TestClient) -> None:
    res = client.get("/ataxx/api/meta")
    assert res.status_code == 200
    data = res.json()

    bot_ids = {b["id"] for b in data["bots"]}
    assert bot_ids == {
        "random_agent",
        "greedy_corners_agent",
        "mcts_agent",
        "student_agent",
    }
    assert "human_agent" not in bot_ids

    board_ids = {b["id"] for b in data["boards"]}
    assert "empty_7x7" in board_ids
    assert "big_x" in board_ids
    assert "the_wall" in board_ids
    assert len(board_ids) == 8


def test_create_game_human_first_and_valid_move_classification(client: TestClient) -> None:
    res = client.post(
        "/ataxx/api/games",
        json={"bot_id": "random_agent", "board_id": "empty_7x7", "human_player": 1},
    )
    assert res.status_code == 200
    state = res.json()

    assert state["status"] == "in_progress"
    assert state["human_player"] == 1
    assert state["bot_player"] == 2
    assert state["current_player"] == 1
    assert state["piece_counts"] == {"1": 2, "2": 2}
    assert len(state["valid_moves"]) > 0

    move_types = {m["move_type"] for m in state["valid_moves"]}
    assert move_types == {"clone", "jump"}

    # Verify a clone move adds 1 disc and passes turn to bot
    clone_move = next(m for m in state["valid_moves"] if m["move_type"] == "clone")
    move_res = client.post(
        f"/ataxx/api/games/{state['game_id']}/move",
        json={"src": clone_move["src"], "dest": clone_move["dest"]},
    )
    assert move_res.status_code == 200
    after_human = move_res.json()
    assert after_human["piece_counts"]["1"] == 3
    assert after_human["current_player"] == 2
    assert after_human["last_move"]["move_type"] == "clone"
    assert after_human["valid_moves"] == []

    # Bot takes its turn
    bot_res = client.post(f"/ataxx/api/games/{state['game_id']}/bot-move")
    assert bot_res.status_code == 200
    after_bot = bot_res.json()
    assert after_bot["current_player"] == 1
    assert after_bot["move_count"] == 2
    assert after_bot["last_move"]["player"] == 2
    assert len(after_bot["valid_moves"]) > 0


def test_create_game_human_second_bot_moves_first(client: TestClient) -> None:
    res = client.post(
        "/ataxx/api/games",
        json={"bot_id": "greedy_corners_agent", "board_id": "big_x", "human_player": 2},
    )
    assert res.status_code == 200
    state = res.json()

    assert state["human_player"] == 2
    assert state["bot_player"] == 1
    assert state["current_player"] == 1
    assert state["valid_moves"] == []

    # Human trying to move out of turn is rejected
    bad_turn = client.post(
        f"/ataxx/api/games/{state['game_id']}/move",
        json={"src": [0, 6], "dest": [0, 5]},
    )
    assert bad_turn.status_code == 400

    # Bot plays opening move as Player 1
    bot_res = client.post(f"/ataxx/api/games/{state['game_id']}/bot-move")
    assert bot_res.status_code == 200
    after_bot = bot_res.json()
    assert after_bot["current_player"] == 2
    assert after_bot["last_move"]["player"] == 1
    assert len(after_bot["valid_moves"]) > 0


def test_illegal_move_and_unknown_game_errors(client: TestClient) -> None:
    assert client.get("/ataxx/api/games/does-not-exist").status_code == 404
    assert (
        client.post(
            "/ataxx/api/games",
            json={"bot_id": "human_agent", "board_id": "empty_7x7", "human_player": 1},
        ).status_code
        == 400
    )

    state = client.post(
        "/ataxx/api/games",
        json={"bot_id": "random_agent", "board_id": "the_wall", "human_player": 1},
    ).json()

    # Jump 3 tiles away -> illegal
    bad_move = client.post(
        f"/ataxx/api/games/{state['game_id']}/move",
        json={"src": [0, 0], "dest": [3, 3]},
    )
    assert bad_move.status_code == 400


@pytest.mark.parametrize(
    "bot_id",
    ["random_agent", "greedy_corners_agent", "mcts_agent", "student_agent"],
)
def test_all_registered_bots_can_play_a_turn(client: TestClient, bot_id: str) -> None:
    state = client.post(
        "/ataxx/api/games",
        json={"bot_id": bot_id, "board_id": "empty_7x7", "human_player": 2},
    ).json()

    started = time.monotonic()
    res = client.post(f"/ataxx/api/games/{state['game_id']}/bot-move")
    elapsed = time.monotonic() - started
    assert res.status_code == 200
    assert elapsed >= 0.28
    after = res.json()
    assert after["move_count"] == 1
    assert after["last_move"]["player"] == 1


def test_forced_pass_and_elimination_endgame() -> None:
    # Board where P1 can capture P2's only piece, eliminating P2 immediately
    board = np.array(
        [
            [1, 0, 2, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
        ],
        dtype=int,
    )
    session = GameSession(
        game_id="elim-test",
        board_id="custom",
        board=board,
        bot_id="random_agent",
        human_player=1,
    )
    res = session.apply_human_move(src=(0, 0), dest=(0, 1))
    assert res.status == "finished"
    assert res.winner == 1
    assert res.piece_counts["2"] == 0

    # Board where P2 is trapped behind obstacles while P1 still has moves -> forced pass
    trapped_board = np.array(
        [
            [2, 3, 3, 0, 0, 0, 0],
            [3, 3, 3, 0, 0, 0, 0],
            [3, 3, 3, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 1],
        ],
        dtype=int,
    )
    trapped_session = GameSession(
        game_id="pass-test",
        board_id="custom",
        board=trapped_board,
        bot_id="random_agent",
        human_player=1,
    )
    res2 = trapped_session.apply_human_move(src=(6, 6), dest=(6, 5))
    assert res2.status == "in_progress"
    assert res2.current_player == 1
    assert res2.notice is not None and "passed" in res2.notice.lower()
