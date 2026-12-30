# 2. High-level design

## 2.1 Design principles

1. **The model proposes, code disposes.** No LLM holds a write tool. Writes are made by a deterministic executor from an approved plan.
2. **Workflow first, agents where judgement is needed.** A LangGraph state machine fixes the order; models reason inside steps.
3. **Portable by interface.** Models, vector search, storage, secrets and CXone each sit behind an adapter.
4. **Residency by construction.** One self-contained cell per region.
5. **Everything is cited, validated and logged.**

## 2.2 System architecture

```mermaid
flowchart LR
  subgraph Users
    C[Consultant]
    A[Customer admin]
  end
  C --> UI[Web UI]
  A --> UI
  UI --> GW[API gateway and auth]
  IDP[Identity provider] --- GW
  GW --> API[Assistant API]
  API --> Q[Job queue]
  Q --> ORC[LangGraph orchestrator]
  ORC --> MG[Model gateway]
  MG --> LLM[LLM and embedding providers]
  ORC --> MCPK[MCP: knowledge server]
  ORC --> MCPR[MCP: CXone read server]
  API --> APPR[Approval service]
  APPR --> EXE[Change executor]
  EXE --> MCPW[MCP: CXone write server]
  EXE -->|drift check and verify| MCPR
  MCPK --> KB[(Knowledge index)]
  MCPR --> CX[CXone APIs]
  MCPW --> CX
  ORC --> DB[(Project DB and checkpoints)]
  APPR --> DB
  EXE --> AUD[(Audit log)]
  SRC[Knowledge sources] --> ING[Ingestion pipeline]
  ING --> KB
  SEC[(Secrets vault)] --- MCPR
  SEC --- MCPW
```

## 2.3 Components

| Component | Responsibility | Portable choice (managed equivalent) |
|---|---|---|
| Web UI | Intake, progress, design view, diff and approval | React single-page app |
| API gateway | OIDC, rate limits, request size limits, WAF | Envoy or cloud gateway |
| Assistant API | Projects, runs, streaming events | Python, FastAPI |
| Job queue | Decouples long analyses from requests | Redis streams (SQS, Service Bus, Pub/Sub) |
| Orchestrator | Runs the workflow, checkpoints state | LangGraph workers in containers |
| Model gateway | One interface for chat, embeddings; routing, fallback, budgets, redaction | Own thin service or LiteLLM |
| MCP servers | Typed, permissioned tools for knowledge and CXone | Separate read and write deployments |
| Knowledge index | Hybrid vector and keyword search | PostgreSQL with pgvector (OpenSearch, Azure AI Search, Vertex AI Search) |
| Project DB | Projects, plans, approvals, LangGraph checkpoints | PostgreSQL with row-level security |
| Object store | Uploads, exports, snapshots | S3-compatible (S3, Blob, Cloud Storage) |
| Approval service | Approval policy, signatures, expiry | Python service |
| Change executor | Applies approved plans, verifies, rolls back | Python worker, no LLM |
| Secrets vault | Per-tenant CXone credentials | Vault or cloud secrets manager with KMS |
| Observability | Traces, metrics, logs, evaluation | OpenTelemetry with any backend |

## 2.4 AI system architecture

```mermaid
flowchart TB
  IN[Requirement text and files] --> SCR[Screen: injection, PII, size]
  SCR --> REQ[Requirement Analyst]
  REQ -->|gaps| CLAR[Ask user]
  CLAR --> REQ
  REQ --> PLAN[Query planner]
  PLAN --> RET[Hybrid retrieval and rerank]
  RET --> STATE[Read tenant configuration]
  STATE --> ARC[Solution Architect]
  ARC --> VAL[Validator: rules then model critic]
  VAL -->|fails, up to 2 times| ARC
  VAL --> REV[Human review of design]
  REV --> CHG[Change Planner]
  CHG --> APR{Human approval}
  APR -->|approved| EXE[Executor]
  APR -->|rejected| CHG
  EXE --> VER[Verify or roll back]
```

### Model tiers

The workflow asks the model gateway for a tier, never a model name.

