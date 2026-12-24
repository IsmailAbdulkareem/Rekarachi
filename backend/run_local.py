"""Demo server on an embedded PostgreSQL in backend/.localdb: python run_local.py

Use it when DATABASE_URL is unreachable. Identity still uses the real providers from .env.
"""

import os
from pathlib import Path

import pgserver
import uvicorn

from app.db.migrate import migrate

if __name__ == "__main__":
    server = pgserver.get_server(Path(__file__).parent / ".localdb")
    os.environ["DATABASE_URL"] = server.get_uri()
    print("Migrations:", migrate(server.get_uri()) or "up to date")
    uvicorn.run("app.main:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
