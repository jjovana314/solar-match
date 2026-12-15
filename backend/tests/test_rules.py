"""The rules that must always hold, exercised directly against the API (no UI)."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import engine
from app.main import app
from tests.conftest import ADDRESS, API, QUOTE, create_project, register, submit_quote

# --- People see only what is theirs ----------------------------------------


def test_homeowner_cannot_see_or_act_on_another_homeowners_project(client, homeowner, installer):
    project = create_project(client, homeowner)
    q = submit_quote(client, installer, project["id"])
    other = register(client, "homeowner")

    assert client.get(f"{API}/projects/mine", headers=other).json() == []
    assert client.get(f"{API}/projects/{project['id']}", headers=other).status_code == 404
    assert client.get(f"{API}/projects/{project['id']}/quotes", headers=other).status_code == 404
    assert client.post(f"{API}/quotes/{q['id']}/accept", headers=other).status_code == 404
    assert client.get(f"{API}/projects/{project['id']}", headers=homeowner).json()["status"] == "open"


def test_installer_sees_only_own_quotes(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    mine = submit_quote(client, installer, pid)
    theirs = submit_quote(client, rival, pid)

    assert [q["id"] for q in client.get(f"{API}/quotes/mine", headers=installer).json()] == [mine["id"]]
    project = client.get(f"{API}/projects/{pid}", headers=installer).json()
    assert project["my_quote_count"] == 1
    assert "quote_count" not in project  # competitors' activity is not revealed

    assert client.put(f"{API}/quotes/{theirs['id']}", json=QUOTE, headers=installer).status_code == 404
    assert client.post(f"{API}/quotes/{theirs['id']}/withdraw", headers=installer).status_code == 404
    assert client.get(f"{API}/projects/{pid}/quotes", headers=installer).status_code == 403


def test_installer_cannot_accept_quotes(client, homeowner, installer):
    q = submit_quote(client, installer, create_project(client, homeowner)["id"])
    assert client.post(f"{API}/quotes/{q['id']}/accept", headers=installer).status_code == 403


def test_closed_project_hidden_from_installers_who_did_not_quote(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    q = submit_quote(client, installer, pid)
    client.post(f"{API}/quotes/{q['id']}/accept", headers=homeowner)
    outsider = register(client, "installer")
    assert client.get(f"{API}/projects/{pid}", headers=outsider).status_code == 404


# --- The address is protected -----------------------------------------------


def _installer_responses(client, headers, project_id) -> list[str]:
    """Every installer-facing response that includes project data."""
    urls = [f"{API}/projects/open", f"{API}/projects/{project_id}", f"{API}/quotes/mine"]
    return [client.get(url, headers=headers).text for url in urls]


def test_address_only_revealed_to_the_winning_installer(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winning = submit_quote(client, installer, pid)
    submit_quote(client, rival, pid)

    for headers in (installer, rival):
        for body in _installer_responses(client, headers, pid):
            assert ADDRESS not in body

    client.post(f"{API}/quotes/{winning['id']}/accept", headers=homeowner)

    for body in _installer_responses(client, rival, pid):
        assert ADDRESS not in body
    winner_view = client.get(f"{API}/projects/{pid}", headers=installer).json()
    assert winner_view["street_address"] == ADDRESS
    assert winner_view["zip_code"] == "94110" and winner_view["state"] == "CA"


def test_withdrawn_quote_does_not_reveal_address(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    withdrawn = submit_quote(client, installer, pid)
    client.post(f"{API}/quotes/{withdrawn['id']}/withdraw", headers=installer)
    client.post(f"{API}/quotes/{submit_quote(client, rival, pid)['id']}/accept", headers=homeowner)

    for body in _installer_responses(client, installer, pid):
        assert ADDRESS not in body


# --- Price per watt and money ------------------------------------------------


@pytest.mark.parametrize(
    ("total_price", "system_size_kw", "expected"),
    [
        ("21000", "7.5", "2.80"),  # the example from the brief
        ("21900", "7.6", "2.88"),  # 2.88157... rounds down
        ("20125", "7", "2.88"),  # 2.875 exactly: half rounds up
        ("100", "0.01", "10.00"),
    ],
)
def test_price_per_watt_is_computed_and_rounded_to_cents(
    client, homeowner, installer, total_price, system_size_kw, expected
):
    pid = create_project(client, homeowner)["id"]
    q = submit_quote(client, installer, pid, total_price=total_price, system_size_kw=system_size_kw)
    assert q["price_per_watt"] == expected
    listed = client.get(f"{API}/projects/{pid}/quotes", headers=homeowner).json()[0]
    assert listed["price_per_watt"] == expected


def test_price_per_watt_cannot_be_supplied_by_the_client(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    res = client.post(
        f"{API}/projects/{pid}/quotes", json={**QUOTE, "price_per_watt": "0.01"}, headers=installer
    )
    assert res.status_code == 422


def test_money_is_exact(client, homeowner, installer):
    pid = create_project(client, homeowner, monthly_bill=0.1)["id"]
    # 19999.99 + friends would drift as binary floats; they must come back exactly.
    q = submit_quote(client, installer, pid, total_price=19999.99, system_size_kw="7.33")
    assert (q["total_price"], q["system_size_kw"]) == ("19999.99", "7.33")
    assert client.get(f"{API}/projects/{pid}", headers=homeowner).json()["monthly_bill"] == "0.10"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("system_size_kw", 0),
        ("system_size_kw", "-1"),
        ("total_price", -500),
        ("total_price", 0),
        ("total_price", "12.345"),  # fractions of a cent
        ("total_price", "NaN"),
        ("total_price", "Infinity"),
        ("total_price", "lots"),
        ("total_price", True),
        ("panel_count", 0),
        ("panel_count", 2.5),
        ("panel_count", True),
        ("warranty_years", -1),
        ("annual_production_kwh", 0),
        ("panel_manufacturer", "   "),
        ("system_size_kw", None),
    ],
)
def test_nonsense_quote_values_are_refused_with_a_clear_error(client, homeowner, installer, field, value):
    pid = create_project(client, homeowner)["id"]
    res = client.post(f"{API}/projects/{pid}/quotes", json={**QUOTE, field: value}, headers=installer)
    assert res.status_code == 422
    errors = res.json()["detail"]
    assert any(e["loc"][-1] == field and e["msg"] for e in errors), errors
    assert client.get(f"{API}/quotes/mine", headers=installer).json() == []


def test_missing_field_is_refused(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    body = {k: v for k, v in QUOTE.items() if k != "total_price"}
    res = client.post(f"{API}/projects/{pid}/quotes", json=body, headers=installer)
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"] == ["body", "total_price"]


# --- The database backs up the rules -----------------------------------------


def _seed_project_with_quotes(client, homeowner, installer, n=2) -> tuple[int, list[int]]:
    pid = create_project(client, homeowner)["id"]
    return pid, [submit_quote(client, installer, pid)["id"] for _ in range(n)]


def test_database_refuses_a_second_accepted_quote(client, homeowner, installer):
    _, (a, b) = _seed_project_with_quotes(client, homeowner, installer)
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text("UPDATE quotes SET status = 'accepted' WHERE id IN (:a, :b)"), {"a": a, "b": b})


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE quotes SET status = 'bogus'",
        "UPDATE quotes SET total_price = 0",
        "UPDATE quotes SET system_size_kw = -1",
        "UPDATE projects SET status = 'bogus'",
        "UPDATE projects SET monthly_bill = 0",
    ],
)
def test_database_refuses_invalid_values(client, homeowner, installer, sql):
    _seed_project_with_quotes(client, homeowner, installer, n=1)
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text(sql))


# --- Concurrency: two things at once -----------------------------------------


def _run_together(*calls):
    """Start all calls at the same moment, each with its own HTTP client; return their responses."""
    barrier = threading.Barrier(len(calls))

    def run(call):
        local = TestClient(app)
        barrier.wait()
        return call(local)

    with ThreadPoolExecutor(len(calls)) as pool:
        return [f.result() for f in [pool.submit(run, c) for c in calls]]


def _quote_statuses(pid: int) -> list[str]:
    with engine.connect() as conn:
        return list(
            conn.scalars(text("SELECT status FROM quotes WHERE project_id = :p ORDER BY id"), {"p": pid})
        )


def _project_status(pid: int) -> str:
    with engine.connect() as conn:
        return conn.scalar(text("SELECT status FROM projects WHERE id = :p"), {"p": pid})


# Races are timing-dependent, so each scenario runs several times.
repeat = pytest.mark.parametrize("_round", range(8))


@repeat
def test_two_simultaneous_accepts_produce_one_winner(client, homeowner, installer, _round):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    a = submit_quote(client, installer, pid)["id"]
    b = submit_quote(client, rival, pid)["id"]
    submit_quote(client, rival, pid)  # untouched third quote

    results = _run_together(
        lambda cl: cl.post(f"{API}/quotes/{a}/accept", headers=homeowner),
        lambda cl: cl.post(f"{API}/quotes/{b}/accept", headers=homeowner),
    )
    assert sorted(r.status_code for r in results) == [200, 409]
    assert sorted(_quote_statuses(pid)) == ["accepted", "declined", "declined"]
    assert _project_status(pid) == "closed"


@repeat
def test_quote_submitted_during_accept_never_stays_pending(client, homeowner, installer, _round):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    q = submit_quote(client, installer, pid)["id"]

    accept, late = _run_together(
        lambda cl: cl.post(f"{API}/quotes/{q}/accept", headers=homeowner),
        lambda cl: cl.post(f"{API}/projects/{pid}/quotes", json=QUOTE, headers=rival),
    )
    assert accept.status_code == 200
    # Either the late quote got in first (and was declined) or it was refused.
    assert late.status_code in (201, 409)
    statuses = _quote_statuses(pid)
    assert statuses.count("accepted") == 1
    assert "pending" not in statuses
    assert _project_status(pid) == "closed"


@repeat
def test_withdraw_racing_accept_leaves_a_consistent_state(client, homeowner, installer, _round):
    pid = create_project(client, homeowner)["id"]
    q = submit_quote(client, installer, pid)["id"]

    accept, withdraw = _run_together(
        lambda cl: cl.post(f"{API}/quotes/{q}/accept", headers=homeowner),
        lambda cl: cl.post(f"{API}/quotes/{q}/withdraw", headers=installer),
    )
    assert sorted([accept.status_code, withdraw.status_code]) == [200, 409]
    if accept.status_code == 200:
        assert (_quote_statuses(pid), _project_status(pid)) == (["accepted"], "closed")
    else:
        assert (_quote_statuses(pid), _project_status(pid)) == (["withdrawn"], "open")


@repeat
def test_edit_racing_accept_never_accepts_an_unseen_price(client, homeowner, installer, _round):
    pid = create_project(client, homeowner)["id"]
    q = submit_quote(client, installer, pid)
    accept_body = {"expected_updated_at": q["updated_at"]}
    new_price = {**QUOTE, "total_price": "99999"}

    accept, edit = _run_together(
        lambda cl: cl.post(f"{API}/quotes/{q['id']}/accept", json=accept_body, headers=homeowner),
        lambda cl: cl.put(f"{API}/quotes/{q['id']}", json=new_price, headers=installer),
    )
    assert sorted([accept.status_code, edit.status_code]) == [200, 409]
    final = client.get(f"{API}/projects/{pid}/quotes", headers=homeowner).json()[0]
    if accept.status_code == 200:
        assert (final["status"], final["total_price"]) == ("accepted", "24000.00")
    else:
        assert (final["status"], final["total_price"]) == ("pending", "99999.00")


def test_simultaneous_registration_with_same_email(client):
    body = {"email": "race@example.com", "password": "secret123", "full_name": "R", "role": "homeowner"}
    results = _run_together(*[lambda cl: cl.post(f"{API}/auth/register", json=body)] * 2)
    assert sorted(r.status_code for r in results) == [201, 409]
