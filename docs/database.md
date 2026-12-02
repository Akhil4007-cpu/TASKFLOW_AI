# Database

## Tables
- `users` — identity, Argon2id `password_hash`.
- `workspaces` — tenant + `owner_user_id` + timezone.
- `workspace_members` — `(workspace_id, user_id)` unique, role, status.
- `customers` — tenant-owned CRM records, `archived_at` for soft archive.
- `tasks` — status/priority check constraints, `due_at`, assignee.
- `appointments` — `starts_at`/`ends_at` (UTC), status check constraint.
- `activity_events` — audit trail (actor, action, target, outcome, correlation).
- `approval_requests` — sensitive-action approvals with expiry + idempotency key.
- `agent_runs` / `agent_tool_events` — AI run + per-tool outcomes/latency.
- `email_events` — email draft/send bookkeeping (mock provider in MVP).

## Conventions
- UUID primary keys, `created_at`/`updated_at` (UTC).
- `workspace_id` on every tenant-owned table; indexed with common filters
  (`status`, `due_at`, `starts_at`).
- Check constraints for task/appointment statuses and task priority.

## Overlap prevention
Availability is checked inside the request transaction
(`starts_at < end AND ends_at > start`, active statuses only). For stronger
concurrency guarantees on PostgreSQL, add an exclusion constraint on
`(assigned_user_id WITH =, tstzrange(starts_at, ends_at) WITH &&)`.

## Migrations
`alembic upgrade head` applies migrations. Generate new ones with
`alembic revision --autogenerate -m "message"`.