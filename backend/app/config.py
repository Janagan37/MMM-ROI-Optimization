import os
from pathlib import Path

from psycopg.conninfo import make_conninfo

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
DB_KEYS = {"DB_HOST": "host", "DB_PORT": "port", "DB_NAME": "dbname",
           "DB_USER": "user", "DB_PASSWORD": "password"}


def read_env_file(path: Path) -> dict:
    """KEY=value lines; one pair of surrounding quotes is removed."""
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            value = value.strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            out[key.strip()] = value
    return out


def database_url(environ, env_file: Path) -> str:
    """DATABASE_URL, else DB_* settings (environment over backend/.env), else the
    project's private cluster."""
    values = {**read_env_file(env_file), **environ}
    if values.get("DATABASE_URL"):
        return values["DATABASE_URL"]
    parts = {name: values[key] for key, name in DB_KEYS.items() if values.get(key)}
    if "dbname" in parts:
        return make_conninfo(**parts)
    return f"host={ROOT / '.pgrun'} port=5433 user=mmm dbname=mmm"


DATABASE_URL = database_url(os.environ, BACKEND / ".env")
DATA_DIR = ROOT / "data"

# Unit economics ASSUMPTION used for ROMI. Contribution margin is premium minus expected
# claims and servicing cost, before commission. Replace with finance figures.
DEFAULT_MARGIN = 0.38
