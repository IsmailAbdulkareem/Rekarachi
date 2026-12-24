"""Marketplace: L1-L4, O1-O5, P3-P5 and the full walkthrough."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

PHONE = "0300-7654321"


@pytest.fixture
def sell(api, photo):
    def create(sub="user_a", headers=None, expect=201, **changes):
        body = {"areaId": "gulshan", "material": "plastic", "weightMode": "unknown", "phone": PHONE, **changes}
        body.setdefault("photoId", photo(sub, "listing"))
        response = api(sub).post("/v1/listings", json=body, headers=headers)
        assert response.status_code == expect, response.text
        assert "7654321" not in response.text
        return response.json()

    return create


def bid(api, sub, listing, rate, key=None):
    headers = {"Idempotency-Key": key} if key else None
    return api(sub).post(f"/v1/listings/{listing['id']}/offers", json={"ratePkrPerKg": rate}, headers=headers)


def accept(api, offer, version=0, sub="user_a"):
    return api(sub).post(f"/v1/offers/{offer['id']}/accept", json={"version": version, "contactConsent": True})


def act(api, sub, listing, action, **body):
    return api(sub).post(f"/v1/pickups/{listing['id']}/{action}", json=body)


def test_listing_weights_and_validation(api, photo, sell):
    unknown = sell()  # L1
    assert unknown["minKg"] is None and unknown["maxKg"] is None and unknown["createdAt"].endswith("Z")
    assert bid(api, "kabari_east", unknown, "100").json()["indicativeMin"] is None
    counted = sell(weightMode="estimate", itemCount=40)  # L2
    assert (counted["minKg"], counted["maxKg"]) == ("1.000", "1.400")
    assert sell(weightMode="manual", weightKg="8.125")["maxKg"] == "8.125"
    for kg in ("0", "-1", "1.0001", "NaN", "Infinity", "10000000", "1e30"):  # L3
        assert sell(weightMode="manual", weightKg=kg, expect=422)["field"] == "weightKg"
    sell(weightMode="manual", expect=422)
    sell(weightMode="estimate", expect=422)
    sell(weightMode="estimate", itemCount=4, material="metal", expect=422)
    sell(weightMode="estimate", itemCount=10**30, expect=422)
    sell(areaId="nowhere", expect=422)
    sell(sellerSub="x", expect=422)
    for phone in ("021 1234567", "0300 123456", "+1 300 1234567"):
        sell(phone=phone, expect=422)
    sell(photoId=photo("user_b", "listing"), expect=404)
    sell(photoId=photo("user_a", "report"), expect=404)


def test_feed_filters_and_privacy(api, sell):  # L4
    plastic, metal = sell(), sell(material="metal", areaId="saddar")
    east = api("kabari_east")
    feed = east.get("/v1/listings", params={"area": "saddar", "material": "metal"})
    assert [x["id"] for x in feed.json()] == [metal["id"]]
    assert "phone" not in feed.text.lower() and "user_a" not in feed.text and "7654321" not in feed.text
    assert [x["id"] for x in east.get("/v1/listings").json()] == [metal["id"], plastic["id"]]
    assert east.get("/v1/listings", params={"area": "\x00"}).status_code == 422
    assert east.get(f"/v1/listings/{plastic['id']}").json() == plastic
    assert api("user_b").get("/v1/listings").json() == []
    assert api("user_b").get(f"/v1/listings/{plastic['id']}").status_code == 404
    assert api("user_b").get(f"/v1/listings/{plastic['id']}/offers").status_code == 404
    assert api("manager").get("/v1/listings").status_code == 403


def test_offers_and_replays(api, photo, sell):
    pid, key = photo("user_a", "listing"), {"Idempotency-Key": "k"}
    listing = sell(photoId=pid, headers=key, weightMode="manual", weightKg="8")
    assert sell(photoId=pid, headers=key, weightMode="manual", weightKg="8") == listing
    sell(photoId=pid, headers=key, expect=409)
    for rate in ("0", "-5", "1.001", "NaN", "10000000000"):  # O5
        assert bid(api, "kabari_east", listing, rate).status_code == 422
    first = bid(api, "kabari_east", listing, "100.00", "one")
    assert first.status_code == 201 and first.json()["indicativeMin"] == "800.00"  # O1
    assert bid(api, "kabari_east", listing, "100.00", "one").json() == first.json()
    assert bid(api, "kabari_east", listing, "100.00", "two").status_code == 409  # O2
    assert bid(api, "user_b", listing, "1").status_code == 403
    assert api("kabari_west").get(f"/v1/listings/{listing['id']}/offers").json() == []
    assert api("kabari_east").get("/v1/listings").json()[0]["myRate"] == "100.00"
    assert api("user_a").get("/v1/listings").json()[0]["offerCount"] == 1
    assert accept(api, first.json(), sub="user_b").status_code == 404
    assert accept(api, first.json(), version=9).status_code == 409
    assert accept(api, first.json()).status_code == 200
    assert bid(api, "kabari_west", listing, "120").status_code == 409  # O2, closed
    assert bid(api, "kabari_east", listing, "100.00", "one").json()["id"] == first.json()["id"]
    assert api("kabari_west").get(f"/v1/listings/{listing['id']}/offers").status_code == 404


def test_concurrent_acceptance(api, sell):  # O3
    listing = sell()
    offers = [bid(api, sub, listing, "100").json() for sub in ("kabari_east", "kabari_west")]
    barrier = Barrier(2)

    def race(offer):
        barrier.wait()
        return accept(api, offer).status_code

    with ThreadPoolExecutor(2) as threads:
        assert sorted(threads.map(race, offers)) == [200, 409]
    wins = [api(sub).get("/v1/pickups").json() for sub in ("kabari_east", "kabari_west")]
    assert sorted(map(len, wins)) == [0, 1]
    states = [o["status"] for o in api("user_a").get(f"/v1/listings/{listing['id']}/offers").json()]
    assert sorted(states) == ["accepted", "declined"]


def test_walkthrough(api, sell):
    listing = sell(weightMode="manual", weightKg="10")
    bid(api, "kabari_west", listing, "95")
    best = bid(api, "kabari_east", listing, "100").json()
    seller_view = api("user_a").get(f"/v1/listings/{listing['id']}/offers")
    assert [o["ratePkrPerKg"] for o in seller_view.json()] == ["100.00", "95.00"]
    assert "7654321" not in seller_view.text
    assert act(api, "kabari_east", listing, "propose", version=0, kg="10").status_code == 404
    accepted = accept(api, best).json()
    assert accepted["agreedRate"] == "100.00" and accepted["contactPhone"] is None
    path = f"/v1/pickups/{listing['id']}"
    assert api("kabari_east").get(path).json()["contactPhone"] == "923007654321"
    for hidden in (path, f"/v1/listings/{listing['id']}"):  # O4
        lost = api("kabari_west").get(hidden)
        assert lost.status_code == 404 and "7654321" not in lost.text

    assert act(api, "user_a", listing, "propose", version=0, kg="10").status_code == 403
    assert act(api, "kabari_west", listing, "propose", version=0, kg="10").status_code == 404
    assert act(api, "kabari_east", listing, "propose", version=0, kg="10000000").status_code == 422
    proposed = act(api, "kabari_east", listing, "propose", version=0, kg="10").json()
    assert (proposed["status"], proposed["proposedTotal"]) == ("weight_proposed", "1000.00")
    assert act(api, "kabari_east", listing, "confirm", version=1, kg="10").status_code == 403  # P4
    assert act(api, "user_a", listing, "dispute", version=1, reason=" ").status_code == 422
    disputed = act(api, "user_a", listing, "dispute", version=1, reason="Bag was wet").json()  # P3
    assert disputed["status"] == "accepted" and disputed["proposedKg"] is None and disputed["finalTotal"] is None
    assert disputed["disputeReason"] == "Bag was wet"
    assert act(api, "kabari_east", listing, "propose", version=2, kg="9.5").json()["version"] == 3
    assert act(api, "user_a", listing, "confirm", version=1, kg="10").status_code == 409
    assert act(api, "user_a", listing, "confirm", version=3, kg="10").status_code == 422
    sold = act(api, "user_a", listing, "confirm", version=3, kg="9.5").json()
    assert (sold["status"], sold["finalTotal"]) == ("sold", "950.00") and sold["confirmedAt"]
    for version in (3, 4):  # P5
        assert act(api, "user_a", listing, "confirm", version=version, kg="9.5").status_code == 409


def test_total_rounds_half_up(api, sell):
    listing = sell()
    accept(api, bid(api, "kabari_east", listing, "0.50").json())
    act(api, "kabari_east", listing, "propose", version=0, kg="0.250")  # 0.125, half-even would give 0.12
    assert act(api, "user_a", listing, "confirm", version=1, kg="0.25").json()["finalTotal"] == "0.13"
