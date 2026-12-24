"""Accounts and photos: A2-A4, I1, I2, I5."""


def test_me_and_onboarding(api):
    assert api("manager").get("/v1/me").json() == {"role": "management"}
    new = api("user_new")
    assert new.get("/v1/me").json() == {"role": "unregistered"}
    body = {"role": "user", "displayName": "New"}
    assert new.post("/v1/onboarding", json={**body, "role": "management"}).status_code == 422
    assert new.post("/v1/onboarding", json=body).json() == {"role": "user"}
    assert new.post("/v1/onboarding", json=body).status_code == 200
    assert new.post("/v1/onboarding", json={**body, "role": "kabari"}).status_code == 409
    assert api("manager").post("/v1/onboarding", json=body).status_code == 403


def test_photo_limits_and_privacy(api, photo):
    a = api("user_a")
    big = a.post("/v1/photos", files={"file": ("x", b"x" * (3 * 1024 * 1024 + 1))}, data={"purpose": "report"})
    assert big.status_code == 413
    bad = a.post("/v1/photos", files={"file": ("x", b"not an image")}, data={"purpose": "report"})
    assert bad.status_code == 422
    denied = a.post("/v1/photos", files={"file": ("x", b"x")}, data={"purpose": "proof"})
    assert denied.status_code == 403
    pid = photo("user_a", "report")
    assert a.get(f"/v1/photos/{pid}").headers["content-type"] == "image/jpeg"
    assert api("user_b").get(f"/v1/photos/{pid}").status_code == 404
    assert api("kabari_east").get(f"/v1/photos/{pid}").status_code == 404
    ask = {"photoId": pid, "intent": "report", "consent": True}
    assert a.post("/v1/analysis", json=ask).json() == {"reviewRequired": True, "suggestion": None}
    assert a.post("/v1/analysis", json={**ask, "consent": False}).status_code == 422
    assert api("user_b").post("/v1/analysis", json=ask).status_code == 404


def test_nul_character_is_invalid_data(api):
    response = api("user_new").post("/v1/onboarding", json={"role": "user", "displayName": "a\x00b"})
    assert response.status_code == 422
