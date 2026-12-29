# MUSEX — Autonomous Personal AI Agent
**By Shwetali Gaikwad** · AI Developer | Cybersecurity Enthusiast · Status: **in development** (Phases 0–5 built & tested, 29 Dec 2026)

MUSEX understands a request, plans the steps, retrieves knowledge from your
documents, uses permission-tiered tools, automates workflows, and remembers
context — asking human approval before any write/external action.
Secure by design, transparent by default: every run returns its plan/tool trace.

## Architecture
```mermaid
flowchart LR
  UI[Warm Graphite Web UI] --> API[FastAPI]
  API --> G[LangGraph Agent<br/>planner → executor → responder]
  G -->|read tools| T[calculator · time · doc_search · fetch_url]
  G -->|write/external: approval interrupt| W[save_note · n8n trigger]
  G --> M[(Memory + Audit Log)]
  G --> R[(Document RAG with citations)]
  API --> A[/audit · rate limit · input guard/]
```

## What works today (verified by tests)
- LangGraph agent loop with step cap and full trace in every response
- Permission tiers: read tools auto-run; write/external pause for approval (`/chat/approve`)
- Long-term memory ("remember my name is …"), conversation log, `/memory` API
- Document ingestion + cited retrieval (`/documents`, `doc_search` tool)
- SSRF-guarded URL fetching; audit log with secret redaction; 60 req/min rate limit
- Provider-agnostic LLM (any OpenAI-compatible API); honest offline-demo mode without a key
- Docker: `docker compose up` → http://localhost:8000

## Not yet wired (roadmap, not claimed)
Live MCP server connections (allow-list + description-hash scaffold ready),
Playwright browser actions, PostgreSQL/Qdrant production stores (SQLite/TF-IDF
local implementations sit behind the same interfaces), Langfuse trace export
(hook ready, needs keys), streaming replies, multi-user auth.

## Run locally
```bash
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload   # UI at localhost:8000, API docs at /docs
pytest tests                    # 8 tests
```
Copy `.env.example` to `.env` and add `MUSEX_LLM_API_KEY` for live LLM planning.
Never commit `.env`.

## Security design
Least-privilege tool tiers · human approval for state-changing actions ·
tool output treated as untrusted · SSRF guards · audit log with redaction ·
rate limits · step caps. (CEH/CCNA-informed.)
