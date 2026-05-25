# RAG One-Page Cheat Sheet (This Project)

## What this system is

A Python-first HR policy assistant using:

1. Query routing
2. LangGraph orchestration
3. Category-aware retrieval
4. Prompt augmentation
5. Local Ollama generation
6. Deterministic fallback

Frontend JavaScript is UI-only. Backend logic is Python-only.

---

## Read order (fastest learning path)

1. [RAG_BEGINNER_GUIDE.md](RAG_BEGINNER_GUIDE.md)
2. [RAG_ANNOTATED_CODE_WALKTHROUGH.md](RAG_ANNOTATED_CODE_WALKTHROUGH.md)
3. [RAG_HANDS_ON_MINI_LAB.md](RAG_HANDS_ON_MINI_LAB.md)
4. [RAG_MINI_LAB_ANSWER_KEY.md](RAG_MINI_LAB_ANSWER_KEY.md)

Core code files to map while reading:

1. [main.py](main.py)
2. [agent_graph.py](agent_graph.py)
3. [agents/router_agent.py](agents/router_agent.py)
4. [rag_engine.py](rag_engine.py)
5. [agents/base_agent.py](agents/base_agent.py)

---

## Pipeline in 9 steps

1. User asks a query in UI
2. [main.py](main.py) receives POST /api/chat
3. [agent_graph.py](agent_graph.py) handles orchestration via ChatOrchestrator
4. [agents/router_agent.py](agents/router_agent.py) checks scope, completeness, category
5. If invalid: guardrail/clarification response
6. If valid: category node + specialist subgraph executes
7. [rag_engine.py](rag_engine.py) retrieves top policy chunks
8. [agents/base_agent.py](agents/base_agent.py) builds grounded prompt + calls Ollama
9. Response returned with trace logs and sources

---

## Architecture at a glance

```mermaid
flowchart LR
    U[User] --> API[main.py]
    API --> O[ChatOrchestrator]
    O --> R[RouterAgent]
    R -->|category| S[Category Node/Subgraph]
    S --> RE[rag_engine.py search]
    RE --> P[(policies)]
    S --> B[BaseAgent runtime]
    B --> L[Ollama]
    L --> API
    API --> U
    R --> F1[Rule fallback]
    B --> F2[Simulator fallback]
```

---

## Where each concern lives

1. API orchestration: [main.py](main.py)
2. Graph orchestration + specialist subgraphs: [agent_graph.py](agent_graph.py)
3. Routing + safety + typo correction: [agents/router_agent.py](agents/router_agent.py)
4. Indexing + chunking + scoring: [rag_engine.py](rag_engine.py)
5. Prompting + generation + fallback: [agents/base_agent.py](agents/base_agent.py)
6. Domain specialization metadata: `AGENT_SPEC` in [agents/](agents/) modules, collected in [agents/__init__.py](agents/__init__.py), assembled into `agent_specs` in [main.py](main.py)

---

## Scoring logic (retrieval)

In [rag_engine.py](rag_engine.py), rank combines:

1. TF-IDF term score
2. keyword coverage boost
3. exact/sub-phrase boost
4. title match boost
5. optional category filter

If no result: fallback string matching.

---

## Routing logic

In [agents/router_agent.py](agents/router_agent.py):

1. Typo correction first
2. Try Ollama JSON router
3. If router fails, use rule-based keyword scoring
4. Set method as LLM Router or Rule-based Router

---

## Prompting rules (grounding)

In [agents/base_agent.py](agents/base_agent.py):

1. Inject retrieved chunks into context
2. Instruct model to answer only from approved documents
3. Include escalation contact
4. If Ollama fails, use deterministic simulator

---

## Runtime checks

1. Health endpoint: GET /api/health
2. Settings endpoint: GET /api/settings
3. Chat endpoint: POST /api/chat

Healthy expected state:

1. health_status = online
2. ollama_active = true
3. indexed_documents > 0

---

## Mini tuning knobs

1. top_k in [agent_graph.py](agent_graph.py)
2. typo mappings in [agents/router_agent.py](agents/router_agent.py)
3. retrieval boosts in [rag_engine.py](rag_engine.py)
4. prompt guardrails in [agents/base_agent.py](agents/base_agent.py)

---

## Common debugging map

1. Wrong category -> check router keywords and typo map
2. Weak answer -> check retrieved chunks and top_k
3. Hallucination risk -> tighten prompt grounding instruction
4. LLM unavailable -> verify simulator fallback behavior
5. No retrieval hits -> inspect chunking and token cleaning

---

## 15-minute practice plan

1. Run one query and inspect router_metrics
2. Inspect documents_consulted
3. Change top_k and compare answer quality
4. Add one typo mapping and retest routing
5. Stop Ollama once and verify fallback still works

If all five pass, you understand the full implementation lifecycle in this project.
