'use client';

import { useState, useEffect } from 'react';
import { encountersAPI } from '@/lib/api';
import { useGeoLocation } from '@/hooks/useGeoLocation';
import { getWorkerProfile } from '@/lib/settings';
import { useTranslation } from '@/lib/i18n';
import VoiceFillButton, { type VoiceFieldMap } from '@/components/VoiceFillButton';
import type { PatientEncounter } from '@/lib/types';

const PRESENCE_OPTIONS = ['Present', 'Absent'] as const;
const TREATMENT_OPTIONS = ['RHCF', 'Others', 'No'] as const;
const YN_OPTIONS = ['Y', 'N'] as const;

interface EncounterFormData {
  worker_name: string;
  worker_email: string;
  branch_name: string;
  geo_location: string;
  village_name: string;
  household_number: string;
  present_absent: string;
  under_treatment: string;
  aware_of_rhcf: string;
  patient_illness: string;
  eye_test: string;
  bp_reading: string;
  sugar_test: string;
  proposed_visit_date: string;
}

function emptyEncounterForm(): EncounterFormData {
  const wp = getWorkerProfile();
  return {
    worker_name: wp.name || '',
    worker_email: wp.email || '',
    branch_name: wp.branch || '',
    geo_location: '',
    village_name: '',
    household_number: '',
    present_absent: '',
    under_treatment: '',
    aware_of_rhcf: '',
    patient_illness: '',
    eye_test: '',
    bp_reading: '',
    sugar_test: '',
    proposed_visit_date: '',
  };
}

/** Map from voice extraction keys to form field keys */
const ENCOUNTER_VOICE_MAP: VoiceFieldMap = {
  rha_name: 'worker_name',
  rha_email: 'worker_email',
  branch_name: 'branch_name',
  village_name: 'village_name',
  household_number: 'household_number',
  patient_illness: 'patient_illness',
  present_absent: 'present_absent',
  under_treatment: 'under_treatment',
  aware_of_rhcf: 'aware_of_rhcf',
  eye_test: 'eye_test',
  bp_reading: 'bp_reading',
  sugar_test: 'sugar_test',
  proposed_visit_date: 'proposed_visit_date',
};

const inputCls = 'w-full border rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-seva-400 focus:border-seva-400 bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-900 dark:text-gray-100 placeholder:text-gray-400 dark:placeholder:text-gray-500';
const labelCls = 'block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1';

interface Props {
  patientId: number;
  onSaved: (encounter: PatientEncounter) => void;
  onCancel: () => void;
}

