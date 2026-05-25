# RAG Annotated Code Walkthrough (Python Backend)

This document teaches your full RAG pipeline using real code snippets from your project, explained in beginner-friendly language.

## Read Order

1. [main.py](main.py)
2. [agent_graph.py](agent_graph.py)
3. [agents/router_agent.py](agents/router_agent.py)
4. [rag_engine.py](rag_engine.py)
5. [agents/base_agent.py](agents/base_agent.py)

---

## 1) Server Setup in main.py

Source: [main.py](main.py)

### What this part does

- Starts the Python HTTP server
- Loads RAG index once at startup
- Imports centralized specialist registry (`SPECIALIST_AGENT_SPECS`)
- Delegates query execution to `ChatOrchestrator`

### Snippet

```python
from agents import SPECIALIST_AGENT_SPECS

rag_engine = RAGEngine(POLICIES_DIR)
router_agent = RouterAgent()

agent_specs = [
    *SPECIALIST_AGENT_SPECS,
    # general fallback spec...
]

chat_orchestrator = ChatOrchestrator(router_agent, agent_specs, rag_engine)
```

### Explanation

- RAGEngine builds and keeps the searchable chunk index in memory.
- RouterAgent decides intent category and validation state.
- `AGENT_SPEC` constants in specialist modules are collected into `SPECIALIST_AGENT_SPECS` in [agents/__init__.py](agents/__init__.py).
- `main.py` combines that registry into runtime `agent_specs`.
- `ChatOrchestrator` compiles the LangGraph workflow from those specs.

---

## 2) Graph Orchestration in agent_graph.py

Source: [agent_graph.py](agent_graph.py)

### Snippet

```python
workflow.add_node("route_query", self._route_query)
workflow.add_node("guardrail_or_clarify", self._guardrail_or_clarify)

for category, spec in self.agent_specs.items():
    node_name = f"agent_{category}"
    self._specialist_subgraphs[category] = self._build_specialist_subgraph(
        spec, StateGraph, START, END
    )
    workflow.add_node(node_name, self._make_agent_node(spec))
```

### Explanation

- Graph nodes are assembled dynamically from categories in `agent_specs`.
- Out-of-scope and incomplete-input paths are centralized in `guardrail_or_clarify`.
- Valid queries are routed to category-specific nodes and then subgraphs.

### 2.1 Subgraph template per category

```python
graph.add_node("retrieve_docs", self._make_retrieve_node(spec))
graph.add_node("generate_answer", self._make_generate_node(spec))

graph.add_edge(start_const, "retrieve_docs")
graph.add_edge("retrieve_docs", "generate_answer")
graph.add_edge("generate_answer", end_const)
```

Why this is useful:

- Retrieval and generation are separated cleanly.
- Every category follows identical execution stages.
- Easier to trace and test per-stage behavior.

---

## 3) Chat Request Entry in main.py

Source: [main.py](main.py)

### Snippet

```python
response = chat_orchestrator.handle_chat(query, context)
```

### Explanation

- `main.py` no longer manually dispatches specialists by class instance map.
- Orchestration logic is delegated to `ChatOrchestrator`.

---

## 4) Router Logic in router_agent.py

Source: [agents/router_agent.py](agents/router_agent.py)

### 4.1 Typo correction

```python
def _correct_typos(self, text: str) -> str:
    typos = {
        r'\bhoilday\b': 'holiday',
        r'\binsurence\b': 'insurance',
        r'\breimbersment\b': 'reimbursement'
    }
    corrected = text
    for typo, correction in typos.items():
        corrected = re.sub(typo, correction, corrected)
    return corrected
```

Why this is useful:

- Improves downstream routing and retrieval recall.
- Prevents user spelling mistakes from breaking category selection.

### 4.2 LLM router call (Ollama)

```python
url = f"{ollama_host}/api/generate"
payload = json.dumps({
    "model": ollama_model,
    "prompt": prompt,
    "stream": False,
    "options": {"temperature": 0.0}
}).encode("utf-8")
```

Why temperature is 0.0:

- Router outputs must be stable and structured.
- Lower creativity, higher determinism for JSON classification.

### 4.3 Rule-based fallback

If LLM router fails, code falls back to:

- Out-of-scope keyword checks
- Insurance completeness checks
- Category score matching with routing_rules

This gives robust behavior even if Ollama is down.

---

## 5) Indexing and Retrieval in rag_engine.py

Source: [rag_engine.py](rag_engine.py)

