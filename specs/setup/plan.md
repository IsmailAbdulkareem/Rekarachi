# Foundation and first preview

Proposed for review on `setup/project`. See the [approved specification](spec.md) and [ordered tasks](tasks.md).

## S1 and S2 · Start the services

The API owner maintains `backend/app/settings.py` and `backend/app/main.py`. Validate settings before serving requests. Require a PostgreSQL DATABASE_URL, one MANAGEMENT_CLERK_USER_ID and explicit ALLOWED_ORIGINS. Report invalid field names without values, exception dumps or credentials. Validate storage configuration before any storage operation. Leave identity, AI and business routes unregistered.

Expose public `GET /health` outside /v1. Return HTTP 200 and exactly `{"status":"ok"}` when the process is running. Do not query downstream services here. Permit browser GET and preflight from configured origins only. Start locally with the UI on http://localhost:3000 and API on http://localhost:8000. List the exact HTTPS preview origin separately when known.

The frontend owner keeps `frontend/app/page.tsx` as the entry point and adds `frontend/app/ApiStatus.tsx` and `frontend/lib/health.ts`. Call the configured NEXT_PUBLIC_API_BASE_URL from the browser without cookies or caching. Validate the response at runtime. Show an accessible loading state, success only for the expected response, and a retryable error for missing configuration, timeout, bad payload or network failure. Keep presentation in the component. Check the installed Next.js App Router guides before editing.

## S1 and S3 · Check readiness and seed lookups

The database owner maintains `backend/app/db/check.py`, `backend/migrations/001_lookups.sql` and `backend/app/db/seed.py`. A separate CLI runs a bounded SELECT 1 with the restricted test role. Exit zero on success and nonzero with a sanitized diagnostic on failure. Keep migrations and seeds explicit, outside server startup.

Use a private schema and restrict grants. Create only these lookup tables in the initial transaction.

| Table | Fields and constraints |
| --- | --- |
| areas | UUID primary key, unique nonblank name, required center latitude in [-90, 90] and longitude in [-180, 180] |
| crews | UUID primary key and unique nonblank name |

Seed three reviewed area centers and two fictional crews with stable UUIDs. Use a single transaction with conflict handling by ID. Abort on conflicting names or invalid centers. Never clear existing data. Confirm the centers before seeding. Use a dedicated test database.

## S4 · Verify photo privacy

The storage owner maintains `backend/app/storage.py` and `backend/tests/test_storage_live.py`. Use server-only SUPABASE_URL, SUPABASE_SECRET_KEY and STORAGE_BUCKET. Check the bucket is private and confirm a harmless fixture exists with authorized access. Then use a separate anonymous client with no credentials or signature against the public object path. Require an access denial with no image bytes. A missing fixture, network error or unavailable credentials cannot establish privacy. Add no public photo endpoint.

## Proposed dependencies and configuration

Keep npm and the existing lockfile. Propose Vitest for frontend unit tests. Use Python 3.12 in a local virtual environment. Pin compatible versions in `backend/requirements.txt` and `backend/requirements-dev.txt` after approval. Runtime packages are FastAPI, Uvicorn, pydantic-settings, psycopg[binary] for PostgreSQL and HTTPX for storage. Use pytest for backend tests. Use versioned SQL directly. Defer Clerk, Gemini and map packages.

Track placeholder-only `frontend/.env.example` and `backend/.env.example`. Update `frontend/.gitignore` to allow the template and add `backend/.gitignore` for secrets, caches and virtual environments. Keep real credentials in local or hosted settings. Only the API base URL is needed in the setup UI.

## Verification and recovery

Write [acceptance tests](tasks.md) before each implementation. Record requirement ID, test name, fixture, expected and observed results and evidence in `specs/setup/tests.md`. Separate mock results from live checks. Use pytest, frontend unit tests, lint, TypeScript and production build, followed by a clean checkout rehearsal. Verify browser CORS, keyboard retry and mobile layout manually. Document commands and configuration in the root README.

Preview publication requires separate approval. Use an isolated test database and private bucket. Repeat the browser and API checks over HTTPS. If a check fails, withhold the preview or restore the previous compatible deployment. Roll back failed SQL transactions. Preserve applied data and use a reviewed corrective migration for committed changes. Disable access immediately if storage is public.
