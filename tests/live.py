import json, time, subprocess, sys, threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4
from pathlib import Path

rows = []
def call(path, data=None):
    start = time.monotonic()
    req = Request("http://127.0.0.1:8000/"+path, None if data is None else json.dumps(data).encode(),
                  {"Content-Type":"application/json"})
    try:
        with urlopen(req, timeout=50) as r:
            code, body, headers = r.status, json.load(r), r.headers
    except HTTPError as e:
        code, body, headers = e.code, e.read().decode(), e.headers
    except OSError as e:
        code, body, headers = 0, str(e), {}
    rows.append(dict(path=path, status=code, node=headers.get("X-Node"),
                     retries=headers.get("X-Retries"), ms=round(1000*(time.monotonic()-start),2)))
    return code, body

def ok(*args):
    code, body = call(*args)
    assert code == 200, (code,body)
    return body

def signup(i):
    return ok("users",dict(name="Guest",email=f"{uuid4()}@example.com"))["id"]

def test():
    path = "events/00000000-0000-4000-8000-000000000001/seats"
    seat = ok(path)[0]["id"]
    with ThreadPoolExecutor(16) as pool:
        users = list(pool.map(signup,range(32)))
        requests = [dict(user_id=u,seat_id=seat,request_id=str(uuid4())) for u in users]
        results = list(pool.map(lambda b: call("bookings",b),requests))
    assert Counter(c for c,_ in results)=={200:1,409:31}, results
    i = next(i for i,r in enumerate(results) if r[0]==200)
    booking = results[i][1]
    assert ok("bookings",requests[i])["id"]==booking["id"]
    assert seat not in [s["id"] for s in ok(path)]
    url = "bookings/"+booking["id"]+"/cancel"
    cancel = dict(user_id=users[i],request_id=str(uuid4()))
    first = ok(url,cancel)
    assert ok(url,cancel)==first
    second = ok("bookings",dict(requests[(i+1)%32],request_id=str(uuid4())))
    assert second["id"]!=booking["id"]
    ok("bookings/"+second["id"]+"/cancel",dict(user_id=second["user_id"],request_id=str(uuid4())))
    assert len({r["node"] for r in rows if r["node"]})==3
    if "--failover" in sys.argv:
        stop = threading.Event()
        def traffic():
            while not stop.is_set():
                call("events")
                stop.wait(.15)
        t = threading.Thread(target=traffic)
        t.start()
        try:
            time.sleep(1)
            subprocess.run(["docker","compose","stop","roach2"],check=True)
            time.sleep(7)
            start = len(rows)
            for j in range(12):
                signup(j)
            assert len({r["node"] for r in rows[start:] if r["node"]})==2
            Path("tests/down.csv").write_bytes(urlopen("http://127.0.0.1:8404/stats;csv",timeout=5).read())
        finally:
            stop.set()
            subprocess.run(["docker","compose","start","roach2"],check=True)
            t.join()
        assert all(r["status"]==200 for r in rows if r["path"]=="events")

passed = False
try:
    test()
    passed = True
finally:
    times = sorted(r["ms"] for r in rows)
    summary = dict(passed=passed,failover="--failover" in sys.argv,status=Counter(r["status"] for r in rows),
                   nodes=Counter(r["node"] or "-" for r in rows),p95_ms=times[int(.95*(len(times)-1))] if times else None)
    print(summary)
    Path("tests/live.json").write_text(json.dumps(dict(summary=summary,requests=rows),indent=2))
