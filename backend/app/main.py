"""The app that uvicorn loads. Start it with backend/run.py, which also sets the limits."""

from app.web import create_app

app = create_app()
