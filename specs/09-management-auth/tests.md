# Management authentication acceptance evidence

## MGTA-03 results

53 tests passed across management, startup, settings and health. The 17 management tests used synthetic provider responses. The configured UUID parsed successfully and the live Supabase Auth settings endpoint returned 200. A real manager sign-in is still required to confirm account ownership.

Run `python -m pytest -q tests/test_management_auth.py --tb=line` from backend/ using the virtual environment. Synthetic provider replies exercise the real HTTP and authorization paths without asking either provider to verify a test token.

| Requirement | Automated check | Fixture and expected result |
| --- | --- | --- |
| MGT-02 | Management response | A valid Supabase Auth reply for the designated UUID lets GET /v1/me return the management role. |
| MGT-03 | Invalid sessions | Missing, invalid, expired and wrong-project sessions receive 401 without protected data or credentials. |
| MGT-04 | Verified non-managers | Another verified Supabase UUID is denied, even with a manager claim or editable role metadata. Verified Clerk residents and dealers are denied with 403. |
| MGT-02–04 | Bad configuration and provider outage | Missing and malformed required settings fail validation. A timeout or provider 503 denies access with a sanitized 503. |

Until a cleanup API exists, the suite mounts the reusable `app.auth.management.require_management` dependency on a test-only route using the real application's exception handlers. It mocks HTTPX only for the configured Supabase user endpoint and replaces the async Clerk verification function in the Clerk denial cases. That function accepts a token and returns a verified subject. Provider and browser sign-in checks are separate.

## Initial results

All 17 management acceptance tests collected. The run returned exit 1 with eight expected failures and nine expected fixture errors. The management role check returned 404 because GET /v1/me is pending. Seven configuration cases received no validation error because the Supabase settings are pending. Nine guard cases stopped during fixture setup because app.auth.management is pending.

Python compilation passed. The existing backend regression run passed 33 tests, skipped 13 live database cases and deselected the separately gated reachable database test. No live authentication or database access was required for this verification.

## Browser checks for MGTA-04 and MGTA-05

1. Open the homepage signed out, follow Management, and verify /management shows the email and password fields with no registration link or protected content. Navigate the form and submit by keyboard.
2. Submit invalid credentials in the development instance. Verify a readable error and no management content. Simulate an Auth outage and verify the retryable state. Restore connectivity.
3. Sign in with the provisioned management account. Verify the management shell, refresh the page, and verify the session still works. Sign out and confirm that refreshing or navigating back does not reveal protected content.
4. Repeat with a different Supabase development user. Confirm access is denied without rendering management content. Repeat from a Clerk resident and a Kabari session. Confirm the existing Clerk sign-in and account controls still work.
5. Repeat on a narrow viewport and check focus visibility and error announcements. Use only development identities. Record results separately from the mocked suite.

## MGTA-02 results

Python compilation passed. The full backend suite recorded 44 passed, 14 skipped, one expected failure and nine expected fixture errors. All seven new settings checks passed. Startup still reports only field names. Health and the unavailable-database probe passed, with management settings deliberately blank for the latter.

The one failure and nine fixture errors still depend on the MGTA-03 endpoint and guard. The live database cases were disabled for this run. No provider session or account was used.

To start the backend locally after this change, set SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and MANAGEMENT_SUPABASE_USER_ID in backend/.env. Use the manager's Supabase Auth UUID and keep the storage secret in SUPABASE_SECRET_KEY. The standalone database readiness command needs only DATABASE_URL.
