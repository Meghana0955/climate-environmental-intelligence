from app.services.google_auth import GoogleAuthError

CREDS = {"email": "Asha@Example.com", "name": "Asha", "password": "correct-horse-1"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**CREDS, **overrides})


def test_register_sets_cookies_and_me_works(db_client):
    res = register(db_client)
    assert res.status_code == 201
    assert res.json()["email"] == "asha@example.com"  # normalised to lowercase
    assert "password" not in res.text
    assert "httponly" in res.headers["set-cookie"].lower()
    assert db_client.get("/api/auth/me").json()["name"] == "Asha"


def test_duplicate_email_rejected(db_client):
    register(db_client)
    assert register(db_client, email="asha@example.com").status_code == 409


def test_short_password_rejected(db_client):
    assert register(db_client, password="short").status_code == 422


def test_login_wrong_password_and_unknown_email_look_the_same(db_client):
    register(db_client)
    db_client.cookies.clear()
    bad_pw = db_client.post("/api/auth/login", json={"email": CREDS["email"], "password": "nope-nope-1"})
    unknown = db_client.post("/api/auth/login", json={"email": "who@example.com", "password": "nope-nope-1"})
    assert bad_pw.status_code == unknown.status_code == 401
    assert bad_pw.json() == unknown.json()


def test_login_success_then_logout(db_client):
    register(db_client)
    db_client.cookies.clear()
    assert db_client.post("/api/auth/login", json={"email": CREDS["email"], "password": CREDS["password"]}).status_code == 200
    assert db_client.get("/api/auth/me").status_code == 200
    db_client.post("/api/auth/logout")
    db_client.cookies.clear()
    assert db_client.get("/api/auth/me").status_code == 401


def test_me_requires_authentication(db_client):
    assert db_client.get("/api/auth/me").status_code == 401


def test_refresh_token_cannot_be_used_as_access_token(db_client):
    from app.core.security import REFRESH, create_token

    register(db_client)
    db_client.cookies.clear()
    token = create_token(1, REFRESH)
    res = db_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_refresh_issues_new_session(db_client):
    register(db_client)
    access_before = db_client.cookies.get("access_token")
    db_client.cookies.delete("access_token")
    res = db_client.post("/api/auth/refresh")
    assert res.status_code == 200
    assert db_client.cookies.get("access_token")
    assert db_client.get("/api/auth/me").status_code == 200
    assert access_before


def test_google_login_creates_account(db_client, monkeypatch):
    monkeypatch.setattr(
        "app.api.auth.verify_google_credential",
        lambda cred: {"sub": "g-123", "email": "new@example.com", "name": "New User"},
    )
    res = db_client.post("/api/auth/google", json={"credential": "x" * 20})
    assert res.status_code == 200
    assert res.json()["email"] == "new@example.com"


def test_google_login_links_existing_password_account(db_client, monkeypatch):
    register(db_client)
    db_client.cookies.clear()
    monkeypatch.setattr(
        "app.api.auth.verify_google_credential",
        lambda cred: {"sub": "g-999", "email": "asha@example.com", "name": "Asha G"},
    )
    res = db_client.post("/api/auth/google", json={"credential": "x" * 20})
    assert res.status_code == 200
    assert res.json()["id"] == 1  # same account, not a duplicate
    assert db_client.post("/api/auth/login", json={"email": CREDS["email"], "password": CREDS["password"]}).status_code == 200


def test_google_login_rejects_bad_credential(db_client, monkeypatch):
    def boom(cred):
        raise GoogleAuthError("Invalid Google credential.")

    monkeypatch.setattr("app.api.auth.verify_google_credential", boom)
    assert db_client.post("/api/auth/google", json={"credential": "x" * 20}).status_code == 401


def test_repeated_wrong_passwords_get_rate_limited(db_client):
    register(db_client)
    db_client.cookies.clear()
    bad = {"email": CREDS["email"], "password": "wrong-pass-1"}
    codes = [db_client.post("/api/auth/login", json=bad).status_code for _ in range(9)]
    assert codes[:8] == [401] * 8
    last = db_client.post("/api/auth/login", json=bad)
    assert last.status_code == 429
    assert int(last.headers["retry-after"]) >= 1
    # Even the right password is refused while the account is throttled.
    assert db_client.post("/api/auth/login", json={"email": CREDS["email"], "password": CREDS["password"]}).status_code == 429
