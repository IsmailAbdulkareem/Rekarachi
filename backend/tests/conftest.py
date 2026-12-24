"""Real PostgreSQL for domain tests: an embedded, throwaway server. Identity is faked at the verifier."""

from io import BytesIO
import importlib
import sys

from fastapi.testclient import TestClient
from PIL import Image
import psycopg
import pytest

from setup_fixtures import synthetic_environment


@pytest.fixture(scope="session")
def database_url(tmp_path_factory):
    import pgserver

    server = pgserver.get_server(tmp_path_factory.mktemp("pg"))
    from app.db.migrate import migrate

    url = server.get_uri()
    assert migrate(url) == ["001_init.sql"]
    assert migrate(url) == []
    yield url
    server.cleanup()


@pytest.fixture
def api(database_url, monkeypatch, tmp_path):
    """api(sub) returns a TestClient acting as that subject. sub 'manager' is management."""
    monkeypatch.chdir(tmp_path)
    for key, value in {**synthetic_environment(), "DATABASE_URL": database_url, "GEMINI_API_KEY": ""}.items():
        monkeypatch.setenv(key, value)
    with psycopg.connect(database_url) as conn:
        conn.execute("TRUNCATE request_keys, pickups, offers, listing_contacts, listings, report_events, reports, photos, profiles")
        conn.execute(
            """INSERT INTO profiles (clerk_id, role, display_name) VALUES
            ('user_a','user','Resident A'), ('user_b','user','Resident B'),
            ('kabari_east','kabari','Kabari East'), ('kabari_west','kabari','Kabari West')"""
        )
    saved = {name: sys.modules.pop(name) for name in list(sys.modules) if name == "app" or name.startswith("app.")}
    main = importlib.import_module("app.main")
    actor = importlib.import_module("app.auth.actor")
    pool = importlib.import_module("app.db.pool")
    from fastapi import Request

    async def fake_identity(request: Request):
        sub = request.headers["x-test-sub"]
        return sub, sub == "manager"

    main.app.dependency_overrides[actor.get_identity] = fake_identity
    yield lambda sub: TestClient(main.app, headers={"x-test-sub": sub})
    pool.get_pool().close()
    for name in [n for n in sys.modules if n == "app" or n.startswith("app.")]:
        del sys.modules[name]
    sys.modules.update(saved)


@pytest.fixture
def photo(api):
    """photo(sub, purpose, color) uploads a synthetic image and returns its id."""

    def upload(sub, purpose, color="red"):
        buffer = BytesIO()
        Image.new("RGB", (40, 30), color).save(buffer, "PNG")
        response = api(sub).post("/v1/photos", files={"file": ("x.png", buffer.getvalue())}, data={"purpose": purpose})
        assert response.status_code == 201, response.text
        return response.json()["photoId"]

    return upload
