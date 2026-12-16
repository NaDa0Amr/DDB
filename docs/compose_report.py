from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as m
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as H
from reportlab.lib.utils import simpleSplit
from pathlib import Path
from PIL import Image
for k,s in [('r',''),('b','b')]:m.registerFont(TTFont(k,'C:/Windows/Fonts/segoeui'+s+'.ttf'))
files=sorted(f for f in Path('docs/screenshots').glob('*.png') if f.name!='roach2_down.png')
c=Canvas('docs/Distributed_Booking_Compose.pdf',pagesize=(640,860));c.setTitle('Distributed ticket booking | Alexandria University')
N='#14234B';B='#5044CC';T='#00786F';G='#475878';W='#FFFFFF';L='#F3F5FD';A='#74EAD3'
def box(x,y,w,h,col,r=12):
 c.setFillColor(H(col));c.roundRect(x,860-y-h,w,h,r,fill=1,stroke=0)
def txt(x,y,v,z=12,col=N,f='r'):
 c.setFillColor(H(col));c.setFont(f,z);c.drawString(x,860-y,v)
 if x+m.stringWidth(v,f,z)>628:print('overflow',v)
def para(y,v,x=36,w=568,z=13):
 for line in simpleSplit(v,'r',z,w):
  txt(x,y,line,z,G);y+=z*1.44
 return y
def page(i,tag,title,src):
 box(0,0,640,860,L,0);box(36,32,17,17,B,5);box(43,39,10,10,A,3)
 txt(64,45,'DISTRIBUTED DATABASES    /    '+tag,10,B,'b');txt(557,45,'%02d   /   11'%i,10,G,'b')
 txt(36,94,title,28,N,'b');box(36,814,568,1,'#CBD3EA',0);txt(36,836,src,10,G)
def pic(i,y,h,crop=(0,0,1,1),x=36,w=568):
 p=str(files[i]);a,b,d,e=crop;u,v=Image.open(p).size
 k=min(w/(u*(d-a)),h/(v*(e-b)));ww=u*k;hh=v*k
 X=x+(w-ww*(d-a))/2;Y=860-y-h+(h-hh*(e-b))/2
 box(x-3,y-3,w+6,h+6,W,7)
 c.saveState();q=c.beginPath();q.rect(X,Y,ww*(d-a),hh*(e-b));c.clipPath(q,stroke=0);c.drawImage(p,X-a*ww,Y-(1-e)*hh,ww,hh);c.restoreState()
def label(y,v):txt(36,y,v,16,B,'b')
def stats(y,values):
 for i,(n,l) in enumerate(values):
  x=36+i*192;box(x,y,184,78,[B,N,T][i]);txt(x+14,y+35,n,23,W,'b');txt(x+14,y+60,l,11,W)
end=c.showPage
box(0,0,640,860,N,0);box(0,0,640,9,A,0)
txt(38,58,'ALEXANDRIA UNIVERSITY     /     DISTRIBUTED DATABASE SYSTEMS',11,A,'b')
txt(36,146,'Distributed',57,W,'b');txt(36,211,'ticket booking',57,A,'b')
txt(39,256,'One seat, 32 competing requests and one confirmed booking.',18,W)
pic(6,298,345)
stats(681,[('3','CockroachDB nodes'),('100','Seats per demo event'),('107.78 ms','Overall p95 latency')])
txt(38,812,'PROJECT REPORT     /     DECEMBER 2026',11,A,'b');txt(516,812,'01   /   11',11,W,'b');end()
page(2,'ARCHITECTURE','How a booking reaches the cluster','Deployment   /   docker-compose.yml, HAProxy configuration and Docker Desktop')
para(127,'The browser sends a reservation to FastAPI. Each transaction attempt opens a new Psycopg connection through HAProxy, which selects a healthy SQL gateway.')
for j,(n,l) in enumerate([('Browser','Seat selection'),('FastAPI','HTTP :8000'),('HAProxy','TCP :26257'),('CockroachDB','3 SQL gateways')]):
 x=36+j*146;box(x,181,130,69,[N,B,T,N][j]);txt(x+11,208,n,14,W,'b');txt(x+11,231,l,11,W)
 if j<3:txt(x+131,220,'›',20,B,'b')
