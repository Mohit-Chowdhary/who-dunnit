"""The real game server, but the host may pick very short timers, so browser tests can play a
whole match quickly. The briefing and the time to reconnect are short too.

Only for tests: python e2e/quick_server.py --port 8011. It changes no game rules, only how long
things take and how often the PM jokes while people code. The sandbox address comes from SANDBOX_URL, as for the normal server.
"""

import argparse
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).parents[2] / "backend"))

from app.config import (
    Config,
    DefaultTimers,
    MatchRules,
    PmChances,
    Range,
    TimerRanges,
)
from app.web import create_app, server_options

QUICK = Config(
    timers=DefaultTimers(briefing=3),
    # Only the lowest choices change, so the lobby looks the same
    timer_ranges=TimerRanges(round=Range(5, 600), standup=Range(5, 300), repair=Range(5, 300)),
    match=MatchRules(reconnect_time=8),
    # These are too rare to wait for otherwise. How often results comments appear stays the same,
    # because one of them cuts the next timer
    pm=PmChances(coding_callout=1, repair_line=1),
)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8011)
    options = parser.parse_args()
    uvicorn.run(create_app(QUICK), host="127.0.0.1", port=options.port, **server_options(QUICK))
