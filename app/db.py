import os
from pathlib import Path
import psycopg2
from psycopg2.extras import RealDictCursor


def run(sql, params=None, fetch=True):
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, params)
                if fetch:
                    return cur.fetchall()
                return cur.rowcount
    finally:
        conn.close()


def init_db():
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    run(sql, fetch=False)