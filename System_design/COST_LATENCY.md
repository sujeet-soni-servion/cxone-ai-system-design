# CXone Migration Assistant – Cost and Latency

All figures are design estimates. Nothing has been built or measured.

## Part 1: Cost

### Usage assumptions
| Item | Assumption |
|---|---|
| Users | 30 engineers |
| Volume | 40 migrations/month × 3 runs each = 120 runs/month |
| Typical run | 400 inventory items; catalogue covers 70%, so 120 go to the LLM = 6 batches of 20 |
| Retries | 25% of mapper batches (1.5 batches per run on average) |
| Embeddings | Local model (all-MiniLM-L6-v2), no API cost |
| Prices per 1M tokens | gpt-oss-20b: $0.17 in / $0.36 out; gpt-oss-120b: $0.33 in / $0.71 out |

The prices are the ones quoted in the reference design. They were **not verified** against
[groq.com/pricing](https://groq.com/pricing); check them before using these totals.

### Tokens per typical run
| Call | Model | Input | Output (incl. reasoning) |
|---|---|---|---|
| Goals Analyst | 20b | 2,000 | 800 |
| Mapper, 6 batches | 120b | 30,000 | 12,000 |
| Judge, 6 batches | 20b | 24,000 | 3,000 |
| Mapper retries | 120b | 7,500 | 3,000 |
| Cutover Planner | 120b | 8,000 | 3,000 |
| **Total** | | **71,500** | **21,800** |

Re-judging retried batches adds about 8% more judge tokens; it does not change the totals
below in any meaningful way.

### LLM cost
| | Per run | Per month (120 runs) |
|---|---|---|
| Mixed models, as designed | ~$0.034 | ~$4 |
| 120b for every call | ~$0.039 | ~$5 |
| 10× safety margin | ~$0.34 | ~$40 |

### Infrastructure (monthly, rough ranges)
| Item | Cost |
|---|---|
| Containers: API ×2, worker ×2, MCP ×1 | $150–250 |
| Postgres with pgvector | $50–100 |
| Redis (queue, rate limits, cache) | $30–50 |
| Object storage | $5–10 |
| Observability (Langfuse) | $0–60 |
| Vault, logs, backups | $20–50 |
| **Total** | **$255–520** |

### Total
- **~$260–525 per month**, or **~$7–13 per migration** (40 a month).
- LLM tokens are about 1–2% of the cost; infrastructure is almost all of it.
- For comparison, one saved day of manual discovery is worth far more than one migration's cost.

### How we keep cost down
- Code parses the export and applies the catalogue, so most items cost no tokens.
- Small model for extraction and judging, large model for mapping and planning.
- Cache each item mapping; a re-run pays only for changed items.
- Token budget of 500k per run; stop and flag if exceeded.
- Scale workers down outside business hours.

### Limits to plan for
- A typical run is ~93k tokens in under a minute. Five at once is ~470k tokens, which needs a paid tier with a matching tokens-per-minute limit. The queue caps concurrency to stay under it.
- A 2,000-item run has 30 batches, about 350k tokens, inside the 500k budget.

## Part 2: Latency

### Target
Mapping ready < 3 min (p95) for up to 500 items, < 10 min for 2,000. The cutover plan
comes after approval, so it has its own target of < 30 s.

### Where the time goes (400 items, up to the first approval)
| Stage | Typical | p95 | Notes |
|---|---|---|---|
| Queue + parse + masking | 2 s | 5 s | Longer if the queue is busy |
| Goals Analyst | 2 s | 4 s | |
| Catalogue match | 3 s | 5 s | Database work |
| Retrieval + tenant config (parallel) | 4 s | 10 s | CXone API is the slower side |
| Mapper: 6 batches, 3 at a time | 12 s | 20 s | Two rounds; **biggest cost** |
| Judge: two rounds | 4 s | 8 s | |
| Retries | – | 10 s | Only when a batch fails |
| Output check + save | 1 s | 2 s | |
| **Total** | **~28 s** | **~64 s** | Well inside 3 min |

For 2,000 items (30 batches, 10 rounds) the estimate is about 1.5–2 min typical and about
4 min p95, inside the 10 min target. Rate limits, not model speed, are the likely cause
of a miss.

The wait that really matters is human review, which takes hours or days. Speed work
matters less than making review quick: sort `gap`, `partial` and `manual_review` first.

### Optimisations
| Optimisation | Saves | Cost of doing it |
|---|---|---|
| Grow the catalogue from approved mappings | Fewer LLM batches, fewer retries | Review effort per rule |
| Run batches in parallel | Cuts mapper time about 3× | Hits rate limits sooner |
| Group items of one type per batch | Better reuse of retrieved chunks | Slightly more code |
| Cache item mappings and tenant config (15 min) | Most of a re-run | Invalidate on catalogue or doc change |
| Warm the embedding model at startup | Removes a cold start | Small |
| Show results batch by batch | Review can start early | More UI work |

### How we measure it
- One trace per run with time and tokens per node and per batch.
- Dashboard: p50/p95 per stage, retry rate, catalogue coverage, `manual_review` rate, edit rate at review, 429 count.
- Alert if p95 exceeds target, or if the edit rate at review rises above 10%.
