# CXone Migration Assistant – High-Level Design

## Architecture

![HLD diagram](diagrams/hld.png)

Mermaid source (renders on GitHub):

```mermaid
flowchart LR
    U["Engineer, Architect,<br/>Change manager<br/>(Web UI, SSO)"] --> API["API service<br/>FastAPI"]
    API --> FS[("Object storage<br/>uploaded exports")]
    API --> Q[["Job queue<br/>Redis"]]
    Q --> O["Orchestrator worker<br/>LangGraph workflow"]

    subgraph Steps
        S1["Export Parser<br/>code, no LLM"]
        S2["Guardrails<br/>mask PII and secrets"]
        S3["Goals Analyst"]
        S4["Mapper"]
        S5["Validator"]
        S6["Cutover Planner"]
    end
    O --> S1 & S2 & S3 & S4 & S5 & S6
    FS --> S1

    S3 & S4 & S5 & S6 --> LLM["LLM gateway<br/>cache, retry, timeout, budget"]
    LLM --> P["LLM provider"]

    S4 --> CAT[("Mapping catalogue<br/>approved rules")]
    S4 --> RAG["RAG search<br/>vector + keyword"]
    RAG --> VDB[("pgvector")]
    KS["CXone docs<br/>runbooks<br/>past migrations"] --> ING["Ingestion pipeline<br/>chunk + embed"]
    ING --> VDB

    S4 --> MCP["MCP server<br/>CXone tools, read-only"]
    MCP --> CX["CXone APIs<br/>target tenant"]
    MCP -.token.-> V["Secrets vault"]

    O --> H1["Approval 1<br/>mapping"]
    H1 --> H2["Approval 2<br/>cutover plan"]
    H1 & H2 -.review.-> U
    O --> DB[("Postgres<br/>inventory, mappings, plans,<br/>checkpoints, audit")]
    API & O & MCP -.traces.-> OBS["Observability<br/>Langfuse + logs"]
```

## Components

| Component | Job |
|---|---|
| Web UI | Upload an export, watch progress, review and edit the mapping, approve |
| API service | SSO, roles, request ID, rate limit, file checks, queues the job |
| Object storage | Holds uploaded exports, encrypted, deleted after the retention period |
| Job queue | Keeps the API fast; limits how many runs call the LLM at once |
| Orchestrator worker | Runs the workflow, checkpoints each step, pauses for both approvals |
| Export Parser | Turns CSV, JSON and XML into typed inventory items; one adapter per platform |
| Guardrails | Mask PII and secrets in free text, flag prompt injection, check output |
| Goals Analyst | Turns migration goals into structured constraints |
| Mapping catalogue | Versioned, reviewed rules: legacy object type → CXone feature |
| Mapper | Applies the catalogue, asks the LLM only about what is left |
| Validator | Coverage, citation and consistency checks in code, then an LLM judge |
| Cutover Planner | Waves, dependencies, tests and rollback from the approved mapping |
| LLM gateway | One place for model calls: cache, retry, timeout, token budget |
| RAG search + ingestion | Hybrid search over approved knowledge sources |
| MCP server | Read-only CXone tools; the only holder of CXone tokens |
| Postgres | Inventory, mappings, plans, approvals, checkpoints, audit trail |
| Observability | Time, tokens, cost and errors per run |

## Data flow (happy path)
1. The engineer uploads an export and types the migration goals. The API checks role and file, stores it, queues the job and returns `migration_id`.
2. The Parser builds the inventory and lists anything it could not read.
3. Guardrails mask PII and secrets in names, descriptions, prompt text and goals.
4. The Analyst turns the goals into constraints.
5. The Mapper applies the catalogue. For the rest it searches the knowledge base, reads the target tenant through MCP, and asks the LLM in batches of 20.
6. The Validator checks the mapping. A failed batch gets one retry; after that its items are marked `manual_review`.
7. **Approval 1:** the architect approves, edits or sends back the mapping.
8. The Planner builds the cutover plan from the approved mapping, and code checks it.
9. **Approval 2:** the change manager approves or rejects the plan.
10. Mapping and plan can be exported. Approved LLM mappings are proposed as new catalogue rules for review.

## Deployment
- API and worker are Docker images built and tested by CI (lint, tests, dependency audit, smoke test).
- Container platform with 2+ replicas of the API and of the worker.
- Postgres, Redis and object storage are managed services.
- Secrets in a vault; nothing in images or prompts.
