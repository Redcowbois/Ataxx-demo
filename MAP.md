# Codebase Map (`Ataxx-demo`)

Quick navigation guide for both **humans** and **AI agents**. Keep this file updated whenever files are added, moved, or renamed.

## Directory Tree

```text
Ataxx-demo/
├── MAP.md                         # This file — top-level codebase index
├── README.md                      # Setup, CLI usage, web server, and project overview
├── app.py                         # Root web server launcher (delegates to src/web/app.py)
├── Dockerfile                     # Backend container image (Cloud Run / Docker compatible)
├── .dockerignore                  # Excludes venv, git, tests, artifacts from image build
├── simulator.py                   # Root CLI entry point (delegates to src/simulation/simulator.py)
├── requirements.txt               # Full Python dependencies (CLI + UI + tests)
├── requirements-backend.txt       # Slim runtime dependencies for the FastAPI container
├── authors.yaml                   # Team author metadata
├── LICENSE                        # MIT license
├── .gitignore
├── src/
│   ├── __init__.py                # Package marker
│   ├── core/                      # Game engine, rules, constants, agent registry
│   │   ├── __init__.py            # Re-exports core symbols
│   │   ├── constants.py           # Board bounds, player IDs/names/colors
│   │   ├── helpers.py             # MoveCoordinates, move validity, execution, endgame check
│   │   ├── registry.py            # AGENT_REGISTRY dict and @register_agent decorator
│   │   └── world.py               # World game loop, turn timer, exception fallback, rendering hook
│   ├── agents/                    # Player agents (all registered on package import)
│   │   ├── __init__.py            # Imports & registers all agents; defines unique aliases
│   │   ├── base.py                # Base Agent class interface (step, name, autoplay)
│   │   ├── random_agent.py        # "random_agent" — picks a random legal move
│   │   ├── human_agent.py         # "human_agent" — interactive CLI input player
│   │   ├── greedy_corners_agent.py# "greedy_corners_agent" — 1-ply heuristic (score + corners - opp mobility)
│   │   ├── mcts_agent.py          # "mcts_agent" — MCTS prototype with Beta-sampled expansion
│   │   └── student_agent.py       # "student_agent" — bitmask move gen + iterative deepening alpha-beta
│   ├── simulation/                # Match runner & autoplay evaluation
│   │   ├── __init__.py            # Re-exports Simulator, get_args, main
│   │   └── simulator.py           # CLI parser, Simulator.run(), Simulator.autoplay()
│   ├── ui/                        # Visualization
│   │   ├── __init__.py            # Re-exports UIEngine
│   │   └── renderer.py            # Matplotlib live board renderer (optional PDF frame export)
│   ├── utils/                     # Shared helpers & diagnostics
│   │   ├── __init__.py            # Re-exports all_logging_disabled, SimpleProfiler
│   │   ├── logging_utils.py       # Context manager to silence logging during autoplay
│   │   └── profiler.py            # Standalone SimpleProfiler decorator/report utility
│   └── web/                       # FastAPI web backend + Vanilla HTML/CSS/JS frontend
│       ├── __init__.py            # Re-exports app, create_app
│       ├── app.py                 # FastAPI routes (/ataxx/api/*) and StaticFiles mount at /ataxx
│       ├── schemas.py             # Pydantic request/response models
│       ├── service.py             # GameSession & GameManager (sessions, passes, bots)
│       └── static/                # Static frontend assets served directly by FastAPI (or GitHub Pages)
│           ├── index.html         # Single-column editorial UI (masthead, inline controls, board)
│           ├── styles.css         # Off-white paper, 1px ink hairlines, hatched obstacles, clone/jump markers
│           ├── config.js          # Runtime API_BASE_URL config (empty for same-origin; injected on GH Pages)
│           └── app.js             # Fetch API client, in-place board updates, bot turn loop, Escape to deselect
├── .github/workflows/
│   ├── deploy-backend.yml         # Cloud Run auto-deploy workflow for backend changes
│   └── pages.yml                  # GitHub Pages deploy workflow for src/web/static/
├── tests/
│   └── test_web_api.py            # Automated pytest suite for FastAPI endpoints & game flow
├── boards/                        # 7x7 CSV board layouts (0=empty, 1=P1, 2=P2, 3=obstacle)
│   ├── big_x.csv
│   ├── empty_7x7.csv              # Default board when --board_path is omitted
│   ├── plus1.csv
│   ├── plus2.csv
│   ├── point4.csv
│   ├── the_circle.csv
│   ├── the_wall.csv
│   └── watch_the_sides.csv
└── artifacts/                     # Non-code debug outputs and scratch dumps
    └── temp.txt                   # Saved MCTS UCT tree trace
```

## Quick Lookup Table ("Where do I find X?")

