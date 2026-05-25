# Agent Creation and Workflow Guide (LangGraph)

This guide explains how agents are created and how the full workflow runs in this project, with focus on the current LangGraph-based orchestration.

## 1. Big Picture

The project has two layers:

1. Agent definition layer (`AGENT_SPEC` in `agents/*_agent.py`)
2. Agent orchestration layer (LangGraph in agent_graph.py)

Flow summary:

1. User query arrives at API
2. Router classifies query
3. LangGraph routes to a specialist category
4. Specialist subgraph runs retrieve_docs -> generate_answer
5. API returns answer with trace and metadata

---

## 2. Files Involved

Core files:

1. [main.py](main.py): API entrypoint and request handling
2. [agent_graph.py](agent_graph.py): LangGraph orchestration and specialist subgraphs
3. [agents/base_agent.py](agents/base_agent.py): shared LLM/simulator answer generation used by specialist nodes
4. [agents/router_agent.py](agents/router_agent.py): query routing and guardrail logic
5. [rag_engine.py](rag_engine.py): ingestion, indexing, and retrieval

Specialist configuration source:

1. [agents/](agents/): one `AGENT_SPEC` constant per specialist module
2. [agents/__init__.py](agents/__init__.py): imports module specs and assembles `SPECIALIST_AGENT_SPECS`
3. [main.py](main.py): combines `SPECIALIST_AGENT_SPECS` with general fallback into runtime `agent_specs`

Current runtime onboarding is graph + spec driven (no specialist class instantiation).

---

## 3. Step-by-Step: Creating a Specialist Agent

Use this same pattern for any new domain agent.

## Step 1: Add specialist module with AGENT_SPEC

Create a file like `agents/new_policy_agent.py` with an `AGENT_SPEC` dictionary.

Example:

```python
AGENT_SPEC = {
    "name": "New Policy Agent",
    "category": "new_policy",
    "source_documents": [
        "New Policy Handbook"
    ],
    "escalation_contact": "New Policy Desk (new.policy@abc company.com)",
}
```

What this does:

1. `name` controls response labeling
2. `category` links router -> retriever filter -> LangGraph specialist node
3. `escalation_contact` appears in final response

## Step 2: Register category mapping in retriever

In [rag_engine.py](rag_engine.py), update category_map inside load_and_index_policies.

Example:

```python
category_map = {
    # existing entries...
    'new_policy.pdf': 'new_policy'
}
```

Why:

1. Retrieval uses category filtering
2. Without category mapping, chunks default to general

## Step 3: Add router keywords

In [agents/router_agent.py](agents/router_agent.py), add routing_rules entry:

```python
'new_policy': [
    'keyword1', 'keyword2', 'keyword3'
]
```

Why:

1. Router must identify which specialist category should handle query

## Step 4: Register AGENT_SPEC in agents/__init__.py

In [agents/__init__.py](agents/__init__.py), import your module-level constant and add it to `SPECIALIST_AGENT_SPECS`.

Example:

```python
from agents.new_policy_agent import AGENT_SPEC as NEW_POLICY_AGENT_SPEC

SPECIALIST_AGENT_SPECS = [
    # existing entries...
    NEW_POLICY_AGENT_SPEC,
]
```

Why:

1. `main.py` uses `SPECIALIST_AGENT_SPECS` as the source of specialist definitions
2. `ChatOrchestrator` reads assembled `agent_specs` at startup
3. LangGraph builds category nodes/subgraphs from this assembled list

## Step 5: Restart so orchestrator rebuilds graph

Restart server after changing specialist specs/registry.

Why:

1. [agent_graph.py](agent_graph.py) builds category nodes/subgraphs at startup from `agent_specs`
2. Restart ensures your new category is included in routing + specialist execution graph

## Step 6: Restart and test

1. Restart server (if not already done)
2. Ask category-specific query
3. Verify category and agent in response JSON

---

## 4. LangGraph Workflow in This Project

Current orchestration lives in [agent_graph.py](agent_graph.py).

## Main graph nodes

1. route_query
2. guardrail_or_clarify
3. one node per category (agent_career, agent_insurance, etc.)

## Per-specialist subgraph

Each specialist category has a subgraph with:

1. retrieve_docs
2. generate_answer

This subgraph is created in _build_specialist_subgraph.

---

## 5. Runtime Workflow (Detailed)

## Stage A: API receives query

In [main.py](main.py), /api/chat parses query and context, then calls:

1. chat_orchestrator.handle_chat(query, context)

## Stage B: route_query node

In [agent_graph.py](agent_graph.py), _route_query:

1. calls router_agent.analyze_query
2. records router metrics:
   - is_hr
   - missing_input
   - category
   - method
