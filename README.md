# ABC Company - HR Policy Multi-Agent Routing RAG Portal

An enterprise-grade, completely self-contained, multi-agent HR Policy Assistant built with a localized **Routing RAG (Retrieval-Augmented Generation)** architecture and **LangGraph orchestration**.

It serves a beautiful web interface that visualizes multi-agent decision reasoning in real-time, features an integrated spelling typo-correction pipeline, and runs natively on an **isolated, portable Python 3 interpreter** with **zero external pip package dependencies**.

---

## 1. Multi-Agent System Architecture

```text
                        ┌──────────────────────┐
                        │   Employee Query     │
                        └──────────┬───────────┘
                                   │
                                   ▼
                    ┌──────────────────────────┐
                    │  Input Validation Layer  │
                    │  Typo-Correction Engine  │
                    └──────────┬───────────────┘
                               │
                               ▼
                    ┌──────────────────────────┐
                    │      Router Agent        │
                    │ Intent + Category Engine │
                    └──────────┬───────────────┘
                               │
        ┌──────────────────────┼────────────────────────┐
        │                      │                        │
        ▼                      ▼                        ▼
 Career Agent         Insurance Agent          Holiday Agent
        │                      │                        │
        ├──────────────┬───────┴─────────────┬──────────┤
        ▼              ▼                     ▼
 Compliance Agent  Recruitment Agent    Travel Agent
        │              │                     │
        ▼              ▼                     ▼
   POSH Agent      Local Guidelines    Incentive Agent
        │              │                     │
        └──────────────┼─────────────────────┘
                       │
                       ▼
             ┌──────────────────┐
             │ RAG Index Search │ (Consults PDF databases)
             └─────────┬────────┘
                       │
                       ▼
             ┌──────────────────┐
             │ Response Builder │ (Zero-dependency HTTPS API)
             └─────────┬────────┘
                       │
                       ▼
             ┌──────────────────┐
             │ Employee Portal  │ (Native PDF Sidebar Viewer)
             └──────────────────┘
```

---

## 2. Core Features

### 🌟 Isolated Portable Python Interpreter
To bypass system configuration issues, permissions constraints, or lack of local Python installations, the portal runs on an **embeddable, standalone Python 3.10 interpreter** loaded directly in the `./python-embed/` workspace directory.

### 🌟 Zero-Dependency Python Server (`main.py`)
Built from scratch using Python's standard `http.server` module. It serves the visual assets, manages CORS, and processes API queries with **zero pip package downloads (no FastAPI or Uvicorn required)**.

### 🌟 Bulletproof Typo-Correction Pipeline (`agents/router_agent.py`)
To prevent keyword routing failures from simple typos, the Central Router intercepts the query, autocorrecting high-frequency HR spelling errors (e.g. `hoilday` -> `holiday`, `insurence` -> `insurance`, `reimbersment` -> `reimbursement`) before evaluating intent or HR scope.

### 🌟 Professional PDF Generation & Explorer (`policies/`)
All markdown policy files are compiled into corporate-styled, print-ready `.pdf` files featuring elegant typography and tables (rendered headlessly via standard Microsoft Edge). Clicking a document in the sidebar explorer opens the PDF directly inside the browser's native PDF reader!

### 🌟 Local Ollama LLM + Simulator Fallback
Works offline-first using a high-fidelity **Deterministic RAG Simulator** for immediate policy-grounded responses. The Settings panel lets you configure a local **Ollama** host and model (default: `http://localhost:11434`, `llama3.1:8b`) for advanced conversational routing and synthesis without external cloud APIs.

### 🌟 LangGraph-Orchestrated Specialist Flow (`agent_graph.py`)
Routing and execution are orchestrated through a compiled LangGraph flow: `route_query` -> `guardrail_or_clarify` or category node -> per-specialist subgraph (`retrieve_docs` -> `generate_answer`). Specialist metadata is defined as `AGENT_SPEC` in each `agents/*_agent.py` module, collected in `agents/__init__.py`, and assembled into `agent_specs` in `main.py`.

### 🌟 Python-Only Backend + Frontend-Only JavaScript
All backend logic (routing, graph orchestration, RAG retrieval, and response synthesis) is implemented in Python only. JavaScript is restricted to the browser frontend under `static/`.

