# 5. Security threat model

Method: STRIDE across the trust boundaries, plus LLM-specific threats (prompt injection, excessive agency, data leakage).

## 5.1 Assets

CXone write and read credentials; tenant configuration; requirement documents and any personal data in them; the knowledge index; approvals and audit log; the live contact centre itself.

## 5.2 Data flow and trust boundaries

```mermaid
flowchart TB
  subgraph B1[Untrusted: users and content]
    U[Users]
    D[Uploaded documents]
    S[External knowledge sources]
  end
  subgraph B2[Application zone]
    GW[Gateway]
    API[API]
    ORC[Orchestrator]
    KBM[Knowledge and read MCP]
  end
  subgraph B3[Restricted zone]
    APPR[Approval]
    EXE[Executor]
    WR[Write MCP]
    V[(Vault)]
    AUD[(Audit)]
  end
  subgraph B4[External services]
    LLM[Model provider]
    CX[CXone]
  end
  U --> GW
  D --> GW
  S --> KBM
  GW --> API
  API --> ORC
  ORC --> KBM
  ORC --> LLM
  KBM --> CX
  API --> APPR
  APPR --> EXE
  EXE --> WR
  WR --> CX
  V --- WR
  EXE --> AUD
```

## 5.3 Threat register

Likelihood and impact: L, M, H.

| ID | Threat | STRIDE | L | I | Controls | Residual risk |
|---|---|---|---|---|---|---|
| T1 | Direct prompt injection: user tries to override rules | Tampering, EoP | H | M | Permissions enforced in code; models have no write tools; screening; schema-only outputs | Model may give poor advice; reviewer catches it |
| T2 | Indirect injection through a document, web page or CXone field value | Tampering, EoP | M | H | All retrieved and tenant content marked as data; ingestion scan and quarantine; tool allow-list per node; no tool can send data to an arbitrary URL; critic in a fresh context; human approval with field-level diff | A subtle malicious value could pass review |
| T3 | Unauthorised tool execution | EoP | M | H | Write server reachable only by executor; signed, short-lived approval token bound to plan hash; separate read and write credentials | Compromise of executor |
| T4 | Approved plan altered before execution | Tampering | L | H | Immutable plan, SHA-256 hash, server-side load of payload, drift check | Low |
| T5 | Cross-tenant leakage via retrieval, cache or logs | Info disclosure | M | H | Tenant id from token only; row-level security; tenant in every cache key; no semantic cache across tenants; isolation tests in CI | Software defect |
| T6 | Sensitive data sent to a model or stored in logs | Info disclosure | H | H | PII and secret masking before model calls and logging; contact records and recordings never read; EU-resident endpoints; no-training and retention terms with provider | Masking misses some names |
| T7 | Stolen CXone credential | Spoofing | M | H | Vault with KMS; never in prompts, state or logs; least-privilege role; rotation; egress allow-list | Misuse until rotated |
| T8 | Stolen user session, or one person approving their own change | Spoofing | M | H | SSO with MFA; short sessions; separation of duties; step-up authentication for high risk | Collusion |
| T9 | Poisoned or stale knowledge produces wrong design | Tampering | M | M | Source allow-list; checksums; versioned index with rollback; citations; version filters | Official documentation can itself be wrong |
| T10 | Denial of service or runaway spend | DoS | M | M | Per-user and per-tenant rate and token budgets; max graph steps and revisions; upload limits | Legitimate spikes get throttled |
| T11 | User denies approving a change | Repudiation | L | M | Hash-chained audit log in write-once storage with identity and plan hash | Low |
| T12 | Malicious upload exploits a parser | EoP | L | H | Type and size checks; malware scan; parsing in a sandbox with no network | Zero-day in parser |
| T13 | Compromised dependency or third-party MCP server | Tampering | L | H | Only first-party MCP servers; pinned and scanned dependencies; signed images | Upstream compromise |
| T14 | Model states something unsupported as fact | Integrity | H | M | Mandatory citations; quote check by code; groundedness check; confidence and assumptions shown | Human must still review |

## 5.4 Controls by layer

| Layer | Controls |
|---|---|
| Identity | OIDC or SAML, MFA, role and tenant claims, workload identity between services |
| Network | Private subnets, egress allow-list, mutual TLS, no orchestrator route to write server |
| Data | TLS 1.2+, encryption at rest with per-tenant data keys, masking, retention timers |
| Model | Input screening, untrusted-content framing, structured output, provider content filters |
| Tool | Allow-list per node, argument schema validation, server-side authorisation |
| Change | Approval, hash binding, drift check, idempotency, rollback, kill switch per tenant and global |
| Monitoring | Alerts on denied tool calls, injection flags, cross-tenant errors, unusual write volume |

Screening and prompt framing lower the chance of injection but do not remove it. Safety rests on the permission and approval controls, which hold even if a model is fully manipulated.

## 5.5 GDPR and data residency

| Obligation | Design response |
|---|---|
| Residency | Tenant pinned to a regional cell; data, backups, logs, embeddings and model calls stay in it. Global endpoints are disabled by policy for EU tenants |
| Lawful basis and DPA | Customer is controller, operator is processor; sub-processors (cloud, model provider, CXone) listed |
| Minimisation | Read configuration only; mask PII at intake |
| Erasure | Delete cascades to uploads, chunks, embeddings, checkpoints and caches; backups expire in 35 days |
| Retention | Defaults: uploads 90 days, run data 12 months, audit 7 years with identifiers pseudonymised. Confirm with the DPO |
| Access and portability | Export per tenant and per user |
| Transparency | Output labelled as AI-generated; humans make decisions |
| Impact assessment | Complete a DPIA before the pilot uses real customer data |

## 5.6 Security tests before pilot

- Injection test set covering uploads, knowledge documents and CXone field values
- Automated cross-tenant access tests on every API and tool
- Attempted write without approval, with an expired token, and with a modified plan: all must fail
- Penetration test and dependency scan
- Erasure request drill
