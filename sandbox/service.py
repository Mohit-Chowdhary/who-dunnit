"""The only way in: POST /run, with the shared secret."""

import logging
import os
import secrets
import threading
import time

from fastapi import FastAPI, Header, HTTPException

from sandbox.containers import Job, Outcome, SandboxBrokenError, run

log = logging.getLogger(__name__)


def create_service(secret: str, at_once: int | None = None) -> FastAPI:
    """`at_once` is how many containers may run together. The rest wait their turn."""
    turns = threading.Semaphore(at_once or 2 * (os.cpu_count() or 1))  # Each gets half a core
    service = FastAPI(title="Who Dunnit sandbox", docs_url=None, redoc_url=None, openapi_url=None)

    @service.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @service.post("/run")
    def run_job(job: Job, x_sandbox_secret: str = Header("")) -> Outcome:
        if not secrets.compare_digest(x_sandbox_secret.encode(), secret.encode()):
            raise HTTPException(403)
        turns.acquire()
        began = time.monotonic()
        try:
            return run(job, when_gone=turns.release)
        except SandboxBrokenError as error:
            log.exception("A container didn't start. Is Docker running?")
            raise HTTPException(503) from error
        finally:
            log.info("Ran code in %.2f seconds", time.monotonic() - began)

    return service
