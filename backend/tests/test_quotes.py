from tests.conftest import API, QUOTE, create_project, register, submit_quote


def test_installer_can_submit_alternatives_and_list_them(client, homeowner, installer):
    project = create_project(client, homeowner)
    a = submit_quote(client, installer, project["id"])
    b = submit_quote(client, installer, project["id"], system_size_kw="10", total_price="27000")
    assert a["status"] == "pending"

    mine = client.get(f"{API}/quotes/mine", headers=installer).json()
    assert {q["id"] for q in mine} == {a["id"], b["id"]}
    assert mine[0]["project"]["my_quote_count"] == 2

    pending = client.get(f"{API}/quotes/mine", params={"status": "pending"}, headers=installer).json()
    assert len(pending) == 2


def test_compare_sorting(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    cheap = submit_quote(
        client, installer, pid, total_price="18000", system_size_kw="5", warranty_years=10
    )  # 3.60/W
    value = submit_quote(
        client, installer, pid, total_price="25000", system_size_kw="10", warranty_years=20
    )  # 2.50/W
    long_ = submit_quote(
        client, installer, pid, total_price="30000", system_size_kw="10", warranty_years=30
    )  # 3.00/W

    def order(sort):
        res = client.get(f"{API}/projects/{pid}/quotes", params={"sort": sort}, headers=homeowner)
        assert res.status_code == 200
        return [q["id"] for q in res.json()]

    assert order("total_price") == [cheap["id"], value["id"], long_["id"]]
    assert order("price_per_watt") == [value["id"], long_["id"], cheap["id"]]
    assert order("warranty") == [long_["id"], value["id"], cheap["id"]]
    assert (
        client.get(f"{API}/projects/{pid}/quotes", params={"sort": "nope"}, headers=homeowner).status_code
        == 422
    )

    quotes = client.get(f"{API}/projects/{pid}/quotes", headers=homeowner).json()
    assert quotes[0]["installer_company"].startswith("Sunny Co")


def test_price_per_watt_sort_uses_rounded_value_then_price(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    # Both round to 3.00/W; the cheaper one comes first.
    pricier = submit_quote(client, installer, pid, total_price="30004", system_size_kw="10")  # 3.0004
    cheaper = submit_quote(client, installer, pid, total_price="29996", system_size_kw="10")  # 2.9996
    quotes = client.get(f"{API}/projects/{pid}/quotes", params={"sort": "price_per_watt"}, headers=homeowner)
    assert [(q["id"], q["price_per_watt"]) for q in quotes.json()] == [
        (cheaper["id"], "3.00"),
        (pricier["id"], "3.00"),
    ]


def test_edit_and_withdraw_while_pending(client, homeowner, installer):
    project = create_project(client, homeowner)
    q = submit_quote(client, installer, project["id"])

    res = client.put(f"{API}/quotes/{q['id']}", json={**QUOTE, "total_price": "22000"}, headers=installer)
    assert res.status_code == 200
    assert res.json()["total_price"] == "22000.00"
    assert res.json()["price_per_watt"] == "2.75"

    res = client.post(f"{API}/quotes/{q['id']}/withdraw", headers=installer)
    assert res.json()["status"] == "withdrawn"

    # Withdrawn quotes are frozen and hidden from the homeowner.
    assert client.put(f"{API}/quotes/{q['id']}", json=QUOTE, headers=installer).status_code == 409
    assert client.post(f"{API}/quotes/{q['id']}/withdraw", headers=installer).status_code == 409
    assert client.get(f"{API}/projects/{project['id']}/quotes", headers=homeowner).json() == []


def test_edit_cannot_change_status(client, homeowner, installer):
    q = submit_quote(client, installer, create_project(client, homeowner)["id"])
    res = client.put(f"{API}/quotes/{q['id']}", json={**QUOTE, "status": "accepted"}, headers=installer)
    assert res.status_code == 422


def test_cannot_quote_on_missing_project(client, installer):
    assert client.post(f"{API}/projects/999/quotes", json=QUOTE, headers=installer).status_code == 404


def test_accept_flow(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winner = submit_quote(client, installer, pid)
    loser_same_installer = submit_quote(client, installer, pid)
    loser = submit_quote(client, rival, pid)
    withdrawn = submit_quote(client, rival, pid)
    client.post(f"{API}/quotes/{withdrawn['id']}/withdraw", headers=rival)

    res = client.post(f"{API}/quotes/{winner['id']}/accept", headers=homeowner)
    assert res.status_code == 200
    assert res.json()["status"] == "accepted"

    detail = client.get(f"{API}/projects/{pid}", headers=homeowner).json()
    assert detail["status"] == "closed"
    assert detail["accepted_quote_id"] == winner["id"]

    statuses = {
        q["id"]: q["status"]
        for h in (installer, rival)
        for q in client.get(f"{API}/quotes/mine", headers=h).json()
    }
    assert statuses == {
        winner["id"]: "accepted",
        loser_same_installer["id"]: "declined",
        loser["id"]: "declined",
        withdrawn["id"]: "withdrawn",  # already out of the running, stays withdrawn
    }


def test_closed_project_is_frozen(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winner = submit_quote(client, installer, pid)
    loser = submit_quote(client, rival, pid)
    client.post(f"{API}/quotes/{winner['id']}/accept", headers=homeowner)

    assert client.post(f"{API}/projects/{pid}/quotes", json=QUOTE, headers=rival).status_code == 409
    assert client.post(f"{API}/quotes/{loser['id']}/accept", headers=homeowner).status_code == 409
    assert client.post(f"{API}/quotes/{winner['id']}/accept", headers=homeowner).status_code == 409
    assert client.put(f"{API}/quotes/{winner['id']}", json=QUOTE, headers=installer).status_code == 409
    assert client.post(f"{API}/quotes/{winner['id']}/withdraw", headers=installer).status_code == 409
    assert client.get(f"{API}/projects/open", headers=rival).json() == []


def test_cannot_accept_withdrawn_quote(client, homeowner, installer):
    q = submit_quote(client, installer, create_project(client, homeowner)["id"])
    client.post(f"{API}/quotes/{q['id']}/withdraw", headers=installer)
    assert client.post(f"{API}/quotes/{q['id']}/accept", headers=homeowner).status_code == 409


def test_accept_refused_if_quote_changed_since_viewed(client, homeowner, installer):
    project = create_project(client, homeowner)
    q = submit_quote(client, installer, project["id"])
    seen = client.get(f"{API}/projects/{project['id']}/quotes", headers=homeowner).json()[0]

    client.put(f"{API}/quotes/{q['id']}", json={**QUOTE, "total_price": "99000"}, headers=installer)

    accept = lambda ts: client.post(  # noqa: E731
        f"{API}/quotes/{q['id']}/accept", json={"expected_updated_at": ts}, headers=homeowner
    )
    assert accept(seen["updated_at"]).status_code == 409
    fresh = client.get(f"{API}/projects/{project['id']}/quotes", headers=homeowner).json()[0]
    assert accept(fresh["updated_at"]).status_code == 200
