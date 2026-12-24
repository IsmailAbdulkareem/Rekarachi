# MGTA-02 · Management configuration

As an operator, I can configure one Supabase Auth manager for the approved management flow. This task implements the settings portion of MGT-02 through MGT-04.

| ID | Given | When | Then |
| --- | --- | --- | --- |
| MC-01 | A valid Supabase project URL, publishable key and manager UUID | The API loads settings | Startup accepts the values and settings mask the key. |
| MC-02 | A missing or malformed required management setting | The API starts | Startup fails with the field name and without exposing supplied values. |
| MC-03 | Valid database settings without management settings | The standalone readiness command runs | It can evaluate the database independently of management configuration. |

Scope covers settings and environment templates. Session verification, user provisioning and the login page belong to subsequent tasks.
