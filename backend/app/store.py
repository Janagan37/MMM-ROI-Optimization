"""What people do in the app: decisions, reviews, experiments, and the audit trail.

Kept in its own schema so that reloading the data (which drops `mi`) does not erase it."""
import os
import re

from psycopg.types.json import Jsonb

from .db import connect

SCHEMA = os.environ.get("APP_SCHEMA", "app")
if not re.fullmatch(r"[a-z_]+", SCHEMA):
    raise ValueError("APP_SCHEMA must be lower-case letters and underscores")

TABLES = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE TABLE IF NOT EXISTS {SCHEMA}.event (
  id serial PRIMARY KEY, at timestamptz NOT NULL DEFAULT now(),
  kind text NOT NULL, subject text NOT NULL, action text NOT NULL,
  actor text NOT NULL, verified boolean NOT NULL, comment text NOT NULL DEFAULT '',
  run_id int, detail jsonb NOT NULL DEFAULT '{{}}');
"""


def add(kind: str, subject: str, action: str, actor: str, verified: bool, comment: str = "",
        run_id: int | None = None, detail: dict | None = None) -> int:
    """Append one event. Nothing is ever updated or deleted: the table is the history."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(TABLES)
        cur.execute(f"INSERT INTO {SCHEMA}.event (kind, subject, action, actor, verified, comment, run_id, detail) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (kind, subject, action, actor, verified, comment, run_id, Jsonb(detail or {})))
        return cur.fetchone()[0]


def events(kind: str | None = None, limit: int = 500) -> list[dict]:
    """Newest first."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(TABLES)
        cur.execute(f"SELECT id, at, kind, subject, action, actor, verified, comment, run_id, detail "
                    f"FROM {SCHEMA}.event WHERE %(kind)s::text IS NULL OR kind = %(kind)s "
                    "ORDER BY id DESC LIMIT %(limit)s", {"kind": kind, "limit": limit})
        names = [d.name for d in cur.description]
        return [{**dict(zip(names, row)), "at": row[1].isoformat()} for row in cur.fetchall()]
