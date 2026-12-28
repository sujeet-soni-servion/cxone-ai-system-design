# CXone Migration Assistant – Requirements

## Problem
Moving a contact centre from a legacy platform to CXone starts with weeks of manual
discovery: reading exports, listing every skill, flow and integration, working out the
CXone equivalent, and planning a cutover. Items get missed and are found after go-live.
The assistant drafts the inventory, mapping and cutover plan. People review and approve.

## Users
| User | What they want |
|---|---|
| Migration engineer | A complete inventory and a first-draft mapping with doc links |
| Solution architect | See parity gaps early and approve the mapping |
| Change manager | A cutover plan with waves, tests and rollback, and the final sign-off |
| Project lead | Status per migration and the count of open gaps |

## Example input
A routing and skills export from a legacy ACD (ZIP of CSV, JSON and XML), plus:
"Insurer, 350 agents, English and French. Move claims first. No change to the toll-free
numbers. No cutover in the last week of a month. Calls are recorded and card payments
must stay PCI compliant."

## Functional requirements
| ID | The system must |
|---|---|
| FR1 | Accept a legacy export (CSV, JSON, XML, or a ZIP of them) and migration goals as text |
| FR2 | Parse the export into an inventory with code, not an LLM; report anything it cannot parse |
| FR3 | Map every inventory item to CXone as `direct`, `partial`, `gap` or `retire`, with a reason |
| FR4 | Use the approved mapping catalogue first; use the LLM only for items it does not cover |
| FR5 | Retrieve CXone knowledge (product docs, runbooks, past migrations) with citations |
| FR6 | Validate: every item mapped exactly once, citations exist, gaps have a reason |
| FR7 | Get the mapping approved: approve, edit items, or send back with comments |
| FR8 | Generate a cutover plan: waves, dependencies, test cases, rollback per wave |
| FR9 | Get the cutover plan approved by a change manager |
| FR10 | Read the target tenant's current config through CXone APIs (read-only, via MCP tools) |
| FR11 | Export the approved mapping and plan as CSV and markdown |
| FR12 | Keep an audit trail: who uploaded, what was generated, who changed and approved |

## Quality targets (non-functional)
| Area | Target |
|---|---|
| Completeness | 100% of parsed items appear in the mapping (enforced by code) |
| Accuracy | ≥ 90% of LLM-proposed mappings accepted unchanged on the eval set; groundedness ≥ 0.8 |
| Latency | Mapping ready < 3 min (p95) for up to 500 items, < 10 min for 2,000 |
| Security | SSO, roles, PII and secrets masked before the LLM, CXone credentials never in prompts |
| Reliability | Retries, timeouts, resume after crash; 99.5% uptime in business hours |
| Cost | Measured per run; estimate in [COST_LATENCY.md](COST_LATENCY.md) |
| Scale | 30 engineers, ~120 runs/month, peaks of 5 at once, up to 2,000 items per run |
| Observability | Every run traced end to end with one request ID |

## Out of scope (v1)
- Writing config to a CXone tenant (read-only; writes come later, behind approval)
- Connecting directly to the legacy platform (files are uploaded by a person)
- Migrating historical recordings or reporting data
- Recording new audio prompts, or pricing and licence quotes

## Assumptions and open questions
- Which legacy platforms get a parser first? (One parser per export format.)
- Who owns and reviews the mapping catalogue?
- Can CXone docs and past project files be indexed (licence, customer permission)?
- Which LLM provider is approved for customer data?
- Is a read-only API user available per target tenant?
