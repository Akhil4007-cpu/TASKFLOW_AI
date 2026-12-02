# Runbook

## Local development
1. Copy `.env.example` to `.env`.
2. Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`.
3. Frontend: `cd frontend && npm install && npm run dev`.
4. Open http://localhost:5173; API docs at http://localhost:8000/docs.

## Full stack (Docker)
```
docker compose up --build
```
- Frontend: http://localhost:8080
- Backend: http://localhost:8000
- PostgreSQL: localhost:5432

## Migrations
- Apply: `alembic upgrade head`
- New: `alembic revision --autogenerate -m "message"`

## Deploy (production outline)
1. Provision managed PostgreSQL; set `DATABASE_URL` in the host secret manager.
2. Set `JWT_SECRET`, `CORS_ORIGINS`, `APP_ENV=production`.
3. Run `alembic upgrade head` as a controlled release step.
4. Deploy backend; verify `/health` and `/ready`.
5. Deploy frontend with the correct `VITE_API_BASE_URL`.
6. Smoke test: login → create customer → create task → create appointment.

## Rollback
- Redeploy the previous backend/frontend image.
- If a migration must be reverted, run `alembic downgrade -1` (only for
  reversible migrations) and redeploy.

## Backup / restore
- Enable managed PostgreSQL backups; test restore into a staging instance on a
  schedule. Record the last successful restore test date here.

## Incidents
- Check structured logs (request_id correlation) and `/health`.
- Provider outage: the app degrades to the mock provider / clear error messages;
  business data is never left in an ambiguous state (approvals are idempotent).