from psycopg.conninfo import conninfo_to_dict

from app.config import database_url

ENV_FILE = 'DB_HOST=localhost\nDB_PORT=5432\nDB_NAME="My db"\nDB_USER=admin\nDB_PASSWORD=p w#\'x\n'


def test_db_settings_in_env_file_are_used_and_quoted(tmp_path):
    f = tmp_path / ".env"
    f.write_text(ENV_FILE)
    got = conninfo_to_dict(database_url({}, f))
    assert got == {"host": "localhost", "port": "5432", "dbname": "My db", "user": "admin",
                   "password": "p w#'x"}


def test_environment_wins_and_default_is_the_private_cluster(tmp_path):
    missing = tmp_path / "none"
    assert database_url({"DATABASE_URL": "dbname=other"}, missing) == "dbname=other"
    assert "port=5433" in database_url({}, missing)
