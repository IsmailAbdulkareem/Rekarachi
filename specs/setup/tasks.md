# Setup tasks

Approved. Follow the [plan](plan.md) and [approved requirements](spec.md). Work in order, one approved task at a time. Record results after each task and wait for approval to continue.

SET-01 through SET-06 completed. See [verification results](tests.md). [SET-07](../07-database-tests/tasks.md) tests and the [SET-08](../08-database-readiness/tasks.md) readiness command are implemented. Live database verification is pending for both. SET-09 through SET-14 remain open.

| ID | Rules | Depends on | Owner and instructions | Done when |
| --- | --- | --- | --- | --- |
| SET-01 | S1–S4 | Plan, task and dependency approval | API and frontend owners prepare dependency manifests, test runners, ignore rules and placeholder templates. Start tests.md with the four requirements. | Clean installs work, both runners start, templates are trackable and real env files are ignored. |
| SET-02 | S1, S2 | SET-01 | API owner writes startup, health and CORS tests in backend/tests. Include missing, blank and malformed settings, secret redaction and disallowed origins. | Tests collect and fail for missing behavior. Record the failures without secret values. |
| SET-03 | S2 | SET-02 | API owner implements typed settings and startup validation. | Valid configuration loads. Missing or blank DATABASE_URL prevents serving, names the field and leaks no values. Invalid management IDs and wildcard origins fail. |
| SET-04 | S1, S2 | SET-03 | API owner implements the FastAPI entry point, health response and origin policy. | Startup and API tests pass. Allowed preflight succeeds, other origins receive no access grant and health succeeds without a database query. |
| SET-05 | S1 | SET-04 | Frontend owner writes mocked health client tests in frontend/tests and browser acceptance steps in tests.md. | Tests cover valid response, malformed data, HTTP failure, timeout and missing configuration. Record expected initial failures. |
| SET-06 | S1 | SET-05 | Frontend owner builds the typed client, ReKarachi shell and accessible connection states. | Unit tests, lint and type checks pass. Stopping the API shows an error and restarting it allows keyboard retry to succeed. |
| SET-07 | S1, S3 | SET-04, dedicated test database | Database owner writes readiness and lookup tests using an isolated database and synthetic fixtures. | Tests cover unavailable database, invalid coordinates, duplicate names, repeat runs and transaction failure. Record expected initial failures. |
| SET-08 | S1 | SET-07 | Database owner implements the standalone readiness command. | A reachable test database returns exit zero. An unreachable one returns nonzero without leaking its URL. Health remains independent. |
| SET-09 | S3 | SET-08 | Database owner adds the initial lookup migration and restricted grants. | Migration applies on an empty test database. Invalid centers, duplicate names and anonymous reads are rejected. |
| SET-10 | S3 | SET-09, reviewed area centers | Database owner adds the transactional seed command and labels demo records in documentation. | Two runs leave three areas and two crews with unchanged IDs. A failed run leaves no partial changes. |
| SET-11 | S4 | SET-01 | Storage owner writes mocked privacy tests and a separately enabled live test with a known harmless photo. | Tests distinguish denied access from a public bucket, missing fixture and network failure. Record expected initial failures. |
| SET-12 | S4 | SET-11, private test bucket for live verification | Storage owner implements the server adapter and runs both test groups. | Mock checks pass. Authorized access confirms the fixture and an unsigned anonymous read is denied without returning photo bytes. Record unavailable live checks as untested. |
| SET-13 | S1–S4 | SET-06, SET-10, SET-12 | Document local startup and recovery in README.md. Rehearse from a clean checkout and update tests.md. | Record actual pytest, UI tests, lint, type check, build, browser, readiness, seed and storage results. Flag missing evidence before release. |
| SET-14 | S1–S4 | SET-13, separate deployment authorization, hosting and exact origins | Release owner configures the preview, repeats live checks and records rollback instructions. | HTTPS shell reaches health, readiness succeeds, seed IDs remain stable, private access holds and no protected routes are exposed. |
