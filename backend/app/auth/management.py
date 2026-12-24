"""Verify identities at their configured provider before granting access."""

import asyncio
import base64
import binascii
import json
from uuid import UUID

import httpx
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..settings import load_settings

settings = load_settings()
bearer = HTTPBearer(auto_error=False)


class AuthError(Exception):
    def __init__(self, status: int):
        self.status = status


def token_issuer(token: str) -> str:
    # Unverified data only selects a verifier. It never supplies a network URL.
    try:
        _, payload, _ = token.split(".")
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if isinstance(data, dict) and isinstance(data.get("iss"), str):
            return data["iss"]
    except (ValueError, binascii.Error, RecursionError):
        pass
    raise AuthError(401)


async def verify_clerk_session(token: str) -> str:
    from clerk_backend_api.security.types import (
        TokenVerificationError,
        TokenVerificationErrorReason,
        VerifyTokenOptions,
    )
    from clerk_backend_api.security.verifytoken import verify_token_async

    if not settings.clerk_secret_key:
        raise AuthError(503)
    options = VerifyTokenOptions(
        secret_key=settings.clerk_secret_key.get_secret_value(),
        authorized_parties=settings.allowed_origins,
    )
    try:
        claims = await asyncio.wait_for(verify_token_async(token, options), timeout=6)
    except TokenVerificationError as exc:
        if exc.reason == TokenVerificationErrorReason.JWK_FAILED_TO_LOAD:
            raise AuthError(503) from None
        raise AuthError(401) from None
    except (TimeoutError, httpx.HTTPError):
        raise AuthError(503) from None
    subject = claims.get("sub")
    if (
        claims.get("iss") != settings.clerk_issuer
        or claims.get("azp") not in settings.allowed_origins
        or not isinstance(subject, str)
        or not subject.startswith("user_")
    ):
        raise AuthError(401)
    return subject


async def require_management(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> UUID:
    if not credentials:
        raise AuthError(401)
    token = credentials.credentials
    issuer = token_issuer(token)
    if settings.clerk_issuer and issuer == settings.clerk_issuer:
        await verify_clerk_session(token)
        raise AuthError(403)

    auth_url = f"{str(settings.supabase_url).rstrip('/')}/auth/v1"
    if issuer != auth_url:
        raise AuthError(401)
    headers = {
        "Authorization": f"Bearer {token}",
        "apikey": settings.supabase_publishable_key.get_secret_value(),
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{auth_url}/user", headers=headers)
    except httpx.HTTPError:
        raise AuthError(503) from None
    if response.status_code in (400, 401, 403):
        raise AuthError(401)
    if response.status_code != 200:
        raise AuthError(503)
    try:
        verified_id = UUID(str(response.json()["id"]))
    except (KeyError, TypeError, ValueError):
        raise AuthError(503) from None
    if verified_id != settings.management_supabase_user_id:
        raise AuthError(403)
    return verified_id
