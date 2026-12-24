"""Cleanup reports: the private case, its management workflow and the public hotspots."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from psycopg import Connection
from pydantic import Field

from ..auth.actor import Actor, AnyActor, ManagerActor, UserActor, require
from ..db.pool import Db, claim_key
from ..errors import ApiError, not_found, stale
from ..schemas import Body

router = APIRouter()
Priority = Literal["low", "medium", "high"]
Status = Literal["pending", "assigned", "in_progress", "resolved"]

# An owner sees the after photo only once the proof is verified.
SELECT = """SELECT r.id, r.status, r.version, r.priority, r.suggested_priority AS "suggestedPriority",
    r.category, r.note, r.area_id AS "areaId", a.name AS "areaName", r.lat, r.lng,
    r.before_id AS "beforeId",
    CASE WHEN %(manager)s OR r.status = 'resolved' THEN r.after_id END AS "afterId",
    r.crew_id AS "crewId", c.name AS "crewName", r.created_at AS "createdAt", r.verified_at AS "verifiedAt"
    FROM reports r JOIN areas a ON a.id = r.area_id LEFT JOIN crews c ON c.id = r.crew_id
    WHERE (%(manager)s OR r.owner_sub = %(sub)s)"""


class NewReport(Body):
    before_id: UUID
    area_id: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    note: str = Field("", max_length=240)
    category: Literal["household", "construction", "drain", "other"]
    suggested_priority: Priority | None = None


class Versioned(Body):
    version: int


class SetPriority(Versioned):
    priority: Priority


class Assign(Versioned):
    crew_id: str


class Proof(Versioned):
    photo_id: UUID


class Reject(Versioned):
    reason: str = Field(min_length=1, max_length=240)


def scope(actor: Actor) -> dict:
    return {"manager": actor.role == "management", "sub": actor.sub}


def detail(db: Connection, report_id: UUID, actor: Actor) -> dict:
    row = db.execute(SELECT + " AND r.id = %(id)s", {**scope(actor), "id": report_id}).fetchone()
    if not row:
        raise not_found()
    row["events"] = db.execute(
        """SELECT action, from_status AS "fromStatus", to_status AS "toStatus", note, created_at AS "createdAt"
        FROM report_events WHERE report_id=%s ORDER BY id""",
        (report_id,),
    ).fetchall()
    return row


def add_event(db: Connection, report_id: UUID, actor: Actor, action: str, before: str | None, after: str, note=""):
    db.execute(
        "INSERT INTO report_events (report_id, actor_sub, action, from_status, to_status, note)"
        " VALUES (%s,%s,%s,%s,%s,%s)",
        (report_id, actor.sub, action, before, after, note),
    )


def lock(db: Connection, report_id: UUID, version: int, *allowed: Status) -> dict:
    """Hold the row until commit, so only one of two concurrent changes can match the version."""
    row = db.execute(
        "SELECT status, version, before_id, after_id FROM reports WHERE id=%s FOR UPDATE", (report_id,)
    ).fetchone()
    if not row:
        raise not_found()
    if row["version"] != version:
        raise stale()
    if row["status"] not in allowed:
        raise ApiError(409, "wrong_status", "This action is not available in the report's current status.")
    return row


@router.post("/reports", status_code=201)
def create(body: NewReport, actor: UserActor, db: Db, idempotency_key: Annotated[str | None, Header()] = None):
    report_id, is_new = claim_key(db, actor.sub, "report", idempotency_key, body.model_dump(mode="json"))
    if not is_new:
        return detail(db, report_id, actor)
    if not db.execute(
        "SELECT 1 FROM photos WHERE id=%s AND owner_sub=%s AND purpose='report'", (body.before_id, actor.sub)
    ).fetchone():
        raise not_found()
    if not db.execute("SELECT 1 FROM areas WHERE id=%s", (body.area_id,)).fetchone():
        raise ApiError(422, "invalid_area", "Choose a listed area.", "areaId")
    db.execute(
        """INSERT INTO reports (id, owner_sub, before_id, area_id, lat, lng, note, category, suggested_priority)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (report_id, actor.sub, body.before_id, body.area_id, body.lat, body.lng, body.note, body.category,
         body.suggested_priority),
    )
    add_event(db, report_id, actor, "created", None, "pending")
    return detail(db, report_id, actor)


