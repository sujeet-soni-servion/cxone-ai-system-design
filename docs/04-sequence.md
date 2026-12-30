# 4. Sequence diagrams

## 4.1 Requirement to applied change

```mermaid
sequenceDiagram
  autonumber
  actor U as Requester
  actor AP as Approver
  participant API as Assistant API
  participant O as Orchestrator
  participant M as Model gateway
  participant K as Knowledge MCP
  participant R as CXone read MCP
  participant DB as Project DB
  participant X as Executor
  participant W as CXone write MCP
  participant CX as CXone APIs

  U->>API: Submit requirement
  API->>API: Authenticate, authorise, check limits
  API->>DB: Create run
  API-->>U: 202 run_id and event stream
  API->>O: Queue run
  O->>M: Screen and mask input
  O->>M: Extract requirements
  alt Gaps or contradictions
    O-->>U: Clarification questions
    U->>O: Answers
  end
  O->>M: Plan search queries
  O->>K: kb.search, parallel queries
  K-->>O: Ranked chunks with ids
  O->>R: cxone.list and cxone.get
  R->>CX: Read with tenant read credential
  CX-->>R: Configuration
  R-->>O: Snapshot and etag
  O->>M: Generate recommendation
  M-->>U: Stream draft sections
  O->>O: Deterministic validation
  O->>M: Critic review
  loop Blocking findings, at most 2
    O->>M: Revise
    O->>O: Validate again
  end
  O->>DB: Save recommendation and checkpoint
  O-->>U: Design with citations and findings
  U->>API: Accept design and request change plan
  O->>M: Draft change plan
  O->>R: cxone.validate
  O->>DB: Save immutable plan and hash
  O-->>AP: Approval request with diff, risk, rollback
  alt Rejected
    AP->>API: Reject with reason
    API->>O: Re-plan
  else Approved
    AP->>API: Approve plan_hash
    API->>DB: Record signed approval
    API->>X: Execute plan
    X->>DB: Verify hash, approvals, expiry
    X->>R: Check for drift
    loop Each change in dependency order
      X->>W: cxone.apply with approval token
      W->>CX: Write with tenant write credential
      CX-->>W: Result
      X->>R: Read back and compare
    end
    alt Any step fails
      X->>W: cxone.rollback completed steps
      X-->>AP: Rolled back, with details
    else All verified
      X->>DB: Audit and status Completed
      X-->>U: Result and manual steps
    end
  end
```

## 4.2 Knowledge ingestion

```mermaid
sequenceDiagram
  autonumber
  participant S as Scheduler or upload
  participant C as Connector
  participant P as Parser and scanner
  participant E as Embedding model
  participant I as Knowledge index
  participant EV as Retrieval evaluation

  S->>C: Sync source
  C->>C: Fetch changed documents by checksum
  C->>P: Common document model
  P->>P: Scan for PII, secrets, injected instructions
  alt Flagged
    P-->>S: Quarantine for human review
  else Clean
    P->>E: Chunks
    E-->>P: Vectors
    P->>I: Upsert as a new index version
    P->>EV: Run retrieval tests
    alt Recall holds
      EV->>I: Make new version live
    else Recall drops
      EV-->>S: Keep previous version and alert
    end
  end
```
