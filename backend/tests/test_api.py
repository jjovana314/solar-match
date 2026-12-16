"""Controllers: the HTTP layer — validation, response shape, roles and what each viewer may see."""

from tests.conftest import ADDRESS, API, PROJECT, QUOTE, create_project, register, submit_quote


def test_register_requires_company_name_only_for_installers(client):
    base = {"email": "x@example.com", "password": "secret123", "full_name": "X"}

    homeowner = client.post(
        f"{API}/auth/register", json={**base, "role": "homeowner", "company_name": "Acme"}
    )
    assert homeowner.status_code == 422
    assert "must not be provided for homeowners" in homeowner.json()["detail"][0]["msg"]
    assert "secret123" not in homeowner.text  # validation errors never echo the request

    installer = client.post(f"{API}/auth/register", json={**base, "role": "installer"})
    assert installer.status_code == 422
    assert "required for installers" in installer.json()["detail"][0]["msg"]

    ok = client.post(f"{API}/auth/register", json={**base, "role": "installer", "company_name": "Acme"})
    assert ok.status_code == 201
    assert ok.json()["access_token"]


def test_address_is_shown_only_to_the_winning_installer(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    rival = register(client, "installer")
    winning = submit_quote(client, installer, pid)
    submit_quote(client, rival, pid)

    for headers in (installer, rival):
        for url in (f"{API}/projects/open", f"{API}/projects/{pid}", f"{API}/quotes/mine"):
            assert ADDRESS not in client.get(url, headers=headers).text, url
    assert client.get(f"{API}/projects/{pid}", headers=rival).json()["zip_code"] == "94110"

    client.post(f"{API}/quotes/{winning['id']}/accept", headers=homeowner)

    assert client.get(f"{API}/projects/{pid}", headers=installer).json()["street_address"] == ADDRESS
    assert ADDRESS not in client.get(f"{API}/projects/{pid}", headers=rival).text


def test_quote_values_are_validated_and_money_is_exact(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]

    nonsense = {
        "system_size_kw": 0,
        "total_price": -500,
        "panel_count": True,
        "warranty_years": -1,
    }
    for field, value in nonsense.items():
        res = client.post(f"{API}/projects/{pid}/quotes", json={**QUOTE, field: value}, headers=installer)
        assert res.status_code == 422, field
        assert res.json()["detail"][0]["loc"] == ["body", field]  # the error names the field

    quote = submit_quote(client, installer, pid, total_price=19999.99, system_size_kw="7.5")
    assert (quote["total_price"], quote["system_size_kw"], quote["price_per_watt"]) == (
        "19999.99",
        "7.50",
        "2.67",
    )


def test_people_can_only_see_and_act_on_their_own_data(client, homeowner, installer):
    pid = create_project(client, homeowner)["id"]
    quote = submit_quote(client, installer, pid)
    stranger = register(client, "homeowner")

    assert client.get(f"{API}/projects/{pid}", headers=stranger).status_code == 404
    assert client.get(f"{API}/projects/{pid}/quotes", headers=stranger).status_code == 404
    assert client.post(f"{API}/quotes/{quote['id']}/accept", headers=stranger).status_code == 404

    assert client.post(f"{API}/quotes/{quote['id']}/accept", headers=installer).status_code == 403
    assert client.post(f"{API}/projects", json=PROJECT, headers=installer).status_code == 403
    assert client.get(f"{API}/auth/me").status_code == 401
