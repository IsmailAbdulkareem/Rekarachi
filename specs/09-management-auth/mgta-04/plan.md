# Screen plan

Use Supabase SSR cookies only for management. Refresh in proxy.ts and validate the access token through FastAPI GET /v1/me before rendering the workspace. Add responsive controls and errors to app/management. Test via build, Vitest, lint, TypeScript and local Chrome. No schema change.
