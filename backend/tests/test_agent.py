import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parents[1]))
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def test_health(): assert c.get("/health").json()["agent"]=="MUSEX"
def test_calculator():
    r=c.post("/chat",json={"message":"calculate 12*(3+4)"}).json()
    assert "84" in r["reply"] and r["tool_results"][0]["tool"]=="calculator"
def test_time():
    r=c.post("/chat",json={"message":"what time is it?"}).json()
    assert r["tool_results"][0]["tool"]=="current_time"
def test_tools_have_tiers():
    assert all(t["tier"] in ("read","write","external") for t in c.get("/tools").json())
def test_memory_and_rag(tmp_path,monkeypatch):
    monkeypatch.setenv("MUSEX_DB",str(tmp_path/"t.db"))
    import importlib, app.memory.store as ms, app.rag.store as rs
    importlib.reload(ms); importlib.reload(rs)
    ms.remember("name","Shwetali"); assert ms.recall()["name"]=="Shwetali"
    assert rs.add_document("notes.txt","MUSEX is an autonomous personal AI agent with secure tools.")>=1
    hits=rs.search("autonomous agent"); assert hits and hits[0]["doc"]=="notes.txt"
def test_write_tool_needs_approval():
    r=c.post("/chat",json={"message":"note: buy milk","thread_id":"t-approve"}).json()
    assert r["pending_approval"]["tool"] if "tool" in str(r["pending_approval"]) else r["pending_approval"]
    r2=c.post("/chat/approve",json={"thread_id":"t-approve","decision":"approve"}).json()
    assert "Saved note" in r2["reply"]
def test_write_tool_denied():
    c.post("/chat",json={"message":"note: secret","thread_id":"t-deny"})
    r=c.post("/chat/approve",json={"thread_id":"t-deny","decision":"deny"}).json()
    assert "not approved" in r["reply"]
def test_audit_and_guards():
    c.post("/chat",json={"message":"calculate 2+2","thread_id":"t-audit"})
    rows=c.get("/audit").json(); assert any(r["tool"]=="calculator" for r in rows)
    assert c.post("/chat",json={"message":"x"*4001}).status_code==413