3. appends trace log entry

## Stage C: graph branching

In _next_step:

1. if is_hr is false -> guardrail_or_clarify
2. if missing_input is true -> guardrail_or_clarify
3. else -> category-specific agent node (for example posh)

## Stage D: guardrail_or_clarify node

In _guardrail_or_clarify:

1. returns out_of_scope safety response, or
2. returns insurance clarification response

Both preserve standard response schema.

## Stage E: category-specific node

In _make_agent_node:

1. resolves category subgraph
2. invokes subgraph with query/context
3. composes final response from subgraph output + router metrics + trace

## Stage F: specialist subgraph execution

Subgraph steps:

1. retrieve_docs node:
   - calls rag_engine.search(query, category, top_k=2)
   - stores docs and documents_consulted metadata
2. generate_answer node:
   - calls agent.run_llm_or_simulator(query, docs)
   - stores answer and agent trace

## Stage G: final API response

The API returns:

1. answer
2. agent
3. category
4. documents_consulted
5. escalation_path
6. trace_logs
7. router_metrics

---

## 6. LangGraph Diagrams

## Orchestration graph

```mermaid
flowchart TD
    START([START]) --> R[route_query]
    R -->|not hr OR missing input| G[guardrail_or_clarify]
    R -->|career| AC[agent_career]
    R -->|insurance| AI[agent_insurance]
    R -->|incentive| AIN[agent_incentive]
    R -->|holiday| AH[agent_holiday]
    R -->|recruitment| AR[agent_recruitment]
    R -->|compliance| ACO[agent_compliance]
    R -->|posh| AP[agent_posh]
    R -->|local_guidelines| ALG[agent_local_guidelines]
    R -->|travel| AT[agent_travel]
    R -->|general| AG[agent_general]

    G --> END([END])
    AC --> END
    AI --> END
    AIN --> END
    AH --> END
    AR --> END
    ACO --> END
    AP --> END
    ALG --> END
    AT --> END
    AG --> END
```

## Orchestration graph (expanded with sub-nodes)

```mermaid
flowchart TD
    START([START]) --> R[route_query]

    R -->|not hr OR missing input| G[guardrail_or_clarify]
    G --> END([END])

    R -->|career| AC[agent_career]
    R -->|insurance| AI[agent_insurance]
    R -->|incentive| AIN[agent_incentive]
    R -->|holiday| AH[agent_holiday]
    R -->|recruitment| AR[agent_recruitment]
    R -->|compliance| ACO[agent_compliance]
    R -->|posh| AP[agent_posh]
    R -->|local_guidelines| ALG[agent_local_guidelines]
    R -->|travel| AT[agent_travel]
    R -->|general| AG[agent_general]

    %% Expanded specialist path example (same internal pattern for each category)
    AC --> CRD[career.retrieve_docs]
    CRD --> CGA[career.generate_answer]
    CGA --> END

    %% Other categories also run retrieve_docs -> generate_answer internally
    AI --> END
    AIN --> END
    AH --> END
    AR --> END
    ACO --> END
    AP --> END
    ALG --> END
    AT --> END
    AG --> END
```

## Specialist subgraph template

```mermaid
flowchart LR
    S([START]) --> RD[retrieve_docs]
    RD --> GA[generate_answer]
    GA --> E([END])
```

---

## 7. How LangGraph Is Used Here (Important Clarification)

This project now uses LangGraph in two places:

1. Main orchestration graph for routing and guardrails
2. Per-specialist subgraphs for retrieval and answer generation

Business logic is graph-driven in [agent_graph.py](agent_graph.py), with shared generation logic in [agents/base_agent.py](agents/base_agent.py) and retrieval logic in [rag_engine.py](rag_engine.py).

---

## 8. Functional Safety and Fallback

If LangGraph import fails, ChatOrchestrator uses classic deterministic fallback path.

Benefits:

1. App still works without graph runtime
2. API contract remains stable
3. Reliability is preserved

---

## 9. Quick Checklist for New Agent Onboarding

1. Add specialist `AGENT_SPEC` module in [agents/](agents/)
2. Add PDF->category map in rag_engine.py
3. Add router keywords in router_agent.py
4. Register new `AGENT_SPEC` in [agents/__init__.py](agents/__init__.py)
5. Restart server so graph recompiles with new category
6. Validate response JSON
7. Verify trace_logs include your new agent path

---

## 10. Validation Queries

Use these after adding/modifying agents:

1. category-specific query for your new agent
2. short/ambiguous query to test missing_input path
3. non-HR query to test out_of_scope path

Expected:

1. Correct category in router_metrics
2. Correct agent label
3. Non-empty documents_consulted for in-scope query
4. Stable response schema
