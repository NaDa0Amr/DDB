# Distributed Ticket Booking

Alexandria University · Distributed Database Systems · Fall 2026

Book and cancel seats through a FastAPI application backed by three CockroachDB nodes and HAProxy.

## Docker Compose

- Start the project from the repository root with `docker compose up -d --build`.
- Open the [booking UI](http://localhost:8000), register a user, select a seat and confirm the booking.
- Follow requests with `docker compose logs -f api`.
- Stop the project with `docker compose down`. Named volumes retain the data.

## Default Ports / URLs

| Service | Address |
| --- | --- |
| Booking UI | [localhost:8000](http://localhost:8000) |
| API documentation | [localhost:8000/docs](http://localhost:8000/docs) |
| CockroachDB Console | [8080](http://localhost:8080) · [8081](http://localhost:8081) · [8082](http://localhost:8082) |
| HAProxy statistics | [localhost:8404/stats](http://localhost:8404/stats) |
| SQL through HAProxy | `postgresql://root@localhost:26257/tickets?sslmode=disable` |

The cluster uses insecure root access for an isolated lab environment.

## Project files

[Application](app/) · [Schema](db/schema.sql) · [Seed data](db/seed.sql) · [HAProxy](haproxy/haproxy.cfg) · [Tests](tests/)

[Testing guide](docs/README.md) · [Project report](docs/Distributed_Booking_Compose.pdf) · [ER diagram](docs/ERD.pdf)
