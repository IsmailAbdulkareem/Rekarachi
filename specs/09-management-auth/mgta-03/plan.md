# MGTA-03 plan

Use backend/app/auth/management.py for bearer-token routing, bounded provider checks and matching the verified Auth UUID. Only configured issuer URLs can select a verification path. Use the official Clerk SDK for public identities. Expose the protected role through backend/app/main.py. Use MGTA-01 fixtures for regression tests.
