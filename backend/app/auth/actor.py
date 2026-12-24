"""Resolve the verified caller and enforce roles."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials

from ..db.pool import get_pool
from ..errors import ApiError
from . import management as auth


@dataclass(frozen=True)
class Actor:
    sub: str
    role: str  # management | user | kabari | unregistered


async def get_identity(
    credentials: HTTPAuthorizationCredentials | None = Depends(auth.bearer),
) -> tuple[str, bool]:
    """Return (verified subject, is_manager)."""
    if not credentials:
        raise auth.AuthError(401)
    token = credentials.credentials
    if auth.settings.clerk_issuer and auth.token_issuer(token) == auth.settings.clerk_issuer:
        return await auth.verify_clerk_session(token), False
    return str(await auth.require_management(credentials)), True


def get_actor(identity: tuple[str, bool] = Depends(get_identity)) -> Actor:
    sub, is_manager = identity
    if is_manager:
        return Actor(sub, "management")
    with get_pool().connection() as conn:
        row = conn.execute("SELECT role FROM profiles WHERE clerk_id=%s", (sub,)).fetchone()
    return Actor(sub, row["role"] if row else "unregistered")


def require(*roles: str):
    def check(actor: Actor = Depends(get_actor)) -> Actor:
        if actor.role not in roles:
            raise ApiError(403, "access_denied", "Your account cannot do this.")
        return actor

    return check


AnyActor = Annotated[Actor, Depends(get_actor)]
UserActor = Annotated[Actor, Depends(require("user"))]
KabariActor = Annotated[Actor, Depends(require("kabari"))]
ManagerActor = Annotated[Actor, Depends(require("management"))]
