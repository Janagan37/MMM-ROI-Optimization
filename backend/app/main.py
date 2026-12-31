"""API entry point:  uvicorn app.main:app --port 8000"""
import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import cache
from .analytics.data import NotReady
from .api.govern import router as govern
from .api.routes import router

app = FastAPI(title="Marketing ROI and Budget Planner API", version="1.0.0")
app.include_router(router)
app.include_router(govern)
app.middleware("http")(cache.middleware)


@app.exception_handler(NotReady)
def not_ready(_: Request, exc: NotReady):
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.exception_handler(psycopg.OperationalError)
def db_down(_: Request, exc: psycopg.OperationalError):
    return JSONResponse({"detail": "Database unavailable. Start it with scripts/db.sh start"}, status_code=503)


@app.exception_handler(ValueError)
def bad_request(_: Request, exc: ValueError):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.get("/health")
def health():
    return {"status": "ok"}
