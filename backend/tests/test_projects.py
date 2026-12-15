from tests.conftest import API, PROJECT, create_project, submit_quote


def test_homeowner_creates_and_lists_projects(client, homeowner):
    project = create_project(client, homeowner)
    assert project["status"] == "open"
    assert project["street_address"] == "12 Elm Street"
    assert project["monthly_bill"] == "185.50"
    assert project["quote_count"] == 0

    mine = client.get(f"{API}/projects/mine", headers=homeowner).json()
    assert [p["id"] for p in mine] == [project["id"]]


def test_project_input_is_normalised(client, homeowner):
    project = create_project(client, homeowner, street_address="  1 Main St ", state="tx", note="   ")
    assert (project["street_address"], project["state"], project["note"]) == ("1 Main St", "TX", None)


def test_project_validation(client, homeowner):
    bad_values = [
        {"zip_code": "123"},
        {"state": "XX"},
        {"roof_type": "straw"},
        {"monthly_bill": 0},
        {"monthly_bill": -10},
        {"monthly_bill": "12.345"},
        {"street_address": "   "},
        {"status": "closed"},  # not a client-settable field
    ]
    for bad in bad_values:
        res = client.post(f"{API}/projects", json={**PROJECT, **bad}, headers=homeowner)
        assert res.status_code == 422, bad


def test_installer_cannot_create_project(client, installer):
    assert client.post(f"{API}/projects", json=PROJECT, headers=installer).status_code == 403


def test_browse_filters_by_state(client, homeowner, installer):
    create_project(client, homeowner, state="CA")
    tx = create_project(client, homeowner, state="TX")

    assert len(client.get(f"{API}/projects/open", headers=installer).json()) == 2
    only_tx = client.get(f"{API}/projects/open", params={"state": "tx"}, headers=installer).json()
    assert [p["id"] for p in only_tx] == [tx["id"]]
    assert client.get(f"{API}/projects/open", params={"state": "Texas"}, headers=installer).status_code == 422


def test_quote_count_excludes_withdrawn(client, homeowner, installer):
    project = create_project(client, homeowner)
    q = submit_quote(client, installer, project["id"])
    submit_quote(client, installer, project["id"])
    client.post(f"{API}/quotes/{q['id']}/withdraw", headers=installer)
    detail = client.get(f"{API}/projects/{project['id']}", headers=homeowner).json()
    assert detail["quote_count"] == 1
