"""Customer CRUD, search, pagination, archive + activity."""
from __future__ import annotations

from tests.conftest import create_workspace, register_and_login


def _h(client):
    h = register_and_login(client, "cust@example.com")
    ws = create_workspace(client, h)
    return h, ws


def test_customer_crud_and_search(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    r = client.post("/api/v1/customers" + q, json={"name": "Acme", "email": "a@acme.com"}, headers=h)
    assert r.status_code == 201
    cid = r.json()["id"]
    # read
    assert client.get(f"/api/v1/customers/{cid}{q}", headers=h).json()["name"] == "Acme"
    # update
    r = client.patch(f"/api/v1/customers/{cid}{q}", json={"phone": "123"}, headers=h)
    assert r.json()["phone"] == "123"
    # search
    r = client.get("/api/v1/customers" + q + "&q=Acme", headers=h)
    assert r.json()["total"] == 1
    # archive
    r = client.delete(f"/api/v1/customers/{cid}{q}", headers=h)
    assert r.json()["archived_at"] is not None
    # not in default list
    r = client.get("/api/v1/customers" + q, headers=h)
    assert r.json()["total"] == 0


def test_customer_pagination(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    for i in range(5):
        client.post("/api/v1/customers" + q, json={"name": f"C{i}"}, headers=h)
    r = client.get("/api/v1/customers" + q + "&limit=2&offset=0", headers=h)
    assert r.json()["total"] == 5
    assert len(r.json()["items"]) == 2


def test_customer_invalid_email_rejected(client):
    h, ws = _h(client)
    r = client.post(f"/api/v1/customers?workspace_id={ws}", json={"name": "X", "email": "not-an-email"}, headers=h)
    assert r.status_code == 422


def test_customer_activity_recorded(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    cid = client.post("/api/v1/customers" + q, json={"name": "Act"}, headers=h).json()["id"]
    client.patch(f"/api/v1/customers/{cid}{q}", json={"notes": "hi"}, headers=h)
    r = client.get(f"/api/v1/customers/{cid}/activity{q}", headers=h)
    types = [e["event_type"] for e in r.json()]
    assert "customer.created" in types and "customer.updated" in types