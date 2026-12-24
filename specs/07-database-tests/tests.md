# SET-07 verification

## Initial run

From backend/ with the virtual environment active, run `python -m compileall -q tests`, `python -m pytest tests/test_database.py --collect-only -q` and `python -m pytest -q -rs --tb=line`.

Compilation passed. All 15 database tests collected. The full backend suite reported 32 passed, one expected failure and 14 skipped (exit 1). No live PostgreSQL data was accessed by this run.

| Requirement | Test | Expected behavior | Actual evidence |
| --- | --- | --- | --- |
| DBT-01 | test_unavailable_database | Bounded, sanitized failure for an unavailable loopback target | Failed before connecting because app.db.check is missing. Implementation belongs to SET-08. |
| DBT-01 | test_reachable_database | A real SELECT 1 succeeds and the CLI exits zero | One skipped |
| DBT-02 | test_private_uuid_primary_key | Both lookup tables have UUID keys and no PUBLIC or anonymous SELECT grants | Two skipped |
| DBT-03 | test_inclusive_coordinate_limits, test_invalid_center, test_lookup_names | Accept boundary coordinates and reject invalid centers and names | Nine skipped |
| DBT-04 | test_repeat_seed | Three areas and two crews retain identical snapshots after two runs | One skipped |
| DBT-05 | test_seed_conflict_rolls_back | The conflicting crew remains and no partial seed changes survive | One skipped |

The 14 skips were caused by absent TEST_DATABASE_URL. A separate guard check with synthetic URLs using the same host, port and database but different usernames stopped at fixture setup before any connection attempt, as intended.

## Live verification pending

1. Supply TEST_DATABASE_URL in the ignored backend/.env for an empty dedicated PostgreSQL database. Use a separate database from DATABASE_URL and a role allowed to create the private schema and lookup tables. Do not put credentials in the repository or paste them into logs.
2. Run `python -m pytest tests/test_database.py -q -rs --tb=line` from backend/ with the virtual environment active.
3. Confirm the independent SELECT 1 succeeds before attributing failures to the missing readiness module or migration. Tests requiring the seed cannot exercise it until the migration exists. Record the remaining dependencies and verify fixture rollback after the migration is implemented.
