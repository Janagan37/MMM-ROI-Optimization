"""Runs against the local database; needs `python -m app.pipeline all` first."""
from fastapi.testclient import TestClient

from app import cache
from app.main import app

client = TestClient(app)


def test_repeat_reads_are_served_from_cache_until_the_model_changes(monkeypatch):
    cache.clear()
    first = client.get("/api/overview?region=S")
    again = client.get("/api/overview?region=S")
    assert (first.headers["x-cache"], again.headers["x-cache"]) == ("miss", "hit")
    assert again.json() == first.json()
    assert client.get("/api/overview?region=N").headers["x-cache"] == "miss"

    monkeypatch.setattr(cache, "run_stamp", lambda: ("retrained",))
    assert client.get("/api/overview?region=S").headers["x-cache"] == "miss"


def test_errors_are_not_cached():
    cache.clear()
    for _ in range(2):
        r = client.get("/api/overview?margin=9")
        assert r.status_code == 422 and r.headers.get("x-cache") != "hit"
