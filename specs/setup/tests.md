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

## SET-02 · Initial backend failures

From backend/ with the virtual environment active, run `python -m pytest --collect-only -q` and then `python -m pytest -q --tb=line`. Collection found 24 tests. The initial suite exited 1 with 24 expected failures and no collection errors. `python -m compileall -q tests` passed.

| Rule | Tests | Fixture and expected behavior | Initial result |
| --- | --- | --- | --- |
| S1 | test_public_health_without_database | Synthetic settings and blocked psycopg connection methods. Anonymous GET returns exactly the status response without accessing PostgreSQL. | 1 failure importing app |
| S1 | test_allowed_browser_get, test_allowed_preflight | Local and synthetic preview origins. GET echoes the allowed origin. Preflight permits GET and the configured request headers. | 3 failures importing app |
| S1 | test_unlisted_origin_gets_no_browser_grant | Wrong port and hostname suffix. GET and OPTIONS return no origin grant. | 4 failures importing app |
| S2 | test_invalid_settings_stop_startup | Isolated Uvicorn processes with invalid database URLs, manager IDs or origin lists. Fail before serving, name the field and omit values and tracebacks. | 16 failures because app.main is missing |

These failures establish the baseline before SET-03 and SET-04. No live database, browser or deployed service was tested.

## SET-03 · Configuration and startup

Run from backend/ with the virtual environment active. Use synthetic values only.

| Rule | Test or command | Expected and observed result |
| --- | --- | --- |
| S2 | test_valid_configuration and test_local_file_and_environment_precedence | Both passed. The database URL is masked in the settings representation. Environment values take precedence over the temporary .env file. |
| S2 | test_reject_non_origins | All six invalid origin cases were rejected, including wildcard hosts and embedded credentials. |
| S2 | test_invalid_settings_stop_startup | All 16 isolated Uvicorn cases passed. Invalid settings stopped startup with field names and no tested values or tracebacks. |
| S1 | test_health.py | Four GET and preflight cases failed with HTTP 404. Four unlisted-origin cases passed on 404 responses without access grants. Repeat against the actual route and middleware in SET-04. |

The eight new settings tests initially failed on the missing module. After implementation, `python -m compileall -q app tests` passed and `python -m pytest -q --tb=line` reported 28 passed and 4 failed (exit 1). To repeat just the SET-03 checks, run `python -m pytest -q tests/test_settings.py tests/test_startup.py`. No live database or Clerk account is required for these tests.

## SET-04 · API health and CORS

From backend/ with the virtual environment active, run `python -m pytest -q`. All 32 tests passed, including 16 isolated startup tests, eight settings tests and eight health tests. Compilation with `python -m compileall -q app tests` passed.

Before implementation, all eight health cases failed after strengthening the checks to exclude 404 responses and require only GET in the preflight method list. After implementation, the tests verified that startup and health used no patched psycopg connection methods.

Six real HTTP requests to a temporary loopback Uvicorn server with synthetic configuration also passed. The server was stopped after verification.

| Request | Observed result |
| --- | --- |
| GET /health with no origin, configured origin and unlisted origin | All three returned 200 and exactly `{"status":"ok"}`. Only the configured origin received an access grant. |
| GET preflight from configured origin | 200 with the configured origin echoed |
| GET preflight from unlisted origin | 400 without an origin grant |
| POST preflight from configured origin | 400 |

To check manually, supply valid settings in backend/.env, start `python -m uvicorn app.main:app --port 8000` from backend/ and request http://localhost:8000/health. Repeat with an Origin header matching ALLOWED_ORIGINS and inspect Access-Control-Allow-Origin. Stop the server with Ctrl+C.

## SET-05 · Frontend health client

Run `npm test -- tests/health.test.ts` from frontend/. The S1 suite mocks fetch and uses a synthetic API origin. It loads the real client before assertions. The proposed `checkHealth()` interface resolves to `{ status: "ok" }` or rejects on failure. The timeout override is for testing and does not specify the production timeout.

