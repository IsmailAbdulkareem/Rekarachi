# MVP plan

FastAPI routers in `backend/app/routers`, SQL migrations in `backend/migrations`, screens in `frontend/app`, shared UI in `frontend/components`.

Differences from TECH-REQUIREMENTS.md, to confirm or replace:

- Photo bytes are stored in a private PostgreSQL column and served through an authorized endpoint, because `SUPABASE_SECRET_KEY` is not configured. No signed URLs.
- The management screen checks its session in the browser against `GET /v1/me`. FastAPI authorizes every request, so no protected data is sent without a valid session. This replaces server-side rendering checks and proxy refresh.
- `backend/run_local.py` runs the API on an embedded PostgreSQL when the configured database is unreachable.

Rollback: revert the branch. The migration only creates new tables.
