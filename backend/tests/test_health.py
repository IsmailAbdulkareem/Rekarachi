"""S1: valid startup, dependency-free liveness and browser access."""

import asyncio
from unittest.mock import Mock

import httpx
import psycopg
import pytest

from setup_fixtures import LOCAL_ORIGIN, PREVIEW_ORIGIN, synthetic_environment


@pytest.fixture
def isolated_api(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for key, value in synthetic_environment().items():
        monkeypatch.setenv(key, value)
    connect = Mock(side_effect=AssertionError("Health must not access the database"))
    monkeypatch.setattr(psycopg, "connect", connect)
    monkeypatch.setattr(psycopg.Connection, "connect", connect)
    monkeypatch.setattr(psycopg.AsyncConnection, "connect", connect)
    yield
    connect.assert_not_called()


pytestmark = pytest.mark.usefixtures("isolated_api")


async def request_health(method="GET", origin=None):
    # Import after configuring the environment, never during pytest collection.
    from app.main import app

    headers = {"Origin": origin} if origin else {}
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = "GET"
        headers["Access-Control-Request-Headers"] = (
            "Authorization, Content-Type, Idempotency-Key"
        )
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, "/health", headers=headers)


def test_public_health_without_database():
    response = asyncio.run(request_health())
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("origin", [LOCAL_ORIGIN, PREVIEW_ORIGIN])
def test_allowed_browser_get(origin):
    response = asyncio.run(request_health(origin=origin))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["access-control-allow-origin"] == origin


def test_allowed_preflight():
    response = asyncio.run(request_health("OPTIONS", LOCAL_ORIGIN))
    assert response.is_success
    assert response.headers["access-control-allow-origin"] == LOCAL_ORIGIN
    methods = response.headers["access-control-allow-methods"].split(",")
    assert {method.strip() for method in methods} == {"GET", "POST"}
    headers = response.headers["access-control-allow-headers"].lower().split(",")
    assert {"authorization", "content-type", "idempotency-key"} <= {
        header.strip() for header in headers
    }


@pytest.mark.parametrize("method", ["GET", "OPTIONS"])
@pytest.mark.parametrize("origin", ["http://localhost:3001", PREVIEW_ORIGIN + ".invalid"])
def test_unlisted_origin_gets_no_browser_grant(method, origin):
    response = asyncio.run(request_health(method, origin))
    assert "access-control-allow-origin" not in response.headers
    if method == "OPTIONS":
        assert response.status_code == 400
    else:
        # The resource is public. CORS controls browser access to its response.
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
