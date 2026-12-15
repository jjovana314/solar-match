"""Endpoints under /quotes."""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import API, QUOTE, create_project, register, submit_quote

# --- GET /quotes/mine ------------------------------------------------------------


def test_my_quotes_lists_only_own_quotes(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    mine = submit_quote(client, installer, pid)
    submit_quote(client, register(client, "installer"), pid)

    quotes = client.get(f"{API}/quotes/mine", headers=installer).json()
    assert [q["id"] for q in quotes] == [mine["id"]]
    assert quotes[0]["project"]["street_address"] is None


def test_my_quotes_filter_by_status(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    withdrawn = submit_quote(client, installer, pid)
    submit_quote(client, installer, pid)
    client.post(f"{API}/quotes/{withdrawn['id']}/withdraw", headers=installer)

    res = client.get(f"{API}/quotes/mine", params={"status": "withdrawn"}, headers=installer)
    assert [q["id"] for q in res.json()] == [withdrawn["id"]]


# --- PUT /quotes/{id} ------------------------------------------------------------


def test_edit_pending_quote(client, homeowner, installer):
    quote = submit_quote(client, installer, create_project(client, homeowner)["id"])
    res = client.put(f"{API}/quotes/{quote['id']}", json={**QUOTE, "total_price": "22000"}, headers=installer)
    assert res.status_code == 200
    assert (res.json()["total_price"], res.json()["price_per_watt"]) == ("22000.00", "2.75")


def test_edit_someone_elses_quote_is_not_found(client, homeowner, installer):
    quote = submit_quote(client, installer, create_project(client, homeowner)["id"])
    res = client.put(f"{API}/quotes/{quote['id']}", json=QUOTE, headers=register(client, "installer"))
    assert res.status_code == 404


def test_edit_quote_that_is_no_longer_pending(client, homeowner, installer):
    quote = submit_quote(client, installer, create_project(client, homeowner)["id"])
    client.post(f"{API}/quotes/{quote['id']}/accept", headers=homeowner)
    assert client.put(f"{API}/quotes/{quote['id']}", json=QUOTE, headers=installer).status_code == 409


# --- POST /quotes/{id}/withdraw --------------------------------------------------


def test_withdraw_hides_quote_from_homeowner(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    quote = submit_quote(client, installer, pid)
    assert (
        client.post(f"{API}/quotes/{quote['id']}/withdraw", headers=installer).json()["status"] == "withdrawn"
    )
    assert client.get(f"{API}/projects/{pid}/quotes", headers=homeowner).json() == []


def test_withdraw_twice_is_refused(client, homeowner, installer):
    quote = submit_quote(client, installer, create_project(client, homeowner)["id"])
    client.post(f"{API}/quotes/{quote['id']}/withdraw", headers=installer)
    assert client.post(f"{API}/quotes/{quote['id']}/withdraw", headers=installer).status_code == 409


# --- POST /quotes/{id}/accept ----------------------------------------------------


def test_accept_closes_project_and_declines_other_quotes(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winner = submit_quote(client, installer, pid)
    submit_quote(client, rival, pid)
    submit_quote(client, rival, pid)

    assert client.post(f"{API}/quotes/{winner['id']}/accept", headers=homeowner).status_code == 200

    project = client.get(f"{API}/projects/{pid}", headers=homeowner).json()
    assert (project["status"], project["accepted_quote_id"]) == ("closed", winner["id"])
    assert [q["status"] for q in client.get(f"{API}/quotes/mine", headers=rival).json()] == ["declined"] * 2


def test_accept_refused_if_quote_changed_since_viewed(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    quote = submit_quote(client, installer, pid)
    client.put(f"{API}/quotes/{quote['id']}", json={**QUOTE, "total_price": "99000"}, headers=installer)

    stale = {"expected_updated_at": quote["updated_at"]}
    assert client.post(f"{API}/quotes/{quote['id']}/accept", json=stale, headers=homeowner).status_code == 409
    assert client.get(f"{API}/projects/{pid}", headers=homeowner).json()["status"] == "open"


@pytest.mark.parametrize("_round", range(5))  # races depend on timing, so try a few times
def test_simultaneous_accepts_produce_exactly_one_winner(client, homeowner, installer, _round):
    pid = create_project(client, homeowner)["id"]
    a = submit_quote(client, installer, pid)["id"]
    b = submit_quote(client, register(client, "installer"), pid)["id"]

    barrier = threading.Barrier(2)

    def accept(quote_id):
        local = TestClient(app)
        barrier.wait()
        return local.post(f"{API}/quotes/{quote_id}/accept", headers=homeowner).status_code

    with ThreadPoolExecutor(2) as pool:
        codes = sorted(pool.map(accept, [a, b]))

    assert codes == [200, 409]
    statuses = [q["status"] for q in client.get(f"{API}/projects/{pid}/quotes", headers=homeowner).json()]
    assert sorted(statuses) == ["accepted", "declined"]
