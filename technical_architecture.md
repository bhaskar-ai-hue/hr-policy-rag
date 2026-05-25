# ABC Company - HR Policy Routing RAG Portal
## Technical Architecture & Setup Guidelines

This document provides a comprehensive technical breakdown of the system architecture, operational pipelines, and implementation details for the ABC Company Enterprise HR Multi-Agent RAG Assistant.

---

## 1. Technical Architecture & System Piping

The portal operates as a fully isolated, zero-dependency, graph-orchestrated multi-agent pipeline. It coordinates safety layers, autocorrection engines, a central router, LangGraph specialist-category nodes with per-specialist subgraphs, and a local TF-IDF semantic vector search index.

### System Pipeline Diagram

```mermaid
graph TD
    %% Define Node Styles
    classDef layerStyle fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#f3f4f6;
    classDef agentStyle fill:#111827,stroke:#6366f1,stroke-width:2px,color:#f3f4f6;
    classDef dbStyle fill:#064e3b,stroke:#10b981,stroke-width:2px,color:#f3f4f6;
    classDef activeStyle fill:#4c1d95,stroke:#a78bfa,stroke-width:2px,color:#f3f4f6;

    %% Data Flow
    UserQuery["Employee Query<br/>(e.g., 'hoilday list')"] --> InputLayer["Input Validation Layer"]
    
    subgraph "Validation & Pre-Routing"
        InputLayer --> TypoEngine["Typo-Correction Engine<br/>(Normalizes spelling errors)"]
        TypoEngine --> RouterAgent["Central Router Agent"]
    end
    
    RouterAgent --> ScopeCheck{"Is Query HR-Related?"}
    
    ScopeCheck -- "No" --> Rejection["Safety Layer Rejection<br/>(Returns compliance template)"]
    ScopeCheck -- "Yes" --> CompletenessCheck{"Are Parameters Complete?"}
    
    CompletenessCheck -- "No (Incomplete)" --> Clarification["Parameter Validation<br/>(Prompts for details)"]
    CompletenessCheck -- "Yes (Complete)" --> RouteDecision["Routing Decision Engine"]
    
    subgraph "LangGraph Specialist Category Layer"
        RouteDecision --> CareerCategory["Career Framework Category"]
        RouteDecision --> InsuranceCategory["Insurance & Benefits Category"]
        RouteDecision --> IncentiveCategory["Incentive & Compensation Category"]
        RouteDecision --> HolidayCategory["Holiday & Leave Category"]
        RouteDecision --> OtherCategories["Compliance, POSH, Local, Travel, Recruitment, General"]
    end
    
    %% RAG Retrieval
    CareerCategory --> RAGEngine["Local TF-IDF RAG Engine"]
    InsuranceCategory --> RAGEngine
    IncentiveCategory --> RAGEngine
    HolidayCategory --> RAGEngine
    OtherCategories --> RAGEngine
    
    subgraph "Approved Knowledge Directory"
        RAGEngine --> PDFRegistry["PDF Policy Vault<br/>(e.g., holiday_lists.pdf)"]
        RAGEngine --> TXTRegistry["TXT Semantic Index<br/>(e.g., holiday_lists.txt)"]
    end
    
    %% Reason & Output
    RAGEngine --> ReasoningLayer["Agentic Reasoning Layer<br/>(Dual LLM / Simulator API)"]
    ReasoningLayer --> ResponseBuilder["Zero-Dependency HTTP Server<br/>(main.py)"]
    ResponseBuilder --> WebUI["Gemini-Style Web UI"]
    WebUI --> SidebarExplorer["PDF Native Tab Viewer"]
    
    %% Apply Styles
    class InputLayer,TypoEngine,RouterAgent,RouteDecision layerStyle;
    class CareerCategory,InsuranceCategory,IncentiveCategory,HolidayCategory,OtherCategories agentStyle;
    class PDFRegistry,TXTRegistry dbStyle;
    class RAGEngine,ReasoningLayer,ResponseBuilder activeStyle;
```

