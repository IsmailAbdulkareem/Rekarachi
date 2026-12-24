# Setup verification

## SET-01 · Tooling checks

Run frontend commands from frontend/ with Node 24.19.0 and npm 11.17.0. Run Python commands from backend/ using a Python 3.12 virtual environment.

| Check | Observed result |
| --- | --- |
| Clean copy with npm ci, npm run lint, npm run build and tsc --noEmit --incremental false | Passed. The initial Vitest install warned about existing ESLint 10 plugin peer ranges. |
| npm test -- --passWithNoTests | Vitest 4.1.12 started and found zero files. The empty-suite override is only for this initial check. |
| python -m pip install -r requirements-dev.txt followed by python -m pip check | Passed in a fresh environment. All five direct runtime packages imported. |
| python -m pytest --collect-only -q | pytest 9.2.0 started and collected zero tests (exit 5). |
| HTTPX in-memory transport against an empty FastAPI instance | Returned the expected 404 outside the sandbox after sandbox probes stalled. Starlette warned that its TestClient integration with HTTPX is deprecated. Use HTTPX ASGITransport directly for async probes. |
| git check-ignore -v | Both service folders ignore .env and .env.local and allow .env.example. The backend virtual environment is ignored. |

## Acceptance tests

The [setup specification](spec.md) defines the acceptance criteria. Record live results separately from mocked tests. Keep credentials and private object paths out of evidence.

| ID | Test and owner | Fixture | Expected result | Actual result and evidence |
| --- | --- | --- | --- | --- |
| S1 | Browser connectivity and readiness · Frontend and API | Clean checkout, configured allowed origin, test database, then authorized preview | GET /health returns 200 with only status. UI reports success and handles downtime. Separate readiness probe reaches the database. | Untested. Local and preview checks pending. |
| S2 | Startup validation · API | Otherwise valid settings with DATABASE_URL omitted, then blank | Startup fails before serving. Output identifies the missing setting without exposing values. | Untested. Startup tests pending. |
| S3 | Repeatable lookup seed · Database | Empty migrated test database, three reviewed centers, two fictional crews | Two runs preserve IDs and leave exactly three areas and two crews. | Untested. Database checks pending. |
| S4 | Anonymous photo denial · Storage | Private bucket and an existing fixture confirmed by authorized access | An unsigned anonymous request is denied and returns no photo bytes. | Untested. Live storage check pending. |