label(294,'Docker Compose deployment')
pic(7,314,300)
para(647,'The initialization container sets up the cluster and then exits. The API, HAProxy and three database nodes stay running. Persistent volumes keep records across container restarts.')
label(731,'What the test covers')
para(757,'All containers share one machine. Stopping a database process tests gateway failover. A host outage would affect every container at once.')
end()
page(3,'LOAD BALANCING','HAProxy configuration','Source   /   haproxy/haproxy.cfg')
box(36,119,355,663,'#11151F')
txt(53,145,'haproxy.cfg',13,A,'b')
for i,line in enumerate(Path('haproxy/haproxy.cfg').read_text().splitlines(),1):
 y=158+i*15.4
 txt(44,y,'%2d'%i,8,'#98A7C5')
 txt(63,y,line,9.35,'#B9C6E3' if line.startswith('#') else W if line.startswith(' ') else A,'Courier')
for y,title,v in [(149,'TCP connections','The proxy accepts up to 4,096 connections. It allows five seconds to connect to a server.'),(362,'SQL frontend','Clients connect on port 26257. HAProxy forwards each connection to the SQL backend.'),(506,'Round robin','New connections rotate across healthy nodes. Two failed checks remove a node. Two passes restore it. Checks run every two seconds.'),(701,'Monitoring','Port 8404 serves /stats. The dashboard refreshes every five seconds.')]:
 txt(408,y,title,15,B,'b');para(y+24,v,408,194,12)
end()
page(4,'DOCKER COMPOSE   /   1 OF 2','Three nodes, one cluster','Source   /   docker-compose.yml     ·     Lines 1–51')
files.append(Path('docs/screenshots/compose/nodes.png'))
pic(-1,130,655,(0,0,.265,1),36,312)
def note(y,title,body):
 txt(370,y,title,15,B,'b')
 para(y+25,body,370,232,12)
note(154,'Node discovery','Each service runs CockroachDB v23.1.30. The --join list gives each node the same three addresses to contact when forming or rejoining the cluster.')
note(312,'Internal addresses','Each container listens on port 26257 for SQL and 8080 for its console. The advertised hostname lets peers reach the correct container on roachnet.')
txt(370,474,'Ports on the host',15,B,'b')
for j,row in enumerate([['Service','SQL','Console'],['roach1','26258','8080'],['roach2','26259','8081'],['roach3','26260','8082']]):
 y=491+j*30
 box(370,y,234,29,N if not j else W,4)
 for xx,v in zip([379,462,524],row):txt(xx,y+19,v,11,W if not j else N,'b')
note(656,'Lab environment','The --insecure flag disables authentication and TLS. This setup is intended for an isolated classroom network.')
end()
page(5,'DOCKER COMPOSE   /   2 OF 2','Starting the cluster and the API','Source   /   docker-compose.yml     ·     Lines 51–100')
files.append(Path('docs/screenshots/compose/services.png'))
pic(-1,120,179,(0,.157,.505,.418))
pic(-1,427,359,(0,.43,.315,.97),36,291)
txt(36,325,'01    Initialize the cluster',15,B,'b')
para(350,'After the node containers start, roach-init waits five seconds and runs cockroach init against roach1:26257. The fallback message appears on any failure, so it cannot confirm that the cluster was already initialized.',36,568,12)
note(451,'02    Route SQL traffic','HAProxy reads haproxy.cfg through a read-only mount. Port 26257 accepts SQL connections and port 8404 serves the statistics dashboard.')
note(588,'03    Start FastAPI','Compose builds the API locally and publishes it on 127.0.0.1:8000. The dependencies set startup order but do not guarantee readiness.')
note(716,'04    Keep node data','Each node has its own persistent volume. All services communicate on the roachnet bridge.')
end()
page(6,'DATABASE SCHEMA','Ticket booking schema','Source   /   db/schema.sql     ·     PK = primary key     FK = foreign key     UQ = unique     * = nullable')
def table(x,y,name,rows):
 box(x,y,251,42+len(rows)*25,W)
 box(x,y,251,35,B if x>40 else N,7)
 txt(x+13,y+24,name,15,W,'b')
 for j,row in enumerate(rows):
  key,col,typ=row.split()
  k=y+54+j*25
  if j%2:box(x+3,k-17,245,24,'#EFF2FC',2)
  if key!='-':txt(x+9,k,key,10,T,'b')
  txt(x+36,k,col,11,N,'b');txt(x+164,k,typ,10,G)
