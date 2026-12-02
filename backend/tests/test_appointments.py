"""Appointment tests: overlap prevention, availability, timezone."""
from __future__ import annotations

from tests.conftest import create_workspace, register_and_login


def _setup(client):
    h = register_and_login(client, "appt@example.com")
    ws = create_workspace(client, h)
    cid = client.post(f"/api/v1/customers?workspace_id={ws}", json={"name": "Cust"}, headers=h).json()["id"]
    return h, ws, cid


def test_appointment_create_and_overlap(client):
    h, ws, cid = _setup(client)
    q = f"?workspace_id={ws}"
    body = {"customer_id": cid, "starts_at": "2030-01-01T10:00:00Z", "ends_at": "2030-01-01T11:00:00Z"}
    r = client.post("/api/v1/appointments" + q, json=body, headers=h)
    assert r.status_code == 201
    # overlapping
    body2 = {"customer_id": cid, "starts_at": "2030-01-01T10:30:00Z", "ends_at": "2030-01-01T11:30:00Z"}
    r = client.post("/api/v1/appointments" + q, json=body2, headers=h)
    assert r.status_code == 409


def test_availability_check(client):
    h, ws, cid = _setup(client)
    q = f"?workspace_id={ws}"
    client.post(
        "/api/v1/appointments" + q,
        json={"customer_id": cid, "starts_at": "2030-01-01T10:00:00Z", "ends_at": "2030-01-01T11:00:00Z"},
        headers=h,
    )
    r = client.post(
        "/api/v1/appointments/check-availability" + q,
        json={"starts_at": "2030-01-01T10:30:00Z", "ends_at": "2030-01-01T11:30:00Z"},
        headers=h,
    )
    assert r.json()["available"] is False
    r = client.post(
        "/api/v1/appointments/check-availability" + q,
        json={"starts_at": "2030-01-01T12:00:00Z", "ends_at": "2030-01-01T13:00:00Z"},
        headers=h,
    )
    assert r.json()["available"] is True


def test_appointment_invalid_range(client):
    h, ws, cid = _setup(client)
    r = client.post(
        f"/api/v1/appointments?workspace_id={ws}",
        json={"customer_id": cid, "starts_at": "2030-01-01T11:00:00Z", "ends_at": "2030-01-01T10:00:00Z"},
        headers=h,
    )
    assert r.status_code == 422


def test_reschedule_to_free_slot(client):
    h, ws, cid = _setup(client)
    q = f"?workspace_id={ws}"
    aid = client.post(
        "/api/v1/appointments" + q,
        json={"customer_id": cid, "starts_at": "2030-01-01T10:00:00Z", "ends_at": "2030-01-01T11:00:00Z"},
        headers=h,
    ).json()["id"]
    r = client.patch(
        f"/api/v1/appointments/{aid}{q}",
        json={"starts_at": "2030-01-01T14:00:00Z", "ends_at": "2030-01-01T15:00:00Z", "status": "rescheduled"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "rescheduled"