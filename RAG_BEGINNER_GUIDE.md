# RAG Beginner Guide for This Project

## 1. What You Built (in simple words)

This project is a **policy Q&A assistant** that answers HR questions using your company policy documents.

Instead of letting an LLM answer from memory, your app first **retrieves relevant policy chunks** and then asks the model to answer from those chunks only.

That is the core idea of RAG:

1. Retrieve relevant text from your own documents
2. Augment the prompt with retrieved text
3. Generate an answer grounded in those documents

---

## 2. Project Architecture at a Glance

```mermaid
flowchart TD
    U[User in Web UI] --> API[Python HTTP Server - main.py]
    API --> G[Chat Orchestrator - agent_graph.py]
    G --> R[Router Agent - agents/router_agent.py]
    R -->|category| S[LangGraph Category Node]
    S --> RE[RAG Engine - rag_engine.py]
    RE --> P[(Policy Corpus - policies/*.pdf + policies/*.txt)]
    S --> B[Base Agent Runtime - agents/base_agent.py]
    B --> O[Ollama Local LLM]
    O --> API
    API --> U

    R -->|fallback| RB[Rule-based Routing]
    B -->|fallback| SIM[Deterministic Simulator]
```

---

## 3. File-by-File Mental Model

- [main.py](main.py): API server, orchestration, endpoint flow
- [agent_graph.py](agent_graph.py): LangGraph orchestration and specialist subgraphs
- [rag_engine.py](rag_engine.py): indexing + retrieval scoring (TF-IDF + boosts)
- [agents/router_agent.py](agents/router_agent.py): query understanding and category selection
- [agents/base_agent.py](agents/base_agent.py): prompt build + Ollama call + fallback simulator
- [agents/](agents/): each specialist module defines `AGENT_SPEC`
- [agents/__init__.py](agents/__init__.py): aggregates module specs into `SPECIALIST_AGENT_SPECS`
- [main.py](main.py): combines `SPECIALIST_AGENT_SPECS` with general fallback into `agent_specs`
- [static/app.js](static/app.js): frontend UI and API calls only

---

## 4. End-to-End Runtime Flow

```mermaid
sequenceDiagram
    participant User
    participant UI as Frontend UI
    participant API as main.py
    participant Graph as ChatOrchestrator
    participant Router as RouterAgent
    participant Agent as Category Subgraph
    participant RAG as RAGEngine
    participant Base as BaseAgent
    participant LLM as Ollama

    User->>UI: Ask HR question
    UI->>API: POST /api/chat
    API->>Graph: handle_chat(query, context)
    Graph->>Router: analyze_query(query)

    alt Out of scope
        Router-->>Graph: is_hr = false
        Graph-->>API: Safety rejection response
        API-->>UI: Safety rejection response
    else Missing input
        Router-->>Graph: missing_input = true
        Graph-->>API: Clarification prompt
        API-->>UI: Clarification prompt
    else Valid HR query
        Router-->>Graph: category + confidence
        Graph->>Agent: run subgraph (retrieve_docs -> generate_answer)
        Agent->>RAG: search(query, category, top_k=2)
        RAG-->>Agent: relevant chunks
        Agent->>Base: run_llm_or_simulator(query, docs)
        Base->>LLM: prompt(context + query)
        LLM-->>Base: grounded answer
        Base-->>Graph: answer
        Graph-->>API: answer + metadata + trace
        API-->>UI: final response JSON
    end
```

---

## 5. Step-by-Step RAG Implementation Details

## Step 1: Document Ingestion and Chunking

Implemented in [rag_engine.py](rag_engine.py).

How it works:

1. Reads all policy PDFs from policies
2. If a matching TXT exists, uses TXT for cleaner extraction
3. Otherwise falls back to raw PDF stream extraction
4. Splits content by markdown-style headers to create chunks
5. Stores chunk metadata: category, title, content, tokens, token counts

Why this matters:

- Chunking by section headings improves retrieval precision
- Metadata (file_name, category, title) helps filtering and explainability

---

## Step 2: Text Cleaning and Tokenization

Implemented in _clean_text in [rag_engine.py](rag_engine.py).

It performs:

1. Lowercasing
2. Word extraction using regex
3. Stopword removal

Why this matters:

- Reduces noise in matching
- Makes search robust to casing and common filler words

---

## Step 3: Build Retrieval Index

Also in [rag_engine.py](rag_engine.py), inside load_and_index_policies.

What is built:

1. Vocabulary set across all chunks
2. Token frequency per chunk (term frequency)
3. Document frequency per token (how many chunks contain it)

This enables TF-IDF style ranking at query time.

---

## Step 4: Query Routing Before Retrieval

