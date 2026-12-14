import time, sqlite3, json
from datetime import datetime
from contextlib import contextmanager
from contextvars import ContextVar
active=ContextVar('active_trace',default=None)
@contextmanager
def stage(name, **details):
    start=time.perf_counter(); status='ok'
    try: yield
    except BaseException as exc:
        details['error']=str(exc)
        status='error'; raise
    finally:
        trace=active.get()
        if trace is not None: trace.append({'stage':name,'seconds':time.perf_counter()-start,'status':status, **details})
def record(path,name,status,trace,seconds,document_id=None):
    with sqlite3.connect(path,timeout=20) as db:
        db.execute('CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, created TEXT, filename TEXT, status TEXT, seconds REAL, stages TEXT)')
        if 'document_id' not in [r[1] for r in db.execute('PRAGMA table_info(telemetry)')]:
            db.execute('ALTER TABLE telemetry ADD COLUMN document_id INTEGER')
        db.execute('INSERT INTO telemetry(created,filename,status,seconds,stages,document_id) VALUES(?,?,?,?,?,?)',(datetime.now().isoformat(timespec='seconds'),name,status,seconds,json.dumps(trace,ensure_ascii=False),document_id))
def rows(path):
    with sqlite3.connect(path,timeout=20) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='telemetry'").fetchone(): return []
        return db.execute('SELECT created,filename,status,seconds,stages FROM telemetry ORDER BY id DESC').fetchall()
