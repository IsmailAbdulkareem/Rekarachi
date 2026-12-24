"""Marketplace: listings, private bids, and the confirmed pickup."""

from decimal import Decimal
import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import Field
from psycopg import Connection

from ..auth.actor import Actor, KabariActor, UserActor, require
from ..db.pool import Db, claim_key
from ..errors import ApiError, not_found, stale
from ..schemas import Body

router = APIRouter()
Trader = Annotated[Actor, Depends(require("user", "kabari"))]
Key = Annotated[str | None, Header(alias="Idempotency-Key")]
Material = Literal["plastic", "paper", "metal", "glass", "ewaste", "other"]
AreaId = Annotated[str, Field(pattern=r"^[a-z0-9_-]{1,50}$")]
Kg = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=3)]
Rate = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
UTC = """'YYYY-MM-DD"T"HH24:MI:SS.MS"Z"'"""

# Decimals leave SQL as text, so they are never converted to floats. round(numeric) is half-up here.
LISTING = f"""l.id, l.status, l.version, l.material, l.area_id AS "areaId", a.name AS "areaName",
    l.photo_id AS "photoId", l.weight_mode AS "weightMode", l.min_kg::text AS "minKg", l.max_kg::text AS "maxKg",
    to_char(l.created_at AT TIME ZONE 'UTC', {UTC}) AS "createdAt" """
LISTING_FROM = "FROM listings l JOIN areas a ON a.id = l.area_id"
OFFER = f"""SELECT o.id, o.status, o.rate_pkr_per_kg::text AS "ratePkrPerKg", b.display_name AS "dealerName",
    round(o.rate_pkr_per_kg * l.min_kg, 2)::text AS "indicativeMin",
    round(o.rate_pkr_per_kg * l.max_kg, 2)::text AS "indicativeMax",
    to_char(o.created_at AT TIME ZONE 'UTC', {UTC}) AS "createdAt"
    FROM offers o JOIN listings l ON l.id = o.listing_id JOIN profiles b ON b.clerk_id = o.buyer_sub"""
PICKUP = f"""SELECT l.id AS "listingId", l.status, p.version, l.material, a.name AS "areaName",
    l.photo_id AS "photoId", p.agreed_rate::text AS "agreedRate", p.proposed_kg::text AS "proposedKg",
    round(p.agreed_rate * p.proposed_kg, 2)::text AS "proposedTotal", p.final_total::text AS "finalTotal",
    p.dispute_reason AS "disputeReason",
    to_char(p.confirmed_at AT TIME ZONE 'UTC', {UTC}) AS "confirmedAt", b.display_name AS "dealerName",
    CASE WHEN o.buyer_sub = %(sub)s THEN c.phone END AS "contactPhone"
    FROM pickups p JOIN listings l ON l.id = p.listing_id JOIN areas a ON a.id = l.area_id
    JOIN offers o ON o.id = p.offer_id JOIN profiles b ON b.clerk_id = o.buyer_sub
    JOIN listing_contacts c ON c.listing_id = l.id"""


def closed() -> ApiError:
    return ApiError(409, "closed", "This is no longer available. Refresh and try again.")


def lock_listing(db: Connection, listing_id: UUID) -> dict:
    """Every write takes this lock first, so bids, acceptance and pickup actions cannot deadlock."""
    row = db.execute("SELECT * FROM listings WHERE id=%s FOR UPDATE", (listing_id,)).fetchone()
    if not row:
        raise not_found()
    return row


class NewListing(Body):
    photo_id: UUID
    area_id: AreaId
    material: Material
    weight_mode: Literal["estimate", "manual", "unknown"]
    item_count: int | None = Field(None, ge=1, le=10000)
    weight_kg: Kg | None = None
    phone: str = Field(max_length=30)