| Looking for... | Path | Key Symbols |
|---|---|---|
| **Run interactive web site** | `app.py` | `app` (`uvicorn app:app`) |
| **FastAPI routes & static mount** | `src/web/app.py` | `create_app`, `app` |
| **Web game sessions & bot turns** | `src/web/service.py` | `GameManager`, `GameSession` |
| **Web API schemas** | `src/web/schemas.py` | `MetaResponse`, `GameStateResponse`, `MoveRequest` |
| **Web frontend (HTML/CSS/JS)** | `src/web/static/` | `index.html`, `styles.css`, `app.js` |
| **Web API tests** | `tests/test_web_api.py` | `pytest tests/test_web_api.py` |
| **Run a game from CLI** | `simulator.py` | `main()` (wraps `src.simulation.simulator`) |
| **CLI flags & autoplay loop** | `src/simulation/simulator.py` | `get_args`, `Simulator`, `main` |
| **Game loop & turn execution** | `src/core/world.py` | `World`, `step`, `render` |
| **Ataxx rules & board helpers** | `src/core/helpers.py` | `MoveCoordinates`, `get_valid_moves`, `check_move_validity`, `execute_move`, `check_endgame`, `count_disc_count_change`, `random_move` |
| **Agent registration** | `src/core/registry.py` | `AGENT_REGISTRY`, `register_agent` |
| **Constants (players, colors, bounds)** | `src/core/constants.py` | `MIN_BOARD_SIZE`, `MAX_BOARD_SIZE`, `PLAYER_1_*`, `PLAYER_2_*`, `OBSTACLE_COLOR` |
| **Agent base interface** | `src/agents/base.py` | `Agent` |
| **Main competition agent** | `src/agents/student_agent.py` | `StudentAgent`, `MinimaxNode`, `super_fast_moves`, `board_to_bitmasks`, `PROFILER` |
| **MCTS agent** | `src/agents/mcts_agent.py` | `StudentAgent` (alias `MCTSAgent`), `MCTSNode`, `evaluate_action` |
| **Greedy heuristic agent** | `src/agents/greedy_corners_agent.py` | `StudentAgent` (alias `GreedyCornersAgent`) |
| **Random / Human agents** | `src/agents/random_agent.py`, `src/agents/human_agent.py` | `RandomAgent`, `HumanAgent` |
| **Board visualization UI** | `src/ui/renderer.py` | `UIEngine` |
| **Silence logs in autoplay** | `src/utils/logging_utils.py` | `all_logging_disabled` |
| **Method-level timing profiler** | `src/utils/profiler.py` | `SimpleProfiler` |
| **Board layouts (CSV)** | `boards/*.csv` | `empty_7x7.csv` (default) |
| **Debug tree trace dump** | `artifacts/temp.txt` | — |

## Architecture & Import Flow

```text
simulator.py (root shim)
  └─> src/simulation/simulator.py
        ├─> src/utils/logging_utils.py
        └─> src/core/world.py
              ├─> src/agents/__init__.py  (triggers @register_agent for all agents)
              │     ├─> src/agents/base.py
              │     ├─> src/core/helpers.py
              │     └─> src/core/registry.py
              ├─> src/core/constants.py
              ├─> src/core/helpers.py
              ├─> src/core/registry.py
              └─> src/ui/renderer.py
                    └─> src/core/constants.py
```

## Registered Agent Names

Use these strings with `--player_1` and `--player_2`:

- `random_agent` → `src/agents/random_agent.py`
- `human_agent` → `src/agents/human_agent.py`
- `greedy_corners_agent` → `src/agents/greedy_corners_agent.py`
- `mcts_agent` → `src/agents/mcts_agent.py`
- `student_agent` → `src/agents/student_agent.py`

## Common Commands

```bash
# Start interactive web UI (http://127.0.0.1:8000/ataxx/)
python app.py
# or with auto-reload during development
uvicorn app:app --reload

# Run web API tests
pytest tests/test_web_api.py -v

# Single game (console output)
python simulator.py --player_1 random_agent --player_2 random_agent

# Single game with Matplotlib UI
python simulator.py --player_1 human_agent --player_2 student_agent --display

# Autoplay evaluation (default 100 games, alternating sides)
python simulator.py --player_1 student_agent --player_2 greedy_corners_agent --autoplay --autoplay_runs 20

# Run module directly
python -m src.simulation.simulator --player_1 random_agent --player_2 random_agent
```

## Notes for Adding a New Agent

1. Create `src/agents/<your_agent>.py`, inheriting from `src.agents.base.Agent`.
2. Decorate your class with `@register_agent("<your_agent>")` imported from `src.core.registry`.
3. Import helpers from `src.core.helpers` (`get_valid_moves`, `execute_move`, `check_endgame`, etc.).
4. Add an import line in `src/agents/__init__.py` so it registers automatically.
5. Update this `MAP.md` table and registered agent list.

> **Course autograder note:** The original COMP 424 submission template expected `student_agent.py` to import from flat top-level modules (`agents.agent`, `store`, `helpers`). If submitting to an external autograder using the original repo layout, revert those 3 import lines inside the submitted copy only.
