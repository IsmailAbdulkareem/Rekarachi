# Clerk frontend acceptance checks

1. Open the homepage signed out. Expect HTTP 200 and visible Sign in and Sign up controls. Open the sign-in dialog and dismiss it.
2. With an existing Clerk user, sign in. Expect the account control, then sign out and verify the signed-out controls return.
3. Run npm test, npm run lint, TypeScript and the Next.js production build from frontend/.

## Observed results

All 15 existing frontend tests, ESLint, TypeScript and the production build passed. Next.js recognized the proxy and partially prerendered the homepage.

Both the existing dev server and a fresh local production process returned HTTP 500. The production diagnostic pointed to Clerk key configuration. Browser sign-in, sign-up and signed-in account checks are pending. Verify that frontend/.env.local supplies NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY and CLERK_SECRET_KEY from the same development instance, then rebuild and restart the frontend.