Implemented in [agents/router_agent.py](agents/router_agent.py).

Flow:

1. Clean and typo-correct query
2. Try LLM-based routing via Ollama to get strict JSON:
   - is_hr
   - missing_input
   - category
   - confidence
3. If LLM routing fails, fallback to rule-based scoring and safety checks

Why this matters:

- Retrieval is category-filtered, which improves relevance
- Safety and completeness checks happen before generation

---

## Step 5: Retrieval Scoring

Implemented in search in [rag_engine.py](rag_engine.py).

Scoring combines multiple signals:

1. TF-IDF term matching
2. Query term coverage boost
3. Phrase/sub-phrase overlap boost
4. Title-match boost
5. Category filter if provided

Then:

1. Sort by score descending
2. Return top_k chunks
3. If no result, use fallback string matching

This is a practical hybrid ranker for beginner projects.

---

## Step 6: Prompt Augmentation

Implemented in run_llm_or_simulator in [agents/base_agent.py](agents/base_agent.py).

The agent builds a prompt with:

1. Agent identity (for tone and scope)
2. Strict instruction: answer only from approved documents
3. Escalation contact
4. Retrieved context chunks
5. User query

This is the Augmentation stage in RAG.

---

## Step 7: Generation with Local LLM

Implemented in call_ollama in [agents/base_agent.py](agents/base_agent.py).

Details:

1. Sends POST to Ollama endpoint /api/generate
2. Uses configured model from OLLAMA_MODEL
3. Uses non-streaming response for simpler integration

If Ollama fails, it falls back to deterministic simulator response.

---

## Step 8: Response Packaging and Explainability

Implemented in [agent_graph.py](agent_graph.py) and [main.py](main.py).

Each response includes:

1. answer
2. agent
3. category
4. documents_consulted
5. escalation_path
6. trace_logs
7. router_metrics

This is excellent for debugging and beginner learning because you can see the internal decision path.

---

## 6. Core Control Flow Diagram

```mermaid
flowchart LR
    A[User Query] --> B[ChatOrchestrator handle_chat]
    B --> C{Router Analyze}
    C -->|is_hr false| D[Guardrail Out of Scope]
    C -->|missing_input true| E[Guardrail Clarification]
    C -->|valid| F[Category Node]
    F --> G[Subgraph retrieve_docs]
    G --> H[RAG Search with Category Filter]
    H --> I[Subgraph generate_answer]
    I --> J{Ollama Available?}
    J -->|Yes| K[Generate via Ollama]
    J -->|No/Failure| L[Deterministic Simulator]
    K --> M[Return Answer + Trace + Sources]
    L --> M
```

---

## 7. Beginner-Friendly Walkthrough Example

Question: Is Apollo Hospital covered under insurance?

1. Router receives query
2. ChatOrchestrator calls router and classifies it as insurance
3. Graph routes to insurance category node
4. Insurance specialist subgraph calls RAG search with category insurance
5. RAG returns top policy chunks from insurance documents
6. BaseAgent creates context-rich prompt
7. Ollama generates answer from retrieved chunks
8. API returns answer and source metadata to UI

If routing or LLM fails, fallback paths still return a safe, useful response.

---

## 8. Why This Design Is Good for Learning

1. Clear separation of concerns (routing, retrieval, generation)
2. No heavy framework dependency
3. Transparent scoring logic you can inspect and tune
4. Local model support with Ollama
5. Built-in fallback strategy for resilience
6. Trace logs for observability

---

## 9. Common Enhancements You Can Add Next

1. Better chunking strategy (sliding windows with overlap)
2. Embedding-based retrieval (semantic vector search)
3. Re-ranking stage after retrieval
4. Structured output validation from router and generator
5. Guardrails to enforce citation-grounded outputs
6. Evaluation suite (accuracy, faithfulness, retrieval hit rate)

---

## 10. Minimal Checklist to Understand the Full Pipeline

1. Read [agents/](agents/) specialist modules to see `AGENT_SPEC` definitions
2. Read [agents/__init__.py](agents/__init__.py) to understand `SPECIALIST_AGENT_SPECS`
3. Read [main.py](main.py) to understand how `agent_specs` is assembled
4. Read [agent_graph.py](agent_graph.py) for graph orchestration and subgraphs
5. Read [agents/router_agent.py](agents/router_agent.py) for routing logic
6. Read [rag_engine.py](rag_engine.py) for indexing and scoring
7. Read [agents/base_agent.py](agents/base_agent.py) for augmentation + generation
8. Run a query and inspect trace_logs + documents_consulted in the API response

You now have the full conceptual and implementation-level view of this RAG system.
