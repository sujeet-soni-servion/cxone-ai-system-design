# 1. Requirement analysis

## 1.1 Problem

Turning a customer's business requirements into a CXone configuration takes expert time: reading documentation, mapping needs to features, writing a design, checking it, and configuring the tenant. The assistant shortens that path while a human stays accountable for every change.

## 1.2 Users and expectations

| Persona | Scope of access | Expects |
|---|---|---|
| Implementation consultant | Tenants they are assigned to | Fast, cited design drafts; reuse across projects; change plans they can review |
| Customer CXone admin | Own tenant only | Plain-language guidance; no surprise changes; clear approval step |
| Approver (lead consultant or customer admin) | Change plans for their tenant | A readable diff, risk level, rollback plan |
| Knowledge manager | Knowledge sources | Add a new source type without code changes to the agents |
| Platform operator | Infrastructure, not customer content | Dashboards, alerts, cost per tenant |
| Security / DPO | Audit records | Proof of who approved what, data location, deletion on request |

## 1.3 Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR1 | Accept requirements as free text or uploaded documents (BRD, call-flow description, spreadsheet) | Must |
| FR2 | Extract structured requirements, show them back, ask about gaps and contradictions | Must |
| FR3 | Retrieve knowledge relevant to the requirement, filtered by tenant and product version | Must |
| FR4 | Generate an implementation recommendation: features, configuration objects, call flow, dependencies, effort, risks | Must |
| FR5 | Cite the source passage for each product claim | Must |
| FR6 | Validate the recommendation against rules and the tenant's current configuration | Must |
| FR7 | Produce a change plan showing before and after values | Must |
| FR8 | Require human approval before any write | Must |
| FR9 | Apply approved changes, verify them, and roll back on failure | Must |
| FR10 | Answer follow-up questions in the same project | Should |
| FR11 | Register new knowledge source types through a connector interface | Must |
| FR12 | Export the design as a document | Should |
| FR13 | Record feedback on recommendations and feed it into evaluation | Should |

## 1.4 Non-functional requirements

Targets are proposals to agree and then measure.

| Area | Target |
|---|---|
| Latency | First token of a chat answer within 3 s (p95); full analysis within 5 min (p95) with visible progress |
| Availability | 99.5% monthly for the assistant; CXone and LLM outages degrade features rather than lose work |
| Scale | 100 analyses a day, 20 concurrent; design holds to 100x by adding replicas and quota |
| Isolation | No tenant can read another tenant's data, including through retrieval or caches |
| Residency | A tenant is pinned to one region; its content, embeddings, logs and model calls stay there |
| Portability | Model provider and cloud are swappable through configuration and adapters |
| Auditability | Every tool call, approval and write is recorded and tamper-evident |
| Quality | At least 90% of cited claims supported by the cited passage on the golden set; zero writes without approval |

## 1.5 System capabilities

1. Requirement understanding
2. Knowledge ingestion and hybrid retrieval
3. Solution generation with citations
4. Deterministic and model-based validation
5. Change planning, approval, execution and rollback
6. Tenant, identity and policy management
7. Observability, cost tracking and evaluation

## 1.6 Out of scope for the pilot

- Voice interaction and real-time agent assist
- Writes that delete objects or move phone numbers
- Autonomous changes without approval
- Fine-tuning models on customer data
- PCI DSS and HIPAA certification (not requested; card and health data are blocked or masked at intake)

## 1.7 Assumptions

- Customers agree to their configuration being read through an API credential they issue.
- CXone API coverage for writes is partial; the assistant produces manual steps for the rest.
- Users authenticate through an existing identity provider using OpenID Connect or SAML.
