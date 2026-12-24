"""Synthetic configuration for the setup acceptance tests."""

import json

LOCAL_ORIGIN = "http://localhost:3000"
PREVIEW_ORIGIN = "https://preview.example.invalid"
MANAGER_ID = "547c63c2-0ba6-4c78-90ed-e026aea8b57d"
SUPABASE_PROJECT = "https://management.example.invalid"
SUPABASE_PUBLISHABLE_KEY = "sb_publishable_fixture"
REDACTION_MARKER = "synthetic-redaction-canary"


def synthetic_environment():
    return {
        "DATABASE_URL": f"postgresql://fixture:{REDACTION_MARKER}@127.0.0.1:1/demo",
        "MANAGEMENT_SUPABASE_USER_ID": MANAGER_ID,
        "SUPABASE_URL": SUPABASE_PROJECT,
        "SUPABASE_PUBLISHABLE_KEY": SUPABASE_PUBLISHABLE_KEY,
        "ALLOWED_ORIGINS": json.dumps([LOCAL_ORIGIN, PREVIEW_ORIGIN]),
        "SUPABASE_SECRET_KEY": REDACTION_MARKER,
    }