pk='PK id UUID'
table(36,128,'events',[pk,'- title STRING','- starts_at TIMESTAMPTZ'])
table(353,128,'seats',[pk,'FK event_id UUID','- label STRING'])
table(36,318,'users',[pk,'- name STRING','UQ email STRING'])
table(353,318,'bookings',[pk,'FK user_id UUID','FK seat_id UUID','UQ request_id UUID','- booked_at TIMESTAMPTZ','- cancelled_at* TIMESTAMPTZ','UQ cancel_request_id* UUID'])
for y in [195,385]:
 box(287,y,66,2,T,0);txt(292,y-7,'1',12,T,'b');txt(327,y-7,'0..*',12,T,'b')
box(477,245,2,73,T,0);txt(486,260,'1',12,T,'b');txt(486,310,'0..*',12,T,'b')
para(467,'Each event has its own seat labels. A user or seat can have many bookings over time.',36,248,12)
box(36,549,568,72,N)
txt(49,573,'One active reservation per seat',14,A,'b')
txt(49,599,'UNIQUE (seat_id) WHERE cancelled_at IS NULL',12,W,'Courier')
para(646,'The pair (event_id, label) is unique. Cancelling a booking sets both cancellation fields and releases the seat while keeping the old record.')
pic(3,685,115,(.10,.23,1,.76))
end()
page(7,'API DESIGN','Safe retries and cancellations','Implementation   /   app/api.py and the supplied FastAPI source screenshots')
label(137,'01    Request validation and retries')
para(164,'FastAPI validates user and request IDs before starting a booking. The API retries transient failures such as SQLSTATE 40001 with a randomized delay, up to ten attempts.')
pic(8,209,237,(.174,.33,.70,.87))
label(489,'02    Booking and releasing a seat')
para(516,'A repeated booking request with the same payload returns the original booking. Cancellation checks ownership and records a separate request ID so the same cancellation can be replayed.')
pic(9,565,229,(.174,.33,.70,.87));end()
page(8,'CONCURRENCY TEST','32 users competed for one seat','Evidence   /   tests/live.py and tests/live.json   ·   Saved run with failover enabled')
stats(125,[('1','Confirmed booking'),('31','HTTP 409 conflicts'),('16','Concurrent workers')])
para(239,'The test submitted 32 distinct booking requests for the same seat. Only one succeeded. The seat disappeared from the availability list until its owner cancelled.')
label(307,'Each square represents one booking attempt')
for j in range(32):box(36+j%16*35.7,329+j//16*32,30,26,T if not j else '#DCD9FF',5)
txt(36,413,'Green = confirmed      /      Lavender = seat already taken',11,G,'b')
pic(5,439,200,(.205,.145,.46,.655),36,245)
txt(304,477,'Recorded run',16,B,'b')
para(511,'The test recorded 38 successful responses through node 1, 37 through node 2 and 15 through node 3.',304,285)
para(601,'The overall 95th percentile response time was 107.78 ms.',304,285)
label(677,'Across all 121 requests')
para(704,'The full run recorded 90 successful responses and 31 expected conflicts. Replaying the winning request returned the same booking ID. A different user then booked the released seat.')
para(765,'Fifteen successful responses reported one retry. The saved headers do not identify the SQL error behind each retry.')
end()
page(9,'FAILOVER TEST','Traffic continued with one node down','Evidence   /   tests/down.csv, tests/live.json and HAProxy statistics')
para(131,'In the recorded workload, the test stopped roach2 during event reads. After seven seconds, 12 user registrations succeeded through the two remaining gateways. Every event read returned HTTP 200.')
down=Path('docs/screenshots/roach2_down.jpg')
if down.exists():
 files.append(down)
 label(211,'01    During the outage   /   roach2 DOWN')
 pic(-1,227,204,(0,.31,.80,.57))
 para(458,'HAProxy marks roach2 as DOWN. The other two servers remain UP and can accept new SQL connections.',z=12)
 label(525,'02    After recovery   /   all servers UP')
 files.append(Path("docs/screenshots/roach2_up.jpg"))
 pic(-1,540,192,(0,.31,.80,.57))
 para(761,'The recovery snapshot shows all three backends accepting connections. These two screenshots document a separate stop and restart of roach2 (n3 in CockroachDB).',z=12)
else:
 label(204,'HAProxy status during the outage')
 stats(224,[('roach1','UP   /   accepting traffic'),('roach2','DOWN   /   TCP timeout'),('roach3','UP   /   accepting traffic')])
 label(346,'After roach2 restarted')
 pic(2,365,294,(0,0,1,.66))
 para(699,'HAProxy shows all three servers UP again. The load balancer recorded 92, 84 and 93 routed sessions for roach1, roach2 and roach3 respectively.')
 para(762,'These counters cover the lifetime of the proxy. The test file counts only requests issued during the recorded run.')
end()
page(10,'FAILOVER TEST','How the two live nodes shared the load','Sources   /   tests/live.py, tests/live.json, tests/down.csv and the CockroachDB node list')
para(132,'Seven seconds after stopping roach2, the test registered 12 users. All 12 requests returned HTTP 200. The counts below exclude background event reads.')
stats(188,[('12 / 12','Registrations completed'),('2 of 3','Gateways responding'),('1','Request retried once')])
label(306,'Registrations during the outage')
def grid(y,rows):
 for j,row in enumerate(rows):
  top=y+36*j
  box(36,top,568,34,N if not j else ('#FFE5E7' if j==2 else W),5)
  for x,v in zip([48,144,224,310,404,501],row):
   txt(x,top+22,v,11,W if not j else ('#98283F' if j==2 else N),'b' if not j or x==48 else 'r')
grid(322,[['Service','Node ID','Status','Completed','Share','Median'],['roach1','n1','UP','5','41.7%','19.80 ms'],['roach2','n3','DOWN','0','0.0%','N/A'],['roach3','n2','UP','7','58.3%','30.02 ms']])
para(489,'CockroachDB identifies roach2 as n3. Requests marked n2 went to roach3. The slowest registration took 3,091.96 ms and finished on roach3 after one retry.',z=12)
label(560,'HAProxy counters at the time of failure')
grid(577,[['Service','Status','Sessions','LB total','Check','Result'],['roach1','UP','74','74','L4OK','Passed'],['roach2','DOWN','70','67','L4TOUT','Timeout'],['roach3','UP','75','75','L4OK','Passed']])
para(745,'These cumulative counters include earlier traffic. The 70 sessions on roach2 include connections before it stopped. No registration in the outage batch finished on roach2.',z=12)
end()
page(11,'CLUSTER HEALTH','All three nodes returned to service','Evidence   /   CockroachDB DB Console   ·   Overview, Node List and Network')
pic(1,121,125,(.15,.406,1,.73))
para(273,'The console shows 66 ranges, with zero under-replicated ranges and zero unavailable ranges.')
pic(0,312,219,(.15,.38,1,.97))
pic(4,559,226,(.20,.08,1,.94),36,304)
txt(365,592,'Network connectivity',16,B,'b')
para(626,'The matrix shows latency between each pair of nodes. No connections were missing when this screenshot was taken.',365,232)
para(735,'The node list also confirms that each gateway was live after recovery.',365,232)
end()

c.save()

