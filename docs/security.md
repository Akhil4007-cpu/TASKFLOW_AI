# Security & Tenant Isolation

## Authentication
- Passwords hashed with **Argon2id** (`argon2-cffi`).
- Login returns a signed **JWT** access token (HS256, 60 min default).
- Unknown emails and wrong passwords return the same message (no user enumeration);
  a verify is still run to reduce timing signal.

## Authorization
- Roles: `owner` > `manager` > `staff`, enforced **server-side** via dependencies.
- `resolve_workspace` verifies active membership on every tenant-scoped request and
  returns `403` for non-members (never revealing workspace existence).

## Tenant isolation
- Every tenant-owned query filters by `workspace_id` in the service layer.
- Automated tests (`tests/test_tenant_isolation.py`) prove cross-workspace reads
  and writes are denied for customers, tasks and appointments.

## AI safety
- The model never receives DB credentials and can only call **registered tools**.
- Arguments validated with Pydantic; permissions re-checked server-side.
- Sensitive tools (`create_appointment`, `send_approved_email`) require a
  persistent, expiring, idempotent **approval** before execution.
- Prompt-injection attempts cannot trigger unregistered tools or send email
  (covered by tests).

## Hardening checklist (production)
- HTTPS, secret manager for `JWT_SECRET` and provider keys.
- Rate-limit auth endpoints; request size limits; CORS allowlist.
- Redact secrets/PII from logs (structured logger redacts common secret fields).
- Back up PostgreSQL and rehearse restore; document rollback.
- Add PostgreSQL RLS as defence-in-depth (not a replacement for app authz).