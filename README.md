# TASKFLOW AI

AI-Powered Business Operations SaaS — a multi-tenant workspace for small service
businesses to manage **customers, tasks, appointments and follow-ups** in one
place, with a **permission-checked AI assistant** that proposes and (with human
approval) executes business operations, backed by a full **audit trail**.

> Portfolio project built from `TASKFLOW_AI_Complete_Project_Blueprint.docx`.
> The guiding rule: *a feature is complete only when the frontend, API,
> persistence, permissions, failure handling, tests and user-facing behaviour
> work together.*

---

## Features (MVP)

| Area | What works |
| --- | --- |
| Auth | Email/password signup + login, Argon2id hashing, JWT access tokens, logout |
| Workspaces | Create a business workspace, invite members, owner/manager/staff roles |
| Tenant isolation | Every query is workspace-scoped; cross-workspace access is denied and tested |
| Customers | Create / read / update / archive / search / paginate, activity history |
| Tasks | Create / assign / prioritise / due dates, validated status transitions, filters |
| Appointments | Create / reschedule / cancel, timezone-aware, overlap prevention |
| AI assistant | Natural-language requests → registered, schema-validated, permission-checked tools |
| Approvals | Sensitive actions require explicit approval bound to action+args+expiry (idempotent) |
| Audit | Actor, workspace, action, target, outcome, correlation id for every event |
| Dashboard | Active customers, open tasks, upcoming appointments |

The MVP is fully usable **without any LLM or paid external service** (deterministic
mock AI provider included).

## Tech stack

- **Frontend:** React + TypeScript + Vite + Tailwind CSS + React Router + TanStack Query
- **Backend:** Python 3.11 + FastAPI + Pydantic v2
- **Data:** SQLAlchemy 2.x + Alembic (SQLite by default, PostgreSQL in production)
- **Auth:** JWT + Argon2id
- **AI:** provider adapter (mock by default, OpenAI/Anthropic optional) with a bounded tool loop
- **Testing:** pytest (unit + integration + tenant-isolation + AI), Vitest + Playwright-ready
- **Infra:** Docker + Docker Compose, GitHub Actions CI

## Repository layout

```
taskflow-ai/
  backend/
    app/
      main.py            # FastAPI app factory
      api/v1/            # route handlers
      core/              # config, security, logging, deps
      db/                # session, base
      models/            # SQLAlchemy models
      schemas/           # Pydantic schemas
      services/          # business logic
      ai/                # provider adapter, tools, orchestration, policies
    tests/               # unit + integration
    alembic/             # migrations
    requirements.txt
  frontend/
    src/
      app/               # routes, providers
      components/        # reusable UI
      features/          # auth, customers, tasks, appointments, assistant, approvals, analytics
      lib/               # api client
  docs/                  # architecture, security, ai-workflows, runbook, test-report
  docker-compose.yml
  .env.example
```

## Quick start (local, zero external services)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env         # then edit as needed
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:5173

### Tests
```bash
cd backend
pytest -q
```

### Docker (full stack)
```bash
docker compose up --build
```

## Documentation

See [`docs/`](docs/) for architecture, database, security, AI workflows, runbook
and the test report. The full product specification lives in
`TASKFLOW_AI_Complete_Project_Blueprint.docx`.

## License

MIT (portfolio project).