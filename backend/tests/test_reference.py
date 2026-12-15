"""Endpoints under /reference."""

from tests.conftest import API, PROJECT

# --- GET /reference/us-states ----------------------------------------------------


def test_us_states_list(client):
    res = client.get(f"{API}/reference/us-states")  # public: no token
    assert res.status_code == 200
    states = res.json()
    assert len(states) == 51  # 50 states + DC
    assert states[0] == {"code": "AL", "name": "Alabama"}


def test_us_states_match_project_validation(client, homeowner):
    """The list the frontend shows and the validation are the same data."""
    for state in client.get(f"{API}/reference/us-states").json():
        res = client.post(f"{API}/projects", json={**PROJECT, "state": state["code"]}, headers=homeowner)
        assert res.status_code == 201, state
