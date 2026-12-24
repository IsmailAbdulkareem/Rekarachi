# SET-08 implementation plan

Implement `python -m app.db.check` from backend/. Reuse the existing database URL validation via a database settings class. The command requires only DATABASE_URL and uses the installed Psycopg driver. Use a five-second connection timeout and a three-second PostgreSQL statement timeout. Return a concise status and sanitized errors. Keep the probe out of FastAPI startup and liveness. No dependencies, tables or HTTP contracts change.

Run the SET-07 readiness acceptance tests and the existing startup and health suites. Verify the configured Supabase target separately with a read-only query. Record unavailable environments and pending migration tests in tests.md.
