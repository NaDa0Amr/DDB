import logging
import random
import time
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from fastapi import HTTPException
DSN = "postgresql://root@haproxy:26257/{}?sslmode=disable&connect_timeout=3"
log = logging.getLogger("uvicorn.error")


def run(work, response=None):
    for attempt in range(10):
        try:
            with psycopg.connect(DSN.format("tickets"), row_factory=dict_row) as db:
                node = db.execute("SELECT crdb_internal.node_id() AS n").fetchone()["n"]
                result = work(db)
            if response is not None:
                response.headers["X-Node"] = str(node)
                response.headers["X-Retries"] = str(attempt)
            return result
        except psycopg.errors.ForeignKeyViolation:
            raise HTTPException(404, "Unknown user or seat")
        except psycopg.errors.UniqueViolation:
            if attempt >= 2:
                raise HTTPException(409, "Conflicting key")
        except psycopg.Error as exc:
            if exc.sqlstate not in ("40001", "40003", "57P01", "57P03") and not isinstance(exc, psycopg.OperationalError) and not (exc.sqlstate or "").startswith("08"):
                raise
            log.warning("retry %d: %s", attempt + 1, exc.sqlstate or type(exc).__name__)
        time.sleep(random.uniform(.05, min(2, .1 * 2**attempt)))
    raise HTTPException(503, "Retry with the same request ID")


@asynccontextmanager
async def lifespan(app):
    for i in range(60):
        try:
            with psycopg.connect(DSN.format("defaultdb"), autocommit=True) as db:
                db.execute("CREATE DATABASE IF NOT EXISTS tickets")
            with psycopg.connect(DSN.format("tickets"), autocommit=True) as db:
                sql_dir = Path(__file__).resolve().parents[1] / "db"
                for name in ("schema.sql", "seed.sql"):
                    sql = (sql_dir / name).read_text(encoding="utf-8")
                    for statement in sql.split(";"):
                        if statement.strip():
                            db.execute(statement)
            break
        except psycopg.OperationalError:
            if i == 59:
                raise
            time.sleep(2)
    yield
