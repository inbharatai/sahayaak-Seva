'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { dashboardAPI, patientsAPI, notesAPI, reportsAPI, alertsAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import type { DashboardStats, PatientStats, Alert, Reminder, DailySummary, PendingAlert } from '@/lib/types';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [pendingAlerts, setPendingAlerts] = useState<PendingAlert[]>([]);
  const [patientStats, setPatientStats] = useState<PatientStats | null>(null);
  const [urgentReminders, setUrgentReminders] = useState<Reminder[]>([]);
  const [markingDone, setMarkingDone] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [dailySummary, setDailySummary] = useState<DailySummary | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(false);
  const { t } = useTranslation();

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [s, a, ps, rem, pa] = await Promise.all([
        dashboardAPI.stats().catch(() => null),
        patientsAPI.alerts().catch(() => ({ alerts: [] })),
        patientsAPI.stats().catch(() => null),
        notesAPI.pendingReminders().catch(() => []),
        alertsAPI.pending().catch(() => ({ alerts: [] })),
      ]);
      if (s) setStats(s);
      if (a) setAlerts(a.alerts || []);
      if (ps) setPatientStats(ps);
      const pending: Reminder[] = Array.isArray(rem) ? rem : [];
      setUrgentReminders(pending.filter((r) => r.title?.startsWith('URGENT')));
      if (pa) setPendingAlerts(pa.alerts || []);
    } catch (e) {
      console.error('Failed to load dashboard:', e);
    } finally {
      setLoading(false);
    }
  }

  async function handleMarkDone(id: number) {
    setMarkingDone(id);
    try {
      await notesAPI.completeReminder(id);
      setUrgentReminders((prev) => prev.filter((r) => r.id !== id));
    } catch (e) {
      console.error('Failed to mark reminder done:', e);
    } finally {
      setMarkingDone(null);
    }
  }

  async function generateDailySummary(forceRefresh = false) {
    setSummaryLoading(true);
    try {
      const summary = await reportsAPI.dailySummary(undefined, forceRefresh);
      setDailySummary(summary);
    } catch (e) {
      console.error('Failed to generate daily summary:', e);
    } finally {
      setSummaryLoading(false);
    }
  }

  const statCards = [
    { key: 'dashboard.children', value: stats?.children_count || 0, icon: '👶', href: '/patients', color: 'bg-blue-50 text-blue-700' },
    { key: 'dashboard.mothers', value: stats?.mothers_count || 0, icon: '🤰', href: '/patients', color: 'bg-pink-50 text-pink-700' },
    { key: 'dashboard.visits', value: stats?.visits_count || 0, icon: '📍', href: '/reports', color: 'bg-green-50 text-green-700' },
    { key: 'dashboard.reports', value: stats?.reports_count || 0, icon: '📋', href: '/reports', color: 'bg-purple-50 text-purple-700' },
    { key: 'dashboard.documents', value: stats?.documents_count || 0, icon: '📄', href: '/scanner', color: 'bg-orange-50 text-orange-700' },
    { key: 'dashboard.notes', value: stats?.notes_count || 0, icon: '📝', href: '/chat', color: 'bg-yellow-50 text-yellow-700' },
  ];

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="animate-spin w-10 h-10 border-4 border-seva-500 border-t-transparent rounded-full mx-auto" />
          <p className="mt-3 text-gray-500">{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{t('dashboard.title')}</h1>
        <p className="text-gray-500 dark:text-gray-400 mt-1">{t('dashboard.welcome')}</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {statCards.map((card) => (
          <Link
            key={card.key}
            href={card.href}
            className={`${card.color} rounded-xl p-4 card-hover block`}
          >
            <div className="text-2xl mb-1">{card.icon}</div>
            <div className="text-2xl font-bold">{card.value}</div>
            <div className="text-sm opacity-75">{t(card.key)}</div>
          </Link>
        ))}
      </div>

      {/* Pending Alerts Banner */}
      {pendingAlerts.length > 0 && (
        <div className="bg-amber-50 border border-amber-300 rounded-xl shadow-sm p-4" role="alert" aria-live="polite">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-amber-800">
              ⏰ {t('dashboard.pending_alerts')} ({pendingAlerts.length})
            </h2>
            <button
              onClick={() => setPendingAlerts([])}
              className="text-xs text-amber-600 hover:text-amber-800 font-medium"
              aria-label="Dismiss alerts"
            >
              {t('common.dismiss')}
            </button>
          </div>
          <div className="space-y-2">
            {pendingAlerts.map((alert) => (
              <div
                key={`${alert.type}-${alert.id}`}
                className={`flex items-start justify-between gap-3 rounded-lg p-3 border ${
                  alert.priority === 'high'
                    ? 'bg-red-50 border-red-200'
                    : 'bg-white border-amber-200'
                }`}
              >
                <div className="flex-1 min-w-0">
                  <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wide mr-2 ${
                    alert.type === 'task' ? 'bg-blue-100 text-blue-700' : 'bg-amber-100 text-amber-700'
                  }`}>
                    {alert.type === 'task' ? t('dashboard.task') : t('dashboard.reminder')}
                  </span>
                  <span className="text-sm font-medium text-gray-900 dark:text-gray-100">{alert.title}</span>
                  {alert.description && (
                    <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">{alert.description}</p>
                  )}
                  <p className="text-xs text-amber-500 mt-0.5">
                    📅 {new Date(alert.due).toLocaleString()}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Daily AI Field Summary */}
      <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200">📊 {t('dashboard.daily_summary')}</h2>
          <button
            onClick={() => generateDailySummary(!!dailySummary)}
            disabled={summaryLoading}
            className="px-4 py-1.5 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700 disabled:opacity-50"
          >
            {summaryLoading ? t('dashboard.generating') : dailySummary ? t('dashboard.refresh') : t('dashboard.generate_summary')}
          </button>
        </div>
        {dailySummary ? (
          <div className="space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div className="bg-green-50 rounded-lg p-3 text-center">
                <div className="text-xl font-bold text-green-700">{dailySummary.households_visited}</div>
                <div className="text-xs text-green-600">{t('dashboard.households')}</div>
              </div>
              <div className="bg-blue-50 rounded-lg p-3 text-center">
                <div className="text-xl font-bold text-blue-700">{dailySummary.villages_covered.length}</div>
                <div className="text-xs text-blue-600">{t('dashboard.villages')}</div>
              </div>
              <div className="bg-purple-50 rounded-lg p-3 text-center">
                <div className="text-xl font-bold text-purple-700">{dailySummary.stats?.visits ?? 0}</div>
                <div className="text-xs text-purple-600">{t('dashboard.visits_today')}</div>
              </div>
              <div className="bg-orange-50 rounded-lg p-3 text-center">
                <div className="text-xl font-bold text-orange-700">{dailySummary.stats?.reports ?? 0}</div>
                <div className="text-xs text-orange-600">{t('dashboard.reports_today')}</div>
              </div>
            </div>
            {dailySummary.narrative && (
              <p className="text-sm text-gray-700 leading-relaxed bg-gray-50 rounded-lg p-3">{dailySummary.narrative}</p>
            )}
            {dailySummary.health_trends && dailySummary.health_trends.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-gray-700 mb-1">{t('dashboard.health_trends')}</h3>
                <ul className="list-disc list-inside text-sm text-gray-600 space-y-0.5">
                  {dailySummary.health_trends.map((trend, i) => <li key={i}>{trend}</li>)}
                </ul>
              </div>
            )}
            {dailySummary.high_priority_cases && dailySummary.high_priority_cases.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-red-700 mb-1">🔴 {t('dashboard.high_priority_cases')}</h3>
                <ul className="list-disc list-inside text-sm text-red-600 space-y-0.5">
                  {dailySummary.high_priority_cases.map((c, i) => <li key={i}>{c}</li>)}
                </ul>
              </div>
            )}
            {dailySummary.recommended_followups && dailySummary.recommended_followups.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-amber-700 mb-1">📋 {t('dashboard.recommended_followups')}</h3>
                <ul className="list-disc list-inside text-sm text-amber-600 space-y-0.5">
                  {dailySummary.recommended_followups.map((f, i) => <li key={i}>{f}</li>)}
                </ul>
              </div>
            )}
            {dailySummary.impact_stories && dailySummary.impact_stories.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-yellow-700 mb-1">⭐ {t('dashboard.impact_stories')}</h3>
                <ul className="space-y-1">
                  {dailySummary.impact_stories.map((s, i) => (
                    <li key={i} className="text-sm text-gray-700 pl-3 border-l-2 border-yellow-400">&ldquo;{s}&rdquo;</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ) : (
          <p className="text-sm text-gray-400">{t('dashboard.summary_prompt')}</p>
        )}
      </div>

      {/* Urgent AI Screening Reminders */}
      {urgentReminders.length > 0 && (
        <div className="bg-red-50 border border-red-300 rounded-xl shadow-sm p-4" role="alert" aria-live="polite">
          <h2 className="text-lg font-semibold text-red-800 mb-3">🚨 {t('dashboard.urgent_reminders')} ({urgentReminders.length})</h2>
          <div className="space-y-3">
            {urgentReminders.map((rem) => (
              <div key={rem.id} className="flex items-start justify-between gap-3 bg-white border border-red-200 rounded-lg p-3 shadow-sm">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-red-100 text-red-700 uppercase tracking-wide">
                      {t('dashboard.ai_screening_alert')}
                    </span>
                  </div>
                  <p className="text-sm font-medium text-gray-900 dark:text-gray-100 leading-snug">{rem.title}</p>
                  {rem.description && (
                    <p className="text-xs text-gray-500 mt-1 leading-relaxed">{rem.description}</p>
                  )}
                  <p className="text-xs text-red-400 mt-1">📅 {rem.due_date ? rem.due_date.replace('T', ' ').split(' ')[0] : ''}</p>
                </div>
                <button
                  onClick={() => handleMarkDone(rem.id)}
                  disabled={markingDone === rem.id}
                  className="shrink-0 px-3 py-1.5 rounded-lg text-xs font-semibold bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 transition-colors"
                >
                  {markingDone === rem.id ? '...' : t('dashboard.mark_done')}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
          <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">⚠️ {t('dashboard.alerts')} ({alerts.length})</h2>
          <div className="space-y-2">
            {alerts.slice(0, 5).map((alert, i) => (
              <div
                key={i}
                className={`p-3 rounded-lg text-sm ${
                  alert.severity === 'critical'
                    ? 'bg-red-50 text-red-800 border border-red-200'
                    : 'bg-yellow-50 text-yellow-800 border border-yellow-200'
                }`}
              >
                <span className="font-medium">
                  {alert.type === 'high_risk' ? '🔴' : alert.type === 'near_delivery' ? '🟡' : '🟠'}
                  {' '}{alert.patient_name}
                </span>
                <span className="ml-2">{alert.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Patient Summary */}
      {patientStats && (
        <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
          <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">📊 {t('dashboard.patient_summary')}</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-gray-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold">{patientStats?.total ?? 0}</div>
              <div className="text-xs text-gray-500">{t('dashboard.total')}</div>
            </div>
            <div className="bg-red-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-red-700">{patientStats?.children_severe_underweight ?? 0}</div>
              <div className="text-xs text-red-600">{t('dashboard.severe_underweight')}</div>
            </div>
            <div className="bg-orange-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-orange-700">{patientStats?.mothers_high_risk ?? 0}</div>
              <div className="text-xs text-orange-600">{t('dashboard.high_risk')}</div>
            </div>
            <div className="bg-yellow-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-yellow-700">{patientStats?.mothers_near_delivery_30d ?? 0}</div>
              <div className="text-xs text-yellow-600">{t('dashboard.near_delivery')}</div>
            </div>
          </div>
        </div>
      )}

      {/* NGO Workflows */}
      <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">🔄 {t('dashboard.workflows')}</h2>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <Link href="/field-form" className="bg-emerald-50 text-emerald-700 rounded-lg p-4 text-center card-hover block border border-emerald-100">
            <div className="text-2xl mb-1">📋</div>
            <div className="text-sm font-semibold">{t('dashboard.field_form')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.field_form_desc')}</div>
          </Link>
          <Link href="/transcribe" className="bg-indigo-50 text-indigo-700 rounded-lg p-4 text-center card-hover block border border-indigo-100">
            <div className="text-2xl mb-1">🎙️</div>
            <div className="text-sm font-semibold">{t('dashboard.transcribe')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.transcribe_desc')}</div>
          </Link>
          <Link href="/survey" className="bg-teal-50 text-teal-700 rounded-lg p-4 text-center card-hover block border border-teal-100">
            <div className="text-2xl mb-1">📋</div>
            <div className="text-sm font-semibold">{t('dashboard.survey')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.survey_desc')}</div>
          </Link>
          <Link href="/survey?mode=feedback" className="bg-amber-50 text-amber-700 rounded-lg p-4 text-center card-hover block border border-amber-100">
            <div className="text-2xl mb-1">💬</div>
            <div className="text-sm font-semibold">{t('dashboard.feedback')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.feedback_desc')}</div>
          </Link>
          <Link href="/prescription" className="bg-rose-50 text-rose-700 rounded-lg p-4 text-center card-hover block border border-rose-100">
            <div className="text-2xl mb-1">💊</div>
            <div className="text-sm font-semibold">{t('dashboard.prescription')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.prescription_desc')}</div>
          </Link>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">⚡ {t('dashboard.quick_actions')}</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Link href="/chat" className="bg-seva-50 text-seva-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">💬</div>
            <div className="text-sm font-medium">{t('dashboard.ask_ai')}</div>
          </Link>
          <Link href="/patients" className="bg-blue-50 text-blue-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📏</div>
            <div className="text-sm font-medium">{t('dashboard.add_patient')}</div>
          </Link>
          <Link href="/scanner" className="bg-orange-50 text-orange-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📸</div>
            <div className="text-sm font-medium">{t('dashboard.scan_doc')}</div>
          </Link>
          <Link href="/nutrition" className="bg-purple-50 text-purple-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">🥗</div>
            <div className="text-sm font-medium">{t('dashboard.nutrition')}</div>
          </Link>
          <Link href="/audit" className="bg-slate-50 text-slate-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📋</div>
            <div className="text-sm font-medium">{t('dashboard.audit_logs')}</div>
          </Link>
        </div>
      </div>

      {/* Recent Visits */}
      {stats?.recent_visits && stats.recent_visits.length > 0 && (
        <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
          <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">📍 {t('dashboard.recent_visits')}</h2>
          <div className="space-y-2">
            {stats.recent_visits.map((visit) => (
              <div key={visit.id} className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded-lg">
                <div>
                  <span className="font-medium text-sm">{t(`reports.${visit.visit_type}`) || visit.visit_type}</span>
                  {visit.worker_name && <span className="text-xs text-gray-500 ml-2">{t('common.by')} {visit.worker_name}</span>}
                </div>
                <span className="text-xs text-gray-400">{visit.visit_date}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
