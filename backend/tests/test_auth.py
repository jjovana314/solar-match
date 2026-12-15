"""Endpoints: /health, /auth/register, /auth/login, /auth/me."""

from tests.conftest import API, register

# --- GET /health ----------------------------------------------------------------


def test_health_reports_database(client):
    assert client.get(f"{API}/health").json() == {"status": "ok", "database": "ok"}


# --- POST /auth/register ---------------------------------------------------------


def test_register_normalises_and_returns_token(client):
    res = client.post(
        f"{API}/auth/register",
        json={"email": "Ann@Example.com", "password": "secret123", "full_name": " Ann ", "role": "homeowner"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["access_token"]
    assert body["user"] | {"id": None} == {
        "id": None,
        "email": "ann@example.com",
        "full_name": "Ann",
        "role": "homeowner",
        "company_name": None,
    }


def test_register_company_name_must_match_role(client):
    base = {"email": "x@example.com", "password": "secret123", "full_name": "X"}
    homeowner = client.post(
        f"{API}/auth/register", json={**base, "role": "homeowner", "company_name": "Acme"}
    )
    installer = client.post(f"{API}/auth/register", json={**base, "role": "installer"})

    assert homeowner.status_code == installer.status_code == 422
    assert "must not be provided for homeowners" in homeowner.json()["detail"][0]["msg"]
    assert "required for installers" in installer.json()["detail"][0]["msg"]
    assert "secret123" not in homeowner.text  # validation errors never echo the request


def test_register_duplicate_email_is_rejected_case_insensitively(client):
    body = {"email": "a@example.com", "password": "secret123", "full_name": "A", "role": "homeowner"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 201
    res = client.post(f"{API}/auth/register", json={**body, "email": "A@EXAMPLE.COM"})
    assert res.status_code == 409


# --- POST /auth/login ------------------------------------------------------------


def test_login_with_correct_password(client):
    register(client, "homeowner")
    res = client.post(
        f"{API}/auth/login", json={"email": "HOMEOWNER0@example.com", "password": "correct-horse"}
    )
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "homeowner"


def test_login_with_wrong_password(client):
    register(client, "homeowner")
    res = client.post(f"{API}/auth/login", json={"email": "homeowner0@example.com", "password": "wrong-pass"})
    assert res.status_code == 401


# --- GET /auth/me ----------------------------------------------------------------


def test_me_returns_current_user(client, installer):
    me = client.get(f"{API}/auth/me", headers=installer).json()
    assert me["role"] == "installer"
    assert me["company_name"].startswith("Sunny Co")


def test_me_requires_a_valid_token(client):
    assert client.get(f"{API}/auth/me").status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401
