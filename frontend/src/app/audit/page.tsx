'use client';

import { useEffect, useState, useCallback, useRef } from 'react';
import Link from 'next/link';
import { auditAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';

interface AuditLog {
  id: number;
  action: string;
  entity_type: string;
  entity_id: number | null;
  details: string | null;
  created_at: string;
}

const PAGE_SIZE = 50;

export default function AuditPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [entityFilter, setEntityFilter] = useState('all');
  const [entityTypes, setEntityTypes] = useState<string[]>([]);
  const { t, locale } = useTranslation();
  const requestId = useRef(0);

  const refreshEntityTypes = useCallback(() => {
    auditAPI.entityTypes()
      .then((res) => setEntityTypes(res.entity_types ?? []))
      .catch(() => { /* non-critical */ });
  }, []);

  // Load distinct entity types from backend on mount
  useEffect(() => { refreshEntityTypes(); }, [refreshEntityTypes]);

  const loadLogs = useCallback(async (newOffset: number) => {
    const id = ++requestId.current;
    setLoading(true);
    setError(null);
    try {
      const filterParam = entityFilter !== 'all' ? entityFilter : undefined;
      const res = await auditAPI.logs(PAGE_SIZE, filterParam, newOffset);
      // Discard stale responses from superseded requests
      if (id !== requestId.current) return;
      setLogs(res.logs ?? []);
      setTotal(res.total ?? 0);
      setOffset(newOffset);
    } catch (e) {
      if (id !== requestId.current) return;
      const msg = e instanceof Error ? e.message : 'Unknown error';
      setError(msg);
      console.error('Failed to load audit logs:', e);
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, [entityFilter]);

  // Re-fetch from page 0 whenever filter changes
  useEffect(() => { loadLogs(0); }, [loadLogs]);

  // Refresh entity types whenever new data arrives (new types become filters)
  useEffect(() => {
    if (!loading && !error) refreshEntityTypes();
  }, [loading, error, refreshEntityTypes]);

  function actionBadgeClass(action: string): string {
    if (action.startsWith('create') || action.startsWith('sync_create')) return 'bg-green-100 text-green-700';
    if (action.startsWith('delete')) return 'bg-red-100 text-red-700';
    if (action.startsWith('update') || action.startsWith('complete')) return 'bg-blue-100 text-blue-700';
    if (action.startsWith('notify')) return 'bg-amber-100 text-amber-700';
    return 'bg-gray-100 text-gray-700';
  }

  const dateLocale = locale === 'asm' ? 'as' : locale === 'od' ? 'or' : locale;

  function formatTimestamp(iso: string): string {
    try {
      return new Date(iso).toLocaleString(dateLocale, {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit',
      });
    } catch {
      return new Date(iso).toLocaleString();
    }
  }

  const hasNextPage = offset + PAGE_SIZE < total;
  const hasPrevPage = offset > 0;
  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <Link href="/dashboard" className="text-gray-400 hover:text-gray-600 text-sm">
          ← {t('common.back')}
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">📋 {t('dashboard.audit_logs')}</h1>
          <p className="text-gray-500 mt-0.5 text-sm">{t('audit.subtitle')}</p>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl shadow-sm border p-4 flex flex-wrap gap-3 items-center justify-between">
        <div className="flex flex-wrap gap-2" role="group" aria-label={t('audit.filter_all')}>
          <button
            onClick={() => setEntityFilter('all')}
            aria-pressed={entityFilter === 'all'}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold capitalize transition-colors ${
              entityFilter === 'all'
                ? 'bg-seva-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {t('audit.filter_all')}
          </button>
          {entityTypes.map((type) => (
            <button
              key={type}
              onClick={() => setEntityFilter(type)}
              aria-pressed={entityFilter === type}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold capitalize transition-colors ${
                entityFilter === type
                  ? 'bg-seva-600 text-white'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {type.replaceAll('_', ' ')}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-3 shrink-0">
          {!loading && (
            <span className="text-xs text-gray-400">
              {total.toLocaleString(dateLocale)} {t('audit.total_logs')}
            </span>
          )}
          <button
            onClick={() => loadLogs(0)}
            disabled={loading}
            className="px-4 py-1.5 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700 disabled:opacity-50"
          >
            {loading ? t('common.loading') : t('audit.refresh')}
          </button>
        </div>
      </div>

      {/* Error State */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center justify-between" role="alert">
          <p className="text-red-700 text-sm">{t('audit.error_loading')}: {error}</p>
          <button
            onClick={() => loadLogs(offset)}
            className="px-3 py-1 bg-red-100 text-red-700 rounded-lg text-xs font-medium hover:bg-red-200"
          >
            {t('audit.retry')}
          </button>
        </div>
      )}

      {/* Log Table */}
      <div className="bg-white rounded-xl shadow-sm border overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-48" aria-busy="true">
            <div className="text-center">
              <div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full mx-auto" />
              <p className="mt-2 text-gray-400 text-sm">{t('common.loading')}</p>
            </div>
          </div>
        ) : !error && logs.length === 0 ? (
          <div className="flex items-center justify-center h-48 text-gray-400 text-sm">
            {t('audit.empty')}
          </div>
        ) : logs.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm" aria-label={t('dashboard.audit_logs')}>
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th scope="col" className="text-left py-3 px-4 font-semibold text-gray-600 whitespace-nowrap">{t('audit.col_timestamp')}</th>
                  <th scope="col" className="text-left py-3 px-4 font-semibold text-gray-600 whitespace-nowrap">{t('audit.col_action')}</th>
                  <th scope="col" className="text-left py-3 px-4 font-semibold text-gray-600 whitespace-nowrap">{t('audit.col_entity')}</th>
                  <th scope="col" className="text-left py-3 px-4 font-semibold text-gray-600 whitespace-nowrap">{t('audit.col_id')}</th>
                  <th scope="col" className="text-left py-3 px-4 font-semibold text-gray-600">{t('audit.col_details')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {logs.map((log) => (
                  <tr key={log.id} className="hover:bg-gray-50 transition-colors">
                    <td className="py-2.5 px-4 text-gray-500 whitespace-nowrap font-mono text-xs">
                      {formatTimestamp(log.created_at)}
                    </td>
                    <td className="py-2.5 px-4 whitespace-nowrap">
                      <span className={`inline-flex px-2 py-0.5 rounded text-xs font-semibold ${actionBadgeClass(log.action)}`}>
                        {log.action}
                      </span>
                    </td>
                    <td className="py-2.5 px-4">
                      <span className="inline-flex px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-600 capitalize">
                        {log.entity_type?.replaceAll('_', ' ') ?? '—'}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 text-gray-400 text-xs">
                      {log.entity_id ?? '—'}
                    </td>
                    <td className="py-2.5 px-4 text-gray-600 max-w-xs truncate" title={log.details ?? undefined}>
                      {log.details ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>

      {/* Pagination — always visible when total > 0 (even during loading) */}
      {total > 0 && (
        <nav className="flex items-center justify-between" aria-label="Pagination">
          <button
            onClick={() => loadLogs(Math.max(0, offset - PAGE_SIZE))}
            disabled={!hasPrevPage || loading}
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            ← {t('audit.prev_page')}
          </button>
          <span className="text-sm text-gray-500">
            {currentPage} / {totalPages}
          </span>
          <button
            onClick={() => loadLogs(offset + PAGE_SIZE)}
            disabled={!hasNextPage || loading}
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {t('audit.next_page')} →
          </button>
        </nav>
      )}
    </div>
  );
}
