# AI Workflow

## Orchestration
`app/ai/graph.py` implements a bounded, single-pass workflow:
authenticate → resolve workspace → provider proposes tool → validate args →
permission check → (sensitive) create approval → execute service → audit → reply.
A `MAX_TOOL_ITERATIONS` cap and per-tool timeouts bound cost and latency.

## Providers
`app/ai/provider.py` defines a `Provider` protocol. The default `MockProvider`
maps natural-language requests to tools deterministically (no network, fully
testable). Real providers implement the same `complete()` interface.

## Registered tools (`app/ai/tools.py`)
| Tool | Risk | Min role | Notes |
| --- | --- | --- | --- |
| search_customers | read | staff | workspace-filtered |
| get_customer_activity | read | staff | access-checked |
| create_customer | write | staff | validated + audited |
| create_task | write | staff | assignee validated |
| check_availability | read | staff | timezone-aware |
| create_appointment | sensitive | staff | approval + executor |
| prepare_email | write | staff | draft only, no send |
| send_approved_email | sensitive | manager | approval + executor |
| generate_summary | read | staff | filtered before model |
| list_overdue_tasks | read | staff | follow-ups |

## Approval policy
- Sensitive actions persist an `approval_requests` row bound to action, args,
  requester, workspace and expiry (`APPROVAL_TTL_MINUTES`).
- Approval re-validates role, arguments and data, then executes via a dedicated
  executor. Idempotency key prevents duplicate execution.
- Rejected/expired approvals cannot execute.

## Evaluation & limitations
- Deterministic tests cover ambiguous input, missing fields, unauthorized records,
  prompt injection and provider outages (mocked).
- The mock provider is heuristic; production requires a real model plus an
  evaluation set. Never claim accuracy without measurement.