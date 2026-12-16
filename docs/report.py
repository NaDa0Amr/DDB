import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit

def page(title):
    c.setFillColorRGB(.13,.26,.55)
    c.setFont("Helvetica-Bold",10)
    c.drawString(48,790,"ALEXANDRIA UNIVERSITY     /     DISTRIBUTED DATABASES     /     FALL 2026")
    c.setFont("Helvetica-Bold",25)
    c.drawString(48,740,title)
    c.setFillColorRGB(.09,.14,.23)

def block(y,title,body):
    c.setFont("Helvetica-Bold",15)
    c.drawString(48,y,title)
    c.setFont("Helvetica",12)
    for line in simpleSplit(body,"Helvetica",12,495):
        y -= 19
        c.drawString(48,y,line)

def diagram():
    page("Ticket booking   /   ERD")
    for x,y,name,fields in [
        (48,500,"events",["PK  id","title","starts_at"]),
        (328,500,"seats",["PK  id","FK  event_id","label","UQ  (event_id, label)"]),
        (48,200,"users",["PK  id","name","UQ  email"]),
        (328,200,"bookings",["PK  id","FK  user_id","FK  seat_id","UQ  request_id","booked_at","cancelled_at","UQ  cancel_request_id"])]:
        c.roundRect(x,y,216,190,8)
        c.setFont("Helvetica-Bold",16)
        c.drawString(x+14,y+162,name)
        c.setFont("Courier",12)
        for i,f in enumerate(fields):
            c.drawString(x+14,y+133-i*18,f)
    c.setFont("Helvetica",11)
    for y in [595,295]:
        c.line(264,y,328,y)
        c.drawString(269,y+6,"1")
        c.drawString(302,y+6,"0..*")
    c.line(436,500,436,390)
    c.drawString(445,480,"1")
    c.drawString(445,400,"0..*")
    block(149,"Seat history","All keys use UUIDs. A seat belongs to one event. The active_seat unique index covers only rows with cancelled_at IS NULL. Cancellation preserves the original request ID and frees the seat for a new booking.")
    c.showPage()

c = Canvas("docs/ERD.pdf")
diagram()
c.save()
c = Canvas("docs/report.pdf")
page("Distributed ticket booking")
block(676,"01    Request path","A REST client sends a booking to FastAPI. Psycopg connects to HAProxy on port 26257. Round robin selects one of three CockroachDB v23.1.30 SQL gateways. Each gateway can process the same transaction. TCP checks remove unreachable gateways from rotation.")
block(533,"02    Concurrent writes","Two users may see the same seat as available. The unique partial index decides which insert can commit. A losing request receives HTTP 409. A matching request ID returns the existing booking, even if the original acknowledgement was lost.")
block(395,"03    Recovery","The API retries the complete transaction on SQLSTATE 40001 with bounded randomized backoff. A fresh connection allows another gateway to handle a retry. After ten unsuccessful transient attempts the client receives HTTP 503 and can reuse its key.")
block(255,"04    Deployment","Docker Compose starts the nodes, initialization job, proxy and API. The API creates the tickets database and applies the schema before serving requests. Persistent volumes retain records across restarts. The three containers share one host, so this experiment tests process failure only.")
c.showPage()
diagram()
page("Validation and evidence")
block(680,"Local checks","Compose resolved six services. SQLite ran the schema with UUID and time defaults removed. Six invalid writes were rejected and a cancelled seat was booked again. This check does not exercise CockroachDB replication or isolation.")
block(535,"Concurrent insertion","The live workload registers 32 users with 16 workers. Exactly one reservation should succeed and 31 should return 409. It then replays booking and cancellation, rebooks the seat and checks for three distinct SQL gateways.")
block(395,"Failure under traffic","The failover run stops roach2 during event reads. After a seven-second detection window it inserts twelve users and checks for two responding gateways. The script restarts the node and records HTTP outcomes, gateway IDs and latency.")
p = Path("tests/live.json")
result = "Pending. No live workload results available." 
if p.exists():
    s = json.loads(p.read_text())["summary"]
    result = f"Passed: {s['passed']}. Failover included: {s['failover']}. HTTP counts: {s['status']}. Gateway counts: {s['nodes']}. Overall p95: {s['p95_ms']} ms."
block(245,"Live run",result)
log = Path("tests/api.log")
block(130,"Serialization retries",f"40001 occurrences in API log: {log.read_bytes().replace(bytes([0]),b'').count(b'40001')}" if log.exists() else "Pending API logs. HTTP 409 alone cannot establish a serialization retry.")
c.showPage()
for name,title in [("cluster","CockroachDB console"),("proxy","HAProxy statistics")]:
    path = Path("tests/"+name+".png")
    if path.exists():
        page(title)
        c.drawImage(str(path),45,100,500,600,preserveAspectRatio=True)
        c.showPage()
c.save()
