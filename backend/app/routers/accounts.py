from typing import Literal

from fastapi import APIRouter
from pydantic import Field

from ..auth.actor import AnyActor
from ..db.pool import Db
from ..errors import ApiError
from ..schemas import Body

router = APIRouter()


class Onboarding(Body):
    role: Literal["user", "kabari"]
    display_name: str = Field(min_length=1, max_length=60)


@router.get("/me")
def me(actor: AnyActor):
    return {"role": actor.role}


@router.post("/onboarding")
def onboard(body: Onboarding, actor: AnyActor, db: Db):
    if actor.role == "management":
        raise ApiError(403, "access_denied", "The management account cannot onboard.")
    db.execute(
        "INSERT INTO profiles (clerk_id, role, display_name) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
        (actor.sub, body.role, body.display_name),
    )
    role = db.execute("SELECT role FROM profiles WHERE clerk_id=%s", (actor.sub,)).fetchone()["role"]
    if role != body.role:
        raise ApiError(409, "role_fixed", f"This account is already registered as {role}.")
    return {"role": role}


@router.get("/areas")
def areas(db: Db):
    return db.execute("SELECT id, name, lat, lng FROM areas ORDER BY name").fetchall()
