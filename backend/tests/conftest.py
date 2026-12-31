"""Tests write approvals and experiments to their own schema, never the one the app uses."""
import os

os.environ["APP_SCHEMA"] = "app_test"
os.environ.pop("APP_USERS", None)

import pytest  # noqa: E402

from app.db import connect  # noqa: E402


@pytest.fixture(autouse=True, scope="session")
def clean_app_schema():
    def drop():
        with connect() as conn:
            conn.execute("DROP SCHEMA IF EXISTS app_test CASCADE")
    drop()
    yield
    drop()
