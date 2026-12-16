CREATE TABLE IF NOT EXISTS users (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 name STRING NOT NULL CHECK (trim(name) <> ''),
 email STRING NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS events (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 title STRING NOT NULL, starts_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS seats (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 event_id UUID NOT NULL REFERENCES events(id),
 label STRING NOT NULL, UNIQUE(event_id,label)
);
CREATE TABLE IF NOT EXISTS bookings (
 id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
 user_id UUID NOT NULL REFERENCES users(id),
 seat_id UUID NOT NULL REFERENCES seats(id),
 request_id UUID NOT NULL UNIQUE,
 booked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 cancelled_at TIMESTAMPTZ,
 cancel_request_id UUID UNIQUE,
 CHECK ((cancelled_at IS NULL) = (cancel_request_id IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS active_seat ON bookings(seat_id) WHERE cancelled_at IS NULL;
