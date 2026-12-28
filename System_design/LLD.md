# CXone Migration Assistant – Low-Level Design

## 1. API (FastAPI)

| Method | Path | Who | What it does |
|---|---|---|---|
| POST | /migrations | engineer | Upload export and goals → queues the run, returns `migration_id` |
| GET | /migrations/{id} | all roles | Status, counts, gaps, plan |
| GET | /migrations/{id}/events | engineer | Live progress (server-sent events) |
| GET | /migrations/{id}/mapping | engineer, architect | Paged mapping, filter by parity or type |
| POST | /migrations/{id}/mapping/decision | architect | Approve / edit / send back |
| POST | /migrations/{id}/plan/decision | change manager | Approve / request changes / reject |
| GET | /migrations/{id}/export | all roles | CSV and markdown of approved results |
| GET | /migrations?status= | project lead | List by status |
| GET | /health, /ready | platform | Liveness and readiness |

Request:
```
POST /migrations   (multipart/form-data)
customer   = "Contoso Insurance"
tenant_id  = "contoso-target"
platform   = "legacy-acd-v1"
goals      = "Move claims first. Keep toll-free numbers. No month-end cutover."
export     = contoso_export.zip
```
Rules: file ≤ 20 MB (≤ 100 MB unpacked), only `.csv .json .xml` inside a ZIP, goals
20–4,000 chars, at most 2,000 items, unknown fields rejected (422), request ID on every
response, 5 runs per user per hour.

## 2. Data structures (Pydantic)

```python
class Item(BaseModel):                      # Export Parser output
    id: str                                 # stable: type + legacy id
    type: Literal["skill", "queue", "flow", "ivr_menu", "prompt",
                  "integration", "schedule", "report"]
    name: str
    attributes: dict[str, str]
    depends_on: list[str]                   # other item ids
    source_ref: str                         # file and line, for tracing back

class Constraints(BaseModel):               # Goals Analyst output
    priority_order: list[str]
    blackout_windows: list[str]
    must_keep: list[str]                    # e.g. "toll-free numbers"
    compliance: list[str]
    open_questions: list[str]

class Mapping(BaseModel):                   # one per Item
    item_id: str
    parity: Literal["direct", "partial", "gap", "retire", "manual_review"]
    cxone_feature: str | None
    reason: str
    citations: list[str]                    # doc id + section, or catalogue rule id
    source: Literal["catalogue", "llm", "human"]

class Wave(BaseModel):
    order: int
    item_ids: list[str]
    tests: list[str]
    rollback: str
    earliest_start: str | None

class CutoverPlan(BaseModel):               # Cutover Planner output
    summary: str
    waves: list[Wave]
    risks: list[str]

class Validation(BaseModel):
    passed: bool
    failed_item_ids: list[str]
    problems: list[str]

class Decision(BaseModel):
    action: Literal["approve", "edit", "send_back", "reject"]
    comment: str = ""
    edits: list[Mapping] = []
    version: int                            # rejects a decision on a stale draft
```

Database (Postgres):

| Table | Key columns |
|---|---|
| migrations | id, customer, tenant_id, platform, status, version, constraints_json, created_by, created_at |
| items | migration_id, item_id, type, name, attributes_json, source_ref |
| mappings | migration_id, item_id, version, parity, cxone_feature, reason, citations, source |
| plans | migration_id, version, plan_json |
| decisions | id, migration_id, stage, action, comment, decided_by, decided_at |
| catalogue_rules | id, platform, match, parity, cxone_feature, version, approved_by |
| audit_log | id, migration_id, request_id, event, actor, at |
| documents | id, source, title, version, indexed_at |

Status:
`queued → parsing → analysing → mapping → validating → mapping_review → planning → plan_review → approved | rejected | failed`

## 3. Steps and agents

