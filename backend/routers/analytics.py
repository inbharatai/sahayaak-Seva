"""Analytics dashboard endpoint — returns aggregated health operations data.

Provides KPIs, patient type distribution, visit trends, risk distribution,
village coverage, vitals summary, and follow-up status. All computed from
deterministic SQL — no AI summary here; that stays in the daily-summary endpoint.
"""

from fastapi import APIRouter, Query
from database import get_db

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard")
def analytics_dashboard():
    """Combined analytics data for the dashboard.

    Returns: kpis, patients_by_type, visits_trend, risk_distribution,
    vitals_summary, village_coverage, followups, recent_activity.
    """
    with get_db() as conn:
        # ── KPIs ──────────────────────────────────────────────────────────
        total_patients = conn.execute("SELECT COUNT(*) as cnt FROM patients").fetchone()["cnt"]
        total_encounters = conn.execute("SELECT COUNT(*) as cnt FROM patient_encounters").fetchone()["cnt"]

        # New patients today
        new_today = conn.execute(
            "SELECT COUNT(*) as cnt FROM patients WHERE DATE(created_at) = CURRENT_DATE"
        ).fetchone()["cnt"]

        # Field visits today (from encounters + visits)
        visits_today = conn.execute(
            """SELECT COUNT(*) as cnt FROM visits WHERE DATE(visit_date) = CURRENT_DATE"""
        ).fetchone()["cnt"]
        encounters_today = conn.execute(
            """SELECT COUNT(*) as cnt FROM patient_encounters WHERE DATE(created_at) = CURRENT_DATE"""
        ).fetchone()["cnt"]

        # High-risk cases
        high_risk = conn.execute(
            "SELECT COUNT(*) as cnt FROM patients WHERE risk_level = 'high'"
        ).fetchone()["cnt"]

        # Follow-ups due (pending reminders)
        due_reminders = conn.execute(
            "SELECT COUNT(*) as cnt FROM reminders WHERE is_completed = 0 AND due_date <= datetime('now')"
        ).fetchone()["cnt"]

        # Documents scanned
        docs_count = conn.execute("SELECT COUNT(*) as cnt FROM documents").fetchone()["cnt"]

        # Prescriptions created
        rx_count = conn.execute("SELECT COUNT(*) as cnt FROM prescriptions").fetchone()["cnt"]

        kpis = {
            "total_patients": total_patients,
            "new_patients_today": new_today,
            "field_visits_today": visits_today + encounters_today,
            "high_risk_cases": high_risk,
            "followups_due": due_reminders,
            "documents_scanned": docs_count,
            "prescriptions_created": rx_count,
            "total_encounters": total_encounters,
        }

        # ── Patients by type ───────────────────────────────────────────────
        patients_by_type = [
            dict(r) for r in conn.execute(
                "SELECT type, COUNT(*) as count FROM patients GROUP BY type ORDER BY count DESC"
            ).fetchall()
        ]

        # ── Visits trend (last 30 days) ─────────────────────────────────────
        visits_trend = [
            dict(r) for r in conn.execute(
                """SELECT DATE(visit_date) as date, COUNT(*) as count
                   FROM visits
                   WHERE visit_date >= DATE('now', '-30 days')
                   GROUP BY DATE(visit_date) ORDER BY date"""
            ).fetchall()
        ]

        # ── Risk distribution ───────────────────────────────────────────────
        risk_distribution = [
            dict(r) for r in conn.execute(
                """SELECT risk_level, type, COUNT(*) as count
                   FROM patients
                   WHERE risk_level IS NOT NULL
                   GROUP BY risk_level, type ORDER BY risk_level, type"""
            ).fetchall()
        ]

        # ── Vitals summary (from encounters) ─────────────────────────────────
        bp_abnormal = conn.execute(
            """SELECT COUNT(*) as cnt FROM patient_encounters
               WHERE bp_reading IS NOT NULL AND bp_reading != ''
               AND (bp_reading LIKE '%160%' OR bp_reading LIKE '%170%'
                    OR bp_reading LIKE '%180%' OR bp_reading LIKE '%190%'
                    OR bp_reading LIKE '%90/%' OR bp_reading LIKE '%100/%')"""
        ).fetchone()["cnt"] if conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE bp_reading IS NOT NULL"
        ).fetchone()["cnt"] > 0 else 0

        total_bp = conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE bp_reading IS NOT NULL AND bp_reading != ''"
        ).fetchone()["cnt"]

        sugar_abnormal = conn.execute(
            """SELECT COUNT(*) as cnt FROM patient_encounters
               WHERE sugar_test IS NOT NULL AND sugar_test != ''
               AND (CAST(REPLACE(sugar_test, ' mg/dL', '') AS REAL) > 200
                    OR CAST(REPLACE(sugar_test, ' mg/dL', '') AS REAL) < 70)"""
        ).fetchone()["cnt"] if conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE sugar_test IS NOT NULL AND sugar_test != ''"
        ).fetchone()["cnt"] > 0 else 0

        total_sugar = conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE sugar_test IS NOT NULL AND sugar_test != ''"
        ).fetchone()["cnt"]

        eye_test_done = conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE eye_test = 'Y'"
        ).fetchone()["cnt"]

        under_treatment = conn.execute(
            "SELECT COUNT(*) as cnt FROM patient_encounters WHERE under_treatment IN ('RHCF', 'Others')"
        ).fetchone()["cnt"]

        vitals_summary = {
            "bp_total": total_bp,
            "bp_abnormal": bp_abnormal,
            "sugar_total": total_sugar,
            "sugar_abnormal": sugar_abnormal,
            "eye_test_done": eye_test_done,
            "under_treatment": under_treatment,
        }

        # ── Village coverage ────────────────────────────────────────────────
        village_coverage = [
            dict(r) for r in conn.execute(
                """SELECT village_name, COUNT(*) as visits,
                          COUNT(DISTINCT patient_id) as unique_patients
                   FROM patient_encounters
                   WHERE village_name IS NOT NULL AND village_name != ''
                   GROUP BY village_name ORDER BY visits DESC LIMIT 20"""
            ).fetchall()
        ]

        # ── Follow-up analytics ─────────────────────────────────────────────
        reminders_total = conn.execute("SELECT COUNT(*) as cnt FROM reminders").fetchone()["cnt"]
        reminders_completed = conn.execute(
            "SELECT COUNT(*) as cnt FROM reminders WHERE is_completed = 1"
        ).fetchone()["cnt"]
        reminders_overdue = conn.execute(
            "SELECT COUNT(*) as cnt FROM reminders WHERE is_completed = 0 AND due_date < datetime('now')"
        ).fetchone()["cnt"]
        reminders_upcoming = conn.execute(
            "SELECT COUNT(*) as cnt FROM reminders WHERE is_completed = 0 AND due_date >= datetime('now') AND due_date <= datetime('now', '+7 days')"
        ).fetchone()["cnt"]

        followups = {
            "total": reminders_total,
            "completed": reminders_completed,
            "overdue": reminders_overdue,
            "upcoming_7d": reminders_upcoming,
        }

        # ── Recent activity (last 20 entries) ──────────────────────────────
        recent_activity = [
            dict(r) for r in conn.execute(
                """SELECT 'patient_created' as action, id as entity_id, name as detail, created_at
                   FROM patients ORDER BY created_at DESC LIMIT 10"""
            ).fetchall()
        ] + [
            dict(r) for r in conn.execute(
                """SELECT 'encounter' as action, id as entity_id,
                          village_name || ' - ' || COALESCE(patient_illness, 'visit') as detail,
                          created_at
                   FROM patient_encounters ORDER BY created_at DESC LIMIT 10"""
            ).fetchall()
        ]
        # Sort combined by created_at descending
        recent_activity.sort(key=lambda x: x.get("created_at") or "", reverse=True)
        recent_activity = recent_activity[:20]

        # ── Document analytics ──────────────────────────────────────────────
        doc_by_kind = [
            dict(r) for r in conn.execute(
                """SELECT COALESCE(media_kind, 'document') as kind, COUNT(*) as count
                   FROM documents GROUP BY media_kind ORDER BY count DESC"""
            ).fetchall()
        ]

        doc_pending_review = conn.execute(
            "SELECT COUNT(*) as cnt FROM documents WHERE review_status = 'pending_review'"
        ).fetchone()["cnt"]

        documents = {
            "by_kind": doc_by_kind,
            "pending_review": doc_pending_review,
        }

        return {
            "kpis": kpis,
            "patients_by_type": patients_by_type,
            "visits_trend": visits_trend,
            "risk_distribution": risk_distribution,
            "vitals_summary": vitals_summary,
            "village_coverage": village_coverage,
            "followups": followups,
            "documents": documents,
            "recent_activity": recent_activity,
        }


