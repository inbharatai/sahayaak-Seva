'use client';

import { useState, useEffect, useCallback } from 'react';
import { reportsAPI, notesAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import { buildNoteShareText, buildReminderShareText, buildReportShareText, shareText, shareToWhatsApp, downloadReminderIcs } from '@/lib/share';
import { getApiBaseUrl } from '@/lib/api';
import { exportTextToPdf } from '@/lib/pdf';
import type { Visit, Report, Note, Reminder, SurveySentimentAnalytics } from '@/lib/types';

function parseJsonContent(content: string | null): Record<string, unknown> | null {
  if (!content) return null;
  try {
    const parsed = JSON.parse(content);
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

function getStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.map((item) => String(item)).filter(Boolean);
}

function toIsoDate(value: Date): string {
  return value.toISOString().slice(0, 10);
}

function getDateDaysAgo(daysAgo: number): string {
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  now.setDate(now.getDate() - daysAgo);
  return toIsoDate(now);
}

export default function ReportsPage() {
  type AnalyticsRangePreset = 'all' | 'week' | 'month' | 'custom';
  const [tab, setTab] = useState<'visits' | 'reports' | 'notes' | 'reminders'>('visits');
  const [visits, setVisits] = useState<Visit[]>([]);
  const [reports, setReports] = useState<Report[]>([]);
  const [notes, setNotes] = useState<Note[]>([]);
  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [analytics, setAnalytics] = useState<SurveySentimentAnalytics | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [analyticsPreset, setAnalyticsPreset] = useState<AnalyticsRangePreset>('all');
  const [analyticsFromDate, setAnalyticsFromDate] = useState('');
  const [analyticsToDate, setAnalyticsToDate] = useState('');
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [toast, setToast] = useState<{ type: 'error' | 'success'; message: string } | null>(null);

  // Visit form
  const [visitForm, setVisitForm] = useState({ visit_type: 'home_visit', mother_id: '', child_id: '', visit_date: '', notes: '', worker_name: '', location: '' });
  // Report form
  const [reportForm, setReportForm] = useState({ report_type: 'daily', title: '', content: '', children_count: '0', mothers_count: '0', visits_count: '0', worker_name: '', report_date: '' });
  // Note form
  const [noteForm, setNoteForm] = useState({ title: '', content: '', category: 'general', tags: '' });
  // Reminder form
  const [reminderForm, setReminderForm] = useState({ title: '', description: '', due_date: '', category: 'general' });
  const { t, locale } = useTranslation();

  useEffect(() => { loadAll(); }, []);

  const loadAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    try {
      let fromDate: string | undefined;
      let toDate: string | undefined;

      if (analyticsPreset === 'week') {
        fromDate = getDateDaysAgo(6);
        toDate = toIsoDate(new Date());
      } else if (analyticsPreset === 'month') {
        fromDate = getDateDaysAgo(29);
        toDate = toIsoDate(new Date());
      } else if (analyticsPreset === 'custom') {
        fromDate = analyticsFromDate || undefined;
        toDate = analyticsToDate || undefined;
      }

      const data = await reportsAPI.surveyAnalytics(fromDate, toDate).catch(() => null);
      setAnalytics(data);
    } finally {
      setAnalyticsLoading(false);
    }
  }, [analyticsPreset, analyticsFromDate, analyticsToDate]);

  useEffect(() => {
    if (tab === 'reports') {
      loadAnalytics();
    }
  }, [tab, loadAnalytics]);

  async function loadAll() {
    try {
      const [v, r, n, rem] = await Promise.all([
        reportsAPI.listVisits().catch(() => []),
        reportsAPI.listReports().catch(() => []),
        notesAPI.list().catch(() => []),
        notesAPI.listReminders().catch(() => []),
      ]);
      setVisits(v); setReports(r); setNotes(n); setReminders(rem);
    } finally { setLoading(false); }
  }

  async function submitVisit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await reportsAPI.createVisit({
        ...visitForm,
        mother_id: visitForm.mother_id ? parseInt(visitForm.mother_id) : null,
        child_id: visitForm.child_id ? parseInt(visitForm.child_id) : null,
      });
      setVisitForm({ visit_type: 'home_visit', mother_id: '', child_id: '', visit_date: '', notes: '', worker_name: '', location: '' });
      setShowForm(false); loadAll();
    } catch (e: unknown) { setToast({ type: 'error', message: e instanceof Error ? e.message : t('errors.failed_to_save_visit') }); }
  }

  async function submitReport(e: React.FormEvent) {
    e.preventDefault();
    try {
      await reportsAPI.createReport({
        ...reportForm,
        children_count: parseInt(reportForm.children_count),
        mothers_count: parseInt(reportForm.mothers_count),
        visits_count: parseInt(reportForm.visits_count),
      });
      setReportForm({ report_type: 'daily', title: '', content: '', children_count: '0', mothers_count: '0', visits_count: '0', worker_name: '', report_date: '' });
      setShowForm(false); loadAll();
    } catch (e: unknown) { setToast({ type: 'error', message: e instanceof Error ? e.message : t('errors.failed_to_save_report') }); }
  }

  async function submitNote(e: React.FormEvent) {
    e.preventDefault();
    try {
      await notesAPI.create(noteForm);
      setNoteForm({ title: '', content: '', category: 'general', tags: '' });
      setShowForm(false); loadAll();
    } catch (e: unknown) { setToast({ type: 'error', message: e instanceof Error ? e.message : t('errors.failed_to_save_note') }); }
  }

  async function submitReminder(e: React.FormEvent) {
    e.preventDefault();
    try {
      await notesAPI.createReminder({ ...reminderForm, due_date: new Date(reminderForm.due_date).toISOString() });
      setReminderForm({ title: '', description: '', due_date: '', category: 'general' });
      setShowForm(false); loadAll();
    } catch (e: unknown) { setToast({ type: 'error', message: e instanceof Error ? e.message : t('errors.failed_to_save_reminder') }); }
  }

  async function completeReminder(id: number) {
    try { await notesAPI.completeReminder(id); loadAll(); } catch (e) { console.error('Failed to complete reminder:', e); }
  }

  async function handleShareNote(title: string, content: string) {
    const result = await shareText(title, buildNoteShareText(title, content));
    if (result === 'copied') {
      setToast({ type: 'success', message: t('reports.note_copied') });
    }
  }

  async function handleShareReport(title: string, content: string, summary: string) {
    const result = await shareText(title, buildReportShareText(title, content, summary));
    if (result === 'copied') {
      setToast({ type: 'success', message: t('reports.report_copied') });
    }
  }

  async function handleShareReminder(title: string, description: string, dueDate: string) {
    const result = await shareText(title, buildReminderShareText(title, description, dueDate));
    if (result === 'copied') {
      setToast({ type: 'success', message: t('reports.reminder_copied') });
    }
  }

  function getReportBody(report: Report): string {
    const parsed = parseJsonContent(report.content);
    if (!parsed) return report.content || '';
    if (report.report_type === 'conversation') {
      const summary = typeof parsed.summary === 'string' ? parsed.summary : '';
      const transcript = typeof parsed.transcript === 'string' ? parsed.transcript : '';
      return summary || transcript || (report.content || '');
    }
    if (report.report_type === 'survey' || report.report_type === 'feedback' || report.report_type === 'prescription') {
      return typeof parsed.summary === 'string' ? parsed.summary : (report.content || '');
    }
    return report.content || '';
  }

  async function exportReportPdf(report: Report) {
    const body = getReportBody(report);
    await exportTextToPdf(report.title, report.title, [
      { heading: 'Summary', body: `${report.report_date} | ${report.visits_count} visits | ${report.children_count} children | ${report.mothers_count} mothers` },
      { heading: 'Content', body: body || 'No report content provided.' },
    ], locale);
  }

  async function exportNotePdf(note: Note) {
    await exportTextToPdf(note.title, note.title, [
      { heading: 'Category', body: note.category || 'general' },
      { heading: 'Content', body: note.content },
    ], locale);
  }

  async function exportReminderPdf(reminder: Reminder) {
    await exportTextToPdf(reminder.title, reminder.title, [
      { heading: 'Due Date', body: new Date(reminder.due_date).toLocaleString() },
      { heading: 'Description', body: reminder.description || 'No description provided.' },
    ], locale);
  }

  const tabs = [
    { id: 'visits' as const, label: `📍 ${t('reports.tab_visits')}`, count: visits.length },
    { id: 'reports' as const, label: `📋 ${t('reports.tab_reports')}`, count: reports.length },
    { id: 'notes' as const, label: `📝 ${t('reports.tab_notes')}`, count: notes.length },
    { id: 'reminders' as const, label: `⏰ ${t('reports.tab_reminders')}`, count: reminders.length },
  ];

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full" /></div>;
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {toast && (
        <div className={`flex items-start gap-3 px-4 py-3 rounded-lg text-sm font-medium ${toast.type === 'error' ? 'bg-red-50 text-red-700 border border-red-200' : 'bg-green-50 text-green-700 border border-green-200'}`}>
          <span className="flex-1">{toast.message}</span>
          <button onClick={() => setToast(null)} className="text-lg leading-none opacity-60 hover:opacity-100">&times;</button>
        </div>
      )}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">📋 {t('reports.title')}</h1>
          <p className="text-gray-500 text-sm">{t('reports.subtitle')}</p>
        </div>
        <button onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">
          {showForm ? t('common.cancel') : `+ ${t('common.new')}`}
        </button>
      </div>

      {/* Tabs */}
      <div className="flex bg-white rounded-xl border overflow-x-auto scrollbar-thin">
        {tabs.map(tabItem => (
          <button key={tabItem.id} onClick={() => { setTab(tabItem.id); setShowForm(false); }}
            className={`flex-1 min-w-0 px-3 py-3 text-xs sm:text-sm font-medium transition-colors whitespace-nowrap ${tab === tabItem.id ? 'bg-seva-50 text-seva-700 border-b-2 border-seva-500' : 'text-gray-500 hover:bg-gray-50'}`}>
            {tabItem.label} <span className="ml-1 text-xs">({tabItem.count})</span>
          </button>
        ))}
      </div>

      {/* Forms */}
      {showForm && tab === 'visits' && (
        <form onSubmit={submitVisit} className="bg-white rounded-xl border p-4 space-y-3">
          <h3 className="font-semibold text-gray-800">{t('reports.new_visit')}</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <select value={visitForm.visit_type} onChange={e => setVisitForm({ ...visitForm, visit_type: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
              <option value="home_visit">{t('reports.home_visit')}</option>
              <option value="anganwadi_visit">{t('reports.anganwadi_visit')}</option>
              <option value="health_checkup">{t('reports.health_checkup')}</option>
              <option value="vaccination">{t('reports.vaccination')}</option>
              <option value="counseling">{t('reports.counseling')}</option>
            </select>
            <input type="date" required value={visitForm.visit_date} onChange={e => setVisitForm({ ...visitForm, visit_date: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="text" placeholder={t('reports.worker_name')} value={visitForm.worker_name} onChange={e => setVisitForm({ ...visitForm, worker_name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="text" placeholder={t('reports.location')} value={visitForm.location} onChange={e => setVisitForm({ ...visitForm, location: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="number" placeholder={t('reports.mother_id')} value={visitForm.mother_id} onChange={e => setVisitForm({ ...visitForm, mother_id: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="number" placeholder={t('reports.child_id')} value={visitForm.child_id} onChange={e => setVisitForm({ ...visitForm, child_id: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
          </div>
          <textarea placeholder={t('common.notes')} value={visitForm.notes} onChange={e => setVisitForm({ ...visitForm, notes: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm h-20 resize-none" />
          <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">{t('reports.save_visit')}</button>
        </form>
      )}

      {showForm && tab === 'reports' && (
        <form onSubmit={submitReport} className="bg-white rounded-xl border p-4 space-y-3">
          <h3 className="font-semibold text-gray-800">{t('reports.new_report')}</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <select value={reportForm.report_type} onChange={e => setReportForm({ ...reportForm, report_type: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
              <option value="daily">{t('reports.daily')}</option>
              <option value="weekly">{t('reports.weekly')}</option>
              <option value="monthly">{t('reports.monthly')}</option>
              <option value="special">{t('reports.special')}</option>
            </select>
            <input type="text" required placeholder={t('reports.report_title')} value={reportForm.title} onChange={e => setReportForm({ ...reportForm, title: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="date" required value={reportForm.report_date} onChange={e => setReportForm({ ...reportForm, report_date: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="text" placeholder={t('reports.worker_name')} value={reportForm.worker_name} onChange={e => setReportForm({ ...reportForm, worker_name: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="number" placeholder={t('reports.children_visited')} value={reportForm.children_count} onChange={e => setReportForm({ ...reportForm, children_count: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
            <input type="number" placeholder={t('reports.mothers_visited')} value={reportForm.mothers_count} onChange={e => setReportForm({ ...reportForm, mothers_count: e.target.value })} className="border rounded-lg px-3 py-2 text-sm" />
          </div>
          <textarea placeholder={t('reports.report_content')} value={reportForm.content} onChange={e => setReportForm({ ...reportForm, content: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm h-24 resize-none" />
          <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">{t('reports.submit_report')}</button>
        </form>
      )}

      {showForm && tab === 'notes' && (
        <form onSubmit={submitNote} className="bg-white rounded-xl border p-4 space-y-3">
          <h3 className="font-semibold text-gray-800">{t('reports.new_note')}</h3>
          <input type="text" required placeholder={t('reports.title_field')} value={noteForm.title} onChange={e => setNoteForm({ ...noteForm, title: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
          <textarea required placeholder={t('reports.content_field')} value={noteForm.content} onChange={e => setNoteForm({ ...noteForm, content: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm h-24 resize-none" />
          <div className="flex gap-3">
            <select value={noteForm.category} onChange={e => setNoteForm({ ...noteForm, category: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
              <option value="general">{t('reports.general')}</option>
              <option value="health">{t('reports.health')}</option>
              <option value="nutrition">{t('reports.nutrition_cat')}</option>
              <option value="field_work">{t('reports.field_work')}</option>
            </select>
            <input type="text" placeholder={t('reports.tags')} value={noteForm.tags} onChange={e => setNoteForm({ ...noteForm, tags: e.target.value })} className="flex-1 border rounded-lg px-3 py-2 text-sm" />
          </div>
          <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">{t('reports.save_note')}</button>
        </form>
      )}

      {showForm && tab === 'reminders' && (
        <form onSubmit={submitReminder} className="bg-white rounded-xl border p-4 space-y-3">
          <h3 className="font-semibold text-gray-800">{t('reports.new_reminder')}</h3>
          <input type="text" required placeholder={t('reports.title_field')} value={reminderForm.title} onChange={e => setReminderForm({ ...reminderForm, title: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
          <input type="text" placeholder={t('reports.description')} value={reminderForm.description} onChange={e => setReminderForm({ ...reminderForm, description: e.target.value })} className="w-full border rounded-lg px-3 py-2 text-sm" />
          <div className="flex gap-3">
            <input type="datetime-local" required value={reminderForm.due_date} onChange={e => setReminderForm({ ...reminderForm, due_date: e.target.value })} className="flex-1 border rounded-lg px-3 py-2 text-sm" />
            <select value={reminderForm.category} onChange={e => setReminderForm({ ...reminderForm, category: e.target.value })} className="border rounded-lg px-3 py-2 text-sm">
              <option value="general">{t('reports.general')}</option>
              <option value="visit">{t('reports.visit_cat')}</option>
              <option value="vaccination">{t('reports.vaccination_cat')}</option>
              <option value="checkup">{t('reports.checkup_cat')}</option>
            </select>
          </div>
          <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">{t('reports.set_reminder')}</button>
        </form>
      )}

      {/* Content */}
      <div className="space-y-3">
        {tab === 'visits' && visits.map(v => (
          <div key={v.id} className="bg-white rounded-xl border p-4 card-hover">
            <div className="flex items-center justify-between mb-1">
              <span className="font-medium text-gray-800 text-sm">{t(`reports.${v.visit_type}`) || v.visit_type.replace(/_/g, ' ')}</span>
              <span className="text-xs text-gray-400">{v.visit_date}</span>
            </div>
            <div className="text-xs text-gray-500 space-x-2">
              {v.worker_name && <span>👤 {v.worker_name}</span>}
              {v.location && <span>📍 {v.location}</span>}
              {v.mother_id && <span>Mother #{v.mother_id}</span>}
              {v.child_id && <span>Child #{v.child_id}</span>}
            </div>
            {v.notes && <p className="text-xs text-gray-400 mt-1">{v.notes}</p>}
          </div>
        ))}

        {tab === 'reports' && (
          <div className="bg-white rounded-xl border p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <h3 className="text-sm font-semibold text-gray-800">{t('reports.sentiment_analytics')}</h3>
              <span className="text-xs text-gray-500">{t('reports.total_entries')}: {analytics?.total ?? 0}</span>
            </div>
            <div className="flex flex-wrap items-end gap-2 mb-4">
              <label className="text-xs text-gray-600 min-w-[96px]">{t('reports.date_range')}</label>
              <select
                value={analyticsPreset}
                onChange={(e) => setAnalyticsPreset(e.target.value as AnalyticsRangePreset)}
                className="border rounded-lg px-3 py-2 text-xs"
              >
                <option value="all">{t('reports.all_time')}</option>
                <option value="week">{t('reports.last_7_days')}</option>
                <option value="month">{t('reports.last_30_days')}</option>
                <option value="custom">{t('reports.custom_range')}</option>
              </select>
              {analyticsPreset === 'custom' && (
                <>
                  <input
                    type="date"
                    value={analyticsFromDate}
                    onChange={(e) => setAnalyticsFromDate(e.target.value)}
                    className="border rounded-lg px-3 py-2 text-xs"
                    aria-label={t('reports.from_date')}
                  />
                  <input
                    type="date"
                    value={analyticsToDate}
                    onChange={(e) => setAnalyticsToDate(e.target.value)}
                    className="border rounded-lg px-3 py-2 text-xs"
                    aria-label={t('reports.to_date')}
                  />
                </>
              )}
            </div>
            {analyticsLoading && <p className="text-xs text-gray-500 mb-3">{t('common.loading')}</p>}
            {analytics ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {[
                  { key: 'positive', color: 'bg-emerald-500', textColor: 'text-emerald-700' },
                  { key: 'negative', color: 'bg-red-500', textColor: 'text-red-700' },
                  { key: 'neutral', color: 'bg-amber-500', textColor: 'text-amber-700' },
                  { key: 'mixed', color: 'bg-blue-500', textColor: 'text-blue-700' },
                ].map((item) => {
                  const pct = analytics.percentages[item.key as keyof SurveySentimentAnalytics['percentages']];
                  const count = analytics.sentiment_counts[item.key as keyof SurveySentimentAnalytics['sentiment_counts']];
                  return (
                    <div key={item.key} className="rounded-lg border p-3">
                      <div className="flex items-center justify-between text-xs mb-2">
                        <span className="text-gray-600">{t(`reports.sentiment_${item.key}`)}</span>
                        <span className={`font-semibold ${item.textColor}`}>{pct.toFixed(1)}%</span>
                      </div>
                      <div className="h-2 rounded-full bg-gray-100 overflow-hidden">
                        <div className={`h-full ${item.color}`} style={{ width: `${Math.min(100, Math.max(0, pct))}%` }} />
                      </div>
                      <p className="text-[11px] text-gray-500 mt-1">{t('reports.entries')}: {count}</p>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="text-xs text-gray-500">{t('reports.no_analytics_data')}</p>
            )}
          </div>
        )}

        {tab === 'reports' && reports.map(r => {
          const isConversation = r.report_type === 'conversation';
          const isSurvey = r.report_type === 'survey';
          const isFeedback = r.report_type === 'feedback';
          const parsed = parseJsonContent(r.content);
          const convo = isConversation && parsed ? parsed : null;
          const convoDetectedLanguage = convo && typeof convo.detected_language_name === 'string' ? convo.detected_language_name : '';
          const convoSummary = convo && typeof convo.summary === 'string' ? convo.summary : '';
          const convoTranscript = convo && typeof convo.transcript === 'string' ? convo.transcript : '';
          const surveySummary = isSurvey && parsed ? String(parsed.summary || '') : '';
          const surveyUrgency = isSurvey && parsed && parsed.urgency !== undefined && parsed.urgency !== null
            ? String(parsed.urgency)
            : '';
          const feedbackSummary = isFeedback && parsed ? String(parsed.summary || '') : '';
          const feedbackSentiment = isFeedback && parsed ? String(parsed.overall_sentiment || '').toLowerCase() : '';
          const surveyConcerns = isSurvey && parsed ? getStringArray(parsed.health_concerns).slice(0, 3) : [];
          const surveyNeedsFollowUp = isSurvey && parsed ? Boolean(parsed.follow_up_needed) : false;
          const reportBodyText = getReportBody(r);

          const reportBadge = isConversation
            ? `🎙️ ${t('conversation.title')}`
            : isSurvey
              ? t('reports.survey')
              : isFeedback
                ? t('reports.feedback')
                : t(`reports.${r.report_type}`) || r.report_type;

          return (
            <div key={r.id} className={`bg-white rounded-xl border p-4 card-hover ${isConversation ? 'border-l-4 border-l-emerald-400' : isSurvey ? 'border-l-4 border-l-blue-400' : isFeedback ? 'border-l-4 border-l-orange-400' : ''}`}>
              <div className="flex items-center justify-between mb-1">
                <span className="font-medium text-gray-800 text-sm">{r.title}</span>
                <span className={`text-xs px-2 py-0.5 rounded ${isConversation ? 'bg-emerald-100 text-emerald-700' : 'bg-gray-100'}`}>
                  {reportBadge}
                </span>
              </div>

              {isConversation && convo ? (
                <div className="mt-2 space-y-2">
                  {convoDetectedLanguage && (
                    <span className="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded-full">{convoDetectedLanguage}</span>
                  )}
                  {convoSummary && (
                    <div>
                      <p className="text-xs font-semibold text-gray-700 mb-1">{t('conversation.summary')}</p>
                      <p className="text-sm text-gray-600 whitespace-pre-wrap break-words">{convoSummary}</p>
                    </div>
                  )}
                  {convoTranscript && (
                    <details className="mt-1">
                      <summary className="text-xs font-semibold text-emerald-700 cursor-pointer hover:underline">{t('conversation.transcript')}</summary>
                      <p className="text-xs text-gray-500 mt-1 whitespace-pre-wrap break-words bg-gray-50 rounded-lg p-2">{convoTranscript}</p>
                    </details>
                  )}
                  <p className="text-xs text-gray-400">{r.report_date}</p>
                </div>
              ) : isSurvey && parsed ? (
                <div className="mt-2 space-y-2">
                  {surveySummary && (
                    <div>
                      <p className="text-xs font-semibold text-gray-700 mb-1">{t('reports.summary')}</p>
                      <p className="text-sm text-gray-600 whitespace-pre-wrap break-words">{surveySummary}</p>
                    </div>
                  )}
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className={`px-2 py-0.5 rounded-full ${surveyNeedsFollowUp ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'}`}>
                      {surveyNeedsFollowUp ? t('reports.followup_needed') : t('reports.followup_not_needed')}
                    </span>
                    {surveyUrgency && <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700">{t('reports.urgency')}: {surveyUrgency}</span>}
                  </div>
                  {surveyConcerns.length > 0 && (
                    <p className="text-xs text-gray-500 break-words">{t('reports.concerns')}: {surveyConcerns.join(', ')}</p>
                  )}
                  <p className="text-xs text-gray-400">{r.report_date}</p>
                </div>
              ) : isFeedback && parsed ? (
                <div className="mt-2 space-y-2">
                  {feedbackSummary && (
                    <div>
                      <p className="text-xs font-semibold text-gray-700 mb-1">{t('reports.summary')}</p>
                      <p className="text-sm text-gray-600 whitespace-pre-wrap break-words">{feedbackSummary}</p>
                    </div>
                  )}
                  {feedbackSentiment && (
                    <span className="text-xs bg-orange-50 text-orange-700 px-2 py-0.5 rounded-full">
                      {t('reports.sentiment')}: {t(`reports.sentiment_${feedbackSentiment}`) || feedbackSentiment}
                    </span>
                  )}
                  <p className="text-xs text-gray-400">{r.report_date}</p>
                </div>
              ) : (
                <>
                  <div className="text-xs text-gray-500">
                    {r.report_date} • 👶 {r.children_count} children • 🤰 {r.mothers_count} mothers • 📍 {r.visits_count} visits
                  </div>
                  {r.content && <p className="text-xs text-gray-400 mt-1 whitespace-pre-wrap break-words">{r.content}</p>}
                </>
              )}

              <div className="flex flex-wrap gap-2 mt-3">
                <button
                  onClick={() => exportReportPdf(r)}
                  className="px-3 py-1.5 rounded-lg bg-seva-50 text-seva-700 text-xs font-medium hover:bg-seva-100"
                >
                  {t('common.export_pdf')}
                </button>
                <button
                  onClick={() => handleShareReport(r.title, reportBodyText, `${r.report_date} • ${r.visits_count} visits`)}
                  className="px-3 py-1.5 rounded-lg bg-gray-100 text-gray-700 text-xs font-medium hover:bg-gray-200"
                >
                  {t('common.share')}
                </button>
                <button
                  onClick={() => shareToWhatsApp(r.title, buildReportShareText(r.title, reportBodyText, `${r.report_date}`))}
                  className="px-3 py-1.5 rounded-lg bg-green-100 text-green-700 text-xs font-medium hover:bg-green-200"
                >
                  {t('common.whatsapp')}
                </button>
              </div>
            </div>
          );
        })}

        {tab === 'notes' && notes.map(n => (
          <div key={n.id} className="bg-white rounded-xl border p-4 card-hover">
            <div className="flex items-center justify-between mb-1">
              <span className="font-medium text-gray-800 text-sm">{n.title}</span>
              <span className="text-xs bg-gray-100 px-2 py-0.5 rounded">{n.category}</span>
            </div>
            <p className="text-sm text-gray-600">{n.content}</p>
            {n.tags && <div className="flex flex-wrap gap-1 mt-2">{n.tags.split(',').map((tag) => <span key={tag.trim()} className="text-xs bg-seva-50 text-seva-700 px-2 py-0.5 rounded-full">{tag.trim()}</span>)}</div>}
            <div className="flex flex-wrap gap-2 mt-3">
              <button
                onClick={() => exportNotePdf(n)}
                className="px-3 py-1.5 rounded-lg bg-seva-50 text-seva-700 text-xs font-medium hover:bg-seva-100"
              >
                {t('common.export_pdf')}
              </button>
              <button
                onClick={() => handleShareNote(n.title, n.content)}
                className="px-3 py-1.5 rounded-lg bg-gray-100 text-gray-700 text-xs font-medium hover:bg-gray-200"
              >
                {t('common.share')}
              </button>
              <button
                onClick={() => shareToWhatsApp(n.title, buildNoteShareText(n.title, n.content))}
                className="px-3 py-1.5 rounded-lg bg-green-100 text-green-700 text-xs font-medium hover:bg-green-200"
              >
                {t('common.whatsapp')}
              </button>
            </div>
          </div>
        ))}

        {tab === 'reminders' && reminders.map(r => (
          <div key={r.id} className={`bg-white rounded-xl border p-4 card-hover ${r.is_completed ? 'opacity-60' : ''}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <button onClick={() => !r.is_completed && completeReminder(r.id)}
                  className={`w-5 h-5 rounded-full border-2 flex items-center justify-center ${r.is_completed ? 'bg-green-500 border-green-500 text-white' : 'border-gray-300 hover:border-seva-500'}`}>
                  {r.is_completed && '✓'}
                </button>
                <span className={`font-medium text-sm ${r.is_completed ? 'line-through text-gray-400' : 'text-gray-800'}`}>{r.title}</span>
              </div>
              <span className="text-xs text-gray-400">{new Date(r.due_date).toLocaleDateString()}</span>
            </div>
            {r.description && <p className="text-xs text-gray-500 ml-7 mt-1">{r.description}</p>}
            <div className="flex flex-wrap gap-2 mt-3 ml-7">
              <button
                onClick={() => exportReminderPdf(r)}
                className="px-3 py-1.5 rounded-lg bg-seva-50 text-seva-700 text-xs font-medium hover:bg-seva-100"
              >
                {t('common.export_pdf')}
              </button>
              <button
                onClick={() => handleShareReminder(r.title, r.description || '', new Date(r.due_date).toLocaleString())}
                className="px-3 py-1.5 rounded-lg bg-gray-100 text-gray-700 text-xs font-medium hover:bg-gray-200"
              >
                {t('common.share')}
              </button>
              <button
                onClick={() => shareToWhatsApp(r.title, buildReminderShareText(r.title, r.description || '', new Date(r.due_date).toLocaleString()))}
                className="px-3 py-1.5 rounded-lg bg-green-100 text-green-700 text-xs font-medium hover:bg-green-200"
              >
                {t('common.whatsapp')}
              </button>
              {!r.is_completed && (
                <button
                  onClick={() => downloadReminderIcs(r.id, getApiBaseUrl())}
                  className="px-3 py-1.5 rounded-lg bg-blue-100 text-blue-700 text-xs font-medium hover:bg-blue-200"
                >
                  📅 {t('common.add_to_calendar')}
                </button>
              )}
            </div>
          </div>
        ))}

        {/* Empty states */}
        {tab === 'visits' && visits.length === 0 && <Empty icon="📍" text={t('reports.no_visits')} />}
        {tab === 'reports' && reports.length === 0 && <Empty icon="📋" text={t('reports.no_reports')} />}
        {tab === 'notes' && notes.length === 0 && <Empty icon="📝" text={t('reports.no_notes')} />}
        {tab === 'reminders' && reminders.length === 0 && <Empty icon="⏰" text={t('reports.no_reminders')} />}
      </div>
    </div>
  );
}

function Empty({ icon, text }: { icon: string; text: string }) {
  return (
    <div className="text-center py-12 text-gray-400">
      <div className="text-4xl mb-2">{icon}</div>
      <p>{text}</p>
    </div>
  );
}
