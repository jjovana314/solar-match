"""Endpoints under /projects."""

import pytest

from tests.conftest import ADDRESS, API, PROJECT, QUOTE, create_project, register, submit_quote

# --- POST /projects --------------------------------------------------------------


def test_create_project(client, homeowner):
    project = create_project(client, homeowner, state="ca", monthly_bill=0.1, note="   ")
    assert project["status"] == "open"
    assert project["state"] == "CA"
    assert project["monthly_bill"] == "0.10"  # money is exact, sent as a decimal string
    assert project["note"] is None
    assert project["street_address"] == ADDRESS


@pytest.mark.parametrize(
    "bad",
    [{"zip_code": "123"}, {"state": "ZZ"}, {"roof_type": "straw"}, {"monthly_bill": 0}, {"status": "closed"}],
)
def test_create_project_rejects_invalid_input(client, homeowner, bad):
    res = client.post(f"{API}/projects", json={**PROJECT, **bad}, headers=homeowner)
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"][-1] == next(iter(bad))


def test_create_project_is_homeowner_only(client, installer):
    assert client.post(f"{API}/projects", json=PROJECT, headers=installer).status_code == 403


# --- GET /projects/mine ----------------------------------------------------------


def test_my_projects_lists_only_own_projects(client, homeowner):
    mine = create_project(client, homeowner)
    create_project(client, register(client, "homeowner"))
    assert [p["id"] for p in client.get(f"{API}/projects/mine", headers=homeowner).json()] == [mine["id"]]


def test_my_projects_counts_quotes_except_withdrawn(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    withdrawn = submit_quote(client, installer, pid)
    submit_quote(client, installer, pid)
    client.post(f"{API}/quotes/{withdrawn['id']}/withdraw", headers=installer)
    assert client.get(f"{API}/projects/mine", headers=homeowner).json()[0]["quote_count"] == 1


# --- GET /projects/{id}/quotes ---------------------------------------------------


def test_project_quotes_sorting(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    cheap = submit_quote(client, installer, pid, total_price="18000", system_size_kw="5", warranty_years=10)
    value = submit_quote(client, installer, pid, total_price="25000", system_size_kw="10", warranty_years=20)
    long_ = submit_quote(client, installer, pid, total_price="30000", system_size_kw="10", warranty_years=30)

    def order(sort):
        quotes = client.get(f"{API}/projects/{pid}/quotes", params={"sort": sort}, headers=homeowner).json()
        return [q["id"] for q in quotes]

    assert order("total_price") == [cheap["id"], value["id"], long_["id"]]  # 18k, 25k, 30k
    assert order("price_per_watt") == [value["id"], long_["id"], cheap["id"]]  # 2.50, 3.00, 3.60
    assert order("warranty") == [long_["id"], value["id"], cheap["id"]]  # 30, 20, 10 years


def test_project_quotes_only_for_the_owner(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    submit_quote(client, installer, pid)
    assert (
        client.get(f"{API}/projects/{pid}/quotes", headers=register(client, "homeowner")).status_code == 404
    )
    assert client.get(f"{API}/projects/{pid}/quotes", headers=installer).status_code == 403


# --- GET /projects/open ----------------------------------------------------------


def test_open_projects_filter_by_state(client, homeowner, installer):
    create_project(client, homeowner, state="CA")
    tx = create_project(client, homeowner, state="TX")
    res = client.get(f"{API}/projects/open", params={"state": "tx"}, headers=installer)
    assert [p["id"] for p in res.json()] == [tx["id"]]
    assert client.get(f"{API}/projects/open", params={"state": "ZZ"}, headers=installer).status_code == 422


def test_open_projects_hide_address_and_closed_projects(client, homeowner, installer):
    open_ = create_project(client, homeowner)
    closed = create_project(client, homeowner)
    client.post(
        f"{API}/quotes/{submit_quote(client, installer, closed['id'])['id']}/accept", headers=homeowner
    )

    res = client.get(f"{API}/projects/open", headers=installer)
    assert [p["id"] for p in res.json()] == [open_["id"]]
    assert ADDRESS not in res.text


# --- POST /projects/{id}/quotes --------------------------------------------------


def test_submit_quote_computes_price_per_watt(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    quote = submit_quote(client, installer, pid, total_price="21000", system_size_kw="7.5")
    assert quote["status"] == "pending"
    assert (quote["total_price"], quote["price_per_watt"]) == ("21000.00", "2.80")  # $21,000 / 7,500 W


@pytest.mark.parametrize(
    ("field", "value"),
    [("system_size_kw", 0), ("total_price", -500), ("total_price", "12.345"), ("panel_count", True)],
)
def test_submit_quote_rejects_nonsense_values(client, homeowner, installer, field, value):
    pid = create_project(client, homeowner)["id"]
    res = client.post(f"{API}/projects/{pid}/quotes", json={**QUOTE, field: value}, headers=installer)
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"] == ["body", field]


def test_submit_quote_on_closed_project_is_refused(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    client.post(f"{API}/quotes/{submit_quote(client, installer, pid)['id']}/accept", headers=homeowner)
    res = client.post(f"{API}/projects/{pid}/quotes", json=QUOTE, headers=register(client, "installer"))
    assert res.status_code == 409


# --- GET /projects/{id} ----------------------------------------------------------


def test_get_project_owner_sees_full_details(client, homeowner):
    pid = create_project(client, homeowner)["id"]
    project = client.get(f"{API}/projects/{pid}", headers=homeowner).json()
    assert project["street_address"] == ADDRESS
    assert client.get(f"{API}/projects/{pid}", headers=register(client, "homeowner")).status_code == 404


def test_get_project_address_only_for_the_winning_installer(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winning = submit_quote(client, installer, pid)
    submit_quote(client, rival, pid)

    before = client.get(f"{API}/projects/{pid}", headers=installer).json()
    assert (before["street_address"], before["zip_code"], before["state"]) == (None, "94110", "CA")

    client.post(f"{API}/quotes/{winning['id']}/accept", headers=homeowner)
    assert client.get(f"{API}/projects/{pid}", headers=installer).json()["street_address"] == ADDRESS
    assert ADDRESS not in client.get(f"{API}/projects/{pid}", headers=rival).text
