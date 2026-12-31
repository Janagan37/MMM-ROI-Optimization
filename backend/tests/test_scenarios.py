"""No filter, however odd, may crash a page: each request answers 200 or says what is wrong."""
import itertools
import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)
meta = client.get("/api/meta").json()

PATHS = sorted(p for p, ops in app.openapi()["paths"].items() if "get" in ops and "{" not in p)
assert len(PATHS) > 15, PATHS
FULL = os.environ.get("ALL_SCENARIOS") == "1"   # every value; takes about ten minutes
pick = lambda items, n: items if FULL else items[:n]
ONE = [{}] \
    + [{"region": r["id"]} for r in pick(meta["regions"], 1)] \
    + [{"channel": c["id"]} for c in pick(meta["channels"], 1)] \
    + [{"product": p["id"]} for p in pick(meta["products"], 1)] \
    + [{"start": "2030-01-01", "end": "2030-02-01"}, {"start": "2026-12-14", "end": "2026-12-14"},
       {"start": "2026-02-01", "end": "2026-01-01"}, {"start": "not-a-date"}, {"region": "nowhere"},
       {"product": "'; DROP TABLE x; --"}]
PAIRS = [{"region": r["id"], "channel": c["id"], "product": p["id"]} for r, c, p in itertools.product(
    pick(meta["regions"][:2], 1), pick(meta["channels"][:3], 1), pick(meta["products"], 2))]


@pytest.mark.parametrize("path", PATHS)
def test_no_filter_crashes(path):
    bad = []
    for params in ONE + PAIRS:
        r = client.get(path, params=params)
        if r.status_code >= 500 or (r.status_code >= 400 and "detail" not in r.json()):
            bad.append((params, r.status_code, r.text[:200]))
    assert not bad, bad[:3]


@pytest.mark.parametrize("path", ["/api/optimize", "/api/compare-plan", "/api/decisions", "/api/reviews",
                                  "/api/experiments", "/api/experiments/result", "/api/campaign",
                                  "/api/campaign/summary"])
@pytest.mark.parametrize("body", [b"", b"{", b"[]", b'{"budget_pct": "x"}', b'{"budget_lakh": NaN}'])
def test_broken_requests_are_refused_not_crashed(path, body):
    r = client.post(path, content=body, headers={"content-type": "application/json"})
    assert r.status_code < 500, (r.status_code, r.text[:200])
    if path != "/api/optimize":   # every setting there is optional and unknown ones are ignored
        assert r.status_code >= 400
