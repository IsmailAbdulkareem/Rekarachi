# SET-08 · PostgreSQL readiness

As an operator, I need to verify that the configured PostgreSQL connection can execute a query. The public API liveness check remains independent.

| ID | Given | When | Then |
| --- | --- | --- | --- |
| DBR-01 | A reachable PostgreSQL connection in DATABASE_URL | The readiness command runs | It executes SELECT 1 and exits zero. |
| DBR-02 | A missing, invalid or unreachable DATABASE_URL | The readiness command runs | It exits nonzero within the acceptance test timeout and reports a safe diagnostic. |
| DBR-03 | PostgreSQL is unavailable | A client requests GET /health | Liveness continues to return the public status response. |

The readiness command accepts local or Supabase PostgreSQL URLs from the environment or backend/.env. Connection and query waits are bounded. Diagnostic output must omit credentials and tracebacks. Migration, seed data and management identity provisioning are separate work.
