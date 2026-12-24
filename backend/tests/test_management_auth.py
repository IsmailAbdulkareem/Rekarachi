"""MGTA-01 acceptance tests with synthetic identities and mocked Auth providers."""

import asyncio
from base64 import urlsafe_b64encode
import importlib
import json
import sys

from fastapi import Depends, FastAPI
import httpx
from pydantic import ValidationError
import pytest

from setup_fixtures import REDACTION_MARKER, synthetic_environment


PROJECT = "https://management.example.invalid"
ISSUER = f"{PROJECT}/auth/v1"
CLERK_ISSUER = "https://clerk.example.invalid"
MANAGER = "547c63c2-0ba6-4c78-90ed-e026aea8b57d"
OTHER_USER = "740fd28a-7ef2-46f6-b995-d508d355fd54"
PUBLISHABLE_KEY = "sb_publishable_fixture"


@pytest.fixture
def management_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    values = {
        **synthetic_environment(),
        "SUPABASE_URL": PROJECT,
        "SUPABASE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
        "MANAGEMENT_SUPABASE_USER_ID": MANAGER,
        "CLERK_ISSUER": CLERK_ISSUER,
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)


def encode_segment(data):
    return urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")


def fixture_token(issuer, subject, case):
    # Signature verification is replaced at the provider boundary in these tests.
    header = encode_segment({"alg": "ES256", "typ": "JWT"})
    claims = encode_segment({"iss": issuer, "sub": subject, "jti": case})
    return f"{header}.{claims}.fixture"


def request(app, path, token):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            return await client.get(path, headers=headers)

    return asyncio.run(send())


def assert_safe_error(response, status, token=None):
    assert response.status_code == status
    body = response.json()
    assert isinstance(body["code"], str) and body["code"]
    assert isinstance(body["message"], str) and body["message"]
    assert "role" not in body
    for value in (token, REDACTION_MARKER, PUBLISHABLE_KEY):
        assert not value or value not in response.text


@pytest.fixture
def supabase(monkeypatch):
    responses = {}
    received = []
    send = httpx.AsyncClient.send

    async def mock_send(client, outbound, *args, **kwargs):
        if outbound.url.host == "test":
            return await send(client, outbound, *args, **kwargs)
        assert str(outbound.url) == f"{ISSUER}/user"
        assert outbound.method == "GET"
        assert outbound.headers["apikey"] == PUBLISHABLE_KEY
        auth = outbound.headers["Authorization"]
        received.append(auth)
        result = responses.get(auth)
        if result == "timeout":
            raise httpx.ReadTimeout(REDACTION_MARKER, request=outbound)
        status, data = result or (401, {"message": REDACTION_MARKER})
        return httpx.Response(status, json=data, request=outbound)

    monkeypatch.setattr(httpx.AsyncClient, "send", mock_send)
    return responses, received


def test_designated_manager_gets_role(management_env, supabase, monkeypatch):
    token = fixture_token(ISSUER, MANAGER, "ready")
    responses, received = supabase
    responses[f"Bearer {token}"] = (200, {"id": MANAGER})
    monkeypatch.delitem(sys.modules, "app.main", raising=False)
    app = importlib.import_module("app.main").app

    response = request(app, "/v1/me", token)

    assert response.status_code == 200
    assert response.json()["role"] == "management"
    assert received == [f"Bearer {token}"]


@pytest.fixture
def protected_app(management_env, monkeypatch):
    # Mount the real dependency on a test-only route until cleanup APIs exist.
    monkeypatch.delitem(sys.modules, "app.auth.management", raising=False)
    management = importlib.import_module("app.auth.management")
    monkeypatch.delitem(sys.modules, "app.main", raising=False)
    handlers = importlib.import_module("app.main").app.exception_handlers
    app = FastAPI(exception_handlers=handlers)

    @app.get("/fixture/management", dependencies=[Depends(management.require_management)])
    async def protected():
        return {"role": "management"}

    return app, management


@pytest.mark.parametrize("case", ["missing", "invalid", "expired", "wrong-project"])
def test_management_rejects_invalid_session(protected_app, supabase, case):
    app, _ = protected_app
    issuer = "https://wrong.example.invalid/auth/v1" if case == "wrong-project" else ISSUER
    token = None if case == "missing" else fixture_token(issuer, MANAGER, case)
    assert_safe_error(request(app, "/fixture/management", token), 401, token)


def test_verified_id_overrides_unverified_manager_claim(protected_app, supabase):
    app, _ = protected_app
    token = fixture_token(ISSUER, MANAGER, "different-verified-user")
    responses, received = supabase
    responses[f"Bearer {token}"] = (
        200,
        {"id": OTHER_USER, "user_metadata": {"role": "management"}},
    )
    assert_safe_error(request(app, "/fixture/management", token), 403, token)
    assert received == [f"Bearer {token}"]


@pytest.mark.parametrize("role", ["user", "kabari"])
def test_management_denies_verified_clerk_users(protected_app, supabase, monkeypatch, role):
    app, management = protected_app
    token = fixture_token(CLERK_ISSUER, f"user_{role}", role)
    _, received = supabase

    async def verify_clerk_session(candidate):
        assert candidate == token
        return f"user_{role}"

    monkeypatch.setattr(management, "verify_clerk_session", verify_clerk_session)
    assert_safe_error(request(app, "/fixture/management", token), 403, token)
    assert not received


@pytest.mark.parametrize("outage", ["timeout", "unavailable"])
def test_auth_provider_outage_fails_closed(protected_app, supabase, outage):
    app, _ = protected_app
    token = fixture_token(ISSUER, MANAGER, outage)
    responses, _ = supabase
    responses[f"Bearer {token}"] = (
        "timeout" if outage == "timeout" else (503, {"message": REDACTION_MARKER})
    )
    assert_safe_error(request(app, "/fixture/management", token), 503, token)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("MANAGEMENT_SUPABASE_USER_ID", None),
        ("MANAGEMENT_SUPABASE_USER_ID", " "),
        ("MANAGEMENT_SUPABASE_USER_ID", "not-a-uuid"),
        ("SUPABASE_URL", None),
        ("SUPABASE_URL", "not-a-url"),
        ("SUPABASE_PUBLISHABLE_KEY", None),
        ("SUPABASE_PUBLISHABLE_KEY", " "),
    ],
)
def test_supabase_management_settings_are_required(management_env, monkeypatch, name, value):
    from app.settings import Settings

    if value is None:
        monkeypatch.delenv(name, raising=False)
    else:
        monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError, match=f"(?i){name}"):
        Settings()
