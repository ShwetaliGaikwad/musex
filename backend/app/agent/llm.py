"""Provider-agnostic LLM client (OpenAI-compatible). Without an API key,
falls back to a deterministic planner so the agent loop is demo-able offline.
The fallback is labelled honestly in responses via `mode`."""
import json, re, httpx
from app.core.config import settings

class LLM:
    @property
    def mode(self): return "live" if settings.llm_api_key else "offline-demo"
    def plan(self, message:str, history:list) -> dict:
        if not settings.llm_api_key:
            return self._offline_plan(message)
        prompt=("You are MUSEX, a personal AI agent. Reply ONLY with JSON: "
          '{"reply":"text or empty","tool_calls":[{"tool":"calculator|current_time|word_count","args":{}}]}. '
          "Use a tool only when it helps. User: "+message)
        r=httpx.post(f"{settings.llm_base_url}/chat/completions",
          headers={"Authorization":f"Bearer {settings.llm_api_key}"},
          json={"model":settings.llm_model,"messages":[{"role":"user","content":prompt}],"temperature":0.2},timeout=60)
        r.raise_for_status()
        text=r.json()["choices"][0]["message"]["content"]
        try: return json.loads(re.search(r"\{.*\}",text,re.S).group(0))
        except Exception: return {"reply":text,"tool_calls":[]}
    def _offline_plan(self,message:str)->dict:
        m=message.lower()
        if m.startswith("remember"):
            return {"reply":"Noted — saved to long-term memory.","tool_calls":[]}
        expr=re.search(r"[-+*/().\d\s]{3,}",message)
        if any(k in m for k in ["calculate","what is","compute"]) and expr and any(c.isdigit() for c in expr.group(0)):
            return {"reply":"","tool_calls":[{"tool":"calculator","args":{"expression":expr.group(0).strip()}}]}
        if "time" in m or "date" in m or "today" in m:
            return {"reply":"","tool_calls":[{"tool":"current_time","args":{}}]}
        if any(k in m for k in ["document","doc","search my","find in","according to"]):
            return {"reply":"","tool_calls":[{"tool":"doc_search","args":{"query":message}}]}
        if m.startswith("note:") or m.startswith("save note"):
            return {"reply":"","tool_calls":[{"tool":"save_note","args":{"text":message.split(":",1)[-1].strip()}}]}
        if m.startswith("run workflow"):
            return {"reply":"","tool_calls":[{"tool":"trigger_workflow","args":{"name":message[12:].strip() or "default"}}]}
        if "word" in m and ":" in message:
            return {"reply":"","tool_calls":[{"tool":"word_count","args":{"text":message.split(":",1)[1]}}]}
        return {"reply":("I'm MUSEX in offline-demo mode (no LLM key configured yet). "
          "Try: 'calculate 12*(3+4)', 'what time is it?', or 'word count: your text here'. "
          "Add MUSEX_LLM_API_KEY to .env for full conversational planning."),"tool_calls":[]}