@router.get("/reports")
def list_reports(
    actor: Annotated[Actor, Depends(require("user", "management"))],
    db: Db,
    status: Status | None = None,
    priority: Priority | None = None,
    area: str | None = None,
):
    if actor.role == "user":
        return db.execute(SELECT + " ORDER BY r.created_at DESC, r.id", scope(actor)).fetchall()
    return db.execute(
        SELECT + """ AND (%(status)s::text IS NULL OR r.status = %(status)s)
        AND (%(priority)s::text IS NULL OR r.priority = %(priority)s)
        AND (%(area)s::text IS NULL OR r.area_id = %(area)s)
        ORDER BY array_position(ARRAY['high','medium','low'], r.priority), r.created_at, r.id""",
        {**scope(actor), "status": status, "priority": priority, "area": area},
    ).fetchall()


@router.get("/reports/{report_id}")
def read(report_id: UUID, actor: AnyActor, db: Db):
    return detail(db, report_id, actor)


@router.post("/reports/{report_id}/priority")
def set_priority(report_id: UUID, body: SetPriority, actor: ManagerActor, db: Db):
    row = lock(db, report_id, body.version, "pending", "assigned", "in_progress")
    db.execute("UPDATE reports SET priority=%s, version=version+1 WHERE id=%s", (body.priority, report_id))
    add_event(db, report_id, actor, "priority", row["status"], row["status"], body.priority)
    return detail(db, report_id, actor)


@router.post("/reports/{report_id}/assign")
def assign(report_id: UUID, body: Assign, actor: ManagerActor, db: Db):
    lock(db, report_id, body.version, "pending")
    crew = db.execute("SELECT name FROM crews WHERE id=%s", (body.crew_id,)).fetchone()
    if not crew:
        raise ApiError(422, "invalid_crew", "Choose a listed crew.", "crewId")
    db.execute(
        "UPDATE reports SET crew_id=%s, status='assigned', version=version+1 WHERE id=%s", (body.crew_id, report_id)
    )
    add_event(db, report_id, actor, "assign", "pending", "assigned", crew["name"])
    return detail(db, report_id, actor)


@router.post("/reports/{report_id}/start")
def start(report_id: UUID, body: Versioned, actor: ManagerActor, db: Db):
    lock(db, report_id, body.version, "assigned")
    db.execute("UPDATE reports SET status='in_progress', version=version+1 WHERE id=%s", (report_id,))
    add_event(db, report_id, actor, "start", "assigned", "in_progress")
    return detail(db, report_id, actor)


@router.post("/reports/{report_id}/proof")
def proof(report_id: UUID, body: Proof, actor: ManagerActor, db: Db):
    row = lock(db, report_id, body.version, "in_progress")
    if not db.execute(
        """SELECT 1 FROM photos WHERE id=%s AND owner_sub=%s AND purpose='proof'
        AND digest <> (SELECT digest FROM photos WHERE id=%s)""",
        (body.photo_id, actor.sub, row["before_id"]),
    ).fetchone():
        raise ApiError(422, "invalid_proof", "Upload a new after photo, different from the original.", "photoId")
    db.execute("UPDATE reports SET after_id=%s, version=version+1 WHERE id=%s", (body.photo_id, report_id))
    add_event(db, report_id, actor, "proof", "in_progress", "in_progress")
    return detail(db, report_id, actor)


def lock_with_proof(db: Connection, report_id: UUID, version: int) -> None:
    if not lock(db, report_id, version, "in_progress")["after_id"]:
        raise ApiError(409, "proof_missing", "Add an after photo first.")


@router.post("/reports/{report_id}/reject")
def reject(report_id: UUID, body: Reject, actor: ManagerActor, db: Db):
    lock_with_proof(db, report_id, body.version)
    db.execute("UPDATE reports SET after_id=NULL, version=version+1 WHERE id=%s", (report_id,))
    add_event(db, report_id, actor, "reject", "in_progress", "in_progress", body.reason)
    return detail(db, report_id, actor)


@router.post("/reports/{report_id}/verify")
def verify(report_id: UUID, body: Versioned, actor: ManagerActor, db: Db):
    lock_with_proof(db, report_id, body.version)
    db.execute(
        "UPDATE reports SET status='resolved', verified_at=now(), version=version+1 WHERE id=%s", (report_id,)
    )
    add_event(db, report_id, actor, "verify", "in_progress", "resolved")
    return detail(db, report_id, actor)


@router.get("/crews")
def crews(actor: ManagerActor, db: Db):
    return db.execute("SELECT id, name FROM crews ORDER BY name").fetchall()


@router.get("/hotspots")
def hotspots(db: Db):
    return db.execute(
        """SELECT a.name, a.lat, a.lng, count(r.id) AS count, count(r.id) >= 3 AS hotspot
        FROM areas a LEFT JOIN reports r ON r.area_id = a.id AND r.status <> 'resolved'
        GROUP BY a.id ORDER BY count(r.id) DESC, a.name"""
    ).fetchall()
