# SET-07 implementation plan

Derived from the [approved setup plan](../setup/plan.md) and [step specification](spec.md). The database owner maintains this suite. No new dependencies, HTTP endpoints or UI changes.

## Test boundaries

- Use Python 3.12, pytest and psycopg from backend/requirements-dev.txt. Add backend/tests/test_database.py and document TEST_DATABASE_URL in backend/.env.example. Read the explicit test URL from the process or backend/.env. Never substitute DATABASE_URL. Reject a matching application database and refuse to apply the initial migration over existing lookup tables.
- DBT-01 invokes `python -m app.db.check` from backend/ in a subprocess with DATABASE_URL overridden for that process only. Use an unavailable loopback endpoint with synthetic credentials and a real test connection separately. The command must finish within the test timeout. Check the missing-module failure separately from an expected connection failure.
- DBT-02 and DBT-03 execute backend/migrations/001_lookups.sql inside a rollback-only test transaction. The runner owns transaction boundaries. The SQL file must not commit. Use savepoints for expected constraint violations. Verify the private schema, UUID keys and read restrictions for PUBLIC and the anonymous role if present.
- DBT-04 and DBT-05 call `app.db.seed.seed(connection)` on the same connection. The seed owns a nested transaction so a late conflict rolls back earlier writes. Compare ordered row snapshots. Use a temporary, rolled-back rehearsal to obtain the real seed names without inventing demo geography.

## Database contract and safety

Use private.areas(id, name, center_lat, center_lng) and private.crews(id, name). Use UUID primary keys, unique nonblank names, non-null latitude and longitude within inclusive bounds. Test coordinates are synthetic.

Use an empty dedicated PostgreSQL database with permission to create the private schema and tables. Keep real credentials in the ignored environment file. Redact connection failures and capture CLI output. Roll back fixtures on success or failure. Never truncate, drop or reseed existing data. Avoid concurrent runs on the same database.

## Verification and handoff

From backend/ run pytest collection, the database suite and the existing backend suite with the virtual environment active. Record the actual outcomes in [tests.md](tests.md). Without TEST_DATABASE_URL, run the unavailable endpoint case and mark live cases skipped. Verify connectivity separately before attributing any failures to pending SET-08, SET-09 or SET-10 work.
