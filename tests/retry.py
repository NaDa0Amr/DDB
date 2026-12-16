"""Run the actual retry loop with simulated driver errors, without Docker."""
import ast
from pathlib import Path
from unittest.mock import Mock
from types import SimpleNamespace
import random

class Error(Exception):
    def __init__(self, code):
        self.sqlstate = code

class Disconnect(Error):
    pass

class HTTPException(Exception):
    pass

class Connection:
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def execute(self, sql):
        return self
    def fetchone(self):
        return {"n": 3}

psycopg = SimpleNamespace(Error=Error, OperationalError=Disconnect,
    errors=SimpleNamespace(ForeignKeyViolation=KeyError,UniqueViolation=ValueError),
    connect=Mock(return_value=Connection()))
time, log, dict_row, DSN = Mock(), Mock(), None, "{}"
tree = ast.parse(Path("app/db.py").read_text())
tree.body = [f for f in tree.body if getattr(f,"name",None)=="run"]
exec(compile(tree,"app/db.py","exec"))
response = SimpleNamespace(headers={})
work = Mock(side_effect=[Error("40001"), Disconnect(None), "committed"])
assert run(work,response)=="committed"
assert psycopg.connect.call_count==3 and response.headers["X-Retries"]=="2"
work = Mock(side_effect=Error("40001"))
try:
    run(work)
except HTTPException as e:
    assert e.args[0]==503 and work.call_count==10
else:
    raise AssertionError()
print("PASS: retry, reconnect and bounded exhaustion")
