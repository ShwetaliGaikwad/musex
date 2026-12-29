"""Long-term memory + conversation log. SQLite for local dev behind a
small interface; swap the connection for PostgreSQL in production
(same tables: facts, messages)."""
import sqlite3, os, datetime, pathlib
DB=os.getenv("MUSEX_DB","musex.db")
def _db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY,key TEXT UNIQUE,value TEXT,updated TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,thread_id TEXT,role TEXT,content TEXT,created TEXT)")
    return c
def remember(key:str,value:str):
    c=_db(); c.execute("INSERT INTO facts(key,value,updated) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated=excluded.updated",
        (key,value,datetime.datetime.now().isoformat())); c.commit(); c.close()
def recall()->dict:
    c=_db(); rows=c.execute("SELECT key,value FROM facts").fetchall(); c.close()
    return {r["key"]:r["value"] for r in rows}
def forget(key:str):
    c=_db(); c.execute("DELETE FROM facts WHERE key=?",(key,)); c.commit(); c.close()
def log(thread_id:str,role:str,content:str):
    c=_db(); c.execute("INSERT INTO messages(thread_id,role,content,created) VALUES(?,?,?,?)",
        (thread_id,role,content,datetime.datetime.now().isoformat())); c.commit(); c.close()
def history(thread_id:str,limit:int=20)->list:
    c=_db(); rows=c.execute("SELECT role,content FROM messages WHERE thread_id=? ORDER BY id DESC LIMIT ?",(thread_id,limit)).fetchall(); c.close()
    return [dict(r) for r in reversed(rows)]
