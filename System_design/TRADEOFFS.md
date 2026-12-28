# CXone Migration Assistant – Architecture Trade-offs

Each decision: what we chose, what we gave up, and when we'd change our mind.

| # | Decision | Chosen | Alternative | Why | What it costs us | Revisit when |
|---|---|---|---|---|---|---|
| D1 | Reading the export | Code parsers per platform | Give the raw files to the LLM | Complete, repeatable, cheap, testable | A parser to write for each platform | Formats become too varied to maintain |
| D2 | Mapping | Catalogue first, LLM for the rest | LLM for every item | Consistent answers; knowledge builds up | Someone must own the rules | Catalogue upkeep outweighs its savings |
| D3 | Completeness | Code checks exactly-once coverage | Trust the LLM and reviewer | A missed item is an outage | Strict schema, more retries | – |
| D4 | Workflow | Fixed LangGraph graph | Autonomous agent | Predictable, auditable, easy to pause | Less flexible | Exports need exploratory analysis |
| D5 | Approvals | Two gates | One gate at the end | Planning from a wrong mapping wastes work; different owners | Slower, two people needed | Edit rate stays near zero |
| D6 | Checkpoints | Postgres | Redis | Runs wait days; state must be durable | Slightly slower writes | – |
| D7 | Execution | Job queue and workers | Run inside the API process | Long batch jobs; controls LLM concurrency | One more moving part | – |
| D8 | Wave ordering | Code, from dependencies and constraints | LLM decides the order | Order must never break a dependency | Less nuanced grouping | Reviewers often reorder waves |
| D9 | Failure handling | `manual_review` per batch | Fail the whole run | One bad batch should not lose the rest | A human must finish those items | The rate goes above 5% |
| D10 | Vector store | pgvector | Dedicated vector DB | One database to run and secure | Slower at very large scale | Millions of chunks |
| D11 | Tenant access | Read-only | Apply config automatically | Cannot break a live centre | Engineers apply changes by hand | Plans are reliably accepted; add writes behind approval |
| D12 | LLM provider | Hosted open models behind a gateway | Self-hosted | No GPUs to run | Masked customer data leaves our network | Policy requires data to stay in-house |

## Overall balance
| Quality | Where we landed |
|---|---|
| Completeness | Highest priority: enforced by code |
| Accuracy | High: catalogue, citations, judge, two approvals |
| Security | High: masking, read-only tools, vault, audit |
| Latency | Relaxed: minutes are fine, review takes longer |
| Cost | Low; infrastructure dominates |
| Complexity | Higher than a one-shot planner: parsers, catalogue, queue |

## What v2 could add
- Generate draft Studio scripts from approved flow mappings.
- Write actions to CXone through MCP, each approved by a human.
- Post-cutover comparison of the live tenant against the approved mapping.
- More legacy platform parsers.
