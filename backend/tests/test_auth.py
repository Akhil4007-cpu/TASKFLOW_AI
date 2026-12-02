"""Auth + workspace tests."""
from __future__ import annotations

from tests.conftest import create_workspace, register_and_login


def test_register_and_login(client):
    headers = register_and_login(client, "owner@example.com")
    r = client.get("/api/v1/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == "owner@example.com"


def test_duplicate_email_rejected(client):
    register_and_login(client, "dup@example.com")
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "password123", "name": "X"},
    )
    assert r.status_code == 409


def test_invalid_login(client):
    register_and_login(client, "a@example.com")
    r = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong"})
    assert r.status_code == 401


def test_login_does_not_leak_existence(client):
    r = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "x"})
    assert r.status_code == 401
    assert "Invalid email or password" in r.json()["detail"]


def test_missing_token_rejected(client):
    r = client.get("/api/v1/customers?workspace_id=abc")
    assert r.status_code == 401


def test_create_workspace_and_me(client):
    headers = register_and_login(client, "o2@example.com")
    ws = create_workspace(client, headers, name="Beta")
    r = client.get("/api/v1/me", headers=headers)
    memberships = r.json()["memberships"]
    assert any(m["workspace_id"] == ws and m["role"] == "owner" for m in memberships)