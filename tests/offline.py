"""Exercise portable schema constraints in SQLite, with explicit UUIDs and dates."""
from pathlib import Path
import sqlite3

db = sqlite3.connect(":memory:")
sql = Path("db/schema.sql").read_text().replace(" DEFAULT gen_random_uuid()", "").replace(" DEFAULT now()", "")
db.executescript("PRAGMA foreign_keys=ON;"+sql+sql)
db.executescript("""
INSERT INTO users VALUES ('u','Guest','guest@example.com');
INSERT INTO events VALUES ('e','Live','2030');
INSERT INTO seats VALUES ('a','e','A'),('b','e','B');
INSERT INTO bookings VALUES ('one','u','a','r','2026',NULL,NULL);
""")
def reject(stmt):
    try:
        db.execute(stmt)
    except sqlite3.IntegrityError:
        return
    raise AssertionError(stmt)

reject("INSERT INTO seats VALUES ('c','e','A')")
reject("INSERT INTO bookings VALUES ('two','u','a','s','2026',NULL,NULL)")
reject("INSERT INTO bookings VALUES ('two','u','b','r','2026',NULL,NULL)")
reject("INSERT INTO bookings VALUES ('two','missing','b','s','2026',NULL,NULL)")
reject("UPDATE bookings SET cancelled_at='2027'")
db.execute("UPDATE bookings SET cancelled_at='2027',cancel_request_id='x'")
db.execute("INSERT INTO bookings VALUES ('two','u','a','s','2027',NULL,NULL)")
reject("UPDATE bookings SET cancelled_at='2028',cancel_request_id='x' WHERE id='two'")
assert db.execute("SELECT count(*) FROM bookings WHERE cancelled_at IS NULL").fetchone()==(1,)
print("PASS: 6 rejected writes and successful rebooking")
