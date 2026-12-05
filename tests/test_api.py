import os, tempfile
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_custom_name_redirect_and_stats():
    r = client.post("/api/links", json={"url": "example.com/very/long/path", "alias": "My-CV"})
    assert r.status_code == 201 and r.json()["code"] == "my-cv"
    go = client.get("/my-cv", follow_redirects=False)
    assert go.status_code == 307 and go.headers["location"] == "https://example.com/very/long/path"
    assert client.get("/api/links/my-cv/stats").json()["total"] == 1


def test_taken_and_reserved_names():
    client.post("/api/links", json={"url": "https://a.com", "alias": "taken"})
    assert client.post("/api/links", json={"url": "https://b.com", "alias": "taken"}).status_code == 409
    assert client.post("/api/links", json={"url": "https://b.com", "alias": "api"}).status_code == 409


def test_random_code_when_no_name():
    r = client.post("/api/links", json={"url": "https://a.com"})
    assert len(r.json()["code"]) == 6