### 5.1 Chunk creation

```python
raw_sections = re.split(r'\n(?=#{1,4} )', content)

chunk_info = {
    'id': f"{category}_{len(self.chunks)}",
    'file_name': file_name,
    'category': category,
    'title': current_main_header,
    'content': section,
    'tokens': tokens,
    'token_counts': {}
}
```

Why chunk by markdown headers:

- Preserves semantic section boundaries.
- Makes retrieval more explainable and targeted.

### 5.2 TF-IDF style scoring

```python
tf = chunk['token_counts'][token] / len(chunk['tokens'])
df = self.doc_frequencies.get(token, 1)
idf = math.log((self.total_docs + 1) / (df + 0.5)) + 1
score += tf * idf
```

What it means:

- TF rewards terms frequent in this chunk.
- IDF rewards terms rare across all chunks.
- Combined score highlights relevant chunks.

### 5.3 Hybrid boosts

Your retriever adds practical boosts:

- keyword coverage boost
- exact phrase containment boost
- sub-phrase overlap boost
- title token boost

This hybrid approach is strong for small-to-medium policy corpora.

---

## 6) Prompt Augmentation and Generation in base_agent.py

Source: [agents/base_agent.py](agents/base_agent.py)

### 6.1 Context build

```python
doc_context_text = "\n\n".join([
    f"--- Document: {doc['file_name']} | Title: {doc['title']} ---\n{doc['content']}"
    for doc in context_documents
])
```

Why this is RAG:

- In current runtime, retrieval happens in `agent_graph.py` (`retrieve_docs` node).
- Query is answered using retrieved chunks, not only model memory.
- Source metadata is preserved for explainability.

### 6.2 Grounding instruction

```python
prompt = (
    f"You are the {self.name} of ABC Company. Your duty is to answer employee queries using ONLY the approved HR documents..."
)
```

Why this instruction matters:

- Reduces hallucination by constraining answer source.
- Keeps responses aligned with policy governance.

### 6.3 Ollama generation + fallback

```python
if ollama_model:
    try:
        return self.call_ollama(prompt, ollama_host, ollama_model)
    except Exception as e:
        print(f"Ollama call failed, falling back to simulator. Error: {e}")

return self.simulate_response(query, context_documents)
```

Resilience pattern:

- Local LLM first
- deterministic simulator if LLM unavailable

---

## 7) Specialist Metadata Pattern

Source: [main.py](main.py)

### Snippet

```python
{
    "name": "Travel & Facilities Agent",
    "category": "travel",
    "source_documents": [
        "Travel Booking Guide",
        "FAQ - Creche Facility",
    ],
    "escalation_contact": "Travel Desk & Facilities Team (travel.desk@abc company.com)",
}
```

Why this design is elegant:

- Specialization is data-driven via module-level `AGENT_SPEC` constants.
- Graph nodes/subgraphs are created automatically from the spec.
- Easy to add a new policy domain without changing graph topology code.

---

## 8) RAG Pipeline Summary (Code-Mapped)

```mermaid
flowchart TD
    Q[User Query] --> O1[ChatOrchestrator handle_chat]
    O1 --> R1[RouterAgent analyze_query]
    R1 -->|Valid| A1[Category Node + Specialist Subgraph]
    A1 --> G1[RAGEngine search with category]
    G1 --> P1[BaseAgent build prompt with retrieved chunks]
    P1 --> L1[Ollama generate]
    L1 --> OUT[Answer + Sources + Trace]

    R1 -->|Out of scope| OOS[Safety response]
    R1 -->|Missing input| CLAR[Clarification response]
    L1 -->|Failure| SIM[Deterministic simulator fallback]
    SIM --> OUT
```

---

## 9) How to Learn Faster (Hands-on)

1. Run one query and inspect router_metrics in response JSON.
2. Print the exact retrieved docs list from documents_consulted.
3. Temporarily stop Ollama and observe simulator fallback behavior.
4. Add one new keyword to routing_rules and test category changes.
5. Adjust top_k in `agent_graph.py` retrieve node and compare answer quality.

---

## 10) Key Beginner Takeaways

- RAG is not one function, it is a pipeline.
- Routing quality directly affects retrieval quality.
- Retrieval quality directly affects generation quality.
- Explainability fields like trace_logs and documents_consulted are as important as the final answer.
- Fallback logic makes production behavior stable.

This is a strong, readable, and practical Python RAG implementation for learning and extension.
