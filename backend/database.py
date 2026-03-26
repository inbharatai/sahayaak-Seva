import re
import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.environ.get(
    "SAHAAYAK_DB_PATH",
    os.path.join(os.path.dirname(__file__), "sahaayakseva.db"),
)

# Whitelist of valid SQL identifiers to prevent injection via ensure_column
_VALID_IDENTIFIER = re.compile(r"^[a-zA-Z_]\w{0,63}$")


def ensure_column(conn, table: str, column: str, definition: str):
    if not _VALID_IDENTIFIER.match(table) or not _VALID_IDENTIFIER.match(column):
        raise ValueError(f"Invalid SQL identifier: table={table}, column={column}")
    existing = conn.execute(f"PRAGMA table_info({table})").fetchall()
    existing_names = {row[1] for row in existing}
    if column not in existing_names:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS children (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age_months INTEGER NOT NULL,
                weight REAL NOT NULL,
                height REAL NOT NULL,
                gender TEXT DEFAULT 'unknown',
                guardian_name TEXT,
                guardian_phone TEXT,
                classification TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS mothers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER,
                phone TEXT,
                address TEXT,
                due_date DATE,
                last_visit DATE,
                health_notes TEXT,
                risk_level TEXT DEFAULT 'normal',
                num_children INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_type TEXT NOT NULL,
                mother_id INTEGER,
                child_id INTEGER,
                visit_date DATE NOT NULL,
                notes TEXT,
                worker_name TEXT,
                location TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (mother_id) REFERENCES mothers(id) ON DELETE SET NULL,
                FOREIGN KEY (child_id) REFERENCES children(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                tags TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_type TEXT,
                extracted_text TEXT,
                ai_analysis TEXT,
                category TEXT DEFAULT 'general',
                stored_path TEXT,
                related_mother_id INTEGER,
                related_child_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (related_mother_id) REFERENCES mothers(id) ON DELETE SET NULL,
                FOREIGN KEY (related_child_id) REFERENCES children(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TIMESTAMP NOT NULL,
                is_completed INTEGER DEFAULT 0,
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL UNIQUE,
                value TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                entity_type TEXT,
                entity_id INTEGER,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_type TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                children_count INTEGER DEFAULT 0,
                mothers_count INTEGER DEFAULT 0,
                visits_count INTEGER DEFAULT 0,
                worker_name TEXT,
                report_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS offline_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                payload TEXT NOT NULL,
                synced INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS news_cache (
                cache_key TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                due_at TIMESTAMP NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'active',
                notified INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS vector_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                namespace TEXT NOT NULL,
                text TEXT NOT NULL,
                vector TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS push_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_ref TEXT NOT NULL,
                endpoint TEXT NOT NULL UNIQUE,
                subscription_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        ensure_column(conn, "documents", "stored_path", "TEXT")
        ensure_column(conn, "reminders", "notified", "INTEGER DEFAULT 0")

        # Performance indexes
        conn.executescript("""
            CREATE INDEX IF NOT EXISTS idx_children_classification ON children(classification);
            CREATE INDEX IF NOT EXISTS idx_children_created_at ON children(created_at);
            CREATE INDEX IF NOT EXISTS idx_mothers_risk_level ON mothers(risk_level);
            CREATE INDEX IF NOT EXISTS idx_mothers_due_date ON mothers(due_date);
            CREATE INDEX IF NOT EXISTS idx_mothers_last_visit ON mothers(last_visit);
            CREATE INDEX IF NOT EXISTS idx_visits_visit_date ON visits(visit_date);
            CREATE INDEX IF NOT EXISTS idx_visits_mother_id ON visits(mother_id);
            CREATE INDEX IF NOT EXISTS idx_visits_child_id ON visits(child_id);
            CREATE INDEX IF NOT EXISTS idx_notes_category ON notes(category);
            CREATE INDEX IF NOT EXISTS idx_notes_updated_at ON notes(updated_at);
            CREATE INDEX IF NOT EXISTS idx_reminders_due_date ON reminders(due_date);
            CREATE INDEX IF NOT EXISTS idx_reminders_is_completed ON reminders(is_completed);
            CREATE INDEX IF NOT EXISTS idx_reports_report_date ON reports(report_date);
            CREATE INDEX IF NOT EXISTS idx_audit_logs_entity_type ON audit_logs(entity_type);
            CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at);
            CREATE INDEX IF NOT EXISTS idx_documents_category ON documents(category);
            CREATE INDEX IF NOT EXISTS idx_memory_key ON memory(key);
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
            CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);
            CREATE INDEX IF NOT EXISTS idx_vector_memory_namespace ON vector_memory(namespace);
            CREATE INDEX IF NOT EXISTS idx_push_subscriptions_user_ref ON push_subscriptions(user_ref);
        """)

        # Retention: prune audit logs older than 90 days and stale news cache (>24h)
        conn.execute("DELETE FROM audit_logs WHERE created_at < datetime('now', '-90 days')")
        conn.execute("DELETE FROM news_cache WHERE fetched_at < datetime('now', '-24 hours')")
