# Architecture

## Components
- **Frontend** (React + TypeScript + Vite): SPA with protected routes, workspace
  switcher, and feature modules (auth, customers, tasks, appointments,
  assistant, approvals, analytics).
- **Backend** (FastAPI): versioned REST API under `/api/v1`, typed with Pydantic.
- **Data** (SQLAlchemy 2.x + Alembic): SQLite by default for zero-config local
  runs; PostgreSQL in production via `DATABASE_URL`.
- **AI layer**: provider adapter + tool registry + bounded orchestrator. The
  model proposes a registered tool; the application validates arguments,
  permissions and risk before any operation.

## Request flow (AI)
```
user message
  -> authenticate + resolve workspace membership (deps)
  -> provider proposes a registered tool + arguments
  -> Pydantic argument validation
  -> server-side role/permission check
  -> sensitive? create persistent approval request and stop
  -> execute application service (same as REST)
  -> persist result + audit event
  -> return reply (+ approval id if needed)
```

## Key decisions
- **Provider-agnostic AI**: a deterministic `MockProvider` is the default so the
  product works and is testable with no API key. Real providers slot in behind
  the same interface.
- **Single authorization path**: AI tools call the same service functions as the
  REST endpoints, so tenant scoping and validation cannot diverge.
- **Stateless JWT**: tokens are not stored server-side; logout is client-side.
- **Soft archive** for customers; UTC timestamps with a per-workspace timezone.

## Deployment topology
- Frontend: static host (Vercel/Cloudflare Pages) or the bundled nginx container.
- Backend: managed container host (Render/Railway/Fly) or Docker Compose.
- Database: managed PostgreSQL (Neon/Supabase) or the Compose `db` service.