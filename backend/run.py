"""Starts the server: python backend/run.py [--reload]"""

import argparse
import logging
from pathlib import Path

import uvicorn
from app.config import Config
from app.web import server_options

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true", help="restart when code changes")
    options = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
    folder = str(Path(__file__).parent)
    uvicorn.run(
        "app.main:app",
        host=options.host,
        port=options.port,
        reload=options.reload,
        reload_dirs=[folder] if options.reload else None,
        app_dir=folder,
        **server_options(Config()),
    )
