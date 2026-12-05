import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI

app = FastAPI(title="Ledgerly")

POSTGRES_URL = os.environ["POSTGRES_URL"]


def get_pg_conn():
    return psycopg2.connect(POSTGRES_URL)


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/health/postgres")
def health_postgres():
    with get_pg_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT version() AS version;")
        return cur.fetchone()
