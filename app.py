"""Deployment entry point for the Campus Connect API."""

import os

from dotenv import load_dotenv

load_dotenv("backend/.env")

from backend.app import app

__all__ = ["app"]


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
    )