| Tier | Used for | AWS (EU geo) | Azure (EU Data Zone) | Google (EU multi-region) |
|---|---|---|---|---|
| `main` | Extraction, design, critic, change plan, chat | Claude Sonnet 5.5 | GPT-6.2 Sol | Gemini 4 Hydrogen |
| `small` | Screening, query planning, groundedness | Claude Haiku 5.5 | GPT-6 Luna | Gemini 3.1 Flash-Lite |
| `embed` | Indexing and queries | A Bedrock embedding model | text-embedding-3-large | Gemini Embedding |

Notes, checked 2026-12-30:

- Claude Sonnet 5.6 on Bedrock has US, India and global profiles but **no EU profile** ([model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-6.html)), so EU tenants use Sonnet 5.5.
- AWS marks the Sonnet 5.5 and Haiku 5.5 inference profiles as having limited model selection, so plan for model lifecycle changes.
- Google EU availability for these models comes from secondary sources; confirm before build.
- Changing the embedding model means re-indexing. Store the model name with every vector.

## 2.5 RAG pipeline

```mermaid
flowchart LR
  S1[Product help] --> CON
  S2[API reference] --> CON
  S3[Release notes] --> CON
  S4[New source types] --> CON[Source connectors]
  CON --> PAR[Parse to common document model]
  PAR --> CLS[Scan: PII, secrets, hidden instructions]
  CLS --> CHK[Structure-aware chunking]
  CHK --> EMB[Embed]
  EMB --> IDX[(Vector and keyword index)]
  QRY[Planned queries] --> FIL[Tenant, product, version, region filter]
  FIL --> HYB[Vector plus BM25-style search]
  IDX --> HYB
  HYB --> RR[Rerank]
  RR --> CTX[Context pack with source ids]
```

| Choice | Setting (starting point, tune with evaluation) |
|---|---|
| Chunking | By heading or API operation; 400-800 tokens; 10% overlap; parent section kept |
| Metadata | `source_type`, `tenant_id` (or `global`), `product_area`, `version`, `valid_from`, `url`, `acl` |
| Retrieval | 30 vector + 30 keyword, fused, reranked to the best 12 |
| Freshness | Release notes daily; product help and API reference weekly; uploads immediately |
| Conflicts | Newer version wins; both are shown if the tenant's version is unknown |
| Flexibility | A new source needs a connector that emits the common document model, plus metadata. Agents do not change |

## 2.6 CXone integration

- All access goes through a CXone adapter inside the two MCP servers.
- Each tenant registers its own API credential with the least role needed; read and write use **different** credentials.
- Tokens are short-lived ([NiCE states they generally expire after an hour](https://developer.niceincontact.com/FAQ)) and refreshed by the adapter.
- NiCE publishes no standard API rate limit, so the adapter throttles per tenant and honours 429 responses.
- A **capability matrix** records, per configuration object, whether the API can read, create and update it. Unsupported objects become manual steps in the plan.

| Object type (candidate) | Read | Write in pilot |
|---|---|---|
| Skills, teams, dispositions, unavailable codes | To verify | To verify |
| Points of contact, hours of operation | To verify | To verify |
| Studio scripts | To verify | No: assistant describes the flow; a person builds it |
| Phone numbers, user deletion | To verify | No |

## 2.7 Data flow

| Step | Data | Leaves the regional cell? |
|---|---|---|
| Upload | Requirement documents | No |
| Screening | Text, PII masked before model calls | No |
| Retrieval | Queries and chunks | No |
| Tenant read | Configuration only, no contact records or recordings | From CXone into the cell |
| Model call | Masked context | No: EU tenants use EU-resident endpoints only |
| Apply | Approved values | To the tenant's CXone region |

## 2.8 Deployment

```mermaid
flowchart TB
  RT[Global router: identity and tenant to region only]
  subgraph EU[EU cell]
    E1[Services across 2 zones]
    E2[(Postgres, object store, vault)]
    E3[EU model endpoints]
    E1 --> E2
    E1 --> E3
  end
  subgraph US[Other region cell, same template]
    U1[Services]
    U2[(Data stores)]
    U3[Regional model endpoints]
    U1 --> U2
    U1 --> U3
  end
  RT --> E1
  RT --> U1
```

The pilot can start with the EU cell alone. Infrastructure is defined as code so a second cell is a parameter change.
