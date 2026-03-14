"""Shared test fixtures — ensures DB is initialised before any test runs."""
import os
import sys

# ── Environment (must be set before importing main) ──────────────────────
os.environ.setdefault("SAHAAYAK_REQUIRE_API_KEY", "true")
os.environ.setdefault("SAHAAYAK_API_KEY", "test-secret")

# Ensure the backend directory is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database import init_db  # noqa: E402

# Initialise DB tables once for the entire test session
init_db()
