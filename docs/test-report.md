# Test Report

## Automated tests (backend, pytest)
Run: `cd backend && pytest -q`

Coverage areas:
- **Authentication** — register/login, duplicate email, invalid login, no user
  enumeration, missing/invalid token rejection.
- **Tenant isolation** — cross-workspace read/write denied for customers, tasks,
  appointments; non-member access denied.
- **Customers** — CRUD, search, pagination, archive, activity history, invalid data.
- **Tasks** — create, validated status transitions, invalid transition rejected,
  filters, assignee-must-be-member.
- **Appointments** — create, overlap prevention, availability check, invalid range,
  reschedule.
- **AI assistant** — plain Q&A, tool calling (search/summary), approval required
  for bookings, approval execute/reject, prompt-injection ignored, role enforcement
  (staff cannot send email).

## Frontend
- `npm run build` (TypeScript typecheck + Vite production build) passes.

## Known gaps / next
- No live LLM evaluation yet (mock provider only).
- Browser E2E (Playwright) not yet added.
- PostgreSQL exclusion constraint for appointments is documented but not applied
  (SQLite default uses transaction-scoped checks).
- Load/latency measurement pending realistic seeded data.