export default function NewVisitForm({ patientId, onSaved, onCancel }: Props) {
  const { t, locale } = useTranslation();
  const geo = useGeoLocation(true);
  const [form, setForm] = useState<EncounterFormData>(emptyEncounterForm);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Sync GPS
  useEffect(() => {
    if (geo.coords) setForm((f) => ({ ...f, geo_location: geo.coords }));
  }, [geo.coords]);

  const setField = (key: keyof EncounterFormData, value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
  };

  function handleVoiceExtracted(fields: Record<string, string>) {
    setForm((f) => {
      const updated = { ...f };
      for (const [formKey, value] of Object.entries(fields)) {
        if (formKey in updated) {
          // Worker-profile fields: only fill if empty
          if (['worker_name', 'worker_email', 'branch_name'].includes(formKey) && updated[formKey as keyof EncounterFormData]) continue;
          (updated as Record<string, string>)[formKey] = value;
        }
      }
      return updated;
    });
  }

  async function handleSave() {
    setError('');
    setSaving(true);
    try {
      const encounter = await encountersAPI.create(patientId, {
        worker_name: form.worker_name || undefined,
        worker_email: form.worker_email || undefined,
        branch_name: form.branch_name || undefined,
        geo_location: form.geo_location || undefined,
        village_name: form.village_name || undefined,
        household_number: form.household_number || undefined,
        present_absent: (form.present_absent as 'Present' | 'Absent') || undefined,
        under_treatment: (form.under_treatment as 'RHCF' | 'Others' | 'No') || undefined,
        aware_of_rhcf: (form.aware_of_rhcf as 'Y' | 'N') || undefined,
        patient_illness: form.patient_illness || undefined,
        eye_test: (form.eye_test as 'Y' | 'N') || undefined,
        bp_reading: form.bp_reading || undefined,
        sugar_test: form.sugar_test || undefined,
        proposed_visit_date: form.proposed_visit_date || undefined,
        source: 'field_visit',
      });
      onSaved(encounter);
      setForm(emptyEncounterForm());
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : (t('field_form.save_error') || 'Failed to save'));
    } finally {
      setSaving(false);
    }
  }

  function fieldClass(key: string): string {
    const hasValue = form[key as keyof EncounterFormData];
    if (hasValue) return 'border-green-400 bg-green-50 dark:bg-green-900/20';
    return '';
  }

  return (
    <div className="space-y-5">
      {/* Voice Fill */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h2 className="text-lg font-semibold text-gray-800 dark:text-gray-100">
          🎙️ {t('field_form.voice_section') || 'Voice Fill'}
        </h2>
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900 dark:border-blue-800 dark:bg-blue-900/30 dark:text-blue-100">
          <p className="font-semibold">{t('field_form.autofill_guide_title') || 'Auto-fill from voice'}</p>
          <p className="mt-1 text-xs">{t('field_form.autofill_step_1') || 'Tap Record, speak patient details, tap Stop. Fields will auto-fill.'}</p>
        </div>
        <VoiceFillButton
          fieldMap={ENCOUNTER_VOICE_MAP}
          onExtracted={handleVoiceExtracted}
          preserveWorkerFields
          formState={form as unknown as Record<string, string>}
          locale={locale}
        />
      </div>

      {/* Worker Info */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.worker_info') || 'Worker Info'}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.rha_name') || 'Worker Name'}</label>
            <input className={`${inputCls} ${fieldClass('worker_name')}`} value={form.worker_name} onChange={(e) => setField('worker_name', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.rha_email') || 'Worker Email'}</label>
            <input className={`${inputCls} ${fieldClass('worker_email')}`} value={form.worker_email} onChange={(e) => setField('worker_email', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.branch_name') || 'Branch'}</label>
            <input className={`${inputCls} ${fieldClass('branch_name')}`} value={form.branch_name} onChange={(e) => setField('branch_name', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.geo_location') || 'GPS'}</label>
            <div className="flex items-center gap-2">
              <input className={`${inputCls} flex-1 ${fieldClass('geo_location')}`} value={form.geo_location} onChange={(e) => setField('geo_location', e.target.value)} placeholder="lat,lng" />
              {geo.loading && <span className="text-xs text-blue-500 animate-pulse">📍</span>}
              {geo.coords && <span className="text-xs text-green-600" title={`±${geo.accuracy}m`}>✅ ±{geo.accuracy}m</span>}
              {geo.error && <button onClick={geo.retry} className="text-xs text-red-500 underline">Retry</button>}
            </div>
          </div>
        </div>
      </div>

      {/* Patient & Visit Info */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.patient_info') || 'Patient Info'}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.village_name') || 'Village'}</label>
            <input className={`${inputCls} ${fieldClass('village_name')}`} value={form.village_name} onChange={(e) => setField('village_name', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.household_number') || 'Household #'}</label>
            <input className={`${inputCls} ${fieldClass('household_number')}`} value={form.household_number} onChange={(e) => setField('household_number', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.present_absent') || 'Present/Absent'}</label>
            <select className={`${inputCls} ${fieldClass('present_absent')}`} value={form.present_absent} onChange={(e) => setField('present_absent', e.target.value)}>
              <option value="">—</option>
              {PRESENCE_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
            </select>
          </div>
        </div>
      </div>

      {/* Medical Info */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border dark:border-gray-700 p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">{t('field_form.medical_info') || 'Medical Info'}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className={labelCls}>{t('field_form.under_treatment') || 'Under Treatment'}</label>
            <select className={`${inputCls} ${fieldClass('under_treatment')}`} value={form.under_treatment} onChange={(e) => setField('under_treatment', e.target.value)}>
              <option value="">—</option>
              {TREATMENT_OPTIONS.map((o) => <option key={o} value={o}>{o}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>{t('field_form.aware_rhcf') || 'Aware of RHCF?'}</label>
            <select className={`${inputCls} ${fieldClass('aware_of_rhcf')}`} value={form.aware_of_rhcf} onChange={(e) => setField('aware_of_rhcf', e.target.value)}>
              <option value="">—</option>
              {YN_OPTIONS.map((o) => <option key={o} value={o}>{o === 'Y' ? 'Yes' : 'No'}</option>)}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className={labelCls}>{t('field_form.patient_illness') || 'Illness'}</label>
            <textarea rows={2} className={`${inputCls} ${fieldClass('patient_illness')}`} value={form.patient_illness} onChange={(e) => setField('patient_illness', e.target.value)} />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.eye_test') || 'Eye Test'}</label>
            <select className={`${inputCls} ${fieldClass('eye_test')}`} value={form.eye_test} onChange={(e) => setField('eye_test', e.target.value)}>
              <option value="">—</option>
              {YN_OPTIONS.map((o) => <option key={o} value={o}>{o === 'Y' ? 'Yes' : 'No'}</option>)}
            </select>
          </div>
          <div>
            <label className={labelCls}>{t('field_form.bp_reading') || 'BP'}</label>
            <input className={`${inputCls} ${fieldClass('bp_reading')}`} value={form.bp_reading} onChange={(e) => setField('bp_reading', e.target.value)} placeholder="120/80" />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.sugar_test') || 'Sugar'}</label>
            <input className={`${inputCls} ${fieldClass('sugar_test')}`} value={form.sugar_test} onChange={(e) => setField('sugar_test', e.target.value)} placeholder="mg/dL" />
          </div>
          <div>
            <label className={labelCls}>{t('field_form.proposed_visit_date') || 'Next Visit Date'}</label>
            <input type="date" className={`${inputCls} ${fieldClass('proposed_visit_date')}`} value={form.proposed_visit_date} onChange={(e) => setField('proposed_visit_date', e.target.value)} />
          </div>
        </div>
      </div>

      {error && <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-3 text-sm">{error}</div>}

      {/* Actions */}
      <div className="flex gap-3 pb-4">
        <button
          onClick={handleSave}
          disabled={saving}
          className="px-6 py-2.5 bg-seva-600 text-white rounded-lg text-sm font-semibold hover:bg-seva-700 disabled:opacity-50"
        >
          {saving ? (t('common.saving') || 'Saving...') : (t('common.save') || 'Save Visit')}
        </button>
        <button
          onClick={onCancel}
          className="px-6 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50"
        >
          {t('common.cancel') || 'Cancel'}
        </button>
      </div>
    </div>
  );
}