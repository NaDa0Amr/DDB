import logging
import random
import time
from contextlib import asynccontextmanager
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field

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
                with open("schema.sql") as sql:
                    for stmt in sql.read().split(";"):
                        if stmt.strip():
                            db.execute(stmt)
                db.execute("""INSERT INTO events VALUES
                    ('00000000-0000-4000-8000-000000000001','Alexandria Live','2030-06-01 18:00:00+02')
                    ON CONFLICT DO NOTHING""")
                db.execute("""INSERT INTO seats(event_id,label)
                    SELECT '00000000-0000-4000-8000-000000000001'::UUID, 'A' || i::STRING
                    FROM generate_series(1,100) AS s(i) ON CONFLICT DO NOTHING""")
            break
        except psycopg.OperationalError:
            if i == 59:
                raise
            time.sleep(2)
    yield


app = FastAPI(title="Ticket Booking", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse("index.html")


class User(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")
    email: EmailStr


class Cancel(BaseModel):
    request_id: UUID
    user_id: UUID


class Booking(Cancel):
    seat_id: UUID


@app.post("/users")
def register(user: User, response: Response):
    def insert(db):
        row = db.execute("""INSERT INTO users(name,email) VALUES (%s,%s)
            ON CONFLICT(email) DO UPDATE SET email=excluded.email RETURNING *""",
            (user.name, user.email.lower())).fetchone()
        if row["name"] != user.name:
            raise HTTPException(409, "Email already registered")
        return row
    return run(insert, response)


@app.get("/events")
def events(response: Response):
    return run(lambda db: db.execute("SELECT * FROM events ORDER BY starts_at").fetchall(), response)


@app.get("/events/{event_id}/seats")
def seats(event_id: UUID, response: Response):
    return run(lambda db: db.execute("""SELECT s.* FROM seats s WHERE event_id=%s
        AND NOT EXISTS (SELECT 1 FROM bookings WHERE seat_id=s.id AND cancelled_at IS NULL)
        ORDER BY label""", (event_id,)).fetchall(), response)


@app.post("/bookings")
def book(b: Booking, response: Response):
    def reserve(db):
        old = db.execute("SELECT * FROM bookings WHERE request_id=%s", (b.request_id,)).fetchone()
        if old:
            if (old["user_id"], old["seat_id"]) != (b.user_id, b.seat_id):
                raise HTTPException(409, "Request ID reused")
            return old
        row = db.execute("""INSERT INTO bookings(user_id,seat_id,request_id)
            VALUES (%s,%s,%s) ON CONFLICT DO NOTHING RETURNING *""",
            (b.user_id, b.seat_id, b.request_id)).fetchone()
        if not row:
            old = db.execute("SELECT * FROM bookings WHERE request_id=%s", (b.request_id,)).fetchone()
            if old and (old["user_id"], old["seat_id"]) == (b.user_id, b.seat_id):
                return old
            raise HTTPException(409, "Seat or request ID taken")
        return row
    return run(reserve, response)


@app.post("/bookings/{booking_id}/cancel")
def cancel(booking_id: UUID, b: Cancel, response: Response):
    def release(db):
        row = db.execute("""UPDATE bookings SET cancelled_at=coalesce(cancelled_at,now()),
            cancel_request_id=%s WHERE id=%s AND user_id=%s
            AND (cancelled_at IS NULL OR cancel_request_id=%s) RETURNING *""",
            (b.request_id, booking_id, b.user_id, b.request_id)).fetchone()
        if not row:
            raise HTTPException(409, "Booking unavailable")
        return row
    return run(release, response)
