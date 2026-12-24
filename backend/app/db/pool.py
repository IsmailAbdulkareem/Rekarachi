"""One transaction per request. Rows are dicts."""

from collections.abc import Iterator
from functools import lru_cache
import hashlib
import json
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends
from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from ..errors import ApiError
from ..settings import load_settings


@lru_cache
def get_pool() -> ConnectionPool:
    # Opened on first use so /health does not depend on the database.
    return ConnectionPool(
        load_settings().database_url.get_secret_value(),
        min_size=1,
        max_size=5,
        timeout=10,
        # prepare_threshold=None keeps Supabase's connection pooler working.
        kwargs={"row_factory": dict_row, "prepare_threshold": None, "connect_timeout": 8},
        check=ConnectionPool.check_connection,
        open=True,
    )


def get_db() -> Iterator[Connection]:
    with get_pool().connection() as conn:
        yield conn


# "function" scope commits before the response is sent.
Db = Annotated[Connection, Depends(get_db, scope="function")]


def claim_key(conn: Connection, sub: str, operation: str, key: str | None, payload: dict) -> tuple[UUID, bool]:
    """Return (resource id, is_new). A replay of the same key and payload returns the original id."""
    new_id = uuid4()
    if not key:
        return new_id, True
    if len(key) > 200:
        raise ApiError(422, "invalid_key", "Idempotency-Key is too long.")
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    row = conn.execute(
        "INSERT INTO request_keys VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING resource_id",
        (sub, operation, key, digest, new_id),
    ).fetchone()
    if row:
        return new_id, True
    row = conn.execute(
        "SELECT payload_hash, resource_id FROM request_keys WHERE actor_sub=%s AND operation=%s AND key=%s",
        (sub, operation, key),
    ).fetchone()
    if row["payload_hash"] != digest:
        raise ApiError(409, "key_reused", "This request key was used for different content.")
    return row["resource_id"], False
