"""Tenant isolation tests - the core security guarantee."""
from __future__ import annotations

from tests.conftest import create_workspace, register_and_login


def _setup_two_tenants(client):
    h1 = register_and_login(client, "a1@example.com")
    ws1 = create_workspace(client, h1, name="Tenant One")
    h2 = register_and_login(client, "b1@example.com")
    ws2 = create_workspace(client, h2, name="Tenant Two")
    return h1, ws1, h2, ws2


def test_cross_workspace_customer_read_denied(client):
    h1, ws1, h2, ws2 = _setup_two_tenants(client)
    r = client.post(
        "/api/v1/customers?workspace_id=" + ws1,
        json={"name": "Secret Customer"},
        headers=h1,
    )
    cid = r.json()["id"]
    # Tenant two cannot read tenant one's customer.
    r = client.get(f"/api/v1/customers/{cid}?workspace_id={ws2}", headers=h2)
    assert r.status_code == 404


def test_cross_workspace_customer_write_denied(client):
    h1, ws1, h2, ws2 = _setup_two_tenants(client)
    r = client.post("/api/v1/customers?workspace_id=" + ws1, json={"name": "C1"}, headers=h1)
    cid = r.json()["id"]
    r = client.patch(
        f"/api/v1/customers/{cid}?workspace_id={ws2}",
        json={"name": "Hacked"},
        headers=h2,
    )
    assert r.status_code == 404


def test_non_member_cannot_access_workspace(client):
    h1 = register_and_login(client, "solo1@example.com")
    ws1 = create_workspace(client, h1, name="Solo")
    h2 = register_and_login(client, "solo2@example.com")
    r = client.get(f"/api/v1/customers?workspace_id={ws1}", headers=h2)
    assert r.status_code == 403


def test_cross_workspace_task_and_appointment_denied(client):
    h1, ws1, h2, ws2 = _setup_two_tenants(client)
    # task in ws1
    r = client.post("/api/v1/tasks?workspace_id=" + ws1, json={"title": "T1"}, headers=h1)
    tid = r.json()["id"]
    assert client.get(f"/api/v1/tasks/{tid}?workspace_id={ws2}", headers=h2).status_code == 404
    # customer + appointment in ws1
    cid = client.post("/api/v1/customers?workspace_id=" + ws1, json={"name": "C"}, headers=h1).json()["id"]
    appt = client.post(
        "/api/v1/appointments?workspace_id=" + ws1,
        json={"customer_id": cid, "starts_at": "2030-01-01T10:00:00Z", "ends_at": "2030-01-01T11:00:00Z"},
        headers=h1,
    )
    aid = appt.json()["id"]
    assert client.get(f"/api/v1/appointments/{aid}?workspace_id={ws2}", headers=h2).status_code == 404