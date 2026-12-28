# System Design Notes: CXone Migration Assistant

## What I designed
An internal tool that takes a legacy contact centre export and migration goals, builds a
full inventory, maps each item to CXone, shows the gaps, and drafts a cutover plan with
waves, tests and rollback. An architect approves the mapping and a change manager
approves the plan.

This is a design only. Nothing has been built, and the numbers are estimates.

## How it works
1. Code parses the export into typed items. No LLM touches this step.
2. Guardrails mask PII and secrets.
3. A small model turns the goals into constraints.
4. The approved catalogue maps the common items. A large model maps the rest, in batches, with citations.
5. Code checks every item is mapped exactly once; a small model judges the LLM's mappings.
6. The architect approves or edits the mapping.
7. Code orders the waves; a large model writes tests, rollback and risks.
8. The change manager approves the plan.

Diagrams: `diagrams/hld.png`, `diagrams/workflow.png`, `diagrams/sequence.png`.

## Key numbers
| | |
|---|---|
| Latency (400 items, to first review) | ~28 s typical, ~64 s p95 (target < 3 min) |
| Tokens per typical run | ~71.5k in, ~21.8k out |
| LLM cost | ~$0.034 per run, ~$4/month at 120 runs (prices unverified) |
| Total cost | ~$260–525/month, ~$7–13 per migration |
| Threats covered | 14 |

## Main ideas
- Let code do what must be exact (parsing, coverage, ordering) and the model do what needs judgement (mapping the unusual, writing tests).
- A catalogue turns each approved migration into cheaper, more consistent work next time.
- For a migration, a missing item is worse than a wrong one: a wrong one can be seen in review.
- Human review is the real bottleneck, so the UI should put risky items first.

## Open points
- Choose the first legacy platform and get a real sample export.
- Name an owner for the mapping catalogue.
- Confirm the approved LLM provider and current prices.
- Match the MCP tools to real CXone APIs and get a read-only API user.
- Build an eval set from past migrations to check the 90% accuracy target.
