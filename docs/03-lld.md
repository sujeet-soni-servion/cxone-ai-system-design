# 3. Low-level design

## 3.1 Agent and step responsibilities

| Node | Type | Input to output | Tools | Guardrails |
|---|---|---|---|---|
| `screen` | small model + rules | Raw input to masked input, risk flags | none | Size, type, malware scan; block card numbers |
| `analyze_requirements` | agent (main) | Masked input to `RequirementSet` | none | Schema output; at most 3 clarification rounds |
| `plan_queries` | small model | Requirements to search queries | none | Max 8 queries |
| `retrieve` | code | Queries to `ContextPack` | `kb.search`, `kb.get_document` | Tenant filter set by server |
| `read_tenant` | code | Object types to `TenantSnapshot` | `cxone.list`, `cxone.get` | Read credential only |
| `design` | agent (main) | Requirements, context, snapshot to `Recommendation` | `kb.search` (max 4 extra calls) | Every product claim cites a chunk id |
| `validate` | code, then main model | Recommendation to `ValidationReport` | none | Deterministic failures cannot be overridden by the model |
| `review_design` | human | Accept, edit or comment | none | Graph interrupt |
| `plan_changes` | agent (main) | Recommendation and snapshot to `ChangePlan` | `cxone.get`, `cxone.validate` | Only allowed operations and object types |
| `approve` | human | Signed `Approval` | none | Graph interrupt; policy in 3.6 |
| `execute` | code, no model | Approved plan to `ExecutionResult` | `cxone.apply`, `cxone.rollback` | Hash check, drift check, idempotency |
| `verify` | code | Re-read and compare | `cxone.get` | Roll back on mismatch |

## 3.2 Workflow state

```mermaid
stateDiagram-v2
  [*] --> Screening
  Screening --> Rejected: blocked content
  Screening --> Analyzing
  Analyzing --> NeedsInput: gaps
  NeedsInput --> Analyzing
  Analyzing --> Retrieving
  Retrieving --> Designing
  Designing --> Validating
  Validating --> Designing: fail, under 2 revisions
  Validating --> DesignReview: pass, or limit reached with findings shown
  DesignReview --> Designing: changes requested
  DesignReview --> Completed: advice only
  DesignReview --> Planning
  Planning --> AwaitingApproval
  AwaitingApproval --> Planning: rejected with reason
  AwaitingApproval --> Expired: 72 h
  AwaitingApproval --> Executing: approved
  Executing --> Verifying
  Verifying --> Completed: match
  Verifying --> RolledBack: mismatch
  Executing --> RolledBack: error
  RolledBack --> ManualAction: rollback incomplete
```

```python
class RunState(TypedDict):
    run_id: str
    tenant_id: str               # set by the API from the session, never by a model
    user_id: str
    input_refs: list[str]        # object-store keys, not raw content
    requirements: RequirementSet | None
    open_questions: list[str]
    context: ContextPack | None
    snapshot: TenantSnapshot | None
    recommendation: Recommendation | None
    validation: ValidationReport | None
    revision_count: int
    plan_id: str | None
    status: RunStatus
    usage: TokenUsage            # enforced against the per-run budget
```

Checkpoints are written to PostgreSQL after every node, so a restarted worker resumes and a human pause can last days without holding compute. A node that resumes after an interrupt runs again from its start, so nothing with side effects sits before an interrupt.

## 3.3 Data structures

```python
class Requirement(BaseModel):
    id: str
    category: Literal["routing", "ivr", "channel", "hours", "reporting", "integration", "compliance", "other"]
    statement: str
    priority: Literal["must", "should", "could"]
    source_span: str             # where the user said it
    ambiguity: str | None

class Citation(BaseModel):
    chunk_id: str
    quote: str                   # must occur in the chunk; checked by code

class RecommendationItem(BaseModel):
    requirement_ids: list[str]
    feature: str
    config_objects: list[ConfigObject]
    rationale: str
    citations: list[Citation]
    confidence: Literal["high", "medium", "low"]
    assumptions: list[str]

class Change(BaseModel):
    seq: int
    op: Literal["create", "update"]          # no delete in the pilot
    object_type: str
    object_id: str | None
    before: dict | None
    after: dict
    depends_on: list[int]
    risk: Literal["low", "medium", "high"]   # assigned by policy code, not the model
    rollback: dict

class ChangePlan(BaseModel):
    plan_id: str
    tenant_id: str
    environment: Literal["sandbox", "production"]
    snapshot_etag: str
    changes: list[Change]
    manual_steps: list[str]
    plan_hash: str               # SHA-256 of the canonical JSON
```

## 3.4 Database schema

Every tenant table carries `tenant_id` with a row-level security policy.

| Table | Key columns |
|---|---|
| `tenant` | id, region, cxone_base_url, secret_ref_read, secret_ref_write, policy |
| `user_role` | user_id, tenant_id, role (`viewer`, `editor`, `approver`, `tenant_admin`) |
| `project` | id, tenant_id, name, retention_until |
| `run` | id, project_id, tenant_id, status, usage, trace_id |
| `recommendation` | id, run_id, version, body, validation |
| `change_plan` | id, run_id, tenant_id, environment, body, plan_hash, status |
| `approval` | id, plan_id, plan_hash, approver_id, decision, reason, expires_at |
| `execution_step` | plan_id, seq, idempotency_key, status, before, after, error |
| `document` | id, tenant_id, source_type, version, checksum, url, expires_at |
| `chunk` | id, document_id, tenant_id, text, embedding, embed_model, tsv, metadata |
| `audit_event` | id, tenant_id, actor, action, target, payload_hash, prev_hash, at |

