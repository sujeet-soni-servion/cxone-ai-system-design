# 9. Architecture trade-off notes

| # | Decision | Alternative | Why this | What it costs | Revisit when |
|---|---|---|---|---|---|
| D1 | Fixed LangGraph workflow with model steps | Free-roaming multi-agent system | Predictable, testable, bounded cost, clear approval points | Less flexible for unusual requests | Many requests fall outside the flow |
| D2 | No write tools for any model; deterministic executor | Agent calls write tools with a confirmation | Injection cannot cause a write by itself | More code; every object type needs a typed change | Do not relax |
| D3 | Human approval for every write | Auto-apply low-risk changes | Live contact centres; trust not yet earned | Slower; approver fatigue | Months of clean history for a change type |
| D4 | Portable stack behind adapters | All-in on one cloud's managed agent and RAG services | Meets the any-LLM, any-cloud requirement | More to operate; lags new managed features; lowest common denominator | One cloud becomes the settled standard |
| D5 | Model gateway with tiers | Direct SDK calls | Swap, fall back, meter in one place | Extra hop; provider features such as caching need per-adapter code | |
| D6 | PostgreSQL with pgvector for vectors and data | Dedicated search service | One store, row-level security, enough for pilot volume | Weaker keyword ranking and scaling | Millions of chunks or recall targets missed |
| D7 | Hybrid search plus rerank | Vector search only | CXone terms and API names need exact matching | About a second and a reranker to run | |
| D8 | RAG with citations | Fine-tuned model | Docs change often; answers stay traceable and erasable | Retrieval quality limits answer quality | |
| D9 | Regional cells | One global deployment | Residency and smaller failure impact | Duplicate infrastructure per region | |
| D10 | Shared platform with logical tenant isolation | Deployment per customer | Much cheaper at pilot and mid scale | Relies on correct enforcement and testing | A customer requires dedicated infrastructure |
| D11 | Rules plus model critic | Model critic only, or rules only | Rules are exact; the critic catches design weaknesses | Two things to maintain; extra latency and about 17% of model cost | |
| D12 | Asynchronous runs with streaming | Synchronous request | Analyses take minutes | Queue and state handling | |
| D13 | Two MCP servers, read and write | One server | Network and identity separation | One more deployment | |
| D14 | Same-region fallback only | Cross-region fallback for uptime | GDPR | Lower availability during a regional model outage | Customer contract allows it |

## Balancing the qualities

| Quality | Favoured by | Traded against |
|---|---|---|
| Accuracy | Rerank, critic, citations, revision loop | Latency, cost |
| Security | D2, D3, D13, masking | Speed of delivery, convenience |
| Scalability | Stateless workers, queue, checkpoints | Complexity |
| Performance | Parallel steps, caching, streaming | Complexity, staleness |
| Cost | Tiering, caching, shared platform | Some accuracy on small-tier steps |
| Simplicity | One database, fixed workflow | Headroom at large scale |

## Suggested delivery phases

| Phase | Scope | Exit criterion |
|---|---|---|
| 1. Advisor | Intake, RAG, design with citations, evaluation set | Consultants accept most designs with minor edits |
| 2. Tenant-aware | Read-only CXone, validation against real configuration | Isolation tests and DPIA complete |
| 3. Apply in sandbox | Plans, approval, executor, rollback | Rollback drills pass |
| 4. Apply in production | Low-risk object types first | Agreed period without incidents |
