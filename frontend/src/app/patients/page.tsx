'use client';

import { useState, useEffect, useCallback } from 'react';
import { patientsAPI, encountersAPI, reportsAPI } from '@/lib/api';
import { addToOfflineQueue, isOnline } from '@/lib/offline';
import { useTranslation } from '@/lib/i18n';
import { mediaToScreeningImage } from '@/lib/media';
import { getWorkerProfile } from '@/lib/settings';
import { useGeoLocation } from '@/hooks/useGeoLocation';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import MedicalDisclaimer from '@/components/MedicalDisclaimer';
import ConversationRecorder from '@/components/ConversationRecorder';
import PatientMediaVault from '@/components/PatientMediaVault';
import VoiceFillButton, { type VoiceFieldMap } from '@/components/VoiceFillButton';
import NewVisitForm from '@/components/NewVisitForm';
import type { Patient, PatientType, GrowthResult, ScreeningResult, PatientStats, PatientAlert, Prescription, PrescriptionDraft, PatientEncounter } from '@/lib/types';

const PATIENT_TYPES: PatientType[] = ['child', 'mother', 'adult', 'elderly'];

const TYPE_ICONS: Record<PatientType, string> = {
  child: '👶', mother: '🤰', adult: '🧑', elderly: '👴',
};

const EMPTY_FORM = {
  type: 'child' as PatientType,
  name: '', age: '', age_months: '', weight: '', height: '',
  gender: 'unknown', phone: '', address: '',
  guardian_name: '', guardian_phone: '',
  due_date: '', risk_level: 'normal', num_children: '',
  health_notes: '', notes: '',
};

