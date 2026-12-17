"""Starts the sandbox service: python -m sandbox.run. Docker must be running."""

import argparse
import logging
import os
import sys

import uvicorn

from sandbox.containers import build_image, remove_leftovers
from sandbox.service import create_service

DEVELOPMENT_SECRET = "development"  # Only accepted on this computer. Same in the game server

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8100)
    options = parser.parse_args()

    secret = os.environ.get("SANDBOX_SECRET", DEVELOPMENT_SECRET)
    if options.host != "127.0.0.1" and secret == DEVELOPMENT_SECRET:
        sys.exit("Set SANDBOX_SECRET before letting other computers connect.")

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
    build_image()
    remove_leftovers()
    uvicorn.run(create_service(secret), host=options.host, port=options.port)
