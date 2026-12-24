# SET-07 · PostgreSQL acceptance tests

Branch `feature/07-database-tests` · Parent [setup specification](../setup/spec.md) · Requirements S1 and S3

## Objective and user stories

Establish the failing acceptance tests for SET-08 through SET-10. As an operator, I need to tell database readiness apart from API liveness without exposing credentials. As a demo maintainer, I need reproducible lookup data and assurance that failed seed attempts leave existing records intact.

## Scope and rules

Use synthetic fixtures and a dedicated test database only. Never reset a shared database. Run migrations and seeds explicitly. Keep the public health route independent of database availability. A database that cannot be reached is insufficient evidence for any successful database check.

This task covers tests and evidence only. The readiness implementation, actual migration, reviewed area centers, seed implementation, UI, storage and deployment belong to other tasks.

## Functional requirements and acceptance criteria

| ID | Parent | Given | When | Then |
| --- | --- | --- | --- | --- |
| DBT-01 | S1 | A reachable test database or an unavailable local endpoint | The standalone readiness command runs | It exits zero for a reachable database and nonzero for an unavailable database within a bounded time. A failure names the problem without printing credentials or a traceback. |
| DBT-02 | S3 | An empty test database | The lookup migration runs | A private schema contains areas and crews with UUID primary keys. Anonymous reads are denied. |
| DBT-03 | S3 | Migrated lookups | Synthetic rows are inserted | Both coordinate limits are accepted. Missing or out-of-range coordinates, duplicate names and blank or null names are rejected. |
| DBT-04 | S3 | Empty migrated lookups | The seed runs twice | Both runs leave the same three areas and two crews, including identical IDs, names and centers. |
| DBT-05 | S3 | A seed operation that fails after earlier writes | The transaction aborts | The command fails and both lookup tables match their pre-run contents. |

## Edge cases and error handling

Distinguish missing test configuration, failed fixture setup, missing implementation and failed assertions in the evidence. Never treat a skipped check as a pass. Keep secrets out of command arguments and diagnostics. Test endpoints at latitude ±90 and longitude ±180 separately from invalid values.

SET-07 is complete when tests collect, expected initial failures are identified and recorded, and isolation is verified. The tested behavior becomes green in later tasks.
