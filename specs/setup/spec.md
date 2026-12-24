# Setup specification · Foundation and first preview

Approved · Branch `setup/project` · Guide page 9

## Objective and user stories

- As a developer, I can start both services from a clean checkout and verify API reachability independently of database readiness.
- As a demo operator, I can prepare predictable fictional records repeatedly without duplicating them.
- As a resident, I need uploaded photos to remain private even before login is available.

## Scope and business rules

Include a Next.js shell, FastAPI health check, configuration validation, database readiness check, initial migrations, repeatable lookup data, private storage and a minimal preview check. Preserve frontend/ and backend/. Use test infrastructure and clearly labeled fictional data. No protected business routes may be accessible during setup.

Exclude login, reports, AI analysis, maps, listings, offers, settlement and production rollout. Preview publication requires separate authorization.

## Functional requirements and acceptance criteria

| ID | Requirement and owner | Given | When | Then |
| --- | --- | --- | --- | --- |
| S1 | Frontend and API owners provide documented startup and connectivity | A clean checkout with valid test settings and dependencies installed | Both services start and the shell calls GET /health from an allowed origin | HTTP 200 returns only a status field and the shell indicates success. A separate readiness check reaches the test database. Repeat the health check on the authorized preview. |
| S2 | API owner validates required settings | DATABASE_URL is missing or blank and other settings are valid | FastAPI starts | Startup exits unsuccessfully before serving requests. Diagnostics identify the setting and reveal no credentials. |
| S3 | Database owner provides repeatable seed data | A migrated, empty test database | The demo seed runs twice | Both runs leave the same three areas with reviewed centers and two crews, with identical IDs and no duplicates. |
| S4 | Storage owner protects photos | A known test photo exists in the configured bucket | An anonymous client requests it directly without a signature | The bucket is private and the response contains no photo bytes. |

## Edge cases and error handling

- If the API is unreachable, the shell shows a connection error and no success indicator.
- If the database is unreachable with valid configuration, readiness fails separately. A healthy process alone cannot establish readiness.
- If storage is public or unauthenticated access succeeds, S4 fails and the preview cannot be accepted. Never fall back to public files.
- Record unavailable live checks as untested. Never expose connection strings, tokens or private paths in public responses.

## Inputs needed for live verification

A dedicated test database, private bucket, reviewed area centers, approved preview origins and hosting access are needed for the corresponding checks. Keep credentials in local or hosted secret settings.