| Vitest case | Fixture and expected result | Cases |
| --- | --- | --- |
| requests public health | Fetch the configured /health with GET, no credentials, authorization or caching. Accept the exact HTTP 200 payload. | 1 |
| rejects a 200 response / invalid JSON | Reject missing, incorrect or non-string status, extra properties, null, an array and unparseable content. | 7 |
| rejects HTTP errors or unexpected status | Reject 202 and 503 even with a healthy body. | 2 |
| can retry after a network failure | A second call succeeds after a rejected fetch. | 1 |
| aborts a stalled request | A hanging mock observes cancellation when a short timeout is supplied. | 1 |
| rejects missing or blank configuration | Absent, empty and whitespace-only API base URLs fail before fetch. | 3 |

Initial result for all rows above: Vitest collected 15 cases and all 15 failed during setup because ../lib/health is missing (exit 1). No assertions ran. ESLint, TypeScript and the Next.js production build passed. Repeat the suite after implementing the client in SET-06.

### S1 browser checks for SET-06

Use the local test environment. Run the backend as described in SET-04 with http://localhost:3000 allowed. Set NEXT_PUBLIC_API_BASE_URL to http://localhost:8000 in frontend/.env.local and run `npm run dev` from frontend/. Open http://localhost:3000 with the Network panel visible.

1. Throttle requests and reload. Verify an accessible loading message appears before the response. Restore normal speed. Confirm GET /health returns 200 with only the expected status, no cookies or authorization, and an origin grant for the UI. Verify success is announced without moving focus.
2. Stop the API and reload. Verify an understandable connection error replaces success, with a visible retry control. Restart the API. Tab to retry, check the focus indicator and activate it with Enter. Confirm a new request restores success without a page reload.
3. Use a local response override for /health to return malformed JSON with HTTP 200. Verify an error with no success indicator. Remove the override and retry.
4. Temporarily clear the local API base URL and restart Next.js. Confirm a configuration error and no health request. Restore the original value and restart Next.js.
5. Repeat the success and offline flows at 375px and desktop widths. Check for clipped content, horizontal scrolling, keyboard access and status announcements in the accessibility tree.

### SET-06 results

All 15 mocked health tests passed. ESLint, TypeScript and the production build passed. The client uses a five-second default timeout.

Chrome connected to a local production build and FastAPI on loopback ports 3016 and 8016 with synthetic backend settings. The browser received the configured CORS grant and sent no cookies or Authorization header. Stopping the API and reloading showed the offline state. After restarting the API, Tab and Enter restored the connection without reloading.

A delayed malformed response supplied by the browser test showed loading and then an error. Retrying without the override restored success. The development server on port 3000 showed a configuration message with zero health requests before its API address was set. It then connected to port 8000.

No horizontal overflow at 320, 375, 768 or 1366 pixels. Chrome exposed the status in the accessibility tree. Screen reader speech was not tested. Database readiness and hosted preview verification are separate.

## SET-07 · Database acceptance tests

See the [step specification](../07-database-tests/spec.md), [plan](../07-database-tests/plan.md), [tasks](../07-database-tests/tasks.md) and [verification evidence](../07-database-tests/tests.md). Live verification is pending a dedicated test database.

## Acceptance tests

The [setup specification](spec.md) defines the acceptance criteria. Record live results separately from mocked tests. Keep credentials and private object paths out of evidence.

| ID | Test and owner | Fixture | Expected result | Actual result and evidence |
| --- | --- | --- | --- | --- |
| S1 | Browser connectivity and readiness · Frontend and API | Clean checkout, configured allowed origin, test database, then authorized preview | GET /health returns 200 with only status. UI reports success and handles downtime. Separate readiness probe reaches the database. | Local API, CORS and browser checks passed. Database, clean checkout and hosted preview checks pending. |
| S2 | Startup validation · API | Otherwise valid settings with DATABASE_URL omitted, then blank | Startup fails before serving. Output identifies the missing setting without exposing values. | Passed in SET-03. See the isolated startup results above. |
| S3 | Repeatable lookup seed · Database | Empty migrated test database, three reviewed centers, two fictional crews | Two runs preserve IDs and leave exactly three areas and two crews. | Untested. Database checks pending. |
| S4 | Anonymous photo denial · Storage | Private bucket and an existing fixture confirmed by authorized access | An unsigned anonymous request is denied and returns no photo bytes. | Untested. Live storage check pending. |
