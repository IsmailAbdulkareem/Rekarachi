# ReKarachi technical requirements

Draft for review · Source guide pages 4–7, 9–20 and 22. Keep the existing directory names.

## Service boundaries

- Preserve frontend/app, Next.js 16.5.3 App Router, React 19.3.1, strict TypeScript, Tailwind CSS 4 and the npm lockfile. Use accessible, mobile-first screens with loading, empty, success and error states.
- Use backend/ for FastAPI, typed settings, Pydantic contracts, domain services, migrations and pytest. Keep the public GET /health separate from database readiness. Business endpoints use /v1.
- Only FastAPI accesses Supabase PostgreSQL, private object storage and Gemini. The management sign-in flow uses the same project's Supabase Auth service. Use HTTPS in deployment. Allow explicit browser origins and required methods, preflight, Authorization, Content-Type and Idempotency-Key. Never publicly cache personalized responses.

## Identity and API

Verify Clerk bearer tokens on the server for resident and Kabari access, including issuer, validity, authorized origins and subject. Management uses Supabase Auth and exactly one server-configured MANAGEMENT_SUPABASE_USER_ID. Management access requires a valid session from the configured Supabase project and an exact match to that Auth user UUID. Management is sign-in only. Resolve GET /v1/me before protected screens. POST /v1/onboarding atomically fixes user or kabari on first use. Same-role retries succeed and changes conflict. See the [approved management specification](specs/09-management-auth/spec.md).

Guard each record and action. Management handles report transitions. Residents see their own receipts and listings. Dealers see sanitized open listings. Only pickup participants see authorized contact. Public hotspots expose area name, center and open count only.

Reject unexpected role, ownership and total fields. Return errors with code, message and optional field. Use 401 for invalid sessions, 403 for denied roles, 404 for hidden records, 409 for stale or closed actions, 413 for oversized uploads and 422 for invalid data.

## Data integrity

Use UUID resource IDs, UTC timestamps, restricted database access and versioned migrations. Keep profiles, areas, crews, photos, reports, report_events, listings, listing_contacts, offers, pickups and request_keys separate. Enforce unique actor/operation/key combinations and replay matching creates only. Commit report events with their changes.

Lock listings during acceptance. Enforce one bid per dealer per listing, one accepted offer and one pickup bound to that offer. Store positive decimal rates (12,2) and weights (10,3). Multiply frozen rate by seller-confirmed kg on the server and round the final PKR amount half up to two places.

## Photos and AI

Accept JPEG, PNG or WebP up to 3 MiB. Limit decoded pixels, re-encode without metadata and store privately. Check ownership and purpose before use. Issue short-lived signed reads only after authorization. Compare proof digests against immutable originals. Send only consented image bytes and intent to Gemini. Validate typed suggestions and allow correction. Fall back to manual input on missing key, unclear results, invalid output, quota errors or an eight-second timeout.

## Configuration and verification

Use placeholder-only .env.example files. Keep local values out of Git and logs.

| Location | Settings |
| --- | --- |
| Frontend public | NEXT_PUBLIC_API_BASE_URL, NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY |
| Frontend server | CLERK_SECRET_KEY |
| Backend identity and CORS | CLERK_SECRET_KEY, CLERK_ISSUER, MANAGEMENT_SUPABASE_USER_ID, SUPABASE_PUBLISHABLE_KEY, ALLOWED_ORIGINS |
| Backend data | DATABASE_URL, SUPABASE_URL, SUPABASE_SECRET_KEY, STORAGE_BUCKET |
| Backend AI | GEMINI_API_KEY, GEMINI_MODEL |

Approve dependencies before adding them. Write acceptance tests first. Run lint, type checks, UI tests, production build and backend tests as applicable. Distinguish mocks from live checks. Use dedicated test data for integration, privacy and concurrency checks. Preview deployment needs approved hosting and configuration.
