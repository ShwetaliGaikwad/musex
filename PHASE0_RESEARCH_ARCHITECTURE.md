# MUSEX — Phase 0: Research & Architecture
Prepared 29 Dec 2026 for Shwetali Gaikwad. Status: in development; nothing below is implemented yet.

## 1. What MUSEX is (v1 definition)
An autonomous personal AI agent that: understands a request, plans steps, retrieves knowledge from the user's documents, uses tools, automates workflows, and maintains contextual memory — with human approval before any action that sends, changes or deletes something.
Differentiator: **secure by design** (Shwetali's CEH/CCNA side) + transparent plan/tool trace in the UI.

## 2. First use case (recommended)
Personal productivity agent: chat -> plan -> search uploaded documents (RAG) -> use safe tools (calculator, web search, read files) -> answer with sources -> remember preferences across sessions.
Why: demo-able in 2 minutes, uses her exact stack, safe to show recruiters, grows naturally into email/calendar/browser automation later.

## 3. Research findings
- LangGraph (1.x, late 2026) is a durable, graph-based agent runtime: typed state, nodes/edges, checkpointers (PostgresSaver) so runs survive restarts and can pause for human approval via interrupt() + resume. Short-term memory = thread checkpoints; long-term memory = cross-thread store. This fits MUSEX's plan/act/approve loop better than free-form multi-agent chat frameworks.
- MCP standardises tool access but expands attack surface: prompt injection via tool output, tool poisoning via descriptions, excessive agency. Controls: least privilege per tool, separate read vs write tools, approval gates on writes, validate tool inputs server-side, log every tool call, sandbox local servers, narrow filesystem scope.
- Implication: MUSEX's security layer is a feature, not an afterthought — permission tiers per tool, approval interrupts, full audit trace (Langfuse).

## 4. Architecture (v1)
```
[Next.js chat UI] -> [FastAPI API] -> [LangGraph agent]
                                          |  planner node -> tool router -> executor -> reflector
                                          |  approval interrupt for write actions
                    [PostgreSQL: threads, checkpoints, long-term memory, audit log]
                    [Qdrant: document embeddings] <- [LlamaIndex ingestion]
                    [Tools: calculator, web search, doc search, file read]
                    [Langfuse: tracing]   [Redis: cache/rate limits, later]
Later: MCP tool servers, Playwright browser actions, n8n workflow triggers.
```
- LLM behind a provider interface (swap OpenAI/Gemini/Claude/open-source via config).
- Every tool declares: name, description, input schema, permission tier (read / write / external-send).
- Write/external tools always route through an approval interrupt in v1.

## 5. Stack decisions
Python 3.11+, FastAPI, LangGraph, LlamaIndex, Qdrant, PostgreSQL, Docker Compose for local dev, Langfuse. Next.js frontend (reuse Warm Graphite identity). Redis, MCP, Playwright, n8n = Phase 3+ additions, not v1 dependencies.

## 6. Folder structure (proposed)
```
musex/
  backend/  app/{api,agent/{graph,nodes,state},tools,memory,rag,core} tests/
  frontend/ (Next.js chat UI with plan/tool trace panel)
  docker-compose.yml  .env.example  README.md
```

## 7. Roadmap
- Phase 1 Agent core: FastAPI + LangGraph loop, 3 safe tools, streaming replies, tests.
- Phase 2 Memory & RAG: Postgres checkpoints + long-term store, document upload + Qdrant search with citations.
- Phase 3 Tools & automation: MCP client, Playwright, n8n triggers, approval UI.
- Phase 4 Interface polish: Warm Graphite chat UI, plan visualiser, Mini MUSEX mascot tie-in.
- Phase 5 Safety & observability: Langfuse, guardrails, rate limits, audit log, Docker.
- Phase 6 Launch: GitHub, README + architecture diagram, demo video, portfolio case-study update with real screenshots.

## 8. Risks & guardrails
Prompt injection (treat tool output as untrusted), excessive agency (permission tiers + approvals), cost runaway (step/token caps), secret leakage (keys only in env, never in prompts/logs), overclaiming (portfolio stays "in development" until each feature works).

## 9. Decisions needed from Shwetali
1. First use case: personal productivity (recommended) or another?
2. LLM provider to start (which API key she has / wants).
3. Build here with Muse and hand over zips (like portfolio), or code together step by step on her machine?
