"""Task tests: assignment, status transitions, filters."""
from __future__ import annotations

from tests.conftest import create_workspace, register_and_login


def _h(client):
    h = register_and_login(client, "task@example.com")
    ws = create_workspace(client, h)
    return h, ws


def test_task_create_and_transition(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    r = client.post("/api/v1/tasks" + q, json={"title": "Do it", "priority": "high"}, headers=h)
    assert r.status_code == 201
    tid = r.json()["id"]
    assert r.json()["status"] == "open"
    # open -> in_progress
    r = client.patch(f"/api/v1/tasks/{tid}{q}", json={"status": "in_progress"}, headers=h)
    assert r.json()["status"] == "in_progress"
    # in_progress -> completed
    r = client.patch(f"/api/v1/tasks/{tid}{q}", json={"status": "completed"}, headers=h)
    assert r.json()["status"] == "completed"


def test_invalid_transition_rejected(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    tid = client.post("/api/v1/tasks" + q, json={"title": "T"}, headers=h).json()["id"]
    # open -> completed is not allowed
    r = client.patch(f"/api/v1/tasks/{tid}{q}", json={"status": "completed"}, headers=h)
    assert r.status_code == 409


def test_task_filter_by_status(client):
    h, ws = _h(client)
    q = f"?workspace_id={ws}"
    client.post("/api/v1/tasks" + q, json={"title": "A"}, headers=h)
    client.post("/api/v1/tasks" + q, json={"title": "B"}, headers=h)
    tid = client.post("/api/v1/tasks" + q, json={"title": "C"}, headers=h).json()["id"]
    client.patch(f"/api/v1/tasks/{tid}{q}", json={"status": "in_progress"}, headers=h)
    r = client.get("/api/v1/tasks" + q + "&status=in_progress", headers=h)
    assert r.json()["total"] == 1


def test_assignee_must_be_member(client):
    h, ws = _h(client)
    # create a second user who is NOT a member
    other = register_and_login(client, "outsider@example.com")
    me = client.get("/api/v1/me", headers=other).json()
    r = client.post(
        f"/api/v1/tasks?workspace_id={ws}",
        json={"title": "T", "assignee_user_id": me["id"]},
        headers=h,
    )
    assert r.status_code == 400