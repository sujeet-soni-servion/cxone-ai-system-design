# 7. Cost estimate

All figures are planning estimates in USD, checked 2026-12-30. Token volumes are assumptions that no one has measured yet. Recompute with [cost_model.py](cost_model.py).

## 7.1 Volume assumptions

| Item | Value |
|---|---|
| Analyses | 100 a day, 22 working days = 2,200 a month |
| Evaluation runs | 800 analyses a month (8 runs of 100 cases) |
| Follow-up questions | 4 per analysis |
| Revision loop | 30% of analyses |
| Change plan | 40% of analyses |
| Prompt cache | 80% of the cacheable prefix is read; the rest is written |

## 7.2 Tokens per analysis (expected value)

| Step | Tier | Input | of which cacheable | Output |
|---|---|---|---|---|
| Screening and PII | small | 3,000 | 1,000 | 300 |
| Requirement extraction | main | 8,000 | 4,000 | 1,500 |
| Query planning | small | 2,000 | 1,000 | 400 |
| Solution generation | main | 30,000 | 8,000 | 6,000 |
| Validation critic | main | 22,000 | 8,000 | 2,000 |
| Revision (30% x 34,000 / 4,000) | main | 10,200 | 2,400 | 1,200 |
| Change plan (40% x 10,000 / 2,000) | main | 4,000 | 1,600 | 800 |
| Follow-ups (4 x 12,000 / 700) | main | 48,000 | 32,000 | 2,800 |
| Groundedness | small | 20,000 | 2,000 | 500 |
| **Total** | | **147,200** | | **15,500** |

Output includes reasoning tokens, which are billed as output. Live traffic is about 324M input and 34M output tokens a month.

## 7.3 Unit prices (per 1M tokens, EU-resident endpoints)

| Platform and model | Input | Cache read | Cache write | Output | Confidence |
|---|---|---|---|---|---|
| AWS: Claude Sonnet 5.5, EU geo | 2.20 | 0.11 | 2.75 | 11.00 | Derived: list price plus 10% regional premium |
| AWS: Claude Haiku 5.5, EU geo, prompts up to 100K | 0.11 | 0.011 | 0.1375 | 0.55 | Derived, same way |
| Azure: GPT-6.2 Sol, Data Zone | 2.40 | 0.12 | 3.00 | 12.00 | Azure retail price API |
| Azure: GPT-6 Luna, Data Zone | 0.12 | 0.012 | 0.15 | 0.60 | Azure retail price API |
| Google: Gemini 4 Hydrogen, non-global | 1.65 | 0.0825 | 2.06 | 8.25 | Global list price plus 10%; cache write applies from 2027-01-12 |
| Google: Gemini 3.1 Flash-Lite, non-global | 0.275 | 0.0275 | none assumed | 1.65 | Global list price plus 10% |

Sources: [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) (states the 10% regional premium; check [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/) for the billed rate), [Azure retail prices API](https://prices.azure.com/api/retail/prices) (Sweden Central), [Vertex AI pricing](https://cloud.google.com/vertex-ai/generative-ai/pricing).

## 7.4 Model cost

| | AWS | Azure | Google |
|---|---|---|---|
| Per analysis, with caching | $0.34 | $0.37 | $0.26 |
| Per analysis, without caching | $0.43 | $0.47 | $0.33 |
| Live traffic per month | $752 | $820 | $577 |
| Evaluation per month | $273 | $298 | $210 |
| **Model total per month** | **$1,025** | **$1,119** | **$786** |

The models differ in quality and in token counting, so the cheapest column is not automatically the best value. Run the golden set on all candidates and compare cost per accepted design.

Largest items: solution generation (about 35%), follow-up questions (25%), validation critic (17%).

## 7.5 Embeddings and reranking

| Item | Assumption | Monthly cost |
|---|---|---|
| Initial indexing | 20M tokens once | Under $5 one time |
| Refresh and uploads | 5M tokens a month | Under $1 |
| Query embeddings | 2,200 x 8 short queries | Under $1 |
| Reranking | Self-hosted open-source model | Included in compute |

Embedding list prices: Azure text-embedding-3-large Data Zone $0.143 per 1M; Gemini Embedding $0.15 global. The Bedrock price was not verified; about $0.12 is assumed. A managed reranker is an alternative: Bedrock Rerank is listed at $2 per 1,000 queries, about $25-35 a month at this volume.

## 7.6 Other API calls

CXone API calls (about 30 reads per analysis, 70,000 a month) are assumed to be covered by the customer's CXone agreement. Confirm with NiCE.

## 7.7 Infrastructure (one EU cell)

Rough allowances for any of the three clouds. These are **not quotes**; price them in the chosen cloud's calculator.

| Item | Monthly allowance |
|---|---|
| Container compute, 2 zones (API, workers, MCP, executor) | $350 |
| Reranker and parsing compute | $200 |
| PostgreSQL, high availability, pgvector | $400 |
| Redis or queue | $100 |
| Object storage, backups, audit | $50 |
| Gateway, WAF, load balancer, private networking | $200 |
| Vault and keys | $50 |
| Observability | $200 |
| Non-production environment (about 40%) | $600 |
| **Total** | **about $2,150** |

## 7.8 Total and scaling

| | AWS | Azure | Google |
|---|---|---|---|
| Pilot, model plus infrastructure | about $3,200 | about $3,300 | about $2,900 |
| Model cost at 10x volume | $7,500 | $8,200 | $5,800 |
| Model cost at 100x volume | $75,000 | $82,000 | $58,000 |

At pilot scale, infrastructure costs more than tokens. At 10x, tokens dominate. Engineering and support effort are not included and will exceed both.

## 7.9 Cost controls

| Lever | Effect | Note |
|---|---|---|
| Prompt caching with stable prefixes | About 20% of model cost | Already assumed above |
| Small tier for screening, planning, checks | Keeps those steps at 1-3% of model spend | |
| Trim chunks and tenant snapshot | Input is the larger token volume | Watch retrieval recall |
| Route simple follow-ups to the small tier | Up to about 20% | Needs a routing evaluation |
| Batch API for evaluation runs | Up to half the evaluation cost | Not offered for Sonnet 5.5 on Bedrock |
| Cache retrieval results and tenant snapshots | Fewer calls and lower latency | Tenant-scoped keys only |
| Skip the model critic when rules already fail | Avoids wasted calls | Built into validation |
| Per-tenant budgets and alerts | Stops runaway spend | |
