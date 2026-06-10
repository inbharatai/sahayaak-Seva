import re
import sqlite3
import os
from contextlib import contextmanager

# ── Database mode detection ────────────────────────────────────────────────────
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_POSTGRES = DATABASE_URL.startswith("postgresql://") or DATABASE_URL.startswith("postgres://")

# If DATABASE_URL is set but PostgreSQL is unreachable, fall back to SQLite.
# This prevents total service outage when Supabase is misconfigured or down.
_POSTGRES_FALLBACK_TO_SQLITE = os.environ.get("POSTGRES_FALLBACK_TO_SQLITE", "true").lower() in ("true", "1", "yes")

DB_PATH = os.environ.get(
    "SAHAAYAK_DB_PATH",
    os.path.join(os.path.dirname(__file__), "sahaayakseva.db"),
)

# ── Probe PostgreSQL connectivity ──────────────────────────────────────────────
if USE_POSTGRES and _POSTGRES_FALLBACK_TO_SQLITE:
    try:
        import psycopg
        from psycopg.rows import dict_row
        # Quick connectivity probe — try a direct connection with 5s timeout
        _probe_conn = psycopg.connect(DATABASE_URL, connect_timeout=5, row_factory=dict_row)
        _probe_conn.execute("SELECT 1")
        _probe_conn.close()
        import logging
        logging.getLogger("sahaayak").info("PostgreSQL connection verified — using Supabase")
    except Exception as _e:
        import logging
        logging.getLogger("sahaayak").warning(
            f"PostgreSQL connection failed ({type(_e).__name__}: {_e}). "
            f"Falling back to SQLite. Fix DATABASE_URL to use Supabase."
        )
        USE_POSTGRES = False

# Whitelist of valid SQL identifiers to prevent injection via ensure_column
_VALID_IDENTIFIER = re.compile(r"^[a-zA-Z_]\w{0,63}$")

# ── SQLite datetime() / date() → Postgres NOW() / CURRENT_DATE translation ───
_SQLITE_DATETIME_OFFSET_RE = re.compile(
    r"datetime\(\s*'now'\s*,\s*'([+-]\d+)\s+(\w+)'\s*\)",
    re.IGNORECASE,
)
_SQLITE_DATE_OFFSET_RE = re.compile(
    r"date\(\s*'now'\s*,\s*'([+-]\d+)\s+(\w+)'\s*\)",
    re.IGNORECASE,
)


def _translate_sql(sql: str) -> str:
    """Translate SQLite-specific SQL to Postgres-compatible SQL.

    Handles all SQLite date/time patterns present in the codebase:
      datetime('now', '+N unit') → NOW() + INTERVAL 'N unit'
      datetime('now', '-N unit') → NOW() - INTERVAL 'N unit'
      datetime('now')            → NOW()
      date('now', '+N unit')     → CURRENT_DATE + INTERVAL 'N unit'
      date('now', '-N unit')     → CURRENT_DATE - INTERVAL 'N unit'
      date('now')                → CURRENT_DATE
    """
    # Replace ? placeholders with %s
    sql = sql.replace("?", "%s")

    def _offset_repl(base: str):
        def _repl(m):
            sign = m.group(1)
            unit = m.group(2)
            n = sign.lstrip("+")
            op = "-" if n != sign else "+"
            return f"{base} {op} INTERVAL '{n.lstrip('-')} {unit}'"
        return _repl

    # datetime('now', '+/-N unit') → NOW() ± INTERVAL
    sql = _SQLITE_DATETIME_OFFSET_RE.sub(_offset_repl("NOW()"), sql)
    # date('now', '+/-N unit') → CURRENT_DATE ± INTERVAL
    sql = _SQLITE_DATE_OFFSET_RE.sub(_offset_repl("CURRENT_DATE"), sql)
    # datetime('now') (no offset) → NOW()
    sql = re.sub(r"datetime\(\s*'now'\s*\)", "NOW()", sql, flags=re.IGNORECASE)
    # date('now') (no offset) → CURRENT_DATE
    sql = re.sub(r"date\(\s*'now'\s*\)", "CURRENT_DATE", sql, flags=re.IGNORECASE)
    return sql


