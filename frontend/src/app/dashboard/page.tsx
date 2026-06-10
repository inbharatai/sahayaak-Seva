'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { dashboardAPI, patientsAPI, notesAPI, reportsAPI, alertsAPI, analyticsAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import type { DashboardStats, PatientStats, Alert, Reminder, DailySummary, PendingAlert, AnalyticsDashboard } from '@/lib/types';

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
  const [analytics, setAnalytics] = useState<AnalyticsDashboard | null>(null);
  const { t } = useTranslation();

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [s, a, ps, rem, pa, an] = await Promise.all([
        dashboardAPI.stats().catch(() => null),
        patientsAPI.alerts().catch(() => ({ alerts: [] })),
        patientsAPI.stats().catch(() => null),
        notesAPI.pendingReminders().catch(() => []),
        alertsAPI.pending().catch(() => ({ alerts: [] })),
        analyticsAPI.dashboard().catch(() => null),
      ]);
      if (s) setStats(s);
      if (a) setAlerts(a.alerts || []);
      if (ps) setPatientStats(ps);
      const pending: Reminder[] = Array.isArray(rem) ? rem : [];
      setUrgentReminders(pending.filter((r) => r.title?.startsWith('URGENT')));
      if (pa) setPendingAlerts(pa.alerts || []);
      if (an) setAnalytics(an);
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

  // KPI cards driven by analytics (fallback to legacy stats)
  const kpiCards = [
    { key: 'dashboard.total', value: analytics?.kpis?.total_patients ?? stats?.children_count ?? 0, icon: '👥', href: '/patients', color: 'bg-blue-50 text-blue-700' },
    { key: 'dashboard.new_today', value: analytics?.kpis?.new_patients_today ?? 0, icon: '🆕', href: '/patients', color: 'bg-green-50 text-green-700' },
    { key: 'dashboard.field_visits_today', value: analytics?.kpis?.field_visits_today ?? 0, icon: '📍', href: '/reports', color: 'bg-emerald-50 text-emerald-700' },
    { key: 'dashboard.high_risk', value: analytics?.kpis?.high_risk_cases ?? patientStats?.mothers_high_risk ?? 0, icon: '🔴', href: '/patients', color: 'bg-red-50 text-red-700' },
    { key: 'dashboard.followups_due', value: analytics?.kpis?.followups_due ?? 0, icon: '📋', href: '/tasks', color: 'bg-amber-50 text-amber-700' },
    { key: 'dashboard.documents', value: analytics?.kpis?.documents_scanned ?? stats?.documents_count ?? 0, icon: '📄', href: '/scanner', color: 'bg-orange-50 text-orange-700' },
    { key: 'dashboard.prescriptions', value: analytics?.kpis?.prescriptions_created ?? 0, icon: '💊', href: '/prescription', color: 'bg-rose-50 text-rose-700' },
    { key: 'dashboard.encounters', value: analytics?.kpis?.total_encounters ?? 0, icon: '🏠', href: '/patients', color: 'bg-purple-50 text-purple-700' },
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

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
        {kpiCards.map((card) => (
          <Link
            key={card.key}
            href={card.href}
            className={`${card.color} rounded-xl p-3 card-hover block`}
          >
            <div className="text-xl mb-1">{card.icon}</div>
            <div className="text-xl font-bold">{card.value}</div>
            <div className="text-xs opacity-75">{t(card.key)}</div>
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

      {/* Today's Field Work — patient-centric quick actions */}
      <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">🔄 {t('dashboard.field_work')}</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Link href="/patients?action=add" className="bg-blue-50 text-blue-700 rounded-lg p-4 text-center card-hover block border border-blue-100">
            <div className="text-2xl mb-1">🏥</div>
            <div className="text-sm font-semibold">{t('dashboard.add_patient')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.add_patient_desc')}</div>
          </Link>
          <Link href="/patients?action=visit" className="bg-emerald-50 text-emerald-700 rounded-lg p-4 text-center card-hover block border border-emerald-100">
            <div className="text-2xl mb-1">📋</div>
            <div className="text-sm font-semibold">{t('dashboard.record_visit')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.record_visit_desc')}</div>
          </Link>
          <Link href="/scanner" className="bg-orange-50 text-orange-700 rounded-lg p-4 text-center card-hover block border border-orange-100">
            <div className="text-2xl mb-1">📸</div>
            <div className="text-sm font-semibold">{t('dashboard.scan_doc')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.scan_doc_desc')}</div>
          </Link>
          <Link href="/prescription" className="bg-rose-50 text-rose-700 rounded-lg p-4 text-center card-hover block border border-rose-100">
            <div className="text-2xl mb-1">💊</div>
            <div className="text-sm font-semibold">{t('dashboard.prescription')}</div>
            <div className="text-xs opacity-70 mt-1">{t('dashboard.prescription_desc')}</div>
          </Link>
        </div>
      </div>

      {/* Analytics: Patient Distribution + Follow-ups side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Patients by Type */}
        {analytics && analytics.patients_by_type && analytics.patients_by_type.length > 0 && (
          <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
            <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">📊 {t('dashboard.patient_summary')}</h2>
            <div className="space-y-3">
              {analytics.patients_by_type.map((pt) => {
                const total = analytics.patients_by_type.reduce((s, p) => s + p.count, 0) || 1;
                const pct = Math.round((pt.count / total) * 100);
                const typeLabel = t(`patients.type_${pt.type}`) || pt.type;
                const barColor = pt.type === 'child' ? 'bg-blue-500' : pt.type === 'mother' ? 'bg-pink-500' : pt.type === 'adult' ? 'bg-green-500' : 'bg-amber-500';
                return (
                  <div key={pt.type}>
                    <div className="flex items-center justify-between text-sm mb-1">
                      <span className="font-medium text-gray-700 dark:text-gray-300">{typeLabel}</span>
                      <span className="text-gray-500">{pt.count} ({pct}%)</span>
                    </div>
                    <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2.5">
                      <div className={`${barColor} h-2.5 rounded-full`} style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 pt-3 border-t dark:border-gray-700 grid grid-cols-2 gap-3">
              <div className="bg-red-50 rounded-lg p-2 text-center">
                <div className="text-lg font-bold text-red-700">{patientStats?.children_severe_underweight ?? 0}</div>
                <div className="text-xs text-red-600">{t('dashboard.severe_underweight')}</div>
              </div>
              <div className="bg-orange-50 rounded-lg p-2 text-center">
                <div className="text-lg font-bold text-orange-700">{patientStats?.mothers_high_risk ?? 0}</div>
                <div className="text-xs text-orange-600">{t('dashboard.high_risk')}</div>
              </div>
            </div>
          </div>
        )}

        {/* Follow-up Status */}
        {analytics && analytics.followups && (
          <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
            <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">📋 {t('dashboard.followups')}</h2>
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-amber-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-amber-700">{analytics.followups.overdue}</div>
                <div className="text-xs text-amber-600">{t('dashboard.overdue')}</div>
              </div>
              <div className="bg-blue-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-blue-700">{analytics.followups.upcoming_7d}</div>
                <div className="text-xs text-blue-600">{t('dashboard.upcoming_7d')}</div>
              </div>
              <div className="bg-green-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-green-700">{analytics.followups.completed}</div>
                <div className="text-xs text-green-600">{t('dashboard.completed')}</div>
              </div>
              <div className="bg-gray-50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-gray-700">{analytics.followups.total}</div>
                <div className="text-xs text-gray-500">{t('dashboard.total')}</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Analytics: Vitals + Village Coverage */}
      {analytics && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Vitals Summary */}
          {analytics.vitals_summary && (
            <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
              <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">🩺 {t('dashboard.vitals_summary')}</h2>
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-red-50 rounded-lg p-3 text-center">
                  <div className="text-xl font-bold text-red-700">{analytics.vitals_summary.bp_abnormal}/{analytics.vitals_summary.bp_total}</div>
                  <div className="text-xs text-red-600">{t('dashboard.abnormal_bp')}</div>
                </div>
                <div className="bg-orange-50 rounded-lg p-3 text-center">
                  <div className="text-xl font-bold text-orange-700">{analytics.vitals_summary.sugar_abnormal}/{analytics.vitals_summary.sugar_total}</div>
                  <div className="text-xs text-orange-600">{t('dashboard.abnormal_sugar')}</div>
                </div>
                <div className="bg-blue-50 rounded-lg p-3 text-center">
                  <div className="text-xl font-bold text-blue-700">{analytics.vitals_summary.eye_test_done}</div>
                  <div className="text-xs text-blue-600">{t('dashboard.eye_tests')}</div>
                </div>
                <div className="bg-green-50 rounded-lg p-3 text-center">
                  <div className="text-xl font-bold text-green-700">{analytics.vitals_summary.under_treatment}</div>
                  <div className="text-xs text-green-600">{t('dashboard.under_treatment')}</div>
                </div>
              </div>
            </div>
          )}

          {/* Village Coverage */}
          {analytics.village_coverage && analytics.village_coverage.length > 0 && (
            <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
              <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">🏘️ {t('dashboard.village_coverage')}</h2>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {analytics.village_coverage.slice(0, 10).map((v, i) => (
                  <div key={i} className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded-lg">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-gray-700 dark:text-gray-300">{v.village_name}</span>
                    </div>
                    <div className="flex items-center gap-3 text-xs text-gray-500">
                      <span>📍 {v.visits} {t('dashboard.visits_count')}</span>
                      <span>👥 {v.unique_patients} {t('dashboard.patients_label')}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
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
          </div>
        ) : (
          <p className="text-sm text-gray-400">{t('dashboard.summary_prompt')}</p>
        )}
      </div>

      {/* Quick Actions */}
      <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">⚡ {t('dashboard.quick_actions')}</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Link href="/patients" className="bg-blue-50 text-blue-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">🏥</div>
            <div className="text-sm font-medium">{t('dashboard.view_patients')}</div>
          </Link>
          <Link href="/chat" className="bg-seva-50 text-seva-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">💬</div>
            <div className="text-sm font-medium">{t('dashboard.ask_ai')}</div>
          </Link>
          <Link href="/reports" className="bg-purple-50 text-purple-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📋</div>
            <div className="text-sm font-medium">{t('dashboard.reports')}</div>
          </Link>
          <Link href="/tasks" className="bg-green-50 text-green-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">✅</div>
            <div className="text-sm font-medium">{t('nav.tasks')}</div>
          </Link>
        </div>
      </div>

      {/* Recent Activity */}
      {analytics && analytics.recent_activity && analytics.recent_activity.length > 0 && (
        <div className="bg-white dark:bg-gray-900 rounded-xl shadow-sm border dark:border-gray-700 p-4">
          <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-200 mb-3">📍 {t('dashboard.recent_activity')}</h2>
          <div className="space-y-2">
            {analytics.recent_activity.slice(0, 10).map((item, i) => (
              <div key={i} className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded-lg">
                <div className="flex items-center gap-2">
                  <span className="text-sm">{item.action === 'patient_created' ? '🏥' : '📋'}</span>
                  <span className="font-medium text-sm text-gray-900 dark:text-gray-100">{item.detail}</span>
                </div>
                <span className="text-xs text-gray-400">{item.created_at ? new Date(item.created_at).toLocaleDateString() : ''}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Legacy Recent Visits (fallback) */}
      {!analytics?.recent_activity?.length && stats?.recent_visits && stats.recent_visits.length > 0 && (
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