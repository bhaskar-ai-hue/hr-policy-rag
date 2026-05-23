# ABC Company - HR Policy Multi-Agent Routing RAG Portal

An enterprise-grade, completely self-contained, multi-agent HR Policy Assistant built with a localized **Routing RAG (Retrieval-Augmented Generation)** architecture. 

It serves a beautiful, Gemini-style web interface that visualizes multi-agent decision reasoning in real-time, features an integrated spelling typo-correction pipeline, and runs natively on an **isolated, portable Python 3 interpreter** with **zero external pip package dependencies**!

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

### 🌟 Dual LLM & Simulator Engine
Works completely offline out-of-the-box using a high-fidelity **Deterministic RAG Simulator** for immediate, exact matching of policy rules. The secure Settings Vault in the UI allows you to inject `Gemini` or `OpenAI` API keys dynamically to toggle on advanced, conversational LLM RAG synthesis.

---

## 3. Folder Structure

```text
hr-policy-rag/
│
├── agents/                 # Specialized RAG agents
│   ├── __init__.py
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
├── static/                 # Stunning Gemini-style frontend
│   ├── index.html          # Interactive tracing layout
│   ├── style.css           # Glassmorphism space design
│   └── app.js              # Routing animations & API handlers
│
├── python-embed/           # Portable standalone Python 3 interpreter
├── rag_engine.py           # Pure-Python TF-IDF vector index matching
├── generate_pdfs.py        # PDF headless renderer
├── replace_trelleborg.py   # Global branding utility
└── main.py                 # Pure-Python HTTP API backend coordinator
```

---

## 4. Getting Started

### Starting the Server
Simply run the portable Python executable targeting `main.py` inside the workspace:
```powershell
.\python-embed\python.exe -u main.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser.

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
