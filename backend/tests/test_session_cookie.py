"""5 Dec (audit: the sign-in token sat in localStorage, readable by any script on the page): the browser keeps it in
an httpOnly cookie. These check the cookie's settings, that it signs in, that a change made with it needs the
X-SkillMap header (another site cannot add it), and that signing out removes it."""
from conftest import PASSWORD


def _sign_in(client, users):
    email = users.student()
    client.cookies.clear()
    r = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return r


def test_sign_in_sets_an_httponly_strict_cookie(client, users):
    r = _sign_in(client, users)
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("skillmap_session=")
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/" in cookie
    assert "Secure" not in cookie                      # local development is plain http; PRODUCTION=1 adds Secure


def test_the_cookie_alone_signs_in(client, users):
    _sign_in(client, users)
    assert client.get("/auth/me").status_code == 200   # no Authorization header


def test_a_change_with_the_cookie_needs_the_header(client, users):
    _sign_in(client, users)
    body = {"first_name": "Ann", "last_name": "Lee"}
    refused = client.patch("/auth/me", json=body)
    assert refused.status_code == 403 and "refused" in refused.json()["detail"]
    assert client.patch("/auth/me", json=body, headers={"X-SkillMap": "1"}).status_code == 200


def test_signing_out_removes_the_cookie(client, users):
    _sign_in(client, users)
    assert client.post("/auth/logout").status_code == 403          # another site cannot sign a student out
    r = client.post("/auth/logout", headers={"X-SkillMap": "1"})
    assert r.status_code == 204 and 'skillmap_session=""' in r.headers["set-cookie"]
    client.cookies.clear()                             # what the browser does with that answer
    assert client.get("/auth/me").status_code == 401


def test_nobody_signed_in_is_401(client):
    client.cookies.clear()
    assert client.get("/auth/me").status_code == 401
