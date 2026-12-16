# Distributed ticket booking
Alexandria University | Distributed Database Systems | Fall 2026

FastAPI opens a fresh Psycopg 3 connection through HAProxy per transaction attempt.
The three v23.1.30 gateways share the tickets database. The API applies db/schema.sql
and seeds one event with 100 seats at startup. Existing volumes are retained.
Use an isolated lab network. The inherited cluster uses insecure root access.
User IDs identify owners for the demo and do not authenticate clients.

## Run from the repository root
```powershell
docker compose up -d --build
docker compose logs -f api
```
After startup, press Ctrl+C to exit the log viewer. Open http://localhost:8000/docs.
Register a user with name and email, GET /events, then GET /events/{event_id}/seats.
POST /bookings with user_id, seat_id and a fresh UUID request_id.
POST /bookings/{booking_id}/cancel with user_id and a separate UUID request_id.
Reuse the same payload after an uncertain response. Keys are scoped by operation.
A replay returns the current booking record. A conflicting booking returns 409.
Registration uses lowercase email as its key.

## Evidence
Run with Python 3.10+ and no other writers. The tests retain synthetic users and booking history.
The second live command repeats contention, stops roach2 during traffic and restarts it in finally.
Each run replaces tests/live.json. Save a copy before rerunning if needed.
```powershell
python tests/offline.py
python tests/live.py
python tests/live.py --failover
docker compose logs api > tests/api.log
docker compose exec roach1 cockroach node status --insecure
docker compose exec roach1 cockroach sql --insecure -d tickets -e "SHOW TABLES"
```
Inspect tests/down.csv and the retry warnings in tests/api.log. A seat conflict alone
does not demonstrate a 40001. Check that all three nodes recover in the DB Console.
Save screenshots from http://localhost:8080 and http://localhost:8404/stats as
tests/cluster.png and tests/proxy.png. Run python -m pip install reportlab and
python docs/report.py to refresh docs/report.pdf with available results and screenshots.
The ERD is on page 2 and in docs/ERD.pdf. Do not submit a pending report as live evidence.

[Transaction retries](https://www.cockroachlabs.com/docs/stable/transaction-retry-error-reference)
| [Partial indexes](https://www.cockroachlabs.com/docs/stable/partial-indexes)
| [Psycopg](https://www.psycopg.org/psycopg3/docs/basic/transactions.html)
| [HAProxy](https://docs.haproxy.org/3.4/intro.html)