## 3.5 REST API

All paths are under `/v1`. The tenant comes from the token and is checked against the path resource.

| Method and path | Purpose | Role |
|---|---|---|
| `POST /projects` | Create project | editor |
| `POST /projects/{id}/uploads` | Get a pre-signed upload URL | editor |
| `POST /projects/{id}/runs` | Start an analysis; returns `202` with `run_id` | editor |
| `GET /runs/{id}` | Status and results | viewer |
| `GET /runs/{id}/events` | Server-sent events: progress and tokens | viewer |
| `POST /runs/{id}/answers` | Answer clarification questions | editor |
| `POST /runs/{id}/review` | Accept or request changes to the design | editor |
| `POST /runs/{id}/messages` | Follow-up question | viewer |
| `GET /plans/{id}` | Change plan with diff | viewer |
| `POST /plans/{id}/decision` | Approve or reject a specific `plan_hash` | approver |
| `POST /plans/{id}/execute` | Start execution | approver |
| `POST /plans/{id}/rollback` | Roll back an executed plan | approver |
| `POST /sources` | Register a knowledge source | tenant_admin, or platform knowledge manager for global |
| `DELETE /projects/{id}` | Erase project data | tenant_admin |

```http
POST /v1/plans/pl_123/decision
Idempotency-Key: 6f1c...
{ "decision": "approve", "plan_hash": "sha256:9ab4...", "comment": "Sandbox first" }

201 { "approval_id": "ap_77", "expires_at": "2027-01-02T10:00:00Z" }
409 { "error": "plan_changed" }
403 { "error": "separation_of_duties" }
```

## 3.6 Approval policy

| Plan risk | Examples | Required |
|---|---|---|
| Low | Create a disposition in sandbox | One approver |
| Medium | Update a skill in production | One approver who did not start the run |
| High | Routing or hours affecting live contacts | Two approvers, including one customer admin; change window |

For customer tenants, a consultant's plan needs a customer approver for production.

## 3.7 MCP tool interfaces

| Server | Tool | Arguments | Returns |
|---|---|---|---|
| knowledge | `kb.search` | `query`, `source_types?`, `product_area?`, `version?`, `top_k <= 12` | chunks with ids, scores, URLs |
| knowledge | `kb.get_document` | `document_id`, `section?` | text |
| cxone-read | `cxone.list` | `object_type`, `page?` | objects |
| cxone-read | `cxone.get` | `object_type`, `object_id` | object, etag |
| cxone-read | `cxone.validate` | `object_type`, `payload` | schema and reference errors |
| cxone-write | `cxone.apply` | `plan_id`, `seq`, `idempotency_key`, `approval_token` | result, new etag |
| cxone-write | `cxone.rollback` | `plan_id`, `seq`, `approval_token` | result |

Rules:

- No tool takes a `tenant_id` argument. The server derives it from the caller's signed token.
- The write server accepts calls only from the executor's workload identity. The orchestrator has no network route to it.
- `approval_token` is a short-lived signed token binding `plan_id`, `plan_hash`, `tenant_id` and `seq` range. The write server recomputes the hash and refuses anything else.
- `cxone.apply` takes no payload; it reads the approved change from the database.

## 3.8 Core logic

```python
def validate(rec, reqs, snapshot, matrix) -> ValidationReport:
    findings = []
    findings += check_coverage(reqs, rec)          # every "must" is addressed
    findings += check_citations(rec)               # chunk exists, quote matches
    findings += check_objects(rec, matrix)         # supported type and fields
    findings += check_references(rec, snapshot)    # no missing or duplicate names
    findings += check_policy(rec)                  # forbidden operations
    if not any(f.blocking for f in findings):
        findings += model_critic(rec, reqs)        # fresh context, rubric-based
    return ValidationReport(findings)

def execute(plan_id):
    plan = load(plan_id)
    approvals = load_approvals(plan_id)
    require(policy_satisfied(plan, approvals))
    require(sha256(canonical(plan)) == approvals.plan_hash)
    with tenant_lock(plan.tenant_id):
        require(snapshot_etag(plan) == plan.snapshot_etag)   # drift: re-plan
        for change in topological_order(plan.changes):
            step = begin_step(plan_id, change.seq)           # unique idempotency key
            if step.done:
                continue
            result = cxone_apply(change, step.key)
            if not result.ok or not verify(change):
                rollback_completed_steps(plan_id)
                return RolledBack
    return Completed
```

## 3.9 Prompt and context layout

1. System instructions and output schema (static, cacheable)
2. CXone glossary and design rules (static, cacheable)
3. Retrieved chunks, each wrapped as untrusted data with its id
4. Tenant snapshot, trimmed to the object types in scope
5. Requirements and conversation

Static content comes first so prompt caching applies. Prompts are versioned in the repository, and each run records the versions it used.