@router.post("/listings", status_code=201)
def create_listing(body: NewListing, actor: UserActor, db: Db, key: Key = None):
    phone = re.fullmatch(r"(?:\+?92|0092|0)(3[0-9]{9})", re.sub(r"[ ()-]", "", body.phone))
    if not phone:
        raise ApiError(422, "invalid_data", "Enter a Pakistani mobile number, such as 0300 1234567.", "phone")
    low = high = None
    if body.weight_mode == "estimate":
        if body.material != "plastic":
            raise ApiError(422, "invalid_data", "Only plastic items can be estimated.", "weightMode")
        if body.item_count is None:
            raise ApiError(422, "invalid_data", "Enter the number of items.", "itemCount")
        low, high = body.item_count * Decimal("0.025"), body.item_count * Decimal("0.035")
    elif body.weight_mode == "manual":
        if body.weight_kg is None:
            raise ApiError(422, "invalid_data", "Enter the weight in kg.", "weightKg")
        low = high = body.weight_kg
    listing_id, is_new = claim_key(db, actor.sub, "listing", key, body.model_dump())
    if is_new:
        if not db.execute("SELECT 1 FROM areas WHERE id=%s", (body.area_id,)).fetchone():
            raise ApiError(422, "invalid_data", "Choose a listed area.", "areaId")
        if not db.execute(
            "SELECT 1 FROM photos WHERE id=%s AND owner_sub=%s AND purpose='listing'", (body.photo_id, actor.sub)
        ).fetchone():
            raise not_found()
        db.execute(
            """INSERT INTO listings (id, seller_sub, photo_id, area_id, material, weight_mode, min_kg, max_kg)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (listing_id, actor.sub, body.photo_id, body.area_id, body.material, body.weight_mode, low, high),
        )
        db.execute("INSERT INTO listing_contacts (listing_id, phone) VALUES (%s,%s)", (listing_id, "92" + phone[1]))
    return db.execute(f"SELECT {LISTING} {LISTING_FROM} WHERE l.id=%s", (listing_id,)).fetchone()


@router.get("/listings")
def list_listings(actor: Trader, db: Db, area: AreaId | None = None, material: Material | None = None):
    if actor.role == "user":
        return db.execute(
            f"""SELECT {LISTING}, (SELECT count(*) FROM offers o WHERE o.listing_id = l.id) AS "offerCount"
            {LISTING_FROM} WHERE l.seller_sub=%s ORDER BY l.created_at DESC""",
            (actor.sub,),
        ).fetchall()
    return db.execute(
        f"""SELECT {LISTING}, o.rate_pkr_per_kg::text AS "myRate" {LISTING_FROM}
        LEFT JOIN offers o ON o.listing_id = l.id AND o.buyer_sub = %(sub)s
        WHERE l.status = 'open' AND (%(area)s::text IS NULL OR l.area_id = %(area)s)
        AND (%(material)s::text IS NULL OR l.material = %(material)s) ORDER BY l.created_at DESC""",
        {"sub": actor.sub, "area": area, "material": material},
    ).fetchall()


@router.get("/listings/{listing_id}")
def read_listing(listing_id: UUID, actor: Trader, db: Db):
    row = db.execute(
        f"""SELECT {LISTING} {LISTING_FROM} WHERE l.id = %(id)s AND (
            l.seller_sub = %(sub)s OR (%(role)s = 'kabari' AND l.status = 'open')
            OR EXISTS (SELECT 1 FROM offers o WHERE o.listing_id = l.id
                       AND o.buyer_sub = %(sub)s AND o.status = 'accepted'))""",
        {"id": listing_id, "sub": actor.sub, "role": actor.role},
    ).fetchone()
    if not row:
        raise not_found()
    return row


class NewOffer(Body):
    rate_pkr_per_kg: Rate


@router.post("/listings/{listing_id}/offers", status_code=201)
def create_offer(listing_id: UUID, body: NewOffer, actor: KabariActor, db: Db, key: Key = None):
    listing = lock_listing(db, listing_id)
    payload = {"listing": listing_id, **body.model_dump()}
    offer_id, is_new = claim_key(db, actor.sub, "offer", key, payload)
    if is_new:
        if listing["status"] != "open":
            raise closed()
        if not db.execute(
            """INSERT INTO offers (id, listing_id, buyer_sub, rate_pkr_per_kg) VALUES (%s,%s,%s,%s)
            ON CONFLICT (listing_id, buyer_sub) DO NOTHING RETURNING id""",
            (offer_id, listing_id, actor.sub, body.rate_pkr_per_kg),
        ).fetchone():
            raise ApiError(409, "duplicate_offer", "You already sent an offer for this listing.")
    return db.execute(f"{OFFER} WHERE o.id=%s", (offer_id,)).fetchone()


@router.get("/listings/{listing_id}/offers")
def list_offers(listing_id: UUID, actor: Trader, db: Db):
    listing = db.execute("SELECT seller_sub, status FROM listings WHERE id=%s", (listing_id,)).fetchone()
    if not listing or (actor.role == "user" and listing["seller_sub"] != actor.sub):
        raise not_found()
    rows = db.execute(
        f"""{OFFER} WHERE l.id = %(id)s AND %(sub)s IN (l.seller_sub, o.buyer_sub)
        ORDER BY o.rate_pkr_per_kg DESC, o.created_at""",
        {"id": listing_id, "sub": actor.sub},
    ).fetchall()
    if actor.role == "kabari" and not rows and listing["status"] != "open":
        raise not_found()
    return rows


class Acceptance(Body):
    version: int
    contact_consent: Literal[True]


@router.post("/offers/{offer_id}/accept")
def accept_offer(offer_id: UUID, body: Acceptance, actor: UserActor, db: Db):
    offer = db.execute("SELECT listing_id, rate_pkr_per_kg FROM offers WHERE id=%s", (offer_id,)).fetchone()
    if not offer:
        raise not_found()
    listing_id = offer["listing_id"]
    listing = lock_listing(db, listing_id)
    if listing["seller_sub"] != actor.sub:
        raise not_found()
    if listing["status"] != "open":
        raise closed()
    if listing["version"] != body.version:
        raise stale()
    db.execute(
        "UPDATE offers SET status = CASE WHEN id=%s THEN 'accepted' ELSE 'declined' END WHERE listing_id=%s",
        (offer_id, listing_id),
    )
    db.execute("UPDATE listings SET status='accepted', version=version+1 WHERE id=%s", (listing_id,))
    db.execute("UPDATE listing_contacts SET consent_at=now() WHERE listing_id=%s", (listing_id,))
    db.execute(
        "INSERT INTO pickups (listing_id, offer_id, agreed_rate) VALUES (%s,%s,%s)",
        (listing_id, offer_id, offer["rate_pkr_per_kg"]),
    )
    return read_pickup(listing_id, actor, db)


@router.get("/pickups")
def list_pickups(actor: KabariActor, db: Db):
    return db.execute(f"{PICKUP} WHERE o.buyer_sub = %(sub)s ORDER BY c.consent_at DESC", {"sub": actor.sub}).fetchall()


@router.get("/pickups/{listing_id}")
def read_pickup(listing_id: UUID, actor: Trader, db: Db):
    row = db.execute(
        f"{PICKUP} WHERE l.id = %(id)s AND %(sub)s IN (l.seller_sub, o.buyer_sub)",
        {"id": listing_id, "sub": actor.sub},
    ).fetchone()
    if not row:
        raise not_found()
    return row


def lock_pickup(db: Connection, listing_id: UUID, actor: Actor, role: str, status: str, version: int) -> dict:
    listing = lock_listing(db, listing_id)
    pickup = db.execute(
        "SELECT p.*, o.buyer_sub FROM pickups p JOIN offers o ON o.id = p.offer_id WHERE p.listing_id=%s",
        (listing_id,),
    ).fetchone()
    if not pickup or actor.sub not in (listing["seller_sub"], pickup["buyer_sub"]):
        raise not_found()
    if actor.role != role:
        raise ApiError(403, "access_denied", "Your account cannot do this.")
    if pickup["version"] != version:
        raise stale()
    if listing["status"] != status:
        raise closed()
    return pickup


def set_status(db: Connection, listing_id: UUID, status: str) -> None:
    db.execute("UPDATE listings SET status=%s, version=version+1 WHERE id=%s", (status, listing_id))


class Weight(Body):
    version: int
    kg: Kg


class Dispute(Body):
    version: int
    reason: str = Field(min_length=1, max_length=240, pattern=r"^[^\x00]+$")


@router.post("/pickups/{listing_id}/propose")
def propose(listing_id: UUID, body: Weight, actor: Trader, db: Db):
    lock_pickup(db, listing_id, actor, "kabari", "accepted", body.version)
    db.execute("UPDATE pickups SET proposed_kg=%s, version=version+1 WHERE listing_id=%s", (body.kg, listing_id))
    set_status(db, listing_id, "weight_proposed")
    return read_pickup(listing_id, actor, db)


@router.post("/pickups/{listing_id}/dispute")
def dispute(listing_id: UUID, body: Dispute, actor: Trader, db: Db):
    lock_pickup(db, listing_id, actor, "user", "weight_proposed", body.version)
    db.execute(
        "UPDATE pickups SET proposed_kg=NULL, dispute_reason=%s, version=version+1 WHERE listing_id=%s",
        (body.reason, listing_id),
    )
    set_status(db, listing_id, "accepted")
    return read_pickup(listing_id, actor, db)


@router.post("/pickups/{listing_id}/confirm")
def confirm(listing_id: UUID, body: Weight, actor: Trader, db: Db):
    pickup = lock_pickup(db, listing_id, actor, "user", "weight_proposed", body.version)
    if pickup["proposed_kg"] != body.kg:
        raise ApiError(422, "weight_mismatch", "Confirm the weight the dealer proposed.", "kg")
    db.execute(
        """UPDATE pickups SET final_total=round(agreed_rate * proposed_kg, 2), confirmed_at=now(),
        version=version+1 WHERE listing_id=%s""",
        (listing_id,),
    )
    set_status(db, listing_id, "sold")
    return read_pickup(listing_id, actor, db)