# ── Postgres cursor/connection wrappers ──────────────────────────────────────
if USE_POSTGRES:
    try:
        import psycopg
        import psycopg_pool
        from psycopg.rows import dict_row, tuple_row
    except ImportError as _e:
        raise RuntimeError(
            "DATABASE_URL points to Postgres but psycopg/psycopg_pool is not installed. "
            "Run: pip install 'psycopg[binary]' psycopg-pool"
        ) from _e

    # Connection pool — shared across all workers in the process.
    # min_size=1 keeps one connection warm so the first request is fast.
    _pg_pool: "psycopg_pool.ConnectionPool | None" = None

    def _get_pool() -> "psycopg_pool.ConnectionPool":
        global _pg_pool
        if _pg_pool is None:
            _pg_pool = psycopg_pool.ConnectionPool(
                DATABASE_URL,
                kwargs={"row_factory": dict_row},
                min_size=1,
                max_size=5,
                open=True,
            )
        return _pg_pool

    class _PgCursor:
        """Wraps a psycopg cursor to expose sqlite3 cursor API (lastrowid, fetchone, fetchall)."""

        def __init__(self, cur, pg_conn, is_insert: bool = False):
            self._cur = cur
            self._pg_conn = pg_conn
            self.lastrowid: int | None = None
            if is_insert:
                try:
                    id_cur = pg_conn.cursor(row_factory=tuple_row)
                    id_cur.execute("SELECT lastval()")
                    row = id_cur.fetchone()
                    self.lastrowid = int(row[0]) if row else None
                except Exception:
                    # Sequence may not exist for some tables; fall back to RETURNING
                    self.lastrowid = None

        def fetchone(self):
            return self._cur.fetchone()

        def fetchall(self):
            return self._cur.fetchall()

        @property
        def rowcount(self) -> int:
            return self._cur.rowcount

    class _PsycoWrapper:
        """Wraps a psycopg connection to expose the sqlite3 connection API used by all routers."""

        def __init__(self, conn):
            self._conn = conn

        def execute(self, sql: str, params=()):
            pg_sql = _translate_sql(sql)
            cur = self._conn.execute(pg_sql, params if params else ())
            is_insert = pg_sql.strip().upper().startswith("INSERT")
            return _PgCursor(cur, self._conn, is_insert=is_insert)

        def executemany(self, sql: str, params_seq):
            pg_sql = _translate_sql(sql)
            return self._conn.executemany(pg_sql, params_seq)

        def executescript(self, sql: str):
            for stmt in sql.split(";"):
                stmt = stmt.strip()
                if stmt:
                    self._conn.execute(stmt)

        def commit(self):
            self._conn.commit()

        def rollback(self):
            self._conn.rollback()

        def close(self):
            self._conn.close()

    def get_connection() -> _PsycoWrapper:
        conn = _get_pool().getconn()
        return _PsycoWrapper(conn)

    @contextmanager
    def get_db():
        pool = _get_pool()
        with pool.connection() as pg_conn:
            pg_conn.autocommit = False
            wrapper = _PsycoWrapper(pg_conn)
            try:
                yield wrapper
                pg_conn.commit()
            except Exception:
                pg_conn.rollback()
                raise

    def ensure_column(conn, table: str, column: str, definition: str):
        """No-op for Postgres — all columns are created by bootstrap_supabase.py."""
        if not _VALID_IDENTIFIER.match(table) or not _VALID_IDENTIFIER.match(column):
            raise ValueError(f"Invalid SQL identifier: table={table}, column={column}")

else:
    # ── SQLite mode (default for local dev and all tests) ─────────────────────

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


