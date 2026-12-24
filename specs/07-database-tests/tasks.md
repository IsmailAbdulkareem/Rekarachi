# SET-07 task breakdown

These checks implement the approved [SET-07 task](../setup/tasks.md). The database owner records the results in [tests.md](tests.md).

| ID | Requirements | Depends on | Work | Done when |
| --- | --- | --- | --- | --- |
| SET-07.1 | DBT-01–05 | SET-04 | Set up isolated test configuration, connection checks and rollback fixtures. | Missing test configuration skips live tests. The suite never selects the app URL as a fallback. |
| SET-07.2 | DBT-01 | SET-07.1 | Exercise the readiness CLI with reachable and unavailable targets. | Exit codes, bounded execution and safe diagnostics are asserted. Missing CLI code cannot count as a successful negative test. |
| SET-07.3 | DBT-02, DBT-03 | SET-07.1 | Test migration, access restrictions, keys, names and coordinate constraints with synthetic inserts. | Both limits and invalid cases are covered. Each rejected insert is isolated. |
| SET-07.4 | DBT-04, DBT-05 | SET-07.3 | Check repeat runs and force a conflicting name. | Tests compare complete snapshots and detect partial writes. |
| SET-07.5 | DBT-01–05 | SET-07.2–04, dedicated TEST_DATABASE_URL | Run the suite, verify isolation and record evidence. | Collection succeeds, the existing tests pass, and initial failures and unavailable checks are distinguished. |
