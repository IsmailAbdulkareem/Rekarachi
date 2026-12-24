"""Cleanup: R1-R3, R5, D1-D4, V1-V4, H1, H2, H4."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest


@pytest.fixture
def new(api, photo):
    def create(sub="user_a", key=None, **changes):
        body = {"beforeId": changes.pop("beforeId", None) or photo(sub, "report"), "areaId": "gulshan",
                "lat": 24.9, "lng": 67.1, "note": "Bags", "category": "household", **changes}
        return api(sub).post("/v1/reports", json=body, headers={"Idempotency-Key": key} if key else {})

    return create


@pytest.fixture
def act(api):
    def post(report_id, action, version, sub="manager", **body):
        return api(sub).post(f"/v1/reports/{report_id}/{action}", json={"version": version, **body})

    return post


def test_create_validation_and_replay(api, photo, new):  # R1, R2, R5
    pid = photo("user_a", "report")
    first = new(key="k1", beforeId=pid, suggestedPriority="high")
    assert first.status_code == 201, first.text
    report = first.json()
    assert (report["status"], report["version"], report["priority"]) == ("pending", 0, "medium")
    assert (report["suggestedPriority"], report["areaName"]) == ("high", "Gulshan-e-Iqbal")
    assert [e["action"] for e in report["events"]] == ["created"]
    assert new(key="k1", beforeId=pid, suggestedPriority="high").json() == report
    assert new(key="k1", beforeId=pid).status_code == 409
    for bad in ({"lat": 91}, {"lng": -181}, {"areaId": "nowhere"}, {"category": "x"}, {"note": "x" * 241},
                {"status": "resolved"}):
        assert new(beforeId=pid, **bad).status_code == 422, bad
    # A failed create releases its key.
    assert new(key="k2", beforeId=pid, areaId="nowhere").status_code == 422
    assert new(sub="user_b", beforeId=pid).status_code == 404
    assert new(sub="kabari_east", beforeId=pid).status_code == 403
    assert len(api("user_a").get("/v1/reports").json()) == 1
    assert new(key="k2", beforeId=pid).status_code == 201


def test_private_lists_and_filters(api, new, act):  # R3, D1
    old, urgent = new().json()["id"], new(areaId="saddar").json()["id"]
    other = new(sub="user_b").json()["id"]
    assert act(urgent, "priority", 0, priority="high").json()["priority"] == "high"

    def ids(sub, query=""):
        return [r["id"] for r in api(sub).get("/v1/reports" + query).json()]

    assert ids("user_a") == [urgent, old]
    assert ids("manager") == [urgent, old, other]
    assert ids("manager", "?area=saddar&status=pending&priority=high") == [urgent]
    assert ids("manager", "?status=resolved") == []
    assert api("manager").get("/v1/reports?status=x").status_code == 422
    assert api("kabari_east").get("/v1/reports").status_code == 403
    assert api("user_b").get(f"/v1/reports/{old}").status_code == 404
    assert api("kabari_east").get(f"/v1/reports/{old}").status_code == 404
    assert api("manager").get(f"/v1/reports/{uuid4()}").status_code == 404
    assert api("manager").get("/v1/reports/nope").status_code == 422
    assert [c["id"] for c in api("manager").get("/v1/crews").json()] == ["east", "west"]
    assert api("user_a").get("/v1/crews").status_code == 403


def test_assignment_race(api, new, act):  # D2, D3, D4
    rid = new().json()["id"]
    assert act(rid, "assign", 0, sub="user_a", crewId="east").status_code == 403
    assert act(rid, "assign", 0, crewId="nobody").status_code == 422
    assert act(rid, "start", 0).status_code == 409
    barrier = Barrier(2)

    def race(crew):
        barrier.wait()
        return act(rid, "assign", 0, crewId=crew)

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(race, ["east", "west"]))
    assert sorted(r.status_code for r in results) == [200, 409]
    winner = next(r.json() for r in results if r.status_code == 200)
    saved = api("manager").get(f"/v1/reports/{rid}").json()
    assert saved == winner and saved["version"] == 1
    assert [e["action"] for e in saved["events"]] == ["created", "assign"]
    assert act(rid, "assign", 1, crewId="east").status_code == 409


def test_proof_reject_verify(api, photo, new, act):  # V1-V4
    rid = new().json()["id"]
    same, good = photo("manager", "proof"), photo("manager", "proof", "green")
    assert act(rid, "proof", 0, photoId=good).status_code == 409
    act(rid, "assign", 0, crewId="east")
    assert act(rid, "start", 1).json()["status"] == "in_progress"
    assert act(rid, "verify", 2).status_code == 409
    assert act(rid, "reject", 2, reason="No").status_code == 409
    for bad in (same, photo("user_a", "report", "blue"), str(uuid4())):
        assert act(rid, "proof", 2, photoId=bad).status_code == 422
    owner = api("user_a")

    def owner_after():
        listed = owner.get("/v1/reports").json()[0]["afterId"]
        assert owner.get(f"/v1/reports/{rid}").json()["afterId"] == listed
        return listed

    assert act(rid, "proof", 2, photoId=good).json()["afterId"] == good
    assert owner_after() is None
    assert owner.get(f"/v1/photos/{good}").status_code == 404
    assert act(rid, "reject", 3, reason=" ").status_code == 422
    assert act(rid, "reject", 3, reason="Blurry").json()["afterId"] is None
    assert act(rid, "verify", 4).status_code == 409
    final = photo("manager", "proof", "white")
    assert act(rid, "proof", 4, photoId=final).status_code == 200
    assert act(rid, "verify", 4).status_code == 409
    done = act(rid, "verify", 5).json()
    assert (done["status"], done["version"]) == ("resolved", 6) and done["verifiedAt"]
    assert [e["action"] for e in done["events"]] == [
        "created", "assign", "start", "proof", "reject", "proof", "verify"]
    assert done["events"][4]["note"] == "Blurry"
    assert owner_after() == final
    assert owner.get(f"/v1/photos/{final}").status_code == 200
    assert owner.get(f"/v1/photos/{good}").status_code == 404
    assert act(rid, "priority", 6, priority="low").status_code == 409


def test_hotspots(api, photo, new, act):  # H1, H2, H4
    ids = [new().json()["id"] for _ in range(3)]
    new(areaId="saddar")
    # Public: only aggregates, no report fields.
    rows = api("anyone").get("/v1/hotspots").json()
    assert [(r["name"], r["count"], r["hotspot"]) for r in rows] == [
        ("Gulshan-e-Iqbal", 3, True), ("Saddar", 1, False), ("Korangi", 0, False)]
    assert set(rows[0]) == {"name", "lat", "lng", "count", "hotspot"}
    act(ids[0], "assign", 0, crewId="east")
    act(ids[0], "start", 1)
    act(ids[0], "proof", 2, photoId=photo("manager", "proof", "green"))
    assert act(ids[0], "verify", 3).status_code == 200
    row = api("anyone").get("/v1/hotspots").json()[0]
    assert (row["count"], row["hotspot"]) == (2, False)
