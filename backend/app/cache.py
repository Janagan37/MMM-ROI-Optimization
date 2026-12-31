"""Read results only change when the model is retrained, so keep them per model run."""
from collections import OrderedDict

from fastapi import Request, Response
from starlette.concurrency import run_in_threadpool

from .db import query

LIMIT = 200
# These change when a person acts or time passes, not only when the model is retrained.
LIVE = ("/api/campaign", "/api/churn", "/api/retention-plan", "/api/decisions", "/api/audit", "/api/whoami",
        "/api/experiments", "/api/reviews", "/api/competitors", "/api/data-quality")
_store: OrderedDict = OrderedDict()


def clear() -> None:
    _store.clear()


def run_stamp() -> tuple:
    """Identifies the current model run. The timestamp matters: a reload restarts run ids at 1."""
    rows = query("SELECT run_id, created_at FROM mi.model_run ORDER BY run_id DESC LIMIT 1")
    return tuple(rows.iloc[0]) if len(rows) else ()


async def middleware(request: Request, call_next):
    path = request.url.path
    if request.method != "GET" or not path.startswith("/api/") or path in LIVE:
        return await call_next(request)
    try:
        stamp = await run_in_threadpool(run_stamp)
    except Exception:  # no database or no tables yet: let the route report it
        return await call_next(request)
    key = (stamp, request.url.path, request.url.query)
    if key in _store:
        _store.move_to_end(key)
        return Response(_store[key], media_type="application/json", headers={"x-cache": "hit"})
    response = await call_next(request)
    if response.status_code != 200:
        return response
    body = b"".join([chunk async for chunk in response.body_iterator])
    _store[key] = body
    if len(_store) > LIMIT:
        _store.popitem(last=False)
    return Response(body, media_type="application/json", headers={"x-cache": "miss"})
