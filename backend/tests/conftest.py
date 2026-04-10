"""Shared test fixtures — ensures DB is initialised before any test runs."""
import os
import sys

# ── Environment (must be set before importing main) ──────────────────────
os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"
os.environ["SAHAAYAK_RATE_LIMIT_MAX_REQUESTS"] = "5000"

# Ensure the backend directory is on sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database import init_db  # noqa: E402

# Initialise DB tables once for the entire test session
init_db()
