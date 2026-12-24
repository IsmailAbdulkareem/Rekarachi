# Management authentication implementation plan

Proposed for approval on `feature/09-management-auth`. Follow the [approved specification](spec.md).

## Frontend

Add a Management link in the homepage header and a sign-in form under `frontend/app/management/`. Use the official Supabase JavaScript and SSR packages for password sign-in, session refresh and sign-out. Handle Supabase session refresh only for the management area in the existing Next.js proxy and preserve Clerk middleware for resident and Kabari routes. Keep the management check inside the request-time render boundary for Cache Components. Return the login form until a server-side request to FastAPI confirms the management role. Do not prerender or share-cache session-dependent responses.

## FastAPI

Extend typed settings with the Supabase project URL, publishable key and one required management Auth UUID. Update the existing startup tests and environment templates for the approved migration from MANAGEMENT_CLERK_USER_ID. Keep database readiness independent. Add the auth dependencies under `backend/app/auth/` and use them in `GET /v1/me` and future protected management endpoints. The existing PostgreSQL configuration and tables require no migration for this slice.

Use a bounded HTTPX request to the configured project's Auth user endpoint to verify the bearer token and obtain the authenticated user ID. Match the verified ID against MANAGEMENT_SUPABASE_USER_ID. Use the approved Clerk verification path to distinguish a verified resident or Kabari session from invalid credentials. Token claims alone never grant access. Apply the same guard to every future management API.

For the management flow, a verified manager receives HTTP 200 and `{"role":"management"}` from `GET /v1/me`. Invalid, absent, expired and wrong-project credentials receive 401. Verified callers outside the management role receive 403 on management endpoints. An auth provider outage or timeout returns 503. The UI shows a retryable message and withholds protected content. Use the existing error shape and redact tokens, passwords and provider response bodies.

## Dependencies and configuration

Propose adding `@supabase/supabase-js` and `@supabase/ssr` to the frontend and the official Clerk Python SDK for server-side Clerk verification if it remains absent. Reuse HTTPX and pytest on the backend. Pin compatible versions after dependency approval. Use the same Supabase Auth project in both environment templates. Keep SUPABASE_SECRET_KEY and DATABASE_URL server-side. The designated manager is created or invited through Supabase Auth after the account email is provided and the project is confirmed.

## Verification

Write acceptance tests before implementation. Use synthetic identities and mocked provider responses for authorization, configuration and outages. Run pytest, Vitest, lint, TypeScript and the Next.js build. In a development Supabase project, check sign-in and sign-out as the designated manager, denial for another Supabase user, and continued Clerk sign-in for public roles. Record separate evidence for mocked and live checks.

References

- [Supabase SSR setup](https://supabase.com/docs/guides/auth/server-side/creating-a-client?queryGroups=framework&framework=nextjs)
- [Supabase password sign-in](https://supabase.com/docs/reference/javascript/auth-signinwithpassword)
- [Supabase JWT verification](https://supabase.com/docs/guides/auth/jwts)
