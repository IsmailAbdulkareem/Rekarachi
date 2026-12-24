"""Apply each migrations/*.sql file once: python -m app.db.migrate"""

from pathlib import Path

import psycopg

from ..settings import DatabaseSettings

MIGRATIONS = Path(__file__).parents[2] / "migrations"


def migrate(url: str) -> list[str]:
    applied = []
    with psycopg.connect(url, connect_timeout=10) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(727401)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
        done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name not in done:
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations VALUES (%s)", (path.name,))
                applied.append(path.name)
    return applied


if __name__ == "__main__":
    print("Applied:", migrate(DatabaseSettings().database_url.get_secret_value()) or "nothing new")
