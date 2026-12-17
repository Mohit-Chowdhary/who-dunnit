"""Runs the real sandbox service on a free port, for tests."""

import contextlib
import subprocess
import threading
import time
from collections.abc import Iterator

import uvicorn
from fastapi import FastAPI

from sandbox.containers import LABEL, build_image
from sandbox.service import create_service

SECRET = "a secret only for tests"


@contextlib.contextmanager
def served(app: FastAPI) -> Iterator[str]:
    """Serve an app and give back its address."""
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_config=None))
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        while not server.started:
            assert thread.is_alive()
            time.sleep(0.01)
        yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    finally:
        server.should_exit = True
        thread.join()


@contextlib.contextmanager
def running_sandbox(at_once: int | None = None) -> Iterator[str]:
    try:
        build_image()
    except (OSError, subprocess.CalledProcessError):
        raise RuntimeError("These tests need Docker. Start Docker Desktop and try again.") from None
    with served(create_service(SECRET, at_once)) as address:
        yield address


def containers() -> list[str]:
    """Every container the sandbox has right now."""
    return subprocess.run(
        ["docker", "ps", "--all", "--quiet", "--filter", f"label={LABEL}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
