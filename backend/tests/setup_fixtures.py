"""Synthetic configuration for the setup acceptance tests."""

import json

LOCAL_ORIGIN = "http://localhost:3000"
PREVIEW_ORIGIN = "https://preview.example.invalid"
MANAGER_ID = "user_0123456789abcdefghijklmnopq"
REDACTION_MARKER = "synthetic-redaction-canary"


def synthetic_environment():
    return {
        "DATABASE_URL": f"postgresql://fixture:{REDACTION_MARKER}@127.0.0.1:1/demo",
        "MANAGEMENT_CLERK_USER_ID": MANAGER_ID,
        "ALLOWED_ORIGINS": json.dumps([LOCAL_ORIGIN, PREVIEW_ORIGIN]),
        "SUPABASE_SECRET_KEY": REDACTION_MARKER,
    }
