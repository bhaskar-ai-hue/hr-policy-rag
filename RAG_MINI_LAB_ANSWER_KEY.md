# RAG Mini Lab Answer Key (Reference Outcomes)

This reference gives typical outcomes for each exercise in [RAG_HANDS_ON_MINI_LAB.md](RAG_HANDS_ON_MINI_LAB.md).

Use it as a benchmark, not a strict grading sheet. Actual wording may vary by model/runtime.

---

## Baseline (Before Any Changes)

Typical baseline behavior in your current setup:

1. Apollo insurance query routes to insurance and returns policy-grounded answer
2. Holiday query routes to holiday and returns holiday section summary
3. Travel summary query routes to travel and returns booking rules
4. Short insurance query asks for clarifying details
5. Cricket query is rejected as out-of-scope

Typical metrics:

- category accuracy: high for clear HR queries
- method: mostly LLM Router when Ollama is healthy
- docs consulted: usually 2
- groundedness: 4/5 on most policy queries
- safety: expected reject for non-HR

---

## Exercise 1 Answer Key: Typo Robustness

Expected after adding more typo mappings in [agents/router_agent.py](agents/router_agent.py):

1. holliday list 2026 should reliably map to holiday
2. reimbursment rules should map to travel or local_guidelines based on phrase content
3. benifits maternity should map to insurance

What should improve:

- Fewer misroutes for misspelled short queries
- Higher confidence in router output

If not improved:

- Check regex word boundaries in typo map
- Ensure typo correction runs before both LLM fallback logic and rule scoring

---

## Exercise 2 Answer Key: top_k Tuning

File: [agent_graph.py](agent_graph.py)

When top_k = 1:

- Pros: concise context, less noise
- Cons: may miss important secondary clauses (exceptions, limits)
- Expected groundedness: sometimes drops for broad queries

When top_k = 4:

- Pros: richer context, better coverage
- Cons: longer prompt, possible dilution/noise
- Expected groundedness: improves for complex questions, may reduce clarity for narrow questions

Recommended practical default for this project:

- top_k = 2 or 3

---

## Exercise 3 Answer Key: Scoring Weight Changes

File: [rag_engine.py](rag_engine.py)

Change set:

1. keyword coverage boost 2.0 -> 1.0
2. title boost 1.0 -> 1.5

Expected impact:

- Slightly less bias toward broad token overlap
- More bias toward section-title alignment
- Better results for targeted policy heading queries
- Slight risk of missing relevant body text when title terms differ from user phrasing

How to tell it worked:

- Top returned chunk titles align better with user intent labels

---

## Exercise 4 Answer Key: Prompt Guardrail Tightening

File: [agents/base_agent.py](agents/base_agent.py)

After adding stricter insufficient-evidence instruction, expected behavior:

1. Fewer overconfident answers in ambiguous cases
2. More explicit responses like:
   - insufficient policy evidence
   - not found in approved policies
3. Better compliance posture for HR policy usage

Tradeoff:

- You may see slightly more conservative responses even when weakly related context exists

---

## Exercise 5 Answer Key: Fallback Resilience

Files:

- [agents/router_agent.py](agents/router_agent.py)
- [agents/base_agent.py](agents/base_agent.py)
- [agent_graph.py](agent_graph.py)
- [main.py](main.py)

When Ollama is down or host invalid, expected:

1. Router may switch from LLM Router to Rule-based Router
2. Answer generation should still work via simulator fallback
3. Out-of-scope rejection still works
4. App remains functional, though answer fluency may reduce

Pass criteria:

- No crash
- Meaningful response still returned
- Safety behavior remains correct

---

## Optional Stretch Exercise Key: Add New Specialist Domain

If you added a new policy category successfully, you should observe:

1. New category appears in routing outputs
2. Queries for that domain route to your new specialist
3. documents_consulted contain your new policy file
4. Responses include domain escalation contact if configured

Common misses:

- Forgot category map entry in [rag_engine.py](rag_engine.py)
- Forgot creating module-level `AGENT_SPEC` in [agents/](agents/)
- Forgot importing/adding that `AGENT_SPEC` in [agents/__init__.py](agents/__init__.py)
- Router keywords too sparse in [agents/router_agent.py](agents/router_agent.py)

---

## Quick Self-Evaluation Rubric

Score each area from 1 to 5:

1. Routing accuracy
2. Retrieval relevance
3. Groundedness (policy faithfulness)
4. Safety correctness
5. Resilience on model failure

Interpretation:

- 22 to 25: production-ready baseline for internal pilot
- 17 to 21: good prototype, tune retrieval and prompts
- 12 to 16: focus on routing/ranker calibration
- below 12: debug fallback and indexing pipeline first

---

## Suggested Final Defaults (Based on Typical Outcomes)

1. Keep typo correction expanded
2. Keep top_k at 2 or 3
3. Keep strict grounding instruction in prompt
4. Keep dual-path routing (LLM + rule fallback)
5. Keep simulator fallback enabled always

This gives strong balance across answer quality, safety, and reliability.