| Step | Input | Output | LLM? | Notes |
|---|---|---|---|---|
| Export Parser | export files | items, parse errors | no | XML parsed with external entities off |
| Goals Analyst | masked goals | Constraints | gpt-oss-20b, temperature 0 | Open questions if unclear |
| Mapper: catalogue | items | mappings | no | Exact rule match on platform, type and attributes |
| Mapper: LLM | unmatched items, chunks, tenant config | mappings | gpt-oss-120b | Batches of 20, 3 batches in parallel, top 8 chunks per batch |
| Validator | items, mappings, chunks | Validation | rules first, gpt-oss-20b judge second | Judge checks only LLM-made mappings |
| Cutover Planner | approved mappings, constraints, dependencies | CutoverPlan | gpt-oss-120b | Waves are ordered by code; the model writes tests, rollback and risks |

Validator rules (code, no LLM):
1. Every item has exactly one mapping, and no mapping refers to an unknown item.
2. `direct` and `partial` name a CXone feature and cite a source that was actually retrieved, or a catalogue rule.
3. `partial`, `gap` and `retire` have a non-empty reason.

Plan rules (code): every item that is not `retire` is in exactly one wave; no item is
scheduled before something it depends on; every wave has tests and a rollback; no wave
falls in a blackout window.

## 4. MCP tools (CXone, read-only in v1)

| Tool | Input | Returns |
|---|---|---|
| list_skills | tenant_id | skills: id, name, media type |
| list_teams | tenant_id | teams and agent counts |
| list_scripts | tenant_id | Studio script names, last modified |
| list_points_of_contact | tenant_id | numbers and channels already set up |
| search_docs | query, k | doc chunks with ids (wraps RAG) |

Rules: only the Mapper may call tenant tools, arguments validated by schema, tenant must
match the migration's tenant, token fetched from the vault by the MCP server only, every
call logged with the request ID. The tool names are this design's own, not CXone API
names; each must be matched to real CXone endpoints before building.

## 5. Workflow (LangGraph)

![Workflow diagram](diagrams/workflow.png)

Mermaid source (renders on GitHub):

```mermaid
stateDiagram-v2
    [*] --> parse
    parse --> failed: nothing readable
    parse --> analyse
    analyse --> map
    map --> validate
    validate --> map: failed batches, first retry
    validate --> mark_manual: failed again
    validate --> mapping_review: passed
    mark_manual --> mapping_review
    mapping_review --> validate: edited
    mapping_review --> map: sent back
    mapping_review --> plan: approved
    plan --> check_plan
    check_plan --> plan: failed, first retry
    check_plan --> template_plan: failed again
    check_plan --> plan_review: passed
    template_plan --> plan_review
    plan_review --> plan: changes requested
    plan_review --> [*]: approved or rejected
    failed --> [*]
```

State:
```python
class State(TypedDict):
    migration_id: str
    request_id: str
    version: int
    goals: str                        # masked
    constraints: Constraints | None
    items: list[Item]
    mappings: dict[str, Mapping]      # keyed by item_id, so a retry replaces
    tenant_config: dict
    plan: CutoverPlan | None
    validation: Validation | None
    retries: dict[str, int]           # per batch and for the plan
    tokens_used: int
    errors: list[dict]
    status: str
```

- **Checkpoints** go to Postgres after every node and every batch, so a crash or a week-long approval wait resumes exactly.
- **Approvals** use LangGraph `interrupt`; the run resumes when a decision arrives.
- **Edits** are re-checked by the rules only; a human-made mapping is marked `source="human"` and not judged by the LLM.
- **Send back** remaps only the items named in the comment or selected in the UI.
- **Fallbacks:** a batch that fails twice becomes `manual_review`; a plan that fails twice is replaced by a code-built template with one wave per priority group and blank tests to fill in. A plan with blank tests cannot be approved.

## 6. Reliability per call

| Call | Timeout | Retries | On failure |
|---|---|---|---|
| LLM | 60 s | 3, backoff 1/2/4 s, honour retry-after | batch → `manual_review` |
| Vector search | 5 s | 1 | keyword search only |
| CXone API (MCP) | 10 s | 2 | continue without tenant config, flag it on the mapping |
| Object storage | 10 s | 2 | run fails, can be restarted |
| Postgres | 3 s | 2 | stop the run; resume from the last checkpoint |

Reuse: each LLM mapping is cached under item fingerprint + catalogue version + doc
version, so a re-run after a small change only pays for what changed. Only validated
results are cached, and the cache is kept per customer.
