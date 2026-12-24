"""S2: exercise the real server entry point with isolated, synthetic settings."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from setup_fixtures import (
    LOCAL_ORIGIN,
    MANAGER_ID,
    REDACTION_MARKER,
    SUPABASE_PUBLISHABLE_KEY,
    synthetic_environment,
)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("DATABASE_URL", None),
        ("DATABASE_URL", ""),
        ("DATABASE_URL", "   "),
        ("DATABASE_URL", f"https://example.invalid/{REDACTION_MARKER}"),
        ("DATABASE_URL", f"postgresql://localhost:bad-port/{REDACTION_MARKER}"),
        ("MANAGEMENT_SUPABASE_USER_ID", None),
        ("MANAGEMENT_SUPABASE_USER_ID", " "),
        ("MANAGEMENT_SUPABASE_USER_ID", "*"),
        ("MANAGEMENT_SUPABASE_USER_ID", f"{MANAGER_ID},{MANAGER_ID}"),
        ("MANAGEMENT_SUPABASE_USER_ID", REDACTION_MARKER),
        ("SUPABASE_URL", None),
        ("SUPABASE_URL", f"https://{REDACTION_MARKER}@management.example.invalid"),
        ("SUPABASE_PUBLISHABLE_KEY", None),
        ("SUPABASE_PUBLISHABLE_KEY", " "),
        ("ALLOWED_ORIGINS", None),
        ("ALLOWED_ORIGINS", ""),
        ("ALLOWED_ORIGINS", "[]"),
        ("ALLOWED_ORIGINS", json.dumps([LOCAL_ORIGIN, "*"])),
        ("ALLOWED_ORIGINS", json.dumps([f"{LOCAL_ORIGIN}/{REDACTION_MARKER}"])),
        ("ALLOWED_ORIGINS", f"[{REDACTION_MARKER}"),
    ],
    ids=[
        "db-missing", "db-empty", "db-spaces", "db-scheme", "db-port",
        "manager-missing", "manager-blank", "manager-wildcard", "manager-list",
        "manager-malformed", "supabase-url-missing", "supabase-url-credentials",
        "supabase-key-missing", "supabase-key-blank",
        "origins-missing", "origins-empty", "origins-none",
        "origins-wildcard", "origins-path", "origins-invalid-json",
    ],
)
def test_invalid_settings_stop_startup(tmp_path, field, value):
    # A clean working directory prevents a developer's .env filling missing fields.
    inherited = ("SYSTEMROOT", "PATH", "TEMP", "TMP")
    env = {key: os.environ[key] for key in inherited if key in os.environ}
    env.update(synthetic_environment())
    if value is None:
        del env[field]
    else:
        env[field] = value

    try:
        result = subprocess.run(
            [
                sys.executable, "-m", "uvicorn", "app.main:app",
                "--app-dir", str(Path(__file__).resolve().parents[1]),
                "--host", "127.0.0.1", "--port", "0", "--no-use-colors",
            ],
            cwd=tmp_path, env=env, capture_output=True, text=True, timeout=15,
        )
    except subprocess.TimeoutExpired:
        pytest.fail("Invalid configuration did not stop the server in time")

    output = result.stdout + result.stderr
    assert result.returncode != 0
    if "No module named 'app'" in output or 'Could not import module "app.main"' in output:
        pytest.fail("Missing app.main entry point prevented startup validation")
    if any(
        token in output
        for token in (REDACTION_MARKER, MANAGER_ID, LOCAL_ORIGIN, SUPABASE_PUBLISHABLE_KEY)
    ):
        pytest.fail("Configuration values appeared in startup diagnostics")
    if field not in output:
        pytest.fail(f"Startup did not identify {field}")
    assert "Application startup complete" not in output
    assert "Traceback (most recent call last)" not in output
