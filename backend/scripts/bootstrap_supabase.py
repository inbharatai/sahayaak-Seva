"""
bootstrap_supabase.py — Run once to create all RHCF-Seva tables in Supabase Postgres.
Usage:
    cd backend
    python scripts/bootstrap_supabase.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

try:
    import psycopg
except ImportError:
    print("ERROR: psycopg not installed. Run: pip install 'psycopg[binary]'")
    sys.exit(1)

DATABASE_URL = (os.environ.get("DATABASE_URL") or "").strip()

SCHEMA_SQL = """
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

INDEXES_SQL = [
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


def bootstrap():
    if not DATABASE_URL:
        print("ERROR: DATABASE_URL is not set. Export DATABASE_URL before running this script.")
        sys.exit(1)

    print(f"Connecting to: {DATABASE_URL[:50]}...")
    with psycopg.connect(DATABASE_URL) as conn:
        print("Connected. Creating tables...")
        with conn.cursor() as cur:
            # Execute each CREATE TABLE statement individually for better error reporting
            for stmt in SCHEMA_SQL.split(";"):
                stmt = stmt.strip()
                if stmt:
                    cur.execute(stmt)
            print(f"  Tables created.")

            print("Creating indexes...")
            for idx_sql in INDEXES_SQL:
                cur.execute(idx_sql)
            print(f"  {len(INDEXES_SQL)} indexes created.")

        conn.commit()
    print("\nBootstrap complete. Supabase schema is ready.")


if __name__ == "__main__":
    bootstrap()
