# Clerk frontend implementation plan

Install the official @clerk/nextjs SDK with npm. Add Clerk middleware to frontend/proxy.ts with the documented matcher. Add ClerkProvider inside the root layout body and wrap the homepage header controls in Suspense. Document the two key names in frontend/.env.example.

No data model or API contract changes. Keep the Clerk secret server-side. Verify the existing suite, lint, TypeScript, production build and signed-out rendering. Use an existing user for session verification when available.