@router.get("/patient-trends")
def patient_trends(days: int = Query(30, ge=7, le=365)):
    """Patient registration trend over the last N days."""
    with get_db() as conn:
        trend = [
            dict(r) for r in conn.execute(
                """SELECT DATE(created_at) as date, type, COUNT(*) as count
                    FROM patients
                    WHERE created_at >= DATE('now', ? || ' days')
                    GROUP BY DATE(created_at), type
                    ORDER BY date, type""",
                (f"-{days}",),
            ).fetchall()
        ]
        return {"trend": trend, "days": days}


@router.get("/vitals")
def vitals_detail():
    """Detailed vitals breakdown from encounters."""
    with get_db() as conn:
        bp_readings = [
            dict(r) for r in conn.execute(
                """SELECT bp_reading, COUNT(*) as count
                   FROM patient_encounters
                   WHERE bp_reading IS NOT NULL AND bp_reading != ''
                   GROUP BY bp_reading ORDER BY count DESC LIMIT 30"""
            ).fetchall()
        ]
        sugar_readings = [
            dict(r) for r in conn.execute(
                """SELECT sugar_test, COUNT(*) as count
                   FROM patient_encounters
                   WHERE sugar_test IS NOT NULL AND sugar_test != ''
                   GROUP BY sugar_test ORDER BY count DESC LIMIT 30"""
            ).fetchall()
        ]
        illness_counts = [
            dict(r) for r in conn.execute(
                """SELECT patient_illness, COUNT(*) as count
                   FROM patient_encounters
                   WHERE patient_illness IS NOT NULL AND patient_illness != ''
                   GROUP BY patient_illness ORDER BY count DESC LIMIT 20"""
            ).fetchall()
        ]
        return {
            "bp_readings": bp_readings,
            "sugar_readings": sugar_readings,
            "illness_counts": illness_counts,
        }


@router.get("/worker-performance")
def worker_performance():
    """Activity breakdown by worker."""
    with get_db() as conn:
        workers = [
            dict(r) for r in conn.execute(
                """SELECT COALESCE(worker_name, 'Unknown') as worker_name,
                          COUNT(*) as total_encounters,
                          COUNT(DISTINCT patient_id) as unique_patients,
                          COUNT(DISTINCT village_name) as villages_covered
                   FROM patient_encounters
                   GROUP BY worker_name ORDER BY total_encounters DESC"""
            ).fetchall()
        ]
        return {"workers": workers}