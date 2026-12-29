from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import time, collections
from fastapi.responses import FileResponse
import pathlib
from pydantic import BaseModel
from app.agent.graph import agent, llm
from app.tools.registry import TOOLS
from app.memory import store as memory
from app.rag import store as rag
import re
app=FastAPI(title="MUSEX",version="0.5.0")
_hits=collections.defaultdict(list)
@app.middleware("http")
async def rate_limit(request:Request,call_next):
    now=time.time(); ip=request.client.host if request.client else "?"
    _hits[ip]=[t for t in _hits[ip] if now-t<60]
    if len(_hits[ip])>=60: return JSONResponse({"detail":"rate limit: 60 requests/minute"},status_code=429)
    _hits[ip].append(now); return await call_next(request)
class ChatIn(BaseModel):
    message:str; thread_id:str="default"
@app.get("/health")
def health(): return {"status":"ok","agent":"MUSEX","mode":llm.mode}
@app.get("/tools")
def tools(): return [{"name":t.name,"description":t.description,"tier":t.tier} for t in TOOLS.values()]
@app.post("/chat")
def chat(body:ChatIn):
    m=re.match(r"(?i)remember (?:that )?my (\w+) is (.+)",body.message.strip())
    if m: memory.remember(m.group(1).lower(),m.group(2).strip())
    memory.log(body.thread_id,"user",body.message)
    if len(body.message)>4000: return JSONResponse({"detail":"message too long (max 4000 chars)"},status_code=413)
    out=agent.invoke({"message":body.message,"thread_id":body.thread_id,"trace":[]},
                     config={"configurable":{"thread_id":body.thread_id}})
    memory.log(body.thread_id,"assistant",out.get("reply",""))
    pending=out.get("__interrupt__")
    return {"reply":out.get("reply","") or ("Approval needed before I run that tool." if pending else ""),"mode":llm.mode,"memory":memory.recall(),
            "pending_approval":(pending[0].value if pending else None),
            "tool_results":out.get("tool_results",[]),"trace":out.get("trace",[])}

class DocIn(BaseModel):
    name:str; text:str
class FactIn(BaseModel):
    key:str; value:str
@app.post("/documents")
def add_doc(body:DocIn): return {"doc":body.name,"chunks":rag.add_document(body.name,body.text)}
@app.get("/documents")
def docs(): return rag.list_documents()
@app.get("/memory")
def get_memory(): return memory.recall()
@app.post("/memory")
def set_memory(body:FactIn): memory.remember(body.key,body.value); return memory.recall()
@app.delete("/memory/{key}")
def del_memory(key:str): memory.forget(key); return memory.recall()

class ApproveIn(BaseModel):
    thread_id:str="default"; decision:str  # approve | deny
@app.post("/chat/approve")
def approve(body:ApproveIn):
    from langgraph.types import Command
    out=agent.invoke(Command(resume=body.decision),
                     config={"configurable":{"thread_id":body.thread_id}})
    return {"reply":out.get("reply",""),"tool_results":out.get("tool_results",[]),
            "memory":memory.recall(),"trace":out.get("trace",[])}

@app.get("/")
def ui(): return FileResponse(pathlib.Path(__file__).resolve().parents[2]/"frontend"/"index.html")

@app.get("/audit")
def audit_log():
    from app.core import audit; return audit.recent()
