"""LangGraph agent: planner -> executor -> responder, with approval
interrupt for write/external tools and a hard step cap."""
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from app.agent.llm import LLM
from app.tools.registry import TOOLS
from app.core.config import settings
from app.core import audit

class State(TypedDict,total=False):
    message:str; thread_id:str; reply:str; tool_calls:list; tool_results:list; steps:int; trace:list

llm=LLM()
def planner(s:State)->State:
    p=llm.plan(s["message"],[])
    return {"reply":p.get("reply",""),"tool_calls":p.get("tool_calls",[]),
            "steps":s.get("steps",0)+1,"trace":s.get("trace",[])+[{"node":"planner","mode":llm.mode,"tool_calls":p.get("tool_calls",[])}]}
def executor(s:State)->State:
    results=[]
    for call in s.get("tool_calls",[])[:settings.max_steps]:
        tool=TOOLS.get(call.get("tool",""))
        if not tool: results.append({"tool":call.get("tool"),"error":"unknown tool"}); continue
        if tool.tier!="read":
            decision=interrupt({"approval_needed":tool.name,"args":call.get("args",{}),"tier":tool.tier})
            if decision!="approve":
                results.append({"tool":tool.name,"error":"not approved by user"}); continue
        try:
            out=tool.run(**call.get("args",{})); results.append({"tool":tool.name,"result":out})
            audit.record(s.get("thread_id","default"),tool.name,tool.tier,call.get("args",{}),"ok")
        except Exception as e:
            results.append({"tool":tool.name,"error":str(e)})
            audit.record(s.get("thread_id","default"),tool.name,tool.tier,call.get("args",{}),"error")
    return {"tool_results":results,"trace":s.get("trace",[])+[{"node":"executor","results":results}]}
def responder(s:State)->State:
    if s.get("tool_results"):
        parts=[f"{r['tool']}: {r.get('result',r.get('error'))}" for r in s["tool_results"]]
        reply=(s.get("reply")+" " if s.get("reply") else "")+" ".join(parts)
    else: reply=s.get("reply") or "Done."
    return {"reply":reply,"trace":s.get("trace",[])+[{"node":"responder"}]}

g=StateGraph(State)
g.add_node("planner",planner); g.add_node("executor",executor); g.add_node("responder",responder)
g.set_entry_point("planner"); g.add_edge("planner","executor"); g.add_edge("executor","responder"); g.add_edge("responder",END)
agent=g.compile(checkpointer=InMemorySaver())
