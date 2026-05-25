# LangGraph Orchestration Diagram

This diagram shows the main orchestration flow and the specialist sub-nodes used for each category.

```mermaid
flowchart TD
    START([START]) --> R[route_query]

    R -->|not_hr or missing_input| G[guardrail_or_clarify]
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

    %% One expanded specialist path (same pattern for all categories)
    AC --> CRD[career.retrieve_docs]
    CRD --> CGA[career.generate_answer]
    CGA --> END

    %% Other category nodes also run the same two sub-nodes internally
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

## Specialist Subgraph Template

Every specialist node runs this same internal subgraph:

```mermaid
flowchart LR
    S([Subgraph START]) --> RD[retrieve_docs]
    RD --> GA[generate_answer]
    GA --> E([Subgraph END])
```

## How to Read It

1. route_query decides where the request should go.
2. If out-of-scope or incomplete, guardrail_or_clarify handles it.
3. Otherwise, a category node is selected.
4. That category node executes sub-nodes:
   - retrieve_docs
   - generate_answer
