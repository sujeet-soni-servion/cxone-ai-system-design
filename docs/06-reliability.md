# 6. Reliability design

## 6.1 Timeouts and retries

Starting values, to tune from measurements. Retries use exponential backoff with jitter and honour `Retry-After`.

| Call | Timeout | Retries | Notes |
|---|---|---|---|
| Model, small tier | 20 s | 2 | |
| Model, main tier | 30 s to first token, 30 s stall, 300 s total | 2 | Streaming; retry discards partial output |
| Embedding | 10 s | 3 | |
| Knowledge search and rerank | 5 s | 2 | |
| CXone read | 10 s | 3 | Per-tenant throttle |
| CXone write | 30 s | 0 blind retries | Read the object first to learn whether it applied, then retry at most once |
| Whole analysis | 10 min | resumable | Resume from last checkpoint |

Retry only timeouts, 429 and 5xx. Never retry other 4xx errors, policy denials or content refusals.

## 6.2 Fallbacks

| Failure | Behaviour |
|---|---|
| Primary model throttled or down | Circuit breaker routes to another approved model **in the same region**; the run records which was used |
| No in-region model available | Queue the run and tell the user. Never fail over to another region |
| Model refusal or invalid structured output | One repair attempt, then an approved fallback model, then surface the error |
| Reranker down | Use fused search order; mark result "reduced ranking" |
| Vector search down | Keyword search only, with a warning |
| No relevant knowledge | Say so; do not answer from model memory |
| CXone read down | Produce a design from documentation, marked "not checked against tenant"; no change plan |
| CXone write fails midway | Stop, roll back completed steps; if rollback fails, state `ManualAction`, page operator, lock further writes for the tenant |
| Worker crash | Another worker resumes from checkpoint; idempotency keys prevent duplicate writes |
| Queue backlog | Autoscale on depth; show queue position |

Fallback models must pass the same evaluation set before they are approved.

## 6.3 Availability and recovery

| Item | Target |
|---|---|
| Services | At least 2 replicas across 2 zones |
| Database | Managed high availability, point-in-time recovery |
| Recovery point / time | 5 minutes / 4 hours |
| Knowledge index | Rebuildable from the object store |
| Releases | Canary for code, prompts and models, gated by evaluation, one-step rollback |

## 6.4 Observability

One trace per run, propagated through API, orchestrator, model gateway, MCP tools and executor.

| Signal | Examples | Alert |
|---|---|---|
| Latency | Per node, time to first token | p95 over budget for 15 min |
| Errors | Model, tool, CXone error rates; breaker state | Over 5% for 10 min |
| Cost | Tokens and cost per run and tenant; cache hit rate | Daily spend 50% above forecast; cache hit rate below 50% |
| Quality | Groundedness, validation failure rate, revision rate, user feedback, approval rejection rate | Weekly trend drop |
| Safety | Injection flags, denied calls, drift aborts, rollbacks | Any cross-tenant denial or rollback |

Traces store prompt versions, chunk ids and token counts. Prompt and response text is stored masked, in region, with short retention.

## 6.5 Evaluation

- **Golden set:** about 100 requirement cases with expected features and objects, reviewed by senior consultants.
- **Offline metrics:** retrieval recall at 12, requirement coverage, citation support, schema validity, unsafe-plan rate.
- **Gate:** a change to a prompt, model, chunking or index ships only if no metric regresses beyond an agreed margin.
- **Online:** sample runs for human scoring every week.
