# CXone Migration Assistant – Sequence Diagram

One migration from upload to an approved cutover plan.

![Sequence diagram](diagrams/sequence.png)

Mermaid source (renders on GitHub):

```mermaid
sequenceDiagram
    autonumber
    actor E as Engineer
    participant API as API service
    participant O as Orchestrator
    participant G as Guardrails
    participant LLM as LLM gateway
    participant RAG as RAG search
    participant MCP as MCP server
    participant CX as CXone APIs
    participant DB as Postgres
    actor A as Architect
    actor C as Change manager

    E->>API: POST /migrations (export + goals)
    API->>API: check SSO + role, rate limit, file type and size
    API->>DB: save migration (queued)
    API-->>E: 202 Accepted + migration_id
    API->>O: queue job
    E->>API: GET /migrations/{id}/events
    API-->>E: progress stream

    O->>O: parse export into inventory
    O->>G: mask PII and secrets
    G-->>O: masked items and goals
    O->>DB: save items

    O->>LLM: Analyst turns goals into Constraints
    LLM-->>O: Constraints (schema checked)
    O->>O: apply mapping catalogue

    par knowledge
        O->>RAG: search for unmatched item types
        RAG-->>O: chunks with doc ids
    and tenant config
        O->>MCP: list_skills, list_scripts
        MCP->>MCP: allowlist + schema + tenant check, token from vault
        MCP->>CX: read-only API calls
        CX-->>MCP: current config
        MCP-->>O: config
    end

    loop each batch of 20, three in parallel
        O->>LLM: Mapper batch
        LLM-->>O: mappings with citations
        O->>O: rule checks
        O->>LLM: judge, is each mapping supported?
        LLM-->>O: Validation
        opt batch failed
            O->>LLM: one retry with problems listed, then re-check
            LLM-->>O: new mappings, or mark manual_review
        end
    end

    O->>G: check output
    G-->>O: no secrets or PII
    O->>DB: save mapping (mapping_review)
    O-->>A: notify, mapping ready
    Note over O: paused (interrupt)

    A->>API: POST mapping/decision (approve)
    API->>DB: save decision + audit
    API->>O: resume

    O->>LLM: Planner writes tests, rollback, risks
    LLM-->>O: CutoverPlan
    O->>O: plan rules (coverage, dependencies, blackouts)
    O->>G: check output
    G-->>O: no secrets or PII
    O->>DB: save plan (plan_review)
    O-->>C: notify, plan ready
    Note over O: paused (interrupt)

    C->>API: POST plan/decision (approve)
    API->>DB: save decision + audit
    API->>O: resume
    O->>DB: status approved
    O-->>E: notify, ready to export
```

## What happens when things go wrong
| Stage | Problem | What the system does |
|---|---|---|
| Upload | Wrong type, too large, ZIP bomb | 4xx, nothing processed, logged |
| Parse | Some rows unreadable | Continue, list them in the report, block approval until acknowledged |
| Parse | Nothing readable | Status `failed` with the reason |
| Masking | Injection pattern in prompt text or goals | Flag the item, send it to `manual_review`, keep it out of prompts |
| LLM | Rate limit or timeout | Retry with backoff; then the batch becomes `manual_review` |
| Tenant read | CXone API down | Continue; mapping says "target tenant not checked" |
| Validation | Batch fails twice | Items marked `manual_review` for the architect |
| Review | Decision on an old version | 409, reload the current draft |
| Review | `manual_review` items left | Mapping cannot be approved until a human resolves them |
| Plan | Change manager rejects | Status `rejected`, comment saved; engineer can start a new run |
