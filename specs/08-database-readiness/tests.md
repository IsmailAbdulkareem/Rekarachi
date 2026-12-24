# SET-08 verification

From backend/, activate the virtual environment and run `python -m app.db.check` to probe the configured application database. Run `python -m pytest -q -rs` for backend regression tests.

| Requirement | Observed result |
| --- | --- |
| DBR-01 | Live success remains unverified. The application Supabase hostname did not resolve. The local backend environment supplied no usable TEST_DATABASE_URL. |
| DBR-02 | The unavailable PostgreSQL test passed. Running the command with the configured application URL exited 1 and printed only the generic readiness failure. |
| DBR-03 | The existing liveness and startup tests passed. |

Compilation passed. The backend suite reported 33 passed and 14 skipped. All skipped database cases need a populated TEST_DATABASE_URL pointing to a dedicated database.
