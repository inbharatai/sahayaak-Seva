'use client';

import { useState, useEffect } from 'react';
import { childrenAPI, reportsAPI } from '@/lib/api';
import { addToOfflineQueue, isOnline } from '@/lib/offline';
import { useTranslation } from '@/lib/i18n';
import { mediaToScreeningImage } from '@/lib/media';
import MedicalDisclaimer from '@/components/MedicalDisclaimer';
import ConversationRecorder from '@/components/ConversationRecorder';
import type { Child, GrowthResult, ScreeningResult } from '@/lib/types';

export default function ChildrenPage() {
  const [children, setChildren] = useState<Child[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState({
    name: '', age_months: '', weight: '', height: '', gender: 'unknown',
    guardian_name: '', guardian_phone: '', notes: ''
  });
  const [growthResult, setGrowthResult] = useState<GrowthResult | null>(null);
  const [screeningByChildId, setScreeningByChildId] = useState<Record<number, ScreeningResult>>({});
  const [screeningLoadingId, setScreeningLoadingId] = useState<number | null>(null);
  const [scheduleChildId, setScheduleChildId] = useState<number | null>(null);
  const [scheduleDate, setScheduleDate] = useState('');
  const [scheduleType, setScheduleType] = useState('health_checkup');
  const [scheduleNotes, setScheduleNotes] = useState('');
  const [scheduling, setScheduling] = useState(false);
  const { t, locale } = useTranslation();

  useEffect(() => { loadChildren(); }, []);

  async function loadChildren() {
    try {
      const data = await childrenAPI.list();
      setChildren(data);
    } catch (e) { console.error('Failed to load children:', e); }
    finally { setLoading(false); }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const payload = {
      name: form.name,
      age_months: parseInt(form.age_months),
      weight: parseFloat(form.weight),
      height: parseFloat(form.height),
      gender: form.gender,
      guardian_name: form.guardian_name || null,
      guardian_phone: form.guardian_phone || null,
      notes: form.notes || null
    };

    if (!isOnline()) {
      addToOfflineQueue('/api/children/', 'POST', payload);
      alert(t('common.offline_saved'));
      resetForm();
      return;
    }

    try {
      if (editId) {
        await childrenAPI.update(editId, payload);
      } else {
        await childrenAPI.create(payload);
      }
      resetForm();
      loadChildren();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : 'Failed to save');
    }
  }

  async function assessGrowth() {
    if (!form.age_months || !form.weight || !form.height) return;
    try {
      const result = await childrenAPI.assessGrowth({
        age_months: parseInt(form.age_months),
        weight: parseFloat(form.weight),
        height: parseFloat(form.height),
        gender: form.gender
      });
      setGrowthResult(result);
    } catch (e) {
      console.error('Failed to assess growth:', e);
      alert('Request failed');
    }
  }

  function editChild(child: Child) {
    setForm({
      name: child.name,
      age_months: String(child.age_months),
      weight: String(child.weight),
      height: String(child.height),
      gender: child.gender,
      guardian_name: child.guardian_name || '',
      guardian_phone: child.guardian_phone || '',
      notes: child.notes || ''
    });
    setEditId(child.id);
    setShowForm(true);
  }

  async function deleteChild(id: number) {
    if (!confirm(t('children.delete_confirm'))) return;
    try {
      await childrenAPI.delete(id);
      loadChildren();
    } catch (e) { console.error('Failed to delete child:', e); }
  }

  function resetForm() {
    setForm({ name: '', age_months: '', weight: '', height: '', gender: 'unknown', guardian_name: '', guardian_phone: '', notes: '' });
    setEditId(null);
    setShowForm(false);
    setGrowthResult(null);
  }

  async function handleScheduleVisit(childId: number) {
    if (!scheduleDate) return;
    setScheduling(true);
    try {
      await reportsAPI.scheduleVisit({
        visit_type: scheduleType,
        child_id: childId,
        visit_date: scheduleDate,
        notes: scheduleNotes || undefined,
      });
      setScheduleChildId(null);
      setScheduleDate('');
      setScheduleNotes('');
      alert(t('schedule.success'));
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : t('schedule.failed'));
    }
    setScheduling(false);
  }

  async function handleVisualScreening(child: Child, selectedFile?: File) {
    if (!selectedFile) return;
    try {
      setScreeningLoadingId(child.id);
      const imageFile = await mediaToScreeningImage(selectedFile);
      const response = await childrenAPI.visualScreening(child.id, imageFile, child.notes || '', locale);
      setScreeningByChildId(prev => ({ ...prev, [child.id]: response.result || {} }));
      loadChildren();
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : t('common.visual_screening_failed'));
    } finally {
      setScreeningLoadingId(null);
    }
  }

  function riskStyle(level?: string) {
    if (level === 'high') return 'bg-red-100 text-red-700';
    if (level === 'moderate') return 'bg-yellow-100 text-yellow-700';
    return 'bg-green-100 text-green-700';
  }

  function classificationBadge(c: string | null) {
    if (!c) return null;
    const styles: Record<string, string> = {
      normal: 'bg-green-100 text-green-700',
      moderate_underweight: 'bg-yellow-100 text-yellow-700',
      severe_underweight: 'bg-red-100 text-red-700'
    };
    const labels: Record<string, string> = {
      normal: t('children.normal'),
      moderate_underweight: t('children.moderate_underweight'),
      severe_underweight: t('children.severe_underweight')
    };
    return <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${styles[c] || 'bg-gray-100 text-gray-600'}`}>{labels[c] || c}</span>;
  }

  if (loading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full" /></div>;
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <MedicalDisclaimer />

      {/* AI Health Screening Banner */}
      <div className="bg-gradient-to-r from-seva-500 to-seva-600 rounded-xl p-5 text-white shadow-lg">
        <div className="flex items-center gap-4">
          <div className="text-5xl">📷</div>
          <div className="flex-1">
            <h2 className="text-lg font-bold">{t('children.ai_screening_title')}</h2>
            <p className="text-sm text-white/90 mt-1">{t('children.ai_screening_desc')}</p>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">👶 {t('children.title')}</h1>
          <p className="text-gray-500 text-sm">{children.length} {t('children.registered')}</p>
        </div>
        <button
          onClick={() => { resetForm(); setShowForm(!showForm); }}
          className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600"
        >
          {showForm ? t('common.cancel') : `+ ${t('children.add_child')}`}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border p-4 space-y-4">
          <h2 className="font-semibold text-gray-800">{editId ? t('children.edit_child') : t('children.register_new')}</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="child-name" className="block text-sm font-medium text-gray-700 mb-1">{t('common.name')} *</label>
              <input id="child-name" type="text" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-age" className="block text-sm font-medium text-gray-700 mb-1">{t('children.age_months')} *</label>
              <input id="child-age" type="number" required min="0" max="72" value={form.age_months} onChange={e => setForm({ ...form, age_months: e.target.value })}
                inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-weight" className="block text-sm font-medium text-gray-700 mb-1">{t('children.weight_kg')} *</label>
              <input id="child-weight" type="number" required step="0.1" min="0.1" max="50" value={form.weight} onChange={e => setForm({ ...form, weight: e.target.value })}
                inputMode="decimal" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-height" className="block text-sm font-medium text-gray-700 mb-1">{t('children.height_cm')} *</label>
              <input id="child-height" type="number" required step="0.1" min="1" max="200" value={form.height} onChange={e => setForm({ ...form, height: e.target.value })}
                inputMode="decimal" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-gender" className="block text-sm font-medium text-gray-700 mb-1">{t('children.gender')}</label>
              <select id="child-gender" value={form.gender} onChange={e => setForm({ ...form, gender: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm">
                <option value="unknown">{t('children.unknown')}</option>
                <option value="male">{t('children.male')}</option>
                <option value="female">{t('children.female')}</option>
              </select>
            </div>
            <div>
              <label htmlFor="child-guardian" className="block text-sm font-medium text-gray-700 mb-1">{t('children.guardian_name')}</label>
              <input id="child-guardian" type="text" value={form.guardian_name} onChange={e => setForm({ ...form, guardian_name: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-phone" className="block text-sm font-medium text-gray-700 mb-1">{t('children.guardian_phone')}</label>
              <input id="child-phone" type="tel" value={form.guardian_phone} onChange={e => setForm({ ...form, guardian_phone: e.target.value })}
                inputMode="tel" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label htmlFor="child-notes" className="block text-sm font-medium text-gray-700 mb-1">{t('common.notes')}</label>
              <input id="child-notes" type="text" value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
          </div>

          <div className="flex gap-2">
            <button type="submit" className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600">
              {editId ? t('common.update') : t('children.register_btn')}
            </button>
            <button type="button" onClick={assessGrowth}
              className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600">
              📊 {t('children.assess_growth')}
            </button>
          </div>

          {growthResult && (
            <div className={`p-4 rounded-lg ${
              growthResult.classification === 'normal' ? 'bg-green-50 border border-green-200' :
              growthResult.classification === 'moderate_underweight' ? 'bg-yellow-50 border border-yellow-200' :
              'bg-red-50 border border-red-200'
            }`}>
              <h3 className="font-medium mb-2">{t('children.growth_result')}</h3>
              <p className="text-sm"><strong>{t('children.classification')}:</strong> {classificationBadge(growthResult.classification)}</p>
              <p className="text-sm mt-1"><strong>{t('children.weight_label')}:</strong> {growthResult.weight} kg ({t('children.median_weight')}: {growthResult.median_weight} kg, {t('children.ratio')}: {growthResult.weight_ratio})</p>
              <p className="text-sm mt-2">{growthResult.advice}</p>
            </div>
          )}
        </form>
      )}

      {/* Children List */}
      <div className="space-y-3">
        {children.map(child => (
          <div key={child.id} className="bg-white rounded-xl border p-4 card-hover">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-semibold text-gray-900">{child.name}</span>
                  {classificationBadge(child.classification)}
                </div>
                <div className="text-sm text-gray-500 space-x-3">
                  <span>{t('children.age_label')}: {child.age_months} {t('common.months_unit')}</span>
                  <span>{t('children.weight_label_short')}: {child.weight} {t('common.kg_unit')}</span>
                  <span>{t('children.height_label')}: {child.height} {t('common.cm_unit')}</span>
                  {child.gender !== 'unknown' && <span>{t('children.gender_label')}: {child.gender}</span>}
                </div>
                {child.guardian_name && <p className="text-xs text-gray-400 mt-1">{t('children.guardian')}: {child.guardian_name} {child.guardian_phone && `(${child.guardian_phone})`}</p>}
                {child.notes && <p className="text-xs text-gray-400 mt-1">{t('common.notes')}: {child.notes}</p>}

                {/* Schedule Visit */}
                {scheduleChildId === child.id ? (
                  <div className="mt-3 bg-blue-50 border border-blue-200 rounded-xl p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-semibold text-blue-900">{t('schedule.title')}</h4>
                      <button onClick={() => setScheduleChildId(null)} className="text-xs text-blue-500">✕</button>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <select value={scheduleType} onChange={e => setScheduleType(e.target.value)} className="border rounded-lg px-2 py-1.5 text-sm">
                        <option value="health_checkup">{t('schedule.checkup')}</option>
                        <option value="vaccination">{t('schedule.vaccination')}</option>
                        <option value="home_visit">{t('schedule.home_visit')}</option>
                        <option value="counseling">{t('schedule.counseling')}</option>
                        <option value="nutrition_check">{t('schedule.nutrition')}</option>
                      </select>
                      <input type="date" value={scheduleDate} onChange={e => setScheduleDate(e.target.value)}
                        className="border rounded-lg px-2 py-1.5 text-sm" />
                    </div>
                    <input type="text" placeholder={t('schedule.notes_placeholder')} value={scheduleNotes}
                      onChange={e => setScheduleNotes(e.target.value)} className="w-full border rounded-lg px-2 py-1.5 text-sm" />
                    <button onClick={() => handleScheduleVisit(child.id)} disabled={scheduling || !scheduleDate}
                      className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 w-full">
                      {scheduling ? t('common.loading') : t('schedule.confirm')}
                    </button>
                  </div>
                ) : (
                  <button onClick={() => setScheduleChildId(child.id)}
                    className="mt-2 px-3 py-1.5 bg-blue-50 text-blue-700 rounded-lg text-xs font-medium hover:bg-blue-100 border border-blue-200">
                    📅 {t('schedule.schedule_visit')}
                  </button>
                )}

                <ConversationRecorder childId={child.id} subjectName={child.name} />

                {screeningByChildId[child.id] && (() => {
                  const sr = screeningByChildId[child.id];
                  const riskLevel = sr.risk_level || 'low';
                  const riskBorder = riskLevel === 'high' ? 'border-red-400' : riskLevel === 'moderate' ? 'border-yellow-400' : 'border-green-400';
                  const riskBg = riskLevel === 'high' ? 'bg-red-50' : riskLevel === 'moderate' ? 'bg-yellow-50' : 'bg-green-50';
                  return (
                    <div className={`mt-4 rounded-xl border-2 ${riskBorder} ${riskBg} overflow-hidden`}>
                      <div className={`px-4 py-3 flex items-center justify-between ${riskLevel === 'high' ? 'bg-red-100' : riskLevel === 'moderate' ? 'bg-yellow-100' : 'bg-green-100'}`}>
                        <span className="font-bold text-sm">{t('children.screening_result')}</span>
                        <span className={`px-3 py-1 rounded-full text-xs font-bold ${riskStyle(riskLevel)}`}>
                          {t('children.risk_level')}: {riskLevel.toUpperCase()}
                        </span>
                      </div>
                      <div className="p-4 space-y-3">
                        {sr.summary && (
                          <div>
                            <p className="text-sm font-medium text-gray-800">{t('children.ai_advice')}</p>
                            <p className="text-sm text-gray-700 mt-1">{sr.summary}</p>
                          </div>
                        )}
                        {sr.possible_observations && sr.possible_observations.length > 0 && (
                          <div>
                            <p className="text-sm font-medium text-gray-800">{t('children.observations')}</p>
                            <ul className="list-disc list-inside text-sm text-gray-700 mt-1 space-y-0.5">
                              {sr.possible_observations.map((obs, i) => <li key={i}>{obs}</li>)}
                            </ul>
                          </div>
                        )}
                        {sr.immediate_actions && sr.immediate_actions.length > 0 && (
                          <div>
                            <p className="text-sm font-medium text-gray-800">{t('children.immediate_actions')}</p>
                            <ul className="list-disc list-inside text-sm text-gray-700 mt-1 space-y-0.5">
                              {sr.immediate_actions.map((act, i) => <li key={i}>{act}</li>)}
                            </ul>
                          </div>
                        )}
                        {sr.doctor_referral_recommended && (
                          <div className="bg-red-100 border border-red-300 rounded-lg px-3 py-2 flex items-center gap-2">
                            <span className="text-lg">🏥</span>
                            <span className="text-sm font-bold text-red-800">{t('children.doctor_referral')}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })()}
              </div>
              <div className="flex gap-1 items-start">
                <label
                  className={`cursor-pointer transition-all rounded-lg px-3 py-2 text-sm font-medium flex items-center gap-1.5 min-h-[44px] ${screeningLoadingId === child.id ? 'opacity-40 pointer-events-none bg-gray-100 text-gray-400' : 'bg-seva-500 text-white hover:bg-seva-600 shadow-sm'}`}
                  title={t('children.screen_health')}
                >
                  {screeningLoadingId === child.id ? '⏳' : '📷'} {t('children.screen_health')}
                  <input
                    type="file"
                    accept="image/*,video/*"
                    capture="environment"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      handleVisualScreening(child, file);
                      e.currentTarget.value = '';
                    }}
                    disabled={screeningLoadingId === child.id}
                  />
                </label>
                <button onClick={() => editChild(child)} className="p-2.5 text-gray-400 hover:text-blue-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center" aria-label={`Edit ${child.name}`}>✏️</button>
                <button onClick={() => deleteChild(child.id)} className="p-2.5 text-gray-400 hover:text-red-500 text-sm min-w-[44px] min-h-[44px] flex items-center justify-center" aria-label={`Delete ${child.name}`}>🗑️</button>
              </div>
            </div>
            {screeningLoadingId === child.id && <p className="text-xs text-blue-700 mt-2">{t('common.analyzing_media')}</p>}
          </div>
        ))}
        {children.length === 0 && (
          <div className="text-center py-12 text-gray-400">
            <div className="text-4xl mb-2">👶</div>
            <p>{t('children.no_children')}</p>
          </div>
        )}
      </div>
    </div>
  );
}
