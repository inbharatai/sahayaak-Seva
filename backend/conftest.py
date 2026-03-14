"""Root conftest — ensures DB is initialised before any test in the backend."""
import os
import sys

os.environ.setdefault("SAHAAYAK_REQUIRE_API_KEY", "true")
os.environ.setdefault("SAHAAYAK_API_KEY", "test-secret")

sys.path.insert(0, os.path.dirname(__file__))

from database import init_db  # noqa: E402

init_db()
