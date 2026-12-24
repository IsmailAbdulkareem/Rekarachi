# MGTA-02 plan

Extend the existing Pydantic Settings class with the Supabase project URL, publishable key and management Auth UUID. Replace the management-specific Clerk ID and retain the existing CORS configuration. Keep DatabaseSettings independent. Continue using startup's field-only diagnostics.

Update backend and frontend environment templates with the public project URL and publishable key. Keep the manager UUID in the backend template. Reuse pytest and the existing startup process tests to check missing and malformed values, configuration precedence, redaction, health and readiness. No dependency or API additions are needed.
