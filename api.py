"""Entry point: run "python api.py" or "uvicorn api:app"."""

import logging

import uvicorn

from gita_gpt.app import create_app
from gita_gpt.config import load_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

settings = load_settings()
app = create_app(settings)

if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)
