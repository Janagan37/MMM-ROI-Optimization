import pandas as pd
import psycopg

from .config import DATABASE_URL


def connect():
    return psycopg.connect(DATABASE_URL)


def query(sql: str, params: list | dict | None = None) -> pd.DataFrame:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def copy_frame(cur, table: str, df: pd.DataFrame) -> None:
    """Bulk insert. `table` and column names come from our code, never from users."""
    clean = df.astype(object).where(df.notna(), None)
    with cur.copy(f"COPY {table} ({', '.join(df.columns)}) FROM STDIN") as copy:
        for row in clean.itertuples(index=False, name=None):
            copy.write_row(row)
