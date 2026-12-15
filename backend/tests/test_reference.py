from tests.conftest import API, PROJECT


def test_us_states_list(client):
    res = client.get(f"{API}/reference/us-states")
    assert res.status_code == 200
    assert "max-age" in res.headers["cache-control"]

    states = res.json()
    assert len(states) == 51  # 50 states + DC
    assert states[0] == {"code": "AL", "name": "Alabama"}
    assert {"code": "DC", "name": "District of Columbia"} in states
    names = [s["name"] for s in states]
    assert names == sorted(names)


def test_us_states_is_public(client):
    assert client.get(f"{API}/reference/us-states").status_code == 200


def test_every_listed_state_is_accepted_and_nothing_else(client, homeowner, installer):
    """The list the frontend shows and the validation are the same data."""
    for state in client.get(f"{API}/reference/us-states").json():
        res = client.post(f"{API}/projects", json={**PROJECT, "state": state["code"]}, headers=homeowner)
        assert res.status_code == 201, state

    for bad in ("ZZ", "PR", "California", ""):
        res = client.post(f"{API}/projects", json={**PROJECT, "state": bad}, headers=homeowner)
        assert res.status_code == 422, bad
        res = client.get(f"{API}/projects/open", params={"state": bad}, headers=installer)
        assert res.status_code == (200 if bad == "" else 422), bad
