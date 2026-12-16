"""The thin layer between browsers and the game.

Other modules may only import from this file. See README.md.
"""

from app.web._app import create_app
from app.web._contract import build_contract
from app.web._server import server_options

__all__ = ["build_contract", "create_app", "server_options"]
