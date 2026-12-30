# CXone Implementation Assistant: design pack

An AI assistant that takes business requirements, retrieves CXone technical knowledge, proposes an implementation, validates it, and applies it to a CXone tenant only after human approval.

Status: **design proposal**, dated 2026-12-30. Nothing here has been built or measured.

## Documents

| # | Document | Covers |
|---|---|---|
| 1 | [Requirement analysis](01-requirements.md) | Users, functional and non-functional requirements, scope |
| 2 | [High-level design](02-hld.md) | Components, AI system architecture, RAG, data flow, deployment |
| 3 | [Low-level design](03-lld.md) | Agents, workflow state, APIs, data model, MCP tool contracts |
| 4 | [Sequence diagrams](04-sequence.md) | Requirement to approval to apply, plus ingestion |
| 5 | [Threat model](05-threat-model.md) | Trust boundaries, threats, controls, GDPR |
| 6 | [Reliability design](06-reliability.md) | Timeouts, retries, fallbacks, observability |
| 7 | [Cost estimate](07-cost.md) | Token, model and infrastructure assumptions for three clouds |
| 8 | [Latency analysis](08-latency.md) | Latency budget, bottlenecks, optimisations |
| 9 | [Trade-off notes](09-tradeoffs.md) | Design decisions and what they cost |

## Agreed inputs

| Topic | Decision |
|---|---|
| Users | Internal implementation consultants and customer CXone admins |
| CXone actions | Read tenant configuration, propose, write only after human approval |
| LLM and cloud | Must work with any; costed on AWS, Azure and Google Cloud |
| Knowledge | Flexible: product help, API reference, release notes and further source types |
| Scale | Pilot: about 50 users, 10 tenants, 100 analyses a day |
| Compliance | GDPR and data residency |

## Open items to confirm before build

| # | Item | Why it matters |
|---|---|---|
| 1 | Which CXone APIs can write each configuration object in your tenants and regions | Decides what "apply" can automate; the rest becomes a manual runbook step |
| 2 | Licence terms for indexing CXone product help and API documentation | Ingestion may need NiCE permission |
| 3 | Which CXone regions and sovereign clouds customers use | Decides which regional cells are needed |
| 4 | Whether a sandbox tenant exists per customer | Apply-to-sandbox-first is recommended and depends on it |
| 5 | EU availability and price of the chosen models at build time | Model line-ups change monthly |

## Diagram images

Each diagram is also exported to [diagrams/](diagrams/) as a PNG with its Mermaid source. The Mermaid blocks in the documents are the master copy; re-export the images after changing one.

| Image | From |
|---|---|
| [System architecture](diagrams/system-architecture.png) | High-level design |
| [AI system architecture](diagrams/ai-system-architecture.png) | High-level design |
| [RAG pipeline](diagrams/rag-pipeline.png) | High-level design |
| [Deployment](diagrams/deployment.png) | High-level design |
| [Workflow state](diagrams/workflow-state.png) | Low-level design |
| [Sequence: requirement to apply](diagrams/sequence-requirement-to-apply.png) | Sequence diagrams |
| [Sequence: ingestion](diagrams/sequence-ingestion.png) | Sequence diagrams |
| [Threat data flow](diagrams/threat-data-flow.png) | Threat model |