# ── PostgreSQL schema (mirrors bootstrap_supabase.py) ─────────────────────────
_PG_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS children (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    age_months INTEGER NOT NULL,
    weight DOUBLE PRECISION NOT NULL,
    height DOUBLE PRECISION NOT NULL,
    gender TEXT DEFAULT 'unknown',
    guardian_name TEXT,
    guardian_phone TEXT,
    classification TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mothers (
    id SERIAL PRIMARY KEY,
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

CREATE TABLE IF NOT EXISTS patients (
    id SERIAL PRIMARY KEY,
    type TEXT NOT NULL DEFAULT 'adult' CHECK(type IN ('child','mother','adult','elderly')),
    name TEXT NOT NULL,
    age INTEGER,
    age_months INTEGER,
    gender TEXT DEFAULT 'unknown',
    phone TEXT,
    address TEXT,
    guardian_name TEXT,
    guardian_phone TEXT,
    weight DOUBLE PRECISION,
    height DOUBLE PRECISION,
    classification TEXT,
    due_date DATE,
    last_visit DATE,
    risk_level TEXT DEFAULT 'normal',
    num_children INTEGER DEFAULT 0,
    health_notes TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS visits (
    id SERIAL PRIMARY KEY,
    visit_type TEXT NOT NULL,
    mother_id INTEGER,
    child_id INTEGER,
    visit_date DATE NOT NULL,
    notes TEXT,
    worker_name TEXT,
    location TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mother_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (child_id) REFERENCES patients(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    tags TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    filename TEXT NOT NULL,
    file_type TEXT,
    extracted_text TEXT,
    ai_analysis TEXT,
    category TEXT DEFAULT 'general',
    stored_path TEXT,
    patient_id INTEGER,
    visit_id INTEGER,
    media_kind TEXT DEFAULT 'document',
    source_type TEXT DEFAULT 'upload',
    review_status TEXT DEFAULT 'not_required',
    doctor_name TEXT,
    doctor_registration TEXT,
    doctor_notes TEXT,
    reviewed_at TIMESTAMP,
    related_mother_id INTEGER,
    related_child_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (related_mother_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (related_child_id) REFERENCES patients(id) ON DELETE SET NULL,
    FOREIGN KEY (visit_id) REFERENCES visits(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS reminders (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    due_date TIMESTAMP NOT NULL,
    is_completed INTEGER DEFAULT 0,
    category TEXT DEFAULT 'general',
    notified INTEGER DEFAULT 0,
    calendar_event_uid TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS memory (
    id SERIAL PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id INTEGER,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
    action TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    payload TEXT NOT NULL,
    synced INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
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
    id SERIAL PRIMARY KEY,
    namespace TEXT NOT NULL,
    text TEXT NOT NULL,
    vector TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS push_subscriptions (
    id SERIAL PRIMARY KEY,
    user_ref TEXT NOT NULL,
    endpoint TEXT NOT NULL UNIQUE,
    subscription_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS field_survey_responses (
    id SERIAL PRIMARY KEY,
    response_id TEXT NOT NULL UNIQUE,
    date_time TEXT NOT NULL,
    rha_email TEXT,
    rha_name TEXT,
    branch_name TEXT,
    geo_location TEXT,
    village_name TEXT,
    household_number TEXT,
    patient_name TEXT,
    patient_gender TEXT,
    patient_age INTEGER,
    patient_mobile_number TEXT,
    present_absent TEXT,
    under_treatment TEXT,
    aware_of_rhcf TEXT,
    patient_illness TEXT,
    eye_test TEXT,
    bp_reading TEXT,
    sugar_test TEXT,
    proposed_visit_date TEXT,
    transcript TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prescriptions (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
    draft_json TEXT NOT NULL,
    screening_json TEXT,
    verified INTEGER DEFAULT 0,
    doctor_name TEXT,
    doctor_registration TEXT,
    verified_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patient_encounters (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
    worker_name TEXT,
    worker_email TEXT,
    branch_name TEXT,
    geo_location TEXT,
    village_name TEXT,
    household_number TEXT,
    present_absent TEXT,
    under_treatment TEXT,
    aware_of_rhcf TEXT,
    patient_illness TEXT,
    eye_test TEXT,
    bp_reading TEXT,
    sugar_test TEXT,
    proposed_visit_date TEXT,
    transcript TEXT,
    source TEXT DEFAULT 'field_visit',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

_PG_INDEXES_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_children_classification ON children(classification)",
    "CREATE INDEX IF NOT EXISTS idx_children_created_at ON children(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_mothers_risk_level ON mothers(risk_level)",
    "CREATE INDEX IF NOT EXISTS idx_mothers_due_date ON mothers(due_date)",
    "CREATE INDEX IF NOT EXISTS idx_mothers_last_visit ON mothers(last_visit)",
    "CREATE INDEX IF NOT EXISTS idx_visits_visit_date ON visits(visit_date)",
    "CREATE INDEX IF NOT EXISTS idx_visits_mother_id ON visits(mother_id)",
    "CREATE INDEX IF NOT EXISTS idx_visits_child_id ON visits(child_id)",
    "CREATE INDEX IF NOT EXISTS idx_notes_category ON notes(category)",
    "CREATE INDEX IF NOT EXISTS idx_notes_updated_at ON notes(updated_at)",
    "CREATE INDEX IF NOT EXISTS idx_reminders_due_date ON reminders(due_date)",
    "CREATE INDEX IF NOT EXISTS idx_reminders_is_completed ON reminders(is_completed)",
    "CREATE INDEX IF NOT EXISTS idx_reports_report_date ON reports(report_date)",
    "CREATE INDEX IF NOT EXISTS idx_audit_logs_entity_type ON audit_logs(entity_type)",
    "CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_documents_category ON documents(category)",
    "CREATE INDEX IF NOT EXISTS idx_documents_patient_id ON documents(patient_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_visit_id ON documents(visit_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_related_mother_id ON documents(related_mother_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_related_child_id ON documents(related_child_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_media_kind ON documents(media_kind)",
    "CREATE INDEX IF NOT EXISTS idx_documents_review_status ON documents(review_status)",
    "CREATE INDEX IF NOT EXISTS idx_memory_key ON memory(key)",
    "CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)",
    "CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at)",
    "CREATE INDEX IF NOT EXISTS idx_vector_memory_namespace ON vector_memory(namespace)",
    "CREATE INDEX IF NOT EXISTS idx_push_subscriptions_user_ref ON push_subscriptions(user_ref)",
    "CREATE INDEX IF NOT EXISTS idx_field_survey_response_id ON field_survey_responses(response_id)",
    "CREATE INDEX IF NOT EXISTS idx_field_survey_created_at ON field_survey_responses(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_patients_type ON patients(type)",
    "CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(name)",
    "CREATE INDEX IF NOT EXISTS idx_patients_created_at ON patients(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_prescriptions_patient_id ON prescriptions(patient_id)",
    "CREATE INDEX IF NOT EXISTS idx_prescriptions_verified ON prescriptions(verified)",
    "CREATE INDEX IF NOT EXISTS idx_encounters_patient_id ON patient_encounters(patient_id)",
    "CREATE INDEX IF NOT EXISTS idx_encounters_created_at ON patient_encounters(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_encounters_village_name ON patient_encounters(village_name)",
]


def _ensure_pg_columns(conn):
    """Add columns that may have been added after the initial schema, if missing."""
    # Maps table → list of (column, type) to add if absent
    _columns = {
        "documents": [
            ("stored_path", "TEXT"),
            ("patient_id", "INTEGER"),
            ("visit_id", "INTEGER"),
            ("media_kind", "TEXT DEFAULT 'document'"),
            ("source_type", "TEXT DEFAULT 'upload'"),
            ("review_status", "TEXT DEFAULT 'not_required'"),
            ("doctor_name", "TEXT"),
            ("doctor_registration", "TEXT"),
            ("doctor_notes", "TEXT"),
            ("reviewed_at", "TIMESTAMP"),
        ],
        "reminders": [
            ("notified", "INTEGER DEFAULT 0"),
            ("calendar_event_uid", "TEXT"),
        ],
    }
    for table, cols in _columns.items():
        for col_name, col_type in cols:
            if not _VALID_IDENTIFIER.match(table) or not _VALID_IDENTIFIER.match(col_name):
                continue
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col_name} {col_type}")
            except Exception:
                pass  # Column may already exist or table may not exist yet


def init_db():
    if USE_POSTGRES:
        # Auto-create tables and indexes on PostgreSQL — safe to run every startup
        # since all statements use IF NOT EXISTS.
        import logging
        _log = logging.getLogger("sahaayak")
        try:
            with get_db() as conn:
                for stmt in _PG_SCHEMA_SQL.split(";"):
                    stmt = stmt.strip()
                    if stmt:
                        try:
                            conn.execute(stmt)
                        except Exception as e:
                            _log.warning(f"init_db: CREATE TABLE skipped: {e}")
                for idx_sql in _PG_INDEXES_SQL:
                    try:
                        conn.execute(idx_sql)
                    except Exception as e:
                        _log.warning(f"init_db: CREATE INDEX skipped: {e}")
                _ensure_pg_columns(conn)
                _log.info("init_db: PostgreSQL schema verified")
        except Exception as e:
            _log.error(f"init_db: PostgreSQL schema init failed: {e}")
            # Don't crash — the app can still serve requests once the DB comes up
        return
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
                FOREIGN KEY (mother_id) REFERENCES patients(id) ON DELETE SET NULL,
                FOREIGN KEY (child_id) REFERENCES patients(id) ON DELETE SET NULL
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
                patient_id INTEGER,
                visit_id INTEGER,
                media_kind TEXT DEFAULT 'document',
                source_type TEXT DEFAULT 'upload',
                review_status TEXT DEFAULT 'not_required',
                doctor_name TEXT,
                doctor_registration TEXT,
                doctor_notes TEXT,
                reviewed_at TIMESTAMP,
                related_mother_id INTEGER,
                related_child_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL,
                FOREIGN KEY (related_mother_id) REFERENCES patients(id) ON DELETE SET NULL,
                FOREIGN KEY (related_child_id) REFERENCES patients(id) ON DELETE SET NULL,
                FOREIGN KEY (visit_id) REFERENCES visits(id) ON DELETE SET NULL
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

            CREATE TABLE IF NOT EXISTS field_survey_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                response_id TEXT NOT NULL UNIQUE,
                date_time TEXT NOT NULL,
                rha_email TEXT,
                rha_name TEXT,
                branch_name TEXT,
                geo_location TEXT,
                village_name TEXT,
                household_number TEXT,
                patient_name TEXT,
                patient_gender TEXT,
                patient_age INTEGER,
                patient_mobile_number TEXT,
                present_absent TEXT,
                under_treatment TEXT,
                aware_of_rhcf TEXT,
                patient_illness TEXT,
                eye_test TEXT,
                bp_reading TEXT,
                sugar_test TEXT,
                proposed_visit_date TEXT,
                transcript TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL DEFAULT 'adult' CHECK(type IN ('child','mother','adult','elderly')),
                name TEXT NOT NULL,
                age INTEGER,
                age_months INTEGER,
                gender TEXT DEFAULT 'unknown',
                phone TEXT,
                address TEXT,
                guardian_name TEXT,
                guardian_phone TEXT,
                weight REAL,
                height REAL,
                classification TEXT,
                due_date DATE,
                last_visit DATE,
                risk_level TEXT DEFAULT 'normal',
                num_children INTEGER DEFAULT 0,
                health_notes TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS prescriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
                draft_json TEXT NOT NULL,
                screening_json TEXT,
                verified INTEGER DEFAULT 0,
                doctor_name TEXT,
                doctor_registration TEXT,
                verified_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS patient_encounters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER REFERENCES patients(id) ON DELETE CASCADE,
                worker_name TEXT,
                worker_email TEXT,
                branch_name TEXT,
                geo_location TEXT,
                village_name TEXT,
                household_number TEXT,
                present_absent TEXT,
                under_treatment TEXT,
                aware_of_rhcf TEXT,
                patient_illness TEXT,
                eye_test TEXT,
                bp_reading TEXT,
                sugar_test TEXT,
                proposed_visit_date TEXT,
                transcript TEXT,
                source TEXT DEFAULT 'field_visit',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        ensure_column(conn, "documents", "stored_path", "TEXT")
        ensure_column(conn, "documents", "patient_id", "INTEGER")
        ensure_column(conn, "documents", "visit_id", "INTEGER")
        ensure_column(conn, "documents", "media_kind", "TEXT DEFAULT 'document'")
        ensure_column(conn, "documents", "source_type", "TEXT DEFAULT 'upload'")
        ensure_column(conn, "documents", "review_status", "TEXT DEFAULT 'not_required'")
        ensure_column(conn, "documents", "doctor_name", "TEXT")
        ensure_column(conn, "documents", "doctor_registration", "TEXT")
        ensure_column(conn, "documents", "doctor_notes", "TEXT")
        ensure_column(conn, "documents", "reviewed_at", "TIMESTAMP")
        ensure_column(conn, "reminders", "notified", "INTEGER DEFAULT 0")
        ensure_column(conn, "reminders", "calendar_event_uid", "TEXT")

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
            CREATE INDEX IF NOT EXISTS idx_documents_patient_id ON documents(patient_id);
            CREATE INDEX IF NOT EXISTS idx_documents_visit_id ON documents(visit_id);
            CREATE INDEX IF NOT EXISTS idx_documents_related_mother_id ON documents(related_mother_id);
            CREATE INDEX IF NOT EXISTS idx_documents_related_child_id ON documents(related_child_id);
            CREATE INDEX IF NOT EXISTS idx_documents_media_kind ON documents(media_kind);
            CREATE INDEX IF NOT EXISTS idx_documents_review_status ON documents(review_status);
            CREATE INDEX IF NOT EXISTS idx_memory_key ON memory(key);
            CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
            CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON tasks(due_at);
            CREATE INDEX IF NOT EXISTS idx_vector_memory_namespace ON vector_memory(namespace);
            CREATE INDEX IF NOT EXISTS idx_push_subscriptions_user_ref ON push_subscriptions(user_ref);
            CREATE INDEX IF NOT EXISTS idx_field_survey_response_id ON field_survey_responses(response_id);
            CREATE INDEX IF NOT EXISTS idx_field_survey_created_at ON field_survey_responses(created_at);
            CREATE INDEX IF NOT EXISTS idx_patients_type ON patients(type);
            CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(name);
            CREATE INDEX IF NOT EXISTS idx_patients_created_at ON patients(created_at);
            CREATE INDEX IF NOT EXISTS idx_prescriptions_patient_id ON prescriptions(patient_id);
            CREATE INDEX IF NOT EXISTS idx_prescriptions_verified ON prescriptions(verified);
            CREATE INDEX IF NOT EXISTS idx_encounters_patient_id ON patient_encounters(patient_id);
            CREATE INDEX IF NOT EXISTS idx_encounters_created_at ON patient_encounters(created_at);
            CREATE INDEX IF NOT EXISTS idx_encounters_village_name ON patient_encounters(village_name);
        """)

        # Retention: prune audit logs older than 90 days
        conn.execute("DELETE FROM audit_logs WHERE created_at < datetime('now', '-90 days')")

        # One-time migration: copy children -> patients (type='child')
        existing_patients = conn.execute("SELECT COUNT(*) as cnt FROM patients").fetchone()["cnt"]
        existing_children = conn.execute("SELECT COUNT(*) as cnt FROM children").fetchone()["cnt"]
        if existing_patients == 0 and existing_children > 0:
            conn.execute("""
                INSERT INTO patients (type, name, age_months, weight, height, gender, guardian_name, guardian_phone, classification, notes, created_at, updated_at)
                SELECT 'child', name, age_months, weight, height, gender, guardian_name, guardian_phone, classification, notes, created_at, updated_at
                FROM children
            """)
        # One-time migration: copy mothers -> patients (type='mother')
        existing_mothers = conn.execute("SELECT COUNT(*) as cnt FROM mothers").fetchone()["cnt"]
        migrated_mothers = conn.execute("SELECT COUNT(*) as cnt FROM patients WHERE type = 'mother'").fetchone()["cnt"]
        if migrated_mothers == 0 and existing_mothers > 0:
            conn.execute("""
                INSERT INTO patients (type, name, age, gender, phone, address, due_date, last_visit, risk_level, num_children, health_notes, created_at, updated_at)
                SELECT 'mother', name, age, 'female', phone, address, due_date, last_visit, risk_level, num_children, health_notes, created_at, updated_at
                FROM mothers
            """)
