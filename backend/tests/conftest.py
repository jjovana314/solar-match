import os

# Point the app at the test database before anything imports settings.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/solar_match_test"
)

import itertools  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from alembic import command  # noqa: E402
from app.core.enums import UserRole  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

API = "/api/v1"
BACKEND_DIR = Path(__file__).resolve().parents[1]
_counter = itertools.count()


@pytest.fixture(scope="session", autouse=True)
def _schema():
    """Build the test schema with the real migrations, so they are tested too."""
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE quotes, projects, users RESTART IDENTITY CASCADE"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def register(client: TestClient, role: str, **extra) -> dict[str, str]:
    """Register a fresh user and return auth headers."""
    n = next(_counter)
    body = {
        "email": f"{role}{n}@example.com",
        "password": "correct-horse",
        "full_name": f"{role.title()} {n}",
        "role": role,
        **extra,
    }
    if role == "installer":
        body.setdefault("company_name", f"Sunny Co {n}")
    res = client.post(f"{API}/auth/register", json=body)
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def homeowner(client) -> dict[str, str]:
    return register(client, "homeowner")


@pytest.fixture
def installer(client) -> dict[str, str]:
    return register(client, "installer")


ADDRESS = "12 Elm Street"

PROJECT = {
    "street_address": ADDRESS,
    "zip_code": "94110",
    "state": "CA",
    "monthly_bill": "185.50",
    "roof_type": "asphalt_shingle",
    "note": "South-facing roof",
}

QUOTE = {
    "system_size_kw": "8",
    "total_price": "24000",
    "panel_manufacturer": "Acme Solar",
    "panel_count": 20,
    "warranty_years": 25,
    "annual_production_kwh": 11000,
    "message": "Can start next month",
}


def create_project(client, headers, **overrides) -> dict:
    res = client.post(f"{API}/projects", json={**PROJECT, **overrides}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def submit_quote(client, headers, project_id, **overrides) -> dict:
    res = client.post(f"{API}/projects/{project_id}/quotes", json={**QUOTE, **overrides}, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


# --- Service-test helpers: work directly on a database session, no HTTP ----------


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def make_user(db, role: UserRole) -> User:
    n = next(_counter)
    user = User(
        email=f"{role.value}{n}@example.com",
        hashed_password="not-used-in-service-tests",
        full_name=f"{role.value.title()} {n}",
        role=role,
        company_name=f"Sunny Co {n}" if role == UserRole.INSTALLER else None,
    )
    db.add(user)
    db.commit()
    return user
