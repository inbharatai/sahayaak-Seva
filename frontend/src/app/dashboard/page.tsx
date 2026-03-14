'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { dashboardAPI, mothersAPI, childrenAPI, notesAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import type { DashboardStats, ChildStats, Alert, Reminder } from '@/lib/types';

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [childStats, setChildStats] = useState<ChildStats | null>(null);
  const [urgentReminders, setUrgentReminders] = useState<Reminder[]>([]);
  const [markingDone, setMarkingDone] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const { t } = useTranslation();

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [s, a, cs, rem] = await Promise.all([
        dashboardAPI.stats().catch(() => null),
        mothersAPI.alerts().catch(() => ({ alerts: [] })),
        childrenAPI.stats().catch(() => null),
        notesAPI.pendingReminders().catch(() => []),
      ]);
      if (s) setStats(s);
      if (a) setAlerts(a.alerts || []);
      if (cs) setChildStats(cs);
      const pending: Reminder[] = Array.isArray(rem) ? rem : [];
      setUrgentReminders(pending.filter((r) => r.title?.startsWith('URGENT')));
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

  const statCards = [
    { key: 'dashboard.children', value: stats?.children_count || 0, icon: '👶', href: '/children', color: 'bg-blue-50 text-blue-700' },
    { key: 'dashboard.mothers', value: stats?.mothers_count || 0, icon: '🤰', href: '/mothers', color: 'bg-pink-50 text-pink-700' },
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
        <h1 className="text-2xl font-bold text-gray-900">{t('dashboard.title')}</h1>
        <p className="text-gray-500 mt-1">{t('dashboard.welcome')}</p>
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
                  <p className="text-sm font-medium text-gray-900 leading-snug">{rem.title}</p>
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
        <div className="bg-white rounded-xl shadow-sm border p-4">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">⚠️ {t('dashboard.alerts')} ({alerts.length})</h2>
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
                  {' '}{alert.mother_name}
                </span>
                <span className="ml-2">{alert.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Child Growth Summary */}
      {childStats && (
        <div className="bg-white rounded-xl shadow-sm border p-4">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">👶 {t('dashboard.growth_summary')}</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="bg-gray-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold">{childStats?.total ?? 0}</div>
              <div className="text-xs text-gray-500">{t('dashboard.total')}</div>
            </div>
            <div className="bg-green-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-green-700">{childStats?.normal ?? 0}</div>
              <div className="text-xs text-green-600">{t('dashboard.normal')}</div>
            </div>
            <div className="bg-yellow-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-yellow-700">{childStats?.moderate_underweight ?? 0}</div>
              <div className="text-xs text-yellow-600">{t('dashboard.moderate')}</div>
            </div>
            <div className="bg-red-50 rounded-lg p-3 text-center">
              <div className="text-xl font-bold text-red-700">{childStats?.severe_underweight ?? 0}</div>
              <div className="text-xs text-red-600">{t('dashboard.severe')}</div>
            </div>
          </div>
        </div>
      )}

      {/* Quick Actions */}
      <div className="bg-white rounded-xl shadow-sm border p-4">
        <h2 className="text-lg font-semibold text-gray-800 mb-3">⚡ {t('dashboard.quick_actions')}</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Link href="/chat" className="bg-seva-50 text-seva-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">💬</div>
            <div className="text-sm font-medium">{t('dashboard.ask_ai')}</div>
          </Link>
          <Link href="/children" className="bg-blue-50 text-blue-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📏</div>
            <div className="text-sm font-medium">{t('dashboard.add_child')}</div>
          </Link>
          <Link href="/scanner" className="bg-orange-50 text-orange-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">📸</div>
            <div className="text-sm font-medium">{t('dashboard.scan_doc')}</div>
          </Link>
          <Link href="/schemes" className="bg-purple-50 text-purple-700 rounded-lg p-3 text-center card-hover block">
            <div className="text-2xl mb-1">🏛️</div>
            <div className="text-sm font-medium">{t('dashboard.view_schemes')}</div>
          </Link>
        </div>
      </div>

      {/* Recent Visits */}
      {stats?.recent_visits && stats.recent_visits.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border p-4">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">📍 {t('dashboard.recent_visits')}</h2>
          <div className="space-y-2">
            {stats.recent_visits.map((visit) => (
              <div key={visit.id} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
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
