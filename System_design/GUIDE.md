# System Design: CXone Migration Assistant

Goal: design (not build) an AI assistant that reads a legacy contact centre export
(skills, routing flows, IVR menus, integrations), maps every item to CXone, flags what
does not carry over, and drafts a cutover plan that humans approve.

It follows the structure of the [System_design reference](https://github.com/neeteshser/fde-first-repo/tree/main/System_design)
with a different problem: migrating an existing contact centre instead of planning a
new one from free text.

## What is different from the reference

| Area | Reference: Implementation Assistant | This design: Migration Assistant |
|---|---|---|
| Input | Requirements text | Legacy export files plus migration goals |
| First step | LLM extracts a spec | Code parses the export into an inventory, no LLM |
| Mapping | LLM writes a plan from retrieved docs | Approved mapping catalogue first, LLM only for what it does not cover |
| Key check | Every step cited | Every legacy item accounted for exactly once, plus citations |
| Approvals | One (architect) | Two: mapping (architect), then cutover plan (change manager) |
| Waiting time | Request in seconds | Batched job in minutes, approvals can take days |
| Checkpoints | Redis | Postgres, because a paused run must survive for days |

## Files

| File | Step | What's in it |
|---|---|---|
| [REQUIREMENTS.md](REQUIREMENTS.md) | 1 | Users, what it must do, quality targets, scope |
| [HLD.md](HLD.md) | 2 | Architecture diagram, components, data flow |
| [LLD.md](LLD.md) | 3 | APIs, data structures, agents, tools, workflow logic |
| [SEQUENCE.md](SEQUENCE.md) | 4 | End-to-end sequence diagram |
| [THREAT_MODEL.md](THREAT_MODEL.md) | 5 | Risks and controls |
| [COST_LATENCY.md](COST_LATENCY.md) | 6–7 | Token and cost estimate, latency budget, optimisations |
| [TRADEOFFS.md](TRADEOFFS.md) | 8 | Design decisions and why |
| [DESIGN_NOTES.md](DESIGN_NOTES.md) | – | Summary of the whole design |

Diagrams are Mermaid: they render on GitHub and in a Mermaid-capable markdown preview.