---

## 2. Core Architectural Layers

### A. Pre-Routing Validation & Autocorrection Layer
When a query enters `main.py`, it is instantly passed to the `RouterAgent`. The router runs the query through the spelling correction engine (`_correct_typos`):
- High-frequency typographed inputs (such as `"hoilday"`, `"insurence"`, `"reimbersment"`) are parsed using localized regex borders and normalized to their canonical forms (`"holiday"`, `"insurance"`, `"reimbursement"`).
- This ensures short, typed queries consistently match the core safety indicator mappings (`hr_indicators`), protecting the system from cascading validation rejections.

### B. Central Router Classification Engine
The normalized query is evaluated against a multi-classification rule-based model:
1. **Safety Rejection Boundary**: Queries containing unrelated themes (such as finance, weather, or software tutorials) are matched against negative trigger sets and immediately rejected.
2. **Missing Parameter Detector**: Specific categories (e.g. `insurance`) undergo a parameter completeness check. If critical constraints (like a hospital name or claim type) are absent, the pipeline halts and generates an interactive, structured follow-up prompt.
3. **Specialist Mapping**: Valid queries are parsed for category keywords. The selected category is passed to the LangGraph orchestration layer, which routes execution to the matching category node and specialist subgraph.

### B1. LangGraph Orchestration Layer (`agent_graph.py`)
At startup, `ChatOrchestrator` compiles a graph using specialist metadata defined as `AGENT_SPEC` in `agents/*_agent.py` and assembled into `agent_specs` in `main.py`:
1. Main graph nodes: `route_query`, `guardrail_or_clarify`, and one node per category (`agent_<category>`).
2. Per-category subgraph: `retrieve_docs` -> `generate_answer`.
3. If LangGraph is unavailable, a deterministic fallback path preserves the API response contract.

### C. Local TF-IDF Vector RAG Engine
Instead of utilizing heavy, external database servers (e.g., Pinecone or Weaviate) that introduce installation friction, the system deploys a pure-Python, offline semantic index:
- Raw markdown documents in the `policies/` directory are parsed and split into chunks based on markdown heading bounds.
- Stop-words are filtered out, and Term-Frequency (TF) matrices are compiled.
- **Inverse Document Frequency (IDF)** calculation is formulated as:
  $$\text{IDF}(t) = \ln\left(\frac{N + 1}{DF(t) + 0.5}\right) + 1$$
- Search ranks matching paragraphs using combined TF-IDF cosine-similarity, direct query phrase-level coverage boosts, and structural header weights.

### D. Zero-Dependency HTTP Server Layer (`main.py`)
Operating completely on standard libraries, the server:
- Coordinates the HTTP requests using `http.server.BaseHTTPRequestHandler`.
- Streamlines binary content delivery for static web assets (`HTML`, `CSS`, `JS`).
- Exposes a dedicated `/policies/` binary serving route with custom `application/pdf` MIME headers, letting the frontend open genuine, Edge-compiled PDF documents in a separate tab natively.

---

## 3. Step-by-Step Local Setup & Execution Guide

To run this portal entirely locally, follow these steps:

### Step 1: Open Your Workspace
Ensure your folder is unzipped and set up in the following workspace directory:
`C:\Users\PC\.gemini\antigravity\scratch\hr-policy-rag`

### Step 2: Boot the Server
Run the portable Python executable unbuffered to start the HTTP listener:
```powershell
.\python-embed\python.exe -u main.py
```
*Expected Output:*
```text
Starting ABC Company Pure-Python Multi-Agent HR Portal...
Server listening on http://localhost:8000
```

### Step 3: Access the Portal
Open your web browser and navigate to:
**[http://localhost:8000](http://localhost:8000)**

### Step 4: Configure Local Ollama (Optional)
1. In the top-right sidebar, open **Ollama Settings**.
2. Set the local Ollama host URL (default `http://localhost:11434`).
3. Set the model name (for example `llama3.1:8b`) and save.
