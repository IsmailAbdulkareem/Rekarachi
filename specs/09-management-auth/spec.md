# Management sign-in with Supabase Auth

Proposed on `feature/09-management-auth`. This change replaces the management identity provider specified in TECH-REQUIREMENTS.md. The approved client brief still calls for a single designated manager and sign-in only.

## Objective and users

The designated manager can sign in to the management section with a pre-provisioned Supabase Auth account. Residents and Kabari dealers continue to sign in through Clerk.

## Requirements and acceptance criteria

| ID | Given | When | Then |
| --- | --- | --- | --- |
| MGT-01 | A signed-out visitor | They open /management | They see a Supabase Auth sign-in form with no management registration link and no protected content. |
| MGT-02 | A valid session issued by the configured Supabase project for the designated user UUID | The manager opens the management screen or requests a management API | FastAPI recognizes the manager and grants the required access. |
| MGT-03 | A missing, expired, invalid or wrong-project token | A caller requests protected management access | The request returns 401 and reveals no protected data. |
| MGT-04 | A valid session for another Supabase user or a Clerk resident or dealer | The caller requests protected management access | The request returns 403 and reveals no protected data. |
| MGT-05 | A signed-in manager | They sign out | The management section returns to the sign-in screen. |

## Scope and business rules

Propose email and password for the designated account. Configure one Supabase Auth user UUID on the server. Enforce it after token verification. Keep database credentials and the Supabase secret key server-side. Do not grant management access based on client-supplied roles or editable profile data.

This feature covers sign-in, sign-out and server authorization for management. Cleanup queue operations and public account onboarding belong to separate features. Invalid credentials produce an understandable sign-in error. A temporary provider outage displays a retryable error and leaves protected content inaccessible.
