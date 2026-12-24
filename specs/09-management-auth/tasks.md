# Management authentication tasks

Approved. Follow the [implementation plan](plan.md) and [acceptance criteria](spec.md).

MGTA-01 through MGTA-03 are complete. See the [test results](tests.md), [settings](mgta-02/spec.md) and [authorization](mgta-03/spec.md). MGTA-04 and MGTA-05 remain open.

| ID | Requirements | Depends on | Work | Done when |
| --- | --- | --- | --- | --- |
| MGTA-01 | MGT-01–05 | Plan, task and dependency approval | Write backend acceptance tests and browser checks for configuration, access, invalid credentials, provider downtime and sign-out. | Tests collect and initial failures identify missing behavior. |
| MGTA-02 | MGT-02–04 | MGTA-01 | Update typed settings, startup tests and environment templates for the Supabase project and designated UUID. | Required values validate, missing values fail without leaking data, and database readiness and health regressions pass. |
| MGTA-03 | MGT-02–04 | MGTA-02 | Implement provider verification, reusable management authorization and the management response from /v1/me. | Designated manager gets 200, invalid sessions get 401, verified non-managers are denied and provider failures return a sanitized 503. |
| MGTA-04 | MGT-01, MGT-02, MGT-05 | MGTA-03 | Add the Management link, login form, protected shell, session refresh and sign-out. Preserve existing Clerk controls and middleware. | Signed-out visitors see sign-in only, the manager can enter and sign out, and error states withhold protected content. |
| MGTA-05 | MGT-01–05 | MGTA-04, development credentials and designated manager account | Provision or designate the manager and complete local and live verification. | The automated suite passes. Browser evidence covers manager sign-in, denial for other users, sign-out and unchanged Clerk sign-in for public roles. |
