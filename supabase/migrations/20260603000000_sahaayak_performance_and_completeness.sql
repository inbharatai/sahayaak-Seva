-- =============================================================================
-- Sahaayak Seva — Performance, Completeness & Quality of Life Improvements
-- Migration: 20260603000000_sahaayak_performance_and_completeness
-- =============================================================================

-- ---------------------------------------------------------------------------
-- 1. Trigram extension (needed for fast ILIKE / fuzzy name search)
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ---------------------------------------------------------------------------
-- 2. Composite indexes for hot query patterns
-- ---------------------------------------------------------------------------

-- Alert polling: reminders not yet notified and due soon
CREATE INDEX IF NOT EXISTS idx_reminders_alert_poll
    ON reminders(is_completed, notified, due_date);

-- Alert polling: tasks not yet notified and due soon
CREATE INDEX IF NOT EXISTS idx_tasks_alert_poll
    ON tasks(status, notified, due_at);

-- Dashboard: patient type + risk level (high-risk mothers widget)
CREATE INDEX IF NOT EXISTS idx_patients_type_risk
    ON patients(type, risk_level);

-- Dashboard: patient type + classification (severe underweight children widget)
CREATE INDEX IF NOT EXISTS idx_patients_type_classification
    ON patients(type, classification);

-- Dashboard: upcoming deliveries
CREATE INDEX IF NOT EXISTS idx_patients_type_due_date
    ON patients(type, due_date);

-- Review queue: documents pending review sorted by creation
CREATE INDEX IF NOT EXISTS idx_documents_review_queue
    ON documents(review_status, created_at DESC);

-- Audit log lookups by entity
CREATE INDEX IF NOT EXISTS idx_audit_logs_entity
    ON audit_logs(entity_type, entity_id, created_at DESC);

-- Offline queue: unsynced items
CREATE INDEX IF NOT EXISTS idx_offline_queue_unsynced
    ON offline_queue(synced, created_at);

-- ---------------------------------------------------------------------------
-- 3. Trigram indexes for fast patient/child/mother name search
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_patients_name_trgm
    ON patients USING gin (name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_children_name_trgm
    ON children USING gin (name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_mothers_name_trgm
    ON mothers USING gin (name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_notes_title_trgm
    ON notes USING gin (title gin_trgm_ops);

-- ---------------------------------------------------------------------------
-- 4. updated_at trigger function (shared)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;

-- ---------------------------------------------------------------------------
-- 5. Attach updated_at triggers to tables that have the column
-- ---------------------------------------------------------------------------
DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_children_updated_at'
    ) THEN
        CREATE TRIGGER trg_children_updated_at
        BEFORE UPDATE ON children
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_mothers_updated_at'
    ) THEN
        CREATE TRIGGER trg_mothers_updated_at
        BEFORE UPDATE ON mothers
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_patients_updated_at'
    ) THEN
        CREATE TRIGGER trg_patients_updated_at
        BEFORE UPDATE ON patients
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_notes_updated_at'
    ) THEN
        CREATE TRIGGER trg_notes_updated_at
        BEFORE UPDATE ON notes
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_memory_updated_at'
    ) THEN
        CREATE TRIGGER trg_memory_updated_at
        BEFORE UPDATE ON memory
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_tasks_updated_at'
    ) THEN
        CREATE TRIGGER trg_tasks_updated_at
        BEFORE UPDATE ON tasks
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 6. Purge old audit_logs helper (keeps table lean for demo — 90-day window)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION purge_old_audit_logs(days_to_keep INTEGER DEFAULT 90)
RETURNS INTEGER LANGUAGE plpgsql AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM audit_logs
    WHERE created_at < NOW() - (days_to_keep || ' days')::INTERVAL;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$;

-- ---------------------------------------------------------------------------
-- 7. Purge old offline_queue helper (synced items older than 7 days)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION purge_synced_offline_queue(days_to_keep INTEGER DEFAULT 7)
RETURNS INTEGER LANGUAGE plpgsql AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM offline_queue
    WHERE synced = 1
      AND created_at < NOW() - (days_to_keep || ' days')::INTERVAL;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$;

-- ---------------------------------------------------------------------------
-- 8. Dashboard stats view — quick counts without full table scans
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW sahaayak_dashboard_stats AS
SELECT
    (SELECT COUNT(*) FROM patients WHERE type = 'child')                                              AS children_total,
    (SELECT COUNT(*) FROM patients WHERE type = 'child' AND classification = 'severe_underweight')    AS children_severe_underweight,
    (SELECT COUNT(*) FROM patients WHERE type = 'mother')                                             AS mothers_total,
    (SELECT COUNT(*) FROM patients WHERE type = 'mother' AND risk_level = 'high')                     AS mothers_high_risk,
    (SELECT COUNT(*) FROM patients WHERE type = 'mother' AND due_date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '30 days') AS upcoming_deliveries_30d,
    (SELECT COUNT(*) FROM visits  WHERE visit_date >= CURRENT_DATE - INTERVAL '30 days')              AS visits_last_30d,
    (SELECT COUNT(*) FROM reminders WHERE is_completed = 0 AND due_date <= NOW() + INTERVAL '15 minutes') AS pending_alerts,
    (SELECT COUNT(*) FROM tasks   WHERE status = 'active' AND due_at <= NOW() + INTERVAL '15 minutes')   AS pending_task_alerts,
    (SELECT COUNT(*) FROM documents WHERE review_status = 'pending')                                  AS docs_pending_review,
    (SELECT COUNT(*) FROM prescriptions WHERE verified = 0)                                           AS prescriptions_unverified;
