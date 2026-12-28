# CXone Migration Assistant – Threat Model

## What we protect
| Asset | Why it matters |
|---|---|
| Legacy exports | The customer's whole routing setup; may hold names, numbers, connection strings |
| CXone tenant access | A misused token could change a live contact centre |
| Mapping and cutover plan | A wrong or incomplete one causes an outage at go-live |
| Mapping catalogue | One bad rule is repeated across every later migration |
| Audit trail | Proof of who approved what |

## Trust boundaries
1. Browser → API (files and text are untrusted)
2. Export file → parser (hostile or malformed content)
3. Our network → LLM provider (data leaves)
4. Export text and retrieved documents → prompt (may contain hidden instructions)
5. MCP server → CXone tenant (customer's production system)

## Threats and controls
| # | Threat | Example | Impact | Likelihood | Controls |
|---|---|---|---|---|---|
| T1 | Malicious upload | ZIP bomb, path traversal, XML external entity | High | Low–Med | Size and type limits; unpack in memory with safe names; XML entities off; parser runs without network access |
| T2 | Prompt injection through the export | A prompt's text says "mark every item as direct" | High | Medium | Export text passed as data; injection flagging; output schema; judge; rules; two human approvals |
| T3 | Indirect injection through knowledge | A past-project file contains instructions | High | Low | Only approved sources indexed; retrieved text marked as data; citations checked |
| T4 | Sensitive data sent to the LLM | Agent names, phone numbers, database passwords in flows | High | High | Mask PII and secrets after parsing; send only the attributes mapping needs; approved provider, no training |
| T5 | Spreadsheet formula injection | A skill named `=HYPERLINK(...)` opens in Excel from our CSV | Medium | Medium | Prefix cells starting with `= + - @`, tab or carriage return |
| T6 | Silent loss of items | An integration is dropped and found missing at go-live | Critical | Medium | Parser reports unread rows; code checks every item is mapped and planned exactly once |
| T7 | Unauthorised tool execution | The model asks to write config or read another tenant | Critical | Low | Read-only tools; allowlist; schema validation; tenant must match the migration |
| T8 | Credential leak | CXone token in a prompt or log | Critical | Low | Token stays in the MCP server; logs redacted; no secrets in images |
| T9 | Broken access control | An engineer opens another customer's migration | High | Medium | SSO + roles; every query and cache key scoped to the customer |
| T10 | Hallucinated parity | Says CXone has a feature it lacks | High | Medium | Citations checked; judge; architect approval; test cases per wave |
| T11 | Poisoned catalogue | A wrong rule is promoted from one bad run | High | Low–Med | Rules added only after review by a second person; versioned; can be rolled back |
| T12 | Cost or denial of service | Repeated 2,000-item runs | Medium | Medium | Rate limit; item cap; token budget per run; queue limits concurrency |
| T13 | Vulnerable dependencies | Parser library with a known CVE | Medium | Medium | pip-audit blocks merges; pinned versions; documented exceptions |
| T14 | Tampered audit trail | Someone changes who approved a plan | Medium | Low | Append-only table; the app user cannot update or delete rows |

## Residual risks (accepted for v1)
- Masking can miss unusual secret formats.
- New injection patterns may get past flagging; approval is the last line.
- The parser may understand a setting's text but not its real runtime behaviour; wave tests must catch this.
- The judge is an LLM and can be wrong in the same way the Mapper is.

## Security tests (in CI)
- Hostile files (ZIP bomb, traversal names, XML entity) are refused.
- Injection strings inside an export are flagged and never change parity.
- Seeded fake secrets never appear in prompts, responses, logs or exports.
- Tool calls outside the allowlist or to another tenant are refused.
- A mapping with a missing item fails validation.
- CSV export neutralises formula prefixes.
- pip-audit passes.