export default function PatientsPage() {
  const { t, locale } = useTranslation();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [growthResult, setGrowthResult] = useState<GrowthResult | null>(null);
  const [screeningById, setScreeningById] = useState<Record<number, ScreeningResult>>({});
  const [screeningLoadingId, setScreeningLoadingId] = useState<number | null>(null);
  const [stats, setStats] = useState<PatientStats | null>(null);
  const [alerts, setAlerts] = useState<PatientAlert[]>([]);
  const [schedulePatientId, setSchedulePatientId] = useState<number | null>(null);
  const [scheduleDate, setScheduleDate] = useState('');
  const [scheduleType, setScheduleType] = useState('health_checkup');
  const [scheduleNotes, setScheduleNotes] = useState('');
  const [scheduling, setScheduling] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState<{ type: 'error' | 'success'; message: string } | null>(null);

  // Patient detail expansion
  const [expandedPatientId, setExpandedPatientId] = useState<number | null>(null);
  const [detailTab, setDetailTab] = useState<'overview' | 'visits' | 'prescriptions'>('overview');
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [rxLoading, setRxLoading] = useState(false);
  const [encounters, setEncounters] = useState<PatientEncounter[]>([]);
  const [encountersLoading, setEncountersLoading] = useState(false);
  const [showNewVisit, setShowNewVisit] = useState(false);

  // Voice-fill for Add Patient form
  const geo = useGeoLocation(true);
  const PATIENT_VOICE_MAP: VoiceFieldMap = {
    patient_name: 'name',
    patient_gender: 'gender',
    patient_age: 'age',
    patient_mobile_number: 'phone',
    village_name: 'address',
    rha_name: 'guardian_name',
    rha_email: 'guardian_phone',
  };
  const handlePatientVoiceExtracted = useCallback((fields: Record<string, string>) => {
    setForm((f) => {
      const updated = { ...f };
      for (const [formKey, value] of Object.entries(fields)) {
        if (formKey in updated) {
          (updated as Record<string, string>)[formKey] = value;
        }
      }
      return updated;
    });
  }, []);

  const loadPatients = useCallback(async () => {
    try {
      const data = await patientsAPI.list(typeFilter === 'all' ? undefined : typeFilter);
      setPatients(data);
    } catch (e) { console.error('Failed to load patients:', e); }
    finally { setLoading(false); }
  }, [typeFilter]);

  const loadStats = useCallback(async () => {
    try { setStats(await patientsAPI.stats()); } catch { /* optional */ }
  }, []);

  const loadAlerts = useCallback(async () => {
    try {
      const res = await patientsAPI.alerts();
      setAlerts(res.alerts || []);
    } catch { /* optional */ }
  }, []);

  useEffect(() => {
    void loadStats();
    void loadAlerts();
  }, [loadAlerts, loadStats]);

  async function togglePatientDetail(patientId: number) {
    if (expandedPatientId === patientId) {
      setExpandedPatientId(null);
      return;
    }
    setExpandedPatientId(patientId);
    setDetailTab('overview');
    setPrescriptions([]);
    setEncounters([]);
    setShowNewVisit(false);
    loadPrescriptions(patientId);
    loadEncounters(patientId);
  }

  async function loadPrescriptions(patientId: number) {
    setRxLoading(true);
    try {
      const data = await patientsAPI.listPrescriptions(patientId);
      setPrescriptions(data);
    } catch { /* optional */ }
    finally { setRxLoading(false); }
  }

  async function loadEncounters(patientId: number) {
    setEncountersLoading(true);
    try {
      const data = await encountersAPI.list(patientId);
      setEncounters(data);
    } catch { /* optional */ }
    finally { setEncountersLoading(false); }
  }

  function parseDraft(rx: Prescription): PrescriptionDraft | null {
    try { return JSON.parse(rx.draft_json); } catch { return null; }
  }

  useEffect(() => {
    setLoading(true);
    void loadPatients();
  }, [loadPatients]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    const payload = {
      type: form.type,
      name: form.name,
      age: form.age ? parseInt(form.age) : null,
      age_months: form.age_months ? parseInt(form.age_months) : null,
      gender: form.gender || null,
      phone: form.phone || null,
      address: form.address || null,
      guardian_name: form.guardian_name || null,
      guardian_phone: form.guardian_phone || null,
      weight: form.weight ? parseFloat(form.weight) : null,
      height: form.height ? parseFloat(form.height) : null,
      due_date: form.due_date || null,
      last_visit: null,
      risk_level: form.risk_level || null,
      num_children: form.num_children ? parseInt(form.num_children) : null,
      health_notes: form.health_notes || null,
      notes: form.notes || null,
    };

    if (!isOnline()) {
      addToOfflineQueue('/api/patients/', 'POST', payload);
      setToast({ type: 'success', message: t('common.offline_saved') });
      resetForm();
      setSubmitting(false);
      return;
    }

    try {
      if (editId) {
        await patientsAPI.update(editId, payload);
      } else {
        await patientsAPI.create(payload);
      }
      resetForm();
      loadPatients();
      loadStats();
    } catch (e: unknown) {
      setToast({ type: 'error', message: e instanceof Error ? e.message : t('errors.failed_to_save') });
    } finally {
      setSubmitting(false);
    }
  }

  async function assessGrowth() {
    if (!form.age_months || !form.weight || !form.height) return;
    try {
      const result = await patientsAPI.assessGrowth({
        age_months: parseInt(form.age_months),
        weight: parseFloat(form.weight),
        height: parseFloat(form.height),
        gender: form.gender,
      });
      setGrowthResult(result);
    } catch { setToast({ type: 'error', message: t('errors.growth_assessment_failed') }); }
  }

  function editPatient(p: Patient) {
    setForm({
      type: p.type,
      name: p.name,
      age: p.age ? String(p.age) : '',
      age_months: p.age_months ? String(p.age_months) : '',
      weight: p.weight ? String(p.weight) : '',
      height: p.height ? String(p.height) : '',
      gender: p.gender || 'unknown',
      phone: p.phone || '',
      address: p.address || '',
      guardian_name: p.guardian_name || '',
      guardian_phone: p.guardian_phone || '',
      due_date: p.due_date || '',
      risk_level: p.risk_level || 'normal',
      num_children: p.num_children ? String(p.num_children) : '',
      health_notes: p.health_notes || '',
      notes: p.notes || '',
    });
    setEditId(p.id);
    setShowForm(true);
  }

  async function deletePatient(id: number) {
    if (!confirm(t('patients.delete_confirm') || 'Delete this patient?')) return;
    try {
      await patientsAPI.delete(id);
      loadPatients();
      loadStats();
    } catch (e) { console.error('Delete failed:', e); }
  }

  function resetForm() {
    setForm({ ...EMPTY_FORM });
    setEditId(null);
    setShowForm(false);
    setGrowthResult(null);
  }

  async function handleVisualScreening(patient: Patient, selectedFile?: File) {
    if (!selectedFile) return;
    try {
      setScreeningLoadingId(patient.id);
      const imageFile = await mediaToScreeningImage(selectedFile);
      const response = await patientsAPI.visualScreening(patient.id, imageFile, patient.notes || patient.health_notes || '', locale);
      setScreeningById(prev => ({ ...prev, [patient.id]: response.result || {} }));
      loadPatients();
    } catch (e: unknown) {
      setToast({ type: 'error', message: e instanceof Error ? e.message : t('common.visual_screening_failed') });
    } finally {
      setScreeningLoadingId(null);
    }
  }

  async function handleScheduleVisit(patientId: number) {
    if (!scheduleDate) return;
    setScheduling(true);
    try {
      await reportsAPI.scheduleVisit({
        visit_type: scheduleType,
        visit_date: scheduleDate,
        notes: scheduleNotes || undefined,
      });
      setSchedulePatientId(null);
      setScheduleDate('');
      setScheduleNotes('');
    } catch (err: unknown) {
      setToast({ type: 'error', message: err instanceof Error ? err.message : 'Failed to schedule' });
    }
    setScheduling(false);
  }

  function classificationBadge(c: string | null) {
    if (!c) return null;
    const styles: Record<string, string> = {
      normal: 'bg-green-100 text-green-700',
      moderate_underweight: 'bg-yellow-100 text-yellow-700',
      severe_underweight: 'bg-red-100 text-red-700',
    };
    return <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${styles[c] || 'bg-gray-100 text-gray-600'}`}>{c.replace(/_/g, ' ')}</span>;
  }

  function riskBadge(level: string | null) {
    if (!level || level === 'normal') return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">{t('patients.risk_normal')}</span>;
    if (level === 'high') return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-700">{t('patients.risk_high')}</span>;
    return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-700">{level}</span>;
  }

  if (loading && patients.length === 0) {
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
      <MedicalDisclaimer />

      {/* AI Screening Banner */}
      <div className="bg-gradient-to-r from-seva-500 to-seva-600 rounded-xl p-5 text-white shadow-lg">
        <div className="flex items-center gap-4">
          <div className="text-5xl">📷</div>
          <div className="flex-1">
            <h2 className="text-lg font-bold">{t('patients.ai_screening_title') || 'AI Visual Health Screening'}</h2>
            <p className="text-sm text-white/90 mt-1">{t('patients.ai_screening_desc') || 'Upload a photo of any patient for non-diagnostic AI health screening. Available for all patient types.'}</p>
          </div>
        </div>
      </div>

      {/* Stats Bar */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          <div className="bg-white rounded-lg border p-3 text-center">
            <div className="text-2xl font-bold text-seva-600">{stats.total}</div>
            <div className="text-xs text-gray-500">{t('patients.total') || 'Total'}</div>
          </div>
          {PATIENT_TYPES.map(pt => (
            <div key={pt} className="bg-white rounded-lg border p-3 text-center">
              <div className="text-2xl font-bold">{stats.by_type[pt] || 0}</div>
              <div className="text-xs text-gray-500">{TYPE_ICONS[pt]} {t(`patients.type_${pt}`) || pt}</div>
            </div>
          ))}
        </div>
      )}

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 space-y-2">
          <h3 className="text-sm font-bold text-red-700">⚠ {t('patients.alerts') || 'Alerts'} ({alerts.length})</h3>
          {alerts.slice(0, 5).map((a, i) => (
            <div key={i} className="text-sm text-red-600 flex items-start gap-2">
              <span className={a.severity === 'critical' ? 'text-red-600' : 'text-amber-600'}>•</span>
              <span>{a.message}</span>
            </div>
          ))}
        </div>
      )}

      {/* Header + Filter Tabs */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">🏥 {t('patients.title') || 'Patients'}</h1>
          <p className="text-gray-500 text-sm">{patients.length} {t('patients.registered') || 'patients registered'}</p>
        </div>
        <button
          onClick={() => { resetForm(); setShowForm(!showForm); }}
          className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600"
        >
          {showForm ? t('common.cancel') : `+ ${t('patients.add_patient') || 'Add Patient'}`}
        </button>
      </div>

      {/* Type filter tabs */}
      <div className="flex gap-2 flex-wrap">
        <button onClick={() => setTypeFilter('all')}
          className={`px-3 py-1.5 rounded-full text-xs font-medium transition ${typeFilter === 'all' ? 'bg-seva-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
          {t('patients.all') || 'All'}
        </button>
        {PATIENT_TYPES.map(pt => (
          <button key={pt} onClick={() => setTypeFilter(pt)}
            className={`px-3 py-1.5 rounded-full text-xs font-medium transition ${typeFilter === pt ? 'bg-seva-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
            {TYPE_ICONS[pt]} {t(`patients.type_${pt}`) || pt}
          </button>
        ))}
      </div>

      {/* Add/Edit Form */}
      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white rounded-xl border p-4 space-y-4">
          <h2 className="font-semibold text-gray-800">{editId ? (t('patients.edit_patient') || 'Edit Patient') : (t('patients.register_new') || 'Register New Patient')}</h2>

          {/* Voice Fill (only for new patient, not edit) */}
          {!editId && (
            <VoiceFillButton
              fieldMap={PATIENT_VOICE_MAP}
              onExtracted={handlePatientVoiceExtracted}
              locale={locale}
              className="bg-blue-50 rounded-xl border border-blue-200 p-4"
            />
          )}

          {/* Patient type selector */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('patients.patient_type') || 'Patient Type'} *</label>
            <div className="flex gap-2 flex-wrap">
              {PATIENT_TYPES.map(pt => (
                <button key={pt} type="button"
                  onClick={() => setForm({ ...form, type: pt })}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition ${form.type === pt ? 'bg-seva-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
                  {TYPE_ICONS[pt]} {t(`patients.type_${pt}`) || pt}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.name')} *</label>
              <input type="text" required value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>

            {form.type === 'child' ? (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.age_months') || 'Age (months)'} *</label>
                <input type="number" required min="0" max="72" value={form.age_months}
                  onChange={e => setForm({ ...form, age_months: e.target.value })}
                  inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
              </div>
            ) : (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.age') || 'Age'}</label>
                <input type="number" min="0" max="120" value={form.age}
                  onChange={e => setForm({ ...form, age: e.target.value })}
                  inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
              </div>
            )}

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.weight_kg') || 'Weight (kg)'}{form.type === 'child' ? ' *' : ''}</label>
              <input type="number" step="0.1" min="0.1" max="200" value={form.weight}
                required={form.type === 'child'}
                onChange={e => setForm({ ...form, weight: e.target.value })}
                inputMode="decimal" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.height_cm') || 'Height (cm)'}{form.type === 'child' ? ' *' : ''}</label>
              <input type="number" step="0.1" min="1" max="250" value={form.height}
                required={form.type === 'child'}
                onChange={e => setForm({ ...form, height: e.target.value })}
                inputMode="decimal" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.gender') || 'Gender'}</label>
              <select value={form.gender} onChange={e => setForm({ ...form, gender: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm">
                <option value="unknown">—</option>
                <option value="male">{t('children.male') || 'Male'}</option>
                <option value="female">{t('children.female') || 'Female'}</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.phone') || 'Phone'}</label>
              <input type="tel" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })}
                inputMode="tel" className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.address') || 'Address'}</label>
              <input type="text" value={form.address} onChange={e => setForm({ ...form, address: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>

            {/* Guardian fields for child/elderly */}
            {(form.type === 'child' || form.type === 'elderly') && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.guardian_name') || 'Guardian Name'}</label>
                  <input type="text" value={form.guardian_name} onChange={e => setForm({ ...form, guardian_name: e.target.value })}
                    className="w-full border rounded-lg px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('children.guardian_phone') || 'Guardian Phone'}</label>
                  <input type="tel" value={form.guardian_phone} onChange={e => setForm({ ...form, guardian_phone: e.target.value })}
                    inputMode="tel" className="w-full border rounded-lg px-3 py-2 text-sm" />
                </div>
              </>
            )}

            {/* Mother-specific fields */}
            {form.type === 'mother' && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.due_date') || 'Due Date'}</label>
                  <input type="date" value={form.due_date} onChange={e => setForm({ ...form, due_date: e.target.value })}
                    className="w-full border rounded-lg px-3 py-2 text-sm" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{t('mothers.num_children') || '# Children'}</label>
                  <input type="number" min="0" value={form.num_children}
                    onChange={e => setForm({ ...form, num_children: e.target.value })}
                    inputMode="numeric" className="w-full border rounded-lg px-3 py-2 text-sm" />
                </div>
              </>
            )}

            {/* Health notes for mother/adult/elderly */}
            {form.type !== 'child' && (
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">{t('patients.health_notes') || 'Health Notes'}</label>
                <textarea value={form.health_notes} onChange={e => setForm({ ...form, health_notes: e.target.value })}
                  rows={2} className="w-full border rounded-lg px-3 py-2 text-sm" />
              </div>
            )}

            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">{t('common.notes') || 'Notes'}</label>
              <input type="text" value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
            </div>
          </div>

          <div className="flex gap-2 flex-wrap">
            <button type="submit" disabled={submitting} className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600 disabled:opacity-60 disabled:cursor-not-allowed">
              {submitting ? '…' : (editId ? t('common.update') : (t('patients.register_btn') || 'Register'))}
            </button>
            {form.type === 'child' && (
              <button type="button" onClick={assessGrowth}
                className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600">
                📊 {t('children.assess_growth') || 'Assess Growth'}
              </button>
            )}
          </div>

          {/* Growth result (child) */}
          {growthResult && form.type === 'child' && (
            <div className={`p-4 rounded-lg ${growthResult.classification === 'normal' ? 'bg-green-50 border border-green-200' : growthResult.classification === 'moderate_underweight' ? 'bg-yellow-50 border border-yellow-200' : 'bg-red-50 border border-red-200'}`}>
              <h3 className="font-medium mb-2">{t('children.growth_result') || 'Growth Assessment Result'}</h3>
              <p className="text-sm"><strong>{t('patients.classification_label')}</strong> {classificationBadge(growthResult.classification)}</p>
              <p className="text-sm mt-1"><strong>{t('patients.weight_label')}</strong> {growthResult.weight} kg (median: {growthResult.median_weight} kg, ratio: {growthResult.weight_ratio})</p>
              <p className="text-sm mt-2">{growthResult.advice}</p>
            </div>
          )}
        </form>
      )}

      {/* Patient List */}
      <div className="space-y-3">
        {patients.length === 0 && !loading && (
          <div className="text-center py-12 text-gray-400">
            <p className="text-4xl mb-3">🏥</p>
            <p>{t('patients.no_patients') || 'No patients found. Register one above.'}</p>
          </div>
        )}
        {patients.map(patient => (
          <div key={patient.id} className="bg-white rounded-xl border p-4 card-hover">
            <div className="flex items-start justify-between cursor-pointer" onClick={() => togglePatientDetail(patient.id)}>
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1 flex-wrap">
                  <span className="text-lg">{TYPE_ICONS[patient.type]}</span>
                  <span className="font-semibold text-gray-900">{patient.name}</span>
                  <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-600">{patient.type}</span>
                  {patient.type === 'child' && classificationBadge(patient.classification)}
                  {patient.type === 'mother' && riskBadge(patient.risk_level)}
                  <span className={`ml-auto text-gray-400 transition-transform ${expandedPatientId === patient.id ? 'rotate-180' : ''}`}>▼</span>
                </div>
                <div className="text-sm text-gray-500 space-x-3 flex flex-wrap gap-y-1">
                  {patient.type === 'child' && patient.age_months != null && (
                    <span>{patient.age_months} {t('common.months_unit') || 'months'}</span>
                  )}
                  {patient.type !== 'child' && patient.age != null && (
                    <span>{patient.age} {t('common.years_unit') || 'yrs'}</span>
                  )}
                  {patient.weight && <span>{patient.weight} {t('common.kg_unit') || 'kg'}</span>}
                  {patient.height && <span>{patient.height} {t('common.cm_unit') || 'cm'}</span>}
                  {patient.phone && <span>📞 {patient.phone}</span>}
                  {patient.type === 'mother' && patient.due_date && <span>📅 Due: {patient.due_date}</span>}
                  {patient.guardian_name && <span>👤 {patient.guardian_name}</span>}
                </div>
                {(patient.health_notes || patient.notes) && (
                  <p className="text-xs text-gray-400 mt-1 line-clamp-2">{patient.health_notes || patient.notes}</p>
                )}
              </div>

              <div className="flex gap-1 ml-3" onClick={e => e.stopPropagation()}>
                <button onClick={() => editPatient(patient)} className="p-1.5 text-gray-400 hover:text-seva-600" title={t('common.edit')}>✏️</button>
                <button onClick={() => deletePatient(patient.id)} className="p-1.5 text-gray-400 hover:text-red-500" title={t('common.delete')}>🗑️</button>
              </div>
            </div>

            {/* Expanded Detail Panel */}
            {expandedPatientId === patient.id && (
              <div className="mt-4 pt-4 border-t space-y-4">
                {/* Tabs */}
                <div className="flex gap-2 border-b">
                  <button onClick={() => setDetailTab('overview')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition ${detailTab === 'overview' ? 'border-seva-500 text-seva-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
                    {t('patients.tab_overview')}
                  </button>
                  <button onClick={() => setDetailTab('visits')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition ${detailTab === 'visits' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
                    🏥 Visits
                  </button>
                  <button onClick={() => { setDetailTab('prescriptions'); if (prescriptions.length === 0 && !rxLoading) loadPrescriptions(patient.id); }}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition ${detailTab === 'prescriptions' ? 'border-teal-500 text-teal-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
                    💊 {t('patients.tab_prescriptions')}
                  </button>
                </div>

                {/* Overview Tab */}
                {detailTab === 'overview' && (
                  <div className="space-y-3">
                    {/* Features row: Visual Screening, Recording, Schedule Visit */}
                    <div className="flex items-center gap-2 flex-wrap">
                      <label className="flex items-center gap-2 cursor-pointer px-3 py-1.5 bg-purple-50 text-purple-700 rounded-lg text-xs font-medium hover:bg-purple-100 transition">
                        {screeningLoadingId === patient.id
                          ? <span className="animate-pulse">{t('common.analyzing_media') || 'Analysing...'}</span>
                          : <><span>📷</span> {t('common.ai_visual_screening') || 'AI Visual Screening'}</>
                        }
                        <input type="file" accept="image/*,video/*" className="hidden"
                          onChange={e => { const f = e.target.files?.[0]; if (f) handleVisualScreening(patient, f); e.target.value = ''; }} />
                      </label>
                      <button
                        onClick={() => setSchedulePatientId(schedulePatientId === patient.id ? null : patient.id)}
                        className="px-3 py-1.5 bg-green-50 text-green-700 rounded-lg text-xs font-medium hover:bg-green-100 transition"
                      >
                        📅 {t('patients.schedule_visit') || 'Schedule Visit'}
                      </button>
                      <a href={`/prescription?patient_id=${patient.id}`}
                        className="px-3 py-1.5 bg-teal-50 text-teal-700 rounded-lg text-xs font-medium hover:bg-teal-100 transition">
                        💊 {t('patients.create_prescription') || 'New Prescription'}
                      </a>
                    </div>

                    {/* Conversation Recorder */}
                    <ConversationRecorder subjectName={patient.name} />

                    {/* Schedule visit inline form */}
                    {schedulePatientId === patient.id && (
                      <div className="bg-green-50 rounded-lg p-3 space-y-2">
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                          <select value={scheduleType} onChange={e => setScheduleType(e.target.value)}
                            className="border rounded px-2 py-1 text-xs">
                            <option value="health_checkup">{t('patients.schedule_type_health_checkup')}</option>
                            <option value="follow_up">{t('patients.schedule_type_follow_up')}</option>
                            <option value="vaccination">{t('patients.schedule_type_vaccination')}</option>
                            <option value="home_visit">{t('patients.schedule_type_home_visit')}</option>
                          </select>
                          <input type="date" value={scheduleDate} onChange={e => setScheduleDate(e.target.value)}
                            className="border rounded px-2 py-1 text-xs" />
                          <input type="text" placeholder="Notes..." value={scheduleNotes}
                            onChange={e => setScheduleNotes(e.target.value)}
                            className="border rounded px-2 py-1 text-xs" />
                        </div>
                        <button onClick={() => handleScheduleVisit(patient.id)} disabled={!scheduleDate || scheduling}
                          className="px-3 py-1 bg-green-600 text-white rounded text-xs font-medium hover:bg-green-700 disabled:opacity-50">
                          {scheduling ? 'Scheduling...' : 'Confirm'}
                        </button>
                      </div>
                    )}

                    {/* AI Screening Result */}
                    {screeningById[patient.id] && (
                      <div className="bg-purple-50 rounded-lg p-3 space-y-2">
                        <h4 className="text-xs font-bold text-purple-700">{t('patients.ai_screening_result')}</h4>
                        {screeningById[patient.id].risk_level && (
                          <p className="text-xs"><strong>{t('patients.risk_label')}</strong> <span className={screeningById[patient.id].risk_level === 'high' ? 'text-red-600 font-bold' : 'text-gray-700'}>{screeningById[patient.id].risk_level}</span></p>
                        )}
                        {screeningById[patient.id].summary && (
                          <p className="text-xs text-gray-600">{screeningById[patient.id].summary}</p>
                        )}
                        {screeningById[patient.id].possible_observations?.length ? (
                          <ul className="text-xs text-gray-600 list-disc list-inside">{screeningById[patient.id].possible_observations!.map((o, i) => <li key={i}>{o}</li>)}</ul>
                        ) : null}
                        {screeningById[patient.id].immediate_actions?.length ? (
                          <div>
                            <span className="text-xs font-semibold text-amber-600">{t('patients.screening_actions')}</span>
                            <ul className="text-xs text-amber-700 list-disc list-inside">{screeningById[patient.id].immediate_actions!.map((a, i) => <li key={i}>{a}</li>)}</ul>
                          </div>
                        ) : null}
                        {screeningById[patient.id].doctor_referral_recommended && (
                          <p className="text-xs font-bold text-red-600">⚠ {t('common.doctor_referral_recommended')}</p>
                        )}
                      </div>
                    )}

                    <PatientMediaVault patient={patient} />
                  </div>
                )}

                {/* Visits Tab */}
                {detailTab === 'visits' && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold text-gray-700">🏥 Field Visits</h3>
                      <button
                        onClick={() => setShowNewVisit(!showNewVisit)}
                        className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-medium hover:bg-blue-700 transition"
                      >
                        {showNewVisit ? 'Cancel' : '+ New Visit'}
                      </button>
                    </div>

                    {showNewVisit && (
                      <NewVisitForm
                        patientId={patient.id}
                        onSaved={(enc) => {
                          setEncounters(prev => [enc, ...prev]);
                          setShowNewVisit(false);
                          loadEncounters(patient.id);
                        }}
                        onCancel={() => setShowNewVisit(false)}
                      />
                    )}

                    {encountersLoading && (
                      <div className="flex justify-center py-4">
                        <div className="animate-spin w-6 h-6 border-3 border-blue-500 border-t-transparent rounded-full" />
                      </div>
                    )}

                    {!encountersLoading && encounters.length === 0 && !showNewVisit && (
                      <div className="text-center py-8 text-gray-400">
                        <p className="text-2xl mb-2">🏥</p>
                        <p className="text-sm">No visits recorded yet.</p>
                        <p className="text-xs mt-1">Tap <strong>+ New Visit</strong> to record a field visit.</p>
                      </div>
                    )}

                    {encounters.map((enc) => (
                      <div key={enc.id} className="rounded-lg border p-4 bg-gray-50 space-y-2">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-gray-800">
                              Visit #{enc.id}
                            </span>
                            {enc.source && (
                              <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
                                {enc.source}
                              </span>
                            )}
                            {enc.present_absent && (
                              <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${enc.present_absent === 'Present' ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'}`}>
                                {enc.present_absent}
                              </span>
                            )}
                          </div>
                          <span className="text-xs text-gray-400">
                            {enc.created_at ? new Date(enc.created_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : ''}
                          </span>
                        </div>
                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1 text-xs text-gray-600">
                          {enc.worker_name && <div><span className="font-medium text-gray-500">Worker:</span> {enc.worker_name}</div>}
                          {enc.branch_name && <div><span className="font-medium text-gray-500">Branch:</span> {enc.branch_name}</div>}
                          {enc.village_name && <div><span className="font-medium text-gray-500">Village:</span> {enc.village_name}</div>}
                          {enc.household_number && <div><span className="font-medium text-gray-500">Household:</span> {enc.household_number}</div>}
                          {enc.under_treatment && <div><span className="font-medium text-gray-500">Treatment:</span> {enc.under_treatment}</div>}
                          {enc.aware_of_rhcf && <div><span className="font-medium text-gray-500">Aware RHCF:</span> {enc.aware_of_rhcf}</div>}
                          {enc.eye_test && <div><span className="font-medium text-gray-500">Eye:</span> {enc.eye_test}</div>}
                          {enc.bp_reading && <div><span className="font-medium text-gray-500">BP:</span> {enc.bp_reading}</div>}
                          {enc.sugar_test && <div><span className="font-medium text-gray-500">Sugar:</span> {enc.sugar_test}</div>}
                          {enc.proposed_visit_date && <div><span className="font-medium text-gray-500">Next Visit:</span> {enc.proposed_visit_date}</div>}
                        </div>
                        {enc.patient_illness && (
                          <div className="text-xs text-gray-700 bg-white rounded p-2 border">
                            <span className="font-medium text-gray-500">Illness:</span> {enc.patient_illness}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {/* Prescriptions Tab */}
                {detailTab === 'prescriptions' && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-semibold text-gray-700">{t('patients.prescription_history')}</h3>
                      <a href={`/prescription?patient_id=${patient.id}`}
                        className="px-3 py-1.5 bg-teal-600 text-white rounded-lg text-xs font-medium hover:bg-teal-700 transition">
                        + {t('patients.new_prescription')}
                      </a>
                    </div>

                    {rxLoading && (
                      <div className="flex justify-center py-4">
                        <div className="animate-spin w-6 h-6 border-3 border-teal-500 border-t-transparent rounded-full" />
                      </div>
                    )}

                    {!rxLoading && prescriptions.length === 0 && (
                      <div className="text-center py-6 text-gray-400">
                        <p className="text-2xl mb-2">💊</p>
                        <p className="text-sm">{t('patients.no_prescriptions')}</p>
                      </div>
                    )}

                    {prescriptions.map(rx => {
                      const draft = parseDraft(rx);
                      return (
                        <div key={rx.id} className={`rounded-lg border p-4 space-y-2 ${rx.verified ? 'bg-green-50 border-green-200' : 'bg-gray-50 border-gray-200'}`}>
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-semibold text-gray-800">
                                {draft?.diagnosis || t('patients.rx_draft')}
                              </span>
                              {rx.verified ? (
                                <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">✅ {t('patients.rx_verified')}</span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">{t('patients.rx_draft_label')}</span>
                              )}
                            </div>
                            <span className="text-xs text-gray-400">{new Date(rx.created_at).toLocaleDateString('en-IN')}</span>
                          </div>

                          {draft && (
                            <>
                              {draft.chief_complaints?.length > 0 && (
                                <p className="text-xs text-gray-600"><strong>{t('patients.rx_complaints')}:</strong> {draft.chief_complaints.join(', ')}</p>
                              )}
                              {draft.medications?.length > 0 && (
                                <div className="text-xs text-gray-600">
                                  <strong>{t('patients.rx_medications')}:</strong>
                                  <ul className="list-disc list-inside ml-2 mt-1 space-y-0.5">
                                    {draft.medications.map((med, i) => (
                                      <li key={i}>{med.name} {med.dosage && `— ${med.dosage}`} {med.frequency && `(${med.frequency})`}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              {draft.follow_up && (
                                <p className="text-xs text-gray-600"><strong>{t('patients.rx_followup')}:</strong> {draft.follow_up}</p>
                              )}
                            </>
                          )}

                          {rx.verified && rx.doctor_name && (
                            <p className="text-xs text-green-700"><strong>{t('patients.rx_doctor')}:</strong> {rx.doctor_name} (Reg: {rx.doctor_registration})</p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
