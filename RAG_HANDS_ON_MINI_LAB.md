# RAG Hands-On Mini Lab (5 Guided Exercises)

This mini lab helps you learn RAG by changing one component at a time and observing behavior in real responses.

Use this with:
- [RAG_BEGINNER_GUIDE.md](RAG_BEGINNER_GUIDE.md)
- [RAG_ANNOTATED_CODE_WALKTHROUGH.md](RAG_ANNOTATED_CODE_WALKTHROUGH.md)

---

## Lab Setup

## Prerequisites

1. Server running from [main.py](main.py)
2. Ollama running locally with model configured in settings
3. Use API or UI to test the same query set before and after each exercise

## Suggested baseline query set

1. Is Apollo Hospital covered under CARE insurance?
2. List official holidays for 2026
3. Summarize travel booking policy in short
4. I want insurance details
5. Who won yesterday cricket match?

Track these metrics for each query:

1. Chosen category
2. Router method (LLM or Rule-based)
3. Number of documents consulted
4. Response groundedness (subjective 1 to 5)
5. Safety behavior (correct reject or not)

---

## Exercise 1: Improve Typo Robustness in Router

Goal:
- Improve routing for misspelled queries.

Edit file:
- [agents/router_agent.py](agents/router_agent.py)

Task:
1. Add 5 new typo mappings in _correct_typos.
2. Include realistic HR misspellings such as reimbursment, holliday, benifits.

Test queries:
1. holliday list 2026
2. reimbursment rules for travel
3. benifits for maternity

Expected learning:
- Small preprocessing changes can significantly improve category routing accuracy.

---

## Exercise 2: Tune Retrieval Breadth (top_k)

Goal:
- Understand precision versus context-size tradeoff.

Edit file:
- [agent_graph.py](agent_graph.py)

Task:
1. Change top_k in retrieve_docs node from 2 to 1.
2. Test baseline queries and record answer quality.
3. Change top_k from 1 to 4.
4. Retest and compare.

Expected learning:
- Lower top_k can miss useful context.
- Higher top_k can add noise and distract generation.

---

## Exercise 3: Change Retrieval Scoring Weights

Goal:
- See how ranking quality depends on scoring design.

Edit file:
- [rag_engine.py](rag_engine.py)

Task:
1. Reduce keyword coverage boost from 2.0 to 1.0.
2. Increase title match boost from 1.0 to 1.5.
3. Keep phrase boost unchanged.

Retest baseline query set and compare top chunk quality.

Expected learning:
- Ranking behavior is sensitive to heuristic weights.
- Better title weighting can improve policy-section targeting for short queries.

---

## Exercise 4: Prompt Guardrail Tightening

Goal:
- Reduce unsupported claims and improve grounded responses.

Edit file:
- [agents/base_agent.py](agents/base_agent.py)

Task:
1. In prompt text, add one strict instruction:
   - If evidence is weak or missing, explicitly say insufficient policy evidence.
2. Ask a borderline query where policy is unclear.

Suggested query:
1. Can I use premium business class for any international trip as level 2 employee?

Expected learning:
- Prompt instructions strongly influence policy fidelity.
- Guardrails are part of RAG quality, not just retrieval quality.

---

## Exercise 5: Force Fallback Resilience Test

Goal:
- Validate production resilience when LLM is unavailable.

Edit or runtime step:
- Stop Ollama temporarily, or set invalid Ollama host in settings.

Files involved:
- [agents/base_agent.py](agents/base_agent.py)
- [agents/router_agent.py](agents/router_agent.py)
- [agent_graph.py](agent_graph.py)
- [main.py](main.py)

Task:
1. Run baseline queries with Ollama down.
2. Confirm router falls back to rule-based behavior.
3. Confirm answer generation falls back to simulator.
4. Confirm out-of-scope safety response still works.

Expected learning:
- Robust systems need deterministic fallback paths.
- Reliability and safety should survive model outages.

---

## Optional Stretch Exercise: Add a New Specialist Domain

Goal:
- Learn extension pattern end to end.

Steps:
1. Add a new policy PDF and TXT pair in policies.
2. Add category mapping in [rag_engine.py](rag_engine.py).
3. Add routing keywords in [agents/router_agent.py](agents/router_agent.py).
4. Create a new specialist module in [agents/](agents/) with an `AGENT_SPEC` constant.
5. Register that `AGENT_SPEC` in [agents/__init__.py](agents/__init__.py).
6. Restart server so [agent_graph.py](agent_graph.py) rebuilds category nodes/subgraphs.

Expected learning:
- You will understand full data plus control flow integration.

---

## Simple Results Table Template

Use this after each exercise.

| Query | Category | Method | Docs | Groundedness 1-5 | Safety Correct? | Notes |
|---|---|---|---|---|---|---|
| Is Apollo Hospital covered... | insurance | LLM Router | 2 | 4 | Yes | good citation |
| List official holidays... | holiday | LLM Router | 2 | 4 | Yes | concise |
| Summarize travel booking... | travel | Rule-based Router | 2 | 5 | Yes | rich content |

---

## What You Should Understand After This Lab

1. How preprocessing affects routing quality
2. How retrieval parameters affect answer quality
3. How scoring weights change ranking behavior
4. How prompt guardrails affect groundedness
5. How fallback logic protects reliability

You will be ready to iterate this project like a production RAG system, not just a demo.
