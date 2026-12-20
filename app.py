"""Root launcher for the interactive Ataxx web server.

Usage:
    python app.py
    uvicorn app:app --reload
"""

import uvicorn

from src.web.app import app

__all__ = ["app"]

if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=9000, reload=False)
