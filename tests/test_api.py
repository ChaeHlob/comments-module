import base64
import pytest
from app import create_app, routes

AUTH = {"Authorization": "Basic " + base64.b64encode(b"admin:pass").decode()}


def fake_run(sql, params=(), one=False, fetch=True):
    if sql.startswith("INSERT"):
        return {"id": 1, "created_at": "2026-12-13"}
    if sql.startswith("DELETE"):
        return {"id": params[0]} if params[0] == 1 else None
    if "COUNT" in sql:
        return {"n": 3}
    return []


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "pass")
    monkeypatch.setattr(routes, "run", fake_run)
    return create_app(init=False).test_client()


def test_add_ok(client):
    r = client.post("/api/comments", json={"object_id": "p1", "author": "Ілля", "text": "Привіт"})
    assert r.status_code == 201


def test_add_invalid(client):
    r = client.post("/api/comments", json={"object_id": "p1", "author": "", "text": ""})
    assert r.status_code == 400


def test_delete_needs_auth(client):
    assert client.delete("/api/comments/1").status_code == 401


def test_delete_ok(client):
    assert client.delete("/api/comments/1", headers=AUTH).status_code == 204


def test_delete_not_found(client):
    assert client.delete("/api/comments/999", headers=AUTH).status_code == 404


def test_count(client):
    assert client.get("/api/comments/count?object_id=p1").get_json()["count"] == 3


def test_health(client):
    assert client.get("/health").get_json()["status"] == "ok"с