"""Read-only PostgreSQL readiness command."""

import sys

import psycopg
from pydantic import ValidationError

from ..settings import DatabaseSettings


def main() -> int:
    try:
        settings = DatabaseSettings()
    except ValidationError:
        print("Invalid or missing DATABASE_URL.", file=sys.stderr)
        return 1

    try:
        with psycopg.connect(
            settings.database_url.get_secret_value(),
            connect_timeout=5,
            autocommit=True,
            options="-c statement_timeout=3000",
        ) as connection:
            if connection.execute("SELECT 1").fetchone() != (1,):
                print("Unexpected PostgreSQL readiness result.", file=sys.stderr)
                return 1
    except psycopg.Error:
        print("PostgreSQL readiness check failed.", file=sys.stderr)
        return 1

    print("PostgreSQL is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
