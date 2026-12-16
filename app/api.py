from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field

from .db import lifespan, run


app = FastAPI(title="Ticket Booking", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(Path(__file__).with_name("index.html"))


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
