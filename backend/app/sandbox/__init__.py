"""Runs player code safely, somewhere else.

Other modules may only import from this file. See README.md.
"""

from app.sandbox._sandbox import Result, Run, Sandbox

__all__ = ["Result", "Run", "Sandbox"]
