# 8. Latency analysis

These are estimates from assumed speeds, not measurements: main tier 2 s to first token and 60 output tokens a second; small tier 0.6 s and 150 tokens a second. Benchmark each candidate model in region before fixing targets.

## 8.1 Full analysis, typical path (no revision)

| Stage | Estimate | Note |
|---|---|---|
| Queue, auth, checkpoint overhead | 2 s | |
| Screening and PII | 3 s | |
| Requirement extraction | 27 s | 1,500 output tokens |
| Query planning | 3 s | |
| Retrieval and rerank (parallel) | 3 s | Self-hosted reranker is the slow part |
| Tenant configuration read (parallel calls) | 8 s | Depends on CXone and object count |
| Solution generation | 102 s | 6,000 output tokens |
| Validation rules | 1 s | |
| Model critic | 35 s | 2,000 output tokens |
| Groundedness check | 4 s | |
| **Total** | **about 3 min** | |

With one revision, add about 105 s (4,000-token rewrite and recheck), for about 5 minutes. Time waiting for people is excluded.

Other interactions: a follow-up answer starts in about 3 s and finishes in about 14 s. A change plan takes about 40 s. Execution of 20 changes takes about 1-2 minutes.

## 8.2 Bottlenecks and fixes

| Bottleneck | Fix | Expected gain | Trade-off |
|---|---|---|---|
| Long generation output (about half the total) | Generate per requirement group in parallel, then merge | 40-60 s | Merge step must resolve conflicts |
| Long generation output | Ask for compact structured output; render prose in the UI | 20-30% of generation | Less narrative |
| Critic runs after generation | Check each section as it completes | 20-30 s | More calls, more complex |
| Tenant reads | Start at the same time as query planning; cache snapshot for 5 min | 3-8 s | Drift check still required before writes |
| Retrieval | Parallel queries; cache embeddings and results | 1-2 s | Invalidate on index change |
| Perceived wait | Stream stage progress and draft sections | Large, though total time is unchanged | Draft may change after validation; label it |
| Model queueing under load | Quota planning; provisioned capacity at higher scale | Removes spikes | Fixed cost |
| Cold starts | Keep minimum replicas; pre-warm prompt cache in working hours | 2-5 s | Small idle cost |
| Reasoning time | Set effort per node: low for extraction and checks, higher for design | Varies | Verify quality per node |

## 8.3 Targets and measurement

| Interaction | p50 | p95 |
|---|---|---|
| Chat first token | 2 s | 3 s |
| Draft design first visible section | 45 s | 75 s |
| Full analysis | 3 min | 5 min |
| Change plan | 40 s | 90 s |

Record time per node in traces. Review the slowest 5% weekly. Bedrock counts each output token of these Claude models as 10 against token quota, so size quota from output volume.
