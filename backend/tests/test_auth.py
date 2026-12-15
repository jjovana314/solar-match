import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import engine
from tests.conftest import API, register


def test_register_login_me(client):
    res = client.post(
        f"{API}/auth/register",
        json={"email": "Ann@Example.com", "password": "secret123", "full_name": " Ann ", "role": "homeowner"},
    )
    assert res.status_code == 201
    assert res.json()["user"] == {
        "id": 1,
        "email": "ann@example.com",
        "full_name": "Ann",
        "role": "homeowner",
        "company_name": None,
    }

    res = client.post(f"{API}/auth/login", json={"email": "ANN@example.com", "password": "secret123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    assert client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"}).json()["id"] == 1


def test_duplicate_email_rejected_case_insensitively(client):
    body = {"email": "a@example.com", "password": "secret123", "full_name": "A", "role": "homeowner"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 201
    body["email"] = "A@EXAMPLE.COM"
    assert client.post(f"{API}/auth/register", json=body).status_code == 409


def test_wrong_password(client):
    register(client, "homeowner")
    res = client.post(f"{API}/auth/login", json={"email": "homeowner0@example.com", "password": "nope-nope"})
    assert res.status_code == 401


def _register_error(client, **body) -> str:
    base = {"email": "x@example.com", "password": "secret123", "full_name": "X"}
    res = client.post(f"{API}/auth/register", json={**base, **body})
    assert res.status_code == 422, res.text
    return res.json()["detail"][0]["msg"]


@pytest.mark.parametrize("company_name", [None, "", "   "])
def test_installer_requires_company_name(client, company_name):
    body = (
        {"role": "installer"} if company_name is None else {"role": "installer", "company_name": company_name}
    )
    assert "company_name is required for installers" in _register_error(client, **body)


@pytest.mark.parametrize("company_name", ["Acme Solar", "", "   "])
def test_homeowner_must_not_send_company_name(client, company_name):
    msg = _register_error(client, role="homeowner", company_name=company_name)
    assert "company_name must not be provided for homeowners" in msg
    assert (
        client.post(f"{API}/auth/login", json={"email": "x@example.com", "password": "secret123"}).status_code
        == 401
    )


def test_homeowner_may_send_explicit_null_company_name(client):
    body = {"email": "h@example.com", "password": "secret123", "full_name": "H", "role": "homeowner"}
    res = client.post(f"{API}/auth/register", json={**body, "company_name": None})
    assert res.status_code == 201
    assert res.json()["user"]["company_name"] is None


@pytest.mark.parametrize(
    ("role", "company_name"),
    [("homeowner", "Acme Solar"), ("installer", None), ("installer", "")],
)
def test_database_refuses_company_name_that_does_not_match_role(role, company_name):
    insert = text(
        "INSERT INTO users (email, hashed_password, full_name, role, company_name)"
        " VALUES ('db@example.com', 'x', 'X', :role, :company)"
    )
    with pytest.raises(IntegrityError, match="ck_users_company_name_matches_role"), engine.begin() as conn:
        conn.execute(insert, {"role": role, "company": company_name})


def test_cannot_register_with_unknown_role(client):
    body = {"email": "x@example.com", "password": "secret123", "full_name": "X", "role": "admin"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 422


def test_requires_valid_token(client):
    assert client.get(f"{API}/projects/mine").status_code == 401
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_roles_are_enforced(client, homeowner, installer):
    assert client.get(f"{API}/projects/open", headers=homeowner).status_code == 403
    assert client.get(f"{API}/quotes/mine", headers=homeowner).status_code == 403
    assert client.get(f"{API}/projects/mine", headers=installer).status_code == 403


def test_validation_errors_do_not_echo_the_request(client):
    secret = "my-secret-password"
    res = client.post(
        f"{API}/auth/register",
        json={"email": "not-an-email", "password": secret, "full_name": "X", "role": "homeowner"},
    )
    assert res.status_code == 422
    assert secret not in res.text
    [error] = res.json()["detail"]
    assert set(error) == {"type", "loc", "msg"}
    assert error["loc"] == ["body", "email"]
