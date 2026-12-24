"""SET-07: readiness and rollback-only PostgreSQL lookup acceptance tests."""

import os
from pathlib import Path
import socket
import subprocess
import sys
from uuid import uuid4

from dotenv import dotenv_values
import psycopg
from psycopg.conninfo import conninfo_to_dict
from pydantic import SecretStr
import pytest

from setup_fixtures import REDACTION_MARKER


BACKEND = Path(__file__).resolve().parents[1]
MIGRATION = BACKEND / "migrations" / "001_lookups.sql"


def database_identity(url):
    try:
        info = conninfo_to_dict(url)
    except psycopg.Error:
        pytest.fail("Invalid database connection settings", pytrace=False)
    return info.get("host"), info.get("port", "5432"), info.get("dbname")


@pytest.fixture(scope="session")
def test_dsn():
    settings = {**dotenv_values(BACKEND / ".env", interpolate=False), **os.environ}
    url = (settings.get("TEST_DATABASE_URL") or "").strip()
    if not url:
        pytest.skip("Dedicated TEST_DATABASE_URL is not configured")
    app_url = settings.get("DATABASE_URL")
    if app_url and database_identity(url) == database_identity(app_url):
        pytest.fail("TEST_DATABASE_URL must use a separate database", pytrace=False)
    return SecretStr(url)


@pytest.fixture(scope="session")
def database(test_dsn):
    try:
        connection = psycopg.connect(
            test_dsn.get_secret_value(), connect_timeout=5, autocommit=True
        )
    except psycopg.Error:
        pytest.fail("Dedicated test database connection failed", pytrace=False)
    with connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)
        yield connection


def run_check(url):
    env = {
        **os.environ,
        "DATABASE_URL": url,
        "MANAGEMENT_SUPABASE_USER_ID": "",
        "SUPABASE_URL": "",
        "SUPABASE_PUBLISHABLE_KEY": "",
    }
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.db.check"],
            env=env, cwd=BACKEND, capture_output=True, text=True, timeout=15,
        )
    except subprocess.TimeoutExpired:
        pytest.fail("Readiness command exceeded 15 seconds", pytrace=False)
    output = result.stdout + result.stderr
    if "No module named" in output or "Error while finding module" in output:
        pytest.fail("Readiness module or dependency missing (SET-08)", pytrace=False)
    password = conninfo_to_dict(url).get("password")
    if any(value and value in output for value in (url, password, REDACTION_MARKER, "Traceback")):
        pytest.fail("Readiness diagnostics disclosed sensitive details", pytrace=False)
    if result.returncode and not output.strip():
        pytest.fail("Readiness failed without a diagnostic", pytrace=False)
    if "Invalid configuration" in output or "Invalid or missing DATABASE_URL" in output:
        pytest.fail("Readiness rejected a valid URL before checking the database", pytrace=False)
    return result.returncode


def test_unavailable_database():
    # Hold the port without listening so another service cannot accept the probe.
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", 0))
        port = endpoint.getsockname()[1]
        url = f"postgresql://fixture:{REDACTION_MARKER}@127.0.0.1:{port}/demo"
        assert run_check(url) != 0


def test_reachable_database(database, test_dsn):
    assert run_check(test_dsn.get_secret_value()) == 0


def lookup_tables(connection):
    return connection.execute(
        "SELECT to_regclass('private.areas'), to_regclass('private.crews')"
    ).fetchone()


@pytest.fixture
def lookups(database):
    if not MIGRATION.is_file():
        pytest.fail("Lookup migration missing (SET-09)", pytrace=False)
    if lookup_tables(database) != (None, None):
        pytest.fail("Refusing to run against existing lookup tables", pytrace=False)
    with database.transaction(force_rollback=True):
        database.execute("SET LOCAL statement_timeout = '5s'")
        database.execute(MIGRATION.read_text(encoding="utf-8"))
        yield database
    assert lookup_tables(database) == (None, None)


@pytest.mark.parametrize("table", ["areas", "crews"])
def test_private_uuid_primary_key(lookups, table):
    row = lookups.execute(
        """
        SELECT a.attname, a.atttypid = 'uuid'::regtype,
               NOT EXISTS (
                   SELECT FROM aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) acl
                   WHERE acl.grantee = 0 AND acl.privilege_type = 'SELECT'
               ),
               NOT EXISTS (
                   SELECT FROM pg_roles r WHERE r.rolname = 'anon'
                   AND has_table_privilege(r.oid, c.oid, 'SELECT')
               )
        FROM pg_class c
        JOIN pg_index i ON i.indrelid = c.oid AND i.indisprimary AND i.indnkeyatts = 1
        JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = i.indkey[0]
        WHERE c.oid = to_regclass(%s)
        """,
        ("private." + table,),
    ).fetchone()
    assert row == ("id", True, True, True)


def insert_area(db, name, lat=0, lng=0):
    db.execute(
        "INSERT INTO private.areas (id, name, center_lat, center_lng) VALUES (%s,%s,%s,%s)",
        (uuid4(), name, lat, lng),
    )


def insert_crew(db, name):
    db.execute("INSERT INTO private.crews (id, name) VALUES (%s,%s)", (uuid4(), name))


def test_inclusive_coordinate_limits(lookups):
    insert_area(lookups, "Synthetic minimum", -90, -180)
    insert_area(lookups, "Synthetic maximum", 90, 180)


@pytest.mark.parametrize(
    ("lat", "lng"),
    [(-91, 0), (91, 0), (0, -181), (0, 181), (None, 0), (0, None)],
)
def test_invalid_center(lookups, lat, lng):
    with pytest.raises(psycopg.IntegrityError), lookups.transaction():
        insert_area(lookups, "Synthetic area", lat, lng)


@pytest.mark.parametrize("insert", [insert_area, insert_crew])
def test_lookup_names(lookups, insert):
    insert(lookups, "Synthetic name")
    with pytest.raises(psycopg.errors.UniqueViolation), lookups.transaction():
        insert(lookups, "Synthetic name")
    for name in (None, "", "   "):
        with pytest.raises(psycopg.IntegrityError), lookups.transaction():
            insert(lookups, name)


def snapshot(db):
    areas = db.execute(
        "SELECT id, name, center_lat, center_lng FROM private.areas ORDER BY id"
    ).fetchall()
    crews = db.execute("SELECT id, name FROM private.crews ORDER BY id").fetchall()
    return areas, crews


def test_repeat_seed(lookups):
    from app.db.seed import seed

    seed(lookups)
    areas, crews = snapshot(lookups)
    assert len(areas) == 3
    assert len(crews) == 2
    seed(lookups)
    assert snapshot(lookups) == (areas, crews)


def test_seed_conflict_rolls_back(lookups):
    from app.db.seed import seed

    # Discover a real crew name without retaining any rehearsal writes.
    with lookups.transaction(force_rollback=True):
        seed(lookups)
        _, crews = snapshot(lookups)
    insert_crew(lookups, crews[-1][1])
    before = snapshot(lookups)
    # The seed, not this assertion, must roll back its failed writes.
    with pytest.raises((psycopg.errors.UniqueViolation, ValueError)):
        seed(lookups)
    assert snapshot(lookups) == before
