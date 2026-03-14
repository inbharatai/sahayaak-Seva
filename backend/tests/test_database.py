"""Tests for database initialization, indexes, and context manager."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_init_db_creates_tables():
    """Test that init_db creates all expected tables."""
    import database
    # Use a temp file to avoid polluting the main DB
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        with database.get_db() as conn:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
            table_names = {row["name"] for row in tables}
            expected = {
                "children", "mothers", "visits", "notes", "documents",
                "reminders", "memory", "audit_logs", "reports",
                "offline_queue", "news_cache",
            }
            assert expected.issubset(table_names), f"Missing tables: {expected - table_names}"
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)


def test_init_db_creates_indexes():
    """Test that init_db creates performance indexes."""
    import database
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        with database.get_db() as conn:
            indexes = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
            ).fetchall()
            index_names = {row["name"] for row in indexes}
            assert len(index_names) >= 10, f"Expected at least 10 indexes, got {len(index_names)}"
            assert "idx_children_classification" in index_names
            assert "idx_mothers_risk_level" in index_names
            assert "idx_visits_visit_date" in index_names
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)


def test_get_db_context_manager_commits():
    """Test that get_db commits on success."""
    import database
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        with database.get_db() as conn:
            conn.execute(
                "INSERT INTO notes (title, content) VALUES (?, ?)",
                ("test", "test content"),
            )
        # Verify data persisted
        with database.get_db() as conn:
            row = conn.execute("SELECT * FROM notes WHERE title = 'test'").fetchone()
            assert row is not None
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)


def test_get_db_context_manager_rollbacks_on_error():
    """Test that get_db rolls back on exception."""
    import database
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        try:
            with database.get_db() as conn:
                conn.execute(
                    "INSERT INTO notes (title, content) VALUES (?, ?)",
                    ("rollback_test", "content"),
                )
                raise ValueError("force rollback")
        except ValueError:
            pass
        # Verify data was rolled back
        with database.get_db() as conn:
            row = conn.execute("SELECT * FROM notes WHERE title = 'rollback_test'").fetchone()
            assert row is None
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)


def test_foreign_keys_enabled():
    """Test that foreign keys are enforced."""
    import database
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        conn = database.get_connection()
        fk_status = conn.execute("PRAGMA foreign_keys").fetchone()
        assert fk_status[0] == 1
        conn.close()
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)


def test_wal_mode_enabled():
    """Test that WAL journal mode is set."""
    import database
    original_path = database.DB_PATH
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        database.DB_PATH = f.name
    try:
        database.init_db()
        conn = database.get_connection()
        mode = conn.execute("PRAGMA journal_mode").fetchone()
        assert mode[0] == "wal"
        conn.close()
    finally:
        database.DB_PATH = original_path
        os.unlink(f.name)