---

## 3. Folder Structure

```text
hr-policy-rag/
│
├── agents/                 # Router + specialist AGENT_SPEC modules + shared runtime
│   ├── __init__.py         # Specialist AGENT_SPEC registry
│   ├── base_agent.py       # Base Specialist (direct HTTPS API calls)
│   ├── router_agent.py     # Central Router (Scope checks & autocorrect)
│   ├── career_agent.py
│   ├── compliance_agent.py
│   ├── holiday_agent.py
│   ├── incentive_agent.py
│   ├── insurance_agent.py
│   ├── local_guidelines_agent.py
│   ├── posh_agent.py
│   ├── recruitment_agent.py
│   └── travel_agent.py
│
├── policies/               # Active approved PDF & text database
│   ├── *.pdf               # Client-facing print policies
│   └── *.txt               # Chunking index text files
│
├── static/                 # Frontend web app (UI only)
│   ├── index.html          # Interactive tracing layout
│   ├── style.css           # Glassmorphism space design
│   └── app.js              # Routing animations & API handlers
│
├── python-embed/           # Portable standalone Python 3 interpreter
├── agent_graph.py          # LangGraph orchestration + specialist subgraphs
├── rag_engine.py           # Pure-Python TF-IDF vector index matching
├── generate_pdfs.py        # PDF headless renderer
├── replace_trelleborg.py   # Global branding utility
└── main.py                 # Pure-Python HTTP API backend coordinator + agent_specs config
```

---

## 4. Getting Started

### Starting the Server
Simply run the portable Python executable targeting `main.py` inside the workspace:
```powershell
.\python-embed\python.exe -u main.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser.

### Optional: Enable Local Ollama LLM
1. Start Ollama locally.
2. Pull a model (example):
```powershell
ollama pull llama3.1:8b
```
3. In the UI Settings panel, set:
   - `Ollama Host URL`: `http://localhost:11434`
   - `Ollama Model`: `llama3.1:8b`

If Ollama is unavailable, the application automatically falls back to the deterministic simulator.

### Optional: Enable Redis Cache (Persists Across Server Restarts)
The app now supports Redis-backed response caching so repeated queries can be answered without re-running router/LLM processing, even after process restarts.

1. Install Redis Python client (one-time):
```powershell
pip install redis
```
2. Start Redis (local or remote) and set environment variables before starting `main.py`:
```powershell
$env:ENABLE_RESPONSE_CACHE = "true"
$env:ENABLE_REDIS_CACHE = "true"
$env:REDIS_URL = "redis://localhost:6379/0"
$env:REDIS_KEY_PREFIX = "hr_rag:response:"
$env:RESPONSE_CACHE_TTL_SECONDS = "600"
```

If Redis is unavailable, the system gracefully falls back to the in-memory cache.

### Cache Admin APIs
1. View cache stats:
```powershell
Invoke-RestMethod -Uri 'http://localhost:8000/api/cache/stats' -Method Get | ConvertTo-Json -Depth 5
```
2. Clear cache:
```powershell
Invoke-RestMethod -Uri 'http://localhost:8000/api/cache/clear' -Method Post | ConvertTo-Json -Depth 5
```

---

## 5. Standard Verification Scenarios

Test the following scenarios inside the chat box:

1. **Typo Handling**:
   - *Query*: `hoilday list`
   - *Result*: Autocorrected to `holiday list`, routed to **Holiday & Leave Agent**, RAG consults `holiday_lists.pdf` and returns official holiday calendars for 2025 and 2026.
2. **Category Routing**:
   - *Query*: `Is Apollo Hospital covered under CARE insurance?`
   - *Result*: Routed to **Insurance & Benefits Agent**, consults `insurance_benefits.pdf` and flags Apollo as currently listed on the cashless exclusion registry.
3. **Incomplete Inputs**:
   - *Query*: `I want insurance details`
   - *Result*: Intercepted by **Router Agent**, prompts user for clarification fields (insurance type, hospital name, claim details).
4. **Out-of-Scope Safety Rejection**:
   - *Query*: `Who won yesterday's cricket match?`
   - *Result*: Rejected professionally using the official HR-only safety template.
