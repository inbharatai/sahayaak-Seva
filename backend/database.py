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
                related_mother_id INTEGER,
                related_child_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (related_mother_id) REFERENCES patients(id) ON DELETE SET NULL,
                FOREIGN KEY (related_child_id) REFERENCES patients(id) ON DELETE SET NULL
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
        """)

        ensure_column(conn, "documents", "stored_path", "TEXT")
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
