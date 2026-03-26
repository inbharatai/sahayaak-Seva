'use client';

import { useState, useEffect } from 'react';
import { mothersAPI } from '@/lib/api';
import { addToOfflineQueue, isOnline } from '@/lib/offline';
import { useTranslation } from '@/lib/i18n';
import { mediaToScreeningImage } from '@/lib/media';
import MedicalDisclaimer from '@/components/MedicalDisclaimer';
import type { Mother, Alert, ScreeningResult } from '@/lib/types';

export default function MothersPage() {
  const [mothers, setMothers] = useState<Mother[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [showAlerts, setShowAlerts] = useState(false);
  const [screeningByMotherId, setScreeningByMotherId] = useState<Record<number, ScreeningResult>>({});
  const [screeningLoadingId, setScreeningLoadingId] = useState<number | null>(null);
  const [form, setForm] = useState({
    name: '', age: '', phone: '', address: '', due_date: '', last_visit: '',
    health_notes: '', risk_level: 'normal', num_children: '0'
  });
  const { t, locale } = useTranslation();

  useEffect(() => { loadData(); }, []);

  async function loadData() {
    try {
      const [m, a] = await Promise.all([
        mothersAPI.list().catch(() => []),
        mothersAPI.alerts().catch(() => ({ alerts: [] }))
      ]);
      setMothers(m);
      setAlerts(a.alerts || []);
    } finally { setLoading(false); }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const payload = {
      name: form.name,
      age: form.age ? parseInt(form.age) : null,
      phone: form.phone || null,
      address: form.address || null,
      due_date: form.due_date || null,
      last_visit: form.last_visit || null,
      health_notes: form.health_notes || null,
      risk_level: form.risk_level,
      num_children: parseInt(form.num_children) || 0
    };

    if (!isOnline()) {
      addToOfflineQueue('/api/mothers/', 'POST', payload);
      alert(t('common.offline_saved'));
      resetForm();
      return;
    }

    try {
      if (editId) { await mothersAPI.update(editId, payload); }
      else { await mothersAPI.create(payload); }
      resetForm();
      loadData();
    } catch (e: unknown) { alert(e instanceof Error ? e.message : 'Failed to save'); }
  }

  function editMother(m: Mother) {
    setForm({
      name: m.name, age: m.age ? String(m.age) : '', phone: m.phone || '',
      address: m.address || '', due_date: m.due_date || '', last_visit: m.last_visit || '',
      health_notes: m.health_notes || '', risk_level: m.risk_level || 'normal',
      num_children: String(m.num_children || 0)
    });
    setEditId(m.id);
    setShowForm(true);
  }

  async function deleteMother(id: number) {
    if (!confirm(t('mothers.delete_confirm'))) return;
    try { await mothersAPI.delete(id); loadData(); } catch (e) { console.error('Failed to delete mother:', e); }
  }

  function resetForm() {
    setForm({ name: '', age: '', phone: '', address: '', due_date: '', last_visit: '', health_notes: '', risk_level: 'normal', num_children: '0' });
    setEditId(null); setShowForm(false);
  }

  function riskBadge(level: string | null) {
    const s: Record<string, string> = {
      normal: 'bg-green-100 text-green-700',
      moderate: 'bg-yellow-100 text-yellow-700',
      high: 'bg-red-100 text-red-700'
    };
    return <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${s[level || 'normal'] || 'bg-gray-100 text-gray-600'}`}>{t(`mothers.risk_${level || 'normal'}`)}</span>;
  }

  async function handleVisualScreening(mother: Mother, selectedFile?: File) {
    if (!selectedFile) return;
    try {
      setScreeningLoadingId(mother.id);
      const imageFile = await mediaToScreeningImage(selectedFile);
      const response = await mothersAPI.visualScreening(mother.id, imageFile, mother.health_notes || '', locale);
      setScreeningByMotherId(prev => ({ ...prev, [mother.id]: response.result || {} }));
      loadData();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : t('common.visual_screening_failed'));
    } finally {
      setScreeningLoadingId(null);
    }
  }

  function screeningRiskStyle(level?: string) {
    if (level === 'high') return 'bg-red-100 text-red-700';
    if (level === 'moderate') return 'bg-yellow-100 text-yellow-700';
    return 'bg-green-100 text-green-700';
  }

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full" /></div>;
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <MedicalDisclaimer />
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">🤰 {t('mothers.title')}</h1>
          <p className="text-gray-500 text-sm">{mothers.length} {t('mothers.registered')}</p>
        </div>
        <div className="flex gap-2">
          {alerts.length > 0 && (
            <button onClick={() => setShowAlerts(!showAlerts)}
              className="px-3 py-2 bg-red-100 text-red-700 rounded-lg text-sm font-medium hover:bg-red-200">
              ⚠️ {alerts.length} {t('mothers.alerts')}
            </button>
          )}
          <button onClick={() => { resetForm(); setShowForm(!showForm); }}
            className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">
            {showForm ? t('common.cancel') : `+ ${t('mothers.add_mother')}`}
          </button>
        </div>
      </div>

      {/* Alerts Panel */}
      {showAlerts && alerts.length > 0 && (
        <div className="bg-white rounded-xl border p-4 space-y-2">
          <h2 className="font-semibold text-gray-800">⚠️ {t('mothers.health_alerts')}</h2>
          {alerts.map((a, i) => (
            <div key={i} className={`p-3 rounded-lg text-sm ${
              a.severity === 'critical' ? 'bg-red-50 text-red-800 border border-red-200' : 'bg-yellow-50 text-yellow-800 border border-yellow-200'
            }`}>
              <span className="font-medium">{a.type === 'high_risk' ? '🔴' : a.type === 'near_delivery' ? '🟡' : '🟠'} {a.mother_name}</span>
              <span className="ml-2">{a.message}</span>
            </div>
          ))}
        </div>
      )}

      {/* Form */}
      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border p-4 space-y-4">
          <h2 className="font-semibold text-gray-800">{editId ? t('mothers.edit_mother') : t('mothers.register_new')}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="mother-name" className="block text-sm font-medium text-gray-700 mb-1">{t('common.name')} *</label>
              <input id="mother-name" type="text" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-age" className="block text-sm font-medium text-gray-700 mb-1">{t('common.age')}</label>
              <input id="mother-age" type="number" min="14" max="60" value={form.age} onChange={e => setForm({ ...form, age: e.target.value })}
                inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-phone" className="block text-sm font-medium text-gray-700 mb-1">{t('common.phone')}</label>
              <input id="mother-phone" type="tel" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })}
                inputMode="tel" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-address" className="block text-sm font-medium text-gray-700 mb-1">{t('common.address')}</label>
              <input id="mother-address" type="text" value={form.address} onChange={e => setForm({ ...form, address: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-due-date" className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.due_date')}</label>
              <input id="mother-due-date" type="date" value={form.due_date} onChange={e => setForm({ ...form, due_date: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-last-visit" className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.last_visit')}</label>
              <input id="mother-last-visit" type="date" value={form.last_visit} onChange={e => setForm({ ...form, last_visit: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-num-children" className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.num_children')}</label>
              <input id="mother-num-children" type="number" min="0" value={form.num_children} onChange={e => setForm({ ...form, num_children: e.target.value })}
                inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="mother-health-notes" className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.health_notes')}</label>
              <input id="mother-health-notes" type="text" value={form.health_notes} onChange={e => setForm({ ...form, health_notes: e.target.value })}
                placeholder={t('mothers.health_notes_hint')}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
          </div>
          <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">
            {editId ? t('common.update') : t('mothers.register_btn')}
          </button>
        </form>
      )}

      {/* Mothers List */}
      <div className="space-y-3">
        {mothers.map(m => (
          <div key={m.id} className="bg-white rounded-xl border p-4 card-hover">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-semibold text-gray-900">{m.name}</span>
                  {riskBadge(m.risk_level)}
                </div>
                <div className="text-sm text-gray-500 space-x-3">
                  {m.age && <span>{t('mothers.age_label')}: {m.age}</span>}
                  {m.due_date && <span>{t('mothers.due_label')}: {m.due_date}</span>}
                  {m.last_visit && <span>{t('mothers.last_visit_label')}: {m.last_visit}</span>}
                  {m.num_children! > 0 && <span>{t('mothers.children_label')}: {m.num_children}</span>}
                </div>
                {m.phone && <p className="text-xs text-gray-400 mt-1">📞 {m.phone}</p>}
                {m.health_notes && <p className="text-xs text-gray-400 mt-1">{t('mothers.notes_label')}: {m.health_notes}</p>}

                {screeningByMotherId[m.id] && (
                  <div className="mt-3 p-3 rounded-lg border bg-blue-50 border-blue-200">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-semibold text-blue-900">{t('common.ai_visual_screening')}</span>
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${screeningRiskStyle(screeningByMotherId[m.id].risk_level)}`}>
                        {(screeningByMotherId[m.id].risk_level || 'low').toUpperCase()}
                      </span>
                    </div>
                    {screeningByMotherId[m.id].summary && (
                      <p className="text-xs text-blue-900">{screeningByMotherId[m.id].summary}</p>
                    )}
                    {screeningByMotherId[m.id].immediate_actions && screeningByMotherId[m.id].immediate_actions!.length > 0 && (
                      <p className="text-xs text-blue-800 mt-1">{t('common.next_label')}: {screeningByMotherId[m.id].immediate_actions!.join(' | ')}</p>
                    )}
                    {screeningByMotherId[m.id].doctor_referral_recommended && (
                      <p className="text-xs text-red-700 mt-1 font-medium">{t('common.doctor_referral_recommended')}</p>
                    )}
                  </div>
                )}
              </div>
              <div className="flex gap-1">
                <label
                  className={`p-2.5 text-sm cursor-pointer transition-opacity min-w-[44px] min-h-[44px] flex items-center justify-center ${screeningLoadingId === m.id ? 'opacity-40 pointer-events-none' : 'text-gray-400 hover:text-blue-600'}`}
                  title="AI visual screening from photo/video"
                >
                  {screeningLoadingId === m.id ? '⏳' : '📷'}
                  <input
                    type="file"
                    accept="image/*,video/*"
                    capture="environment"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      handleVisualScreening(m, file);
                      e.currentTarget.value = '';
                    }}
                    disabled={screeningLoadingId === m.id}
                  />
                </label>
                <button onClick={() => editMother(m)} aria-label={`Edit ${m.name}`} className="p-2.5 text-gray-400 hover:text-blue-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center">✏️</button>
                <button onClick={() => deleteMother(m.id)} aria-label={`Delete ${m.name}`} className="p-2.5 text-gray-400 hover:text-red-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center">🗑️</button>
              </div>
            </div>
            {screeningLoadingId === m.id && <p className="text-xs text-blue-700 mt-2">{t('common.analyzing_media')}</p>}
          </div>
        ))}
        {mothers.length === 0 && (
          <div className="text-center py-12 text-gray-400">
            <div className="text-4xl mb-2">🤰</div>
            <p>{t('mothers.no_mothers')}</p>
          </div>
        )}
      </div>
    </div>
  );
}
