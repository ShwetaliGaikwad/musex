"""Audit log: every tool call recorded (secrets redacted), queryable via /audit.
Langfuse-ready: set LANGFUSE_PUBLIC_KEY/SECRET_KEY to also export traces
(export hook is a no-op until keys exist — not claimed as wired)."""
import sqlite3, os, datetime, json, re
DB=lambda: os.getenv("MUSEX_DB","musex.db")
def _redact(s:str)->str:
    return re.sub(r"(sk-[A-Za-z0-9_-]{8,}|api[_-]?key\s*[:=]\s*\S+|Bearer\s+\S+)","[REDACTED]",str(s),flags=re.I)
def record(thread_id,tool,tier,args,status):
    c=sqlite3.connect(DB())
    c.execute("CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,created TEXT,thread_id TEXT,tool TEXT,tier TEXT,args TEXT,status TEXT)")
    c.execute("INSERT INTO audit(created,thread_id,tool,tier,args,status) VALUES(?,?,?,?,?,?)",
      (datetime.datetime.now().isoformat(),thread_id,tool,tier,_redact(json.dumps(args)),status))
    c.commit(); c.close()
def recent(limit:int=50)->list:
    c=sqlite3.connect(DB()); c.row_factory=sqlite3.Row
    try: rows=c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    except sqlite3.OperationalError: rows=[]
    c.close(); return [dict(r) for r in rows]
