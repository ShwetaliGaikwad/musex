"""Tool registry with permission tiers. Read tools run freely;
write/external tools require human approval (enforced in the graph)."""
import ast, operator, datetime, zoneinfo, os, ipaddress, urllib.parse
from dataclasses import dataclass
from typing import Callable

@dataclass
class Tool:
    name: str; description: str; tier: str; run: Callable[..., str]  # tier: read|write|external

_OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow,ast.Mod:operator.mod,ast.USub:operator.neg}
def _calc(expr:str)->str:
    def ev(n):
        if isinstance(n,ast.Expression): return ev(n.body)
        if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return n.value
        if isinstance(n,ast.BinOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.left),ev(n.right))
        if isinstance(n,ast.UnaryOp) and type(n.op) in _OPS: return _OPS[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    return str(ev(ast.parse(expr,mode="eval")))

def _now(tz:str="Asia/Kolkata")->str:
    return datetime.datetime.now(zoneinfo.ZoneInfo(tz)).strftime("%A %d %B %Y, %I:%M %p %Z")

def _wordcount(text:str)->str:
    return f"{len(text.split())} words, {len(text)} characters"

def _doc_search(query:str="")->str:
    from app.rag.store import search
    hits=search(query)
    if not hits: return "No matching document chunks found."
    return " | ".join(f"[{h['doc']}#{h['chunk']}] {h['text']}" for h in hits)
def _save_note(text:str="")->str:
    from app.memory.store import remember
    import datetime as _d; key="note_"+_d.datetime.now().strftime("%Y%m%d%H%M%S")
    remember(key,text); return f"Saved note as {key}"
def _trigger_workflow(name:str="",payload:str="")->str:
    url=os.getenv("MUSEX_N8N_WEBHOOK_URL","")
    if not url: return f"Workflow '{name}' queued locally (set MUSEX_N8N_WEBHOOK_URL to send to n8n)."
    import httpx; r=httpx.post(url,json={"workflow":name,"payload":payload},timeout=20)
    return f"n8n webhook responded {r.status_code}"
def _fetch_url(url:str="")->str:
    host=urllib.parse.urlparse(url).hostname or ""
    if host in ("localhost",) or host.endswith(".local"): raise ValueError("blocked host")
    try:
        ip=ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local: raise ValueError("blocked private IP")
    except ValueError as e:
        if "blocked" in str(e): raise
    import httpx; r=httpx.get(url,timeout=15,follow_redirects=True); r.raise_for_status()
    return r.text[:1000]
TOOLS={t.name:t for t in [
 Tool("calculator","Evaluate a basic arithmetic expression, e.g. 12*(3+4)","read",lambda expression="":_calc(expression)),
 Tool("current_time","Current date and time in a timezone (default Asia/Kolkata)","read",lambda timezone="Asia/Kolkata":_now(timezone)),
 Tool("doc_search","Search uploaded documents and return cited chunks","read",lambda query="":_doc_search(query)),
 Tool("fetch_url","Fetch a public URL and return the first 1000 characters (SSRF-guarded)","read",lambda url="":_fetch_url(url)),
 Tool("save_note","Save a note to long-term memory (write: needs approval)","write",lambda text="":_save_note(text)),
 Tool("trigger_workflow","Trigger an n8n workflow webhook (external: needs approval)","external",lambda name="",payload="":_trigger_workflow(name,payload)),
 Tool("word_count","Count words and characters in text","read",lambda text="":_wordcount(text)),
]}
