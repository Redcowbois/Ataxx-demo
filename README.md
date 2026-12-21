# Ataxx!

Web app containing a demo of our Ataxx game playing agent. The agent itself uses iterative deepening on the game tree with alpha-beta pruning.

See [MAP.md](MAP.md) for the full codebase directory structure and quick file lookup.

**Project Description & Template** : https://www.overleaf.com/read/khdfckprxqtn#a952b1

## Setup
To setup your Python environment, we highly suggest using virtualenv to keep your dependencies in order. Run:
```bash
python3.10 -m venv env_name
```

To setup the game, clone this repository and install the dependencies. Be sure to have your virtual environment activated.
```bash
pip install -r requirements.txt
```

## Playing in the Browser (Interactive Web UI)

You can play Ataxx against any registered bot in your browser using the FastAPI web app:

```bash
python app.py
# or with auto-reload:
uvicorn app:app --reload
```

Then open `http://127.0.0.1:8000/ataxx/` to pick a bot (`Random`, `Greedy Corners`, `MCTS`, or `Student Alpha-Beta`), choose a board map from `boards/`, select your side (Blue or Brown), and play.

The app mounts at `/ataxx` by default (suitable for `domain.com/ataxx`). You can override the mount prefix via the `ATAXX_BASE_PATH` environment variable (e.g., `ATAXX_BASE_PATH=""` if your reverse proxy strips `/ataxx`).

## About

This is a class project for COMP 424, McGill University, Fall 2025 (it was originally forked with the permission of Jackie Cheung and David Meger).

## License

[MIT](LICENSE)
