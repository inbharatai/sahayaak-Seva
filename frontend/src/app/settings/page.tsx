'use client';

import { useEffect, useState } from 'react';
import { useTranslation } from '@/lib/i18n';
import {
  getLanguageQualityMode,
  getPreferredWhatsAppNumber,
  getWorkerProfile,
  getDoctorProfile,
  setLanguageQualityMode,
  setPreferredWhatsAppNumber,
  setWorkerProfile,
  setDoctorProfile,
  type LanguageQualityMode,
  type WorkerProfile,
  type DoctorProfile,
} from '@/lib/settings';
import { getNotificationPermission, requestNotificationPermission } from '@/lib/notifications';
import { canPickContacts, pickContactPhoneNumber } from '@/lib/share';
import { calendarAPI } from '@/lib/api';

export default function SettingsPage() {
  const { t } = useTranslation();
  const [qualityMode, setQualityMode] = useState<LanguageQualityMode>('natural');
  const [whatsAppNumber, setWhatsAppNumber] = useState('');
  const [saved, setSaved] = useState(false);
  const [notificationPermission, setNotificationPermission] = useState<'default' | 'granted' | 'denied'>('default');
  const [contactPickerSupported, setContactPickerSupported] = useState(false);
  const [contactStatus, setContactStatus] = useState('');
  const [workerProfile, setWorkerProfileState] = useState<WorkerProfile>({ name: '', email: '', branch: '' });
  const [doctorProfile, setDoctorProfileState] = useState<DoctorProfile>({ name: '', registration: '', clinic: '', address: '' });

  // Google Calendar state
  const [calendarConnected, setCalendarConnected] = useState(false);
  const [calendarEmail, setCalendarEmail] = useState('');
  const [calendarAppPassword, setCalendarAppPassword] = useState('');
  const [calendarConnecting, setCalendarConnecting] = useState(false);
  const [calendarError, setCalendarError] = useState('');

  useEffect(() => {
    setQualityMode(getLanguageQualityMode());
    setWhatsAppNumber(getPreferredWhatsAppNumber());
    setNotificationPermission(getNotificationPermission());
    setContactPickerSupported(canPickContacts());
    setWorkerProfileState(getWorkerProfile());
    setDoctorProfileState(getDoctorProfile());

    // Check calendar connection
    calendarAPI.checkCredentials()
      .then(({ configured }) => setCalendarConnected(configured))
      .catch(() => {});
  }, []);

  function handleSave() {
    setLanguageQualityMode(qualityMode);
    setPreferredWhatsAppNumber(whatsAppNumber);
    setWorkerProfile(workerProfile);
    setDoctorProfile(doctorProfile);
    setSaved(true);
    setTimeout(() => setSaved(false), 1600);
  }

  async function handleEnableNotifications() {
    const permission = await requestNotificationPermission();
    setNotificationPermission(permission);
  }

  async function handlePickContact() {
    if (!canPickContacts()) {
      setContactStatus(t('settings.contact_picker_unavailable'));
      return;
    }

    const pickedNumber = await pickContactPhoneNumber();
    if (pickedNumber) {
      setWhatsAppNumber(pickedNumber);
      setContactStatus(t('settings.contact_picked'));
    }
  }

  async function handleConnectCalendar() {
    if (!calendarEmail || !calendarAppPassword) return;
    setCalendarConnecting(true);
    setCalendarError('');
    try {
      await calendarAPI.saveCredentials(calendarEmail, calendarAppPassword);
      setCalendarConnected(true);
      setCalendarAppPassword('');
    } catch {
      setCalendarError(t('settings.calendar_error'));
    } finally {
      setCalendarConnecting(false);
    }
  }

  async function handleDisconnectCalendar() {
    try {
      await calendarAPI.removeCredentials();
      setCalendarConnected(false);
      setCalendarEmail('');
      setCalendarAppPassword('');
    } catch {
      setCalendarError(t('settings.calendar_error'));
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('settings.title')}</h1>
        <p className="text-gray-500 text-sm">{t('settings.subtitle')}</p>
      </div>

      <div className="bg-white rounded-xl border p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-gray-800">{t('settings.worker_profile')}</h2>
          <p className="text-sm text-gray-500 mt-1">{t('settings.worker_profile_desc')}</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.worker_name')}</label>
            <input
              type="text"
              value={workerProfile.name}
              onChange={(e) => setWorkerProfileState({ ...workerProfile, name: e.target.value })}
              placeholder={t('settings.worker_name_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.worker_email')}</label>
            <input
              type="email"
              value={workerProfile.email}
              onChange={(e) => setWorkerProfileState({ ...workerProfile, email: e.target.value })}
              placeholder={t('settings.worker_email_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.worker_branch')}</label>
            <input
              type="text"
              value={workerProfile.branch}
              onChange={(e) => setWorkerProfileState({ ...workerProfile, branch: e.target.value })}
              placeholder={t('settings.worker_branch_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>
      </div>

      {/* Doctor / Clinic Profile */}
      <div className="bg-white rounded-xl border p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-gray-800">🏥 {t('settings.doctor_profile')}</h2>
          <p className="text-sm text-gray-500 mt-1">{t('settings.doctor_profile_desc')}</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.doctor_name')}</label>
            <input
              type="text"
              value={doctorProfile.name}
              onChange={(e) => setDoctorProfileState({ ...doctorProfile, name: e.target.value })}
              placeholder={t('settings.doctor_name_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.doctor_registration')}</label>
            <input
              type="text"
              value={doctorProfile.registration}
              onChange={(e) => setDoctorProfileState({ ...doctorProfile, registration: e.target.value })}
              placeholder={t('settings.doctor_registration_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.doctor_clinic')}</label>
            <input
              type="text"
              value={doctorProfile.clinic}
              onChange={(e) => setDoctorProfileState({ ...doctorProfile, clinic: e.target.value })}
              placeholder={t('settings.doctor_clinic_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">{t('settings.doctor_address')}</label>
            <input
              type="text"
              value={doctorProfile.address}
              onChange={(e) => setDoctorProfileState({ ...doctorProfile, address: e.target.value })}
              placeholder={t('settings.doctor_address_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border p-5 space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-gray-800">{t('settings.quality_mode')}</h2>
          <p className="text-sm text-gray-500 mt-1">{t('settings.quality_desc')}</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {(['literal', 'natural', 'formal'] as LanguageQualityMode[]).map((mode) => (
            <button
              key={mode}
              onClick={() => setQualityMode(mode)}
              className={`rounded-lg border px-4 py-3 text-sm font-medium transition-colors ${
                qualityMode === mode
                  ? 'border-seva-500 bg-seva-50 text-seva-700'
                  : 'border-gray-200 text-gray-600 hover:bg-gray-50'
              }`}
            >
              {t(`settings.${mode}`)}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-white rounded-xl border p-5 space-y-3">
        <h2 className="text-lg font-semibold text-gray-800">{t('settings.whatsapp_number')}</h2>
        <p className="text-sm text-gray-500">{t('settings.whatsapp_number_desc')}</p>
        <input
          type="tel"
          value={whatsAppNumber}
          onChange={(e) => setWhatsAppNumber(e.target.value)}
          placeholder={t('settings.whatsapp_number_placeholder')}
          inputMode="tel"
          className="w-full border rounded-lg px-3 py-2 text-sm"
        />
        <div className="flex items-center gap-3">
          <button
            onClick={handlePickContact}
            disabled={!contactPickerSupported}
            className="px-4 py-2 bg-green-500 text-white rounded-lg text-sm font-medium hover:bg-green-600 disabled:opacity-50"
          >
            {t('settings.pick_contact')}
          </button>
          {contactStatus && <span className="text-sm text-gray-500">{contactStatus}</span>}
        </div>
      </div>

      {/* Google Calendar */}
      <div className="bg-white rounded-xl border p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-gray-800">{t('settings.calendar_title')}</h2>
            <p className="text-sm text-gray-500">{t('settings.calendar_desc')}</p>
          </div>
          {calendarConnected && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-green-50 border border-green-200 px-3 py-1 text-xs font-semibold text-green-700">
              <span className="h-2 w-2 rounded-full bg-green-500" />
              {t('settings.calendar_connected')}
            </span>
          )}
        </div>

        {calendarConnected ? (
          <button
            onClick={handleDisconnectCalendar}
            className="px-4 py-2 bg-red-50 text-red-600 border border-red-200 rounded-lg text-sm font-medium hover:bg-red-100"
          >
            {t('settings.calendar_disconnect')}
          </button>
        ) : (
          <div className="space-y-3">
            <input
              type="email"
              value={calendarEmail}
              onChange={(e) => setCalendarEmail(e.target.value)}
              placeholder={t('auth.email_placeholder')}
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
            <input
              type="password"
              value={calendarAppPassword}
              onChange={(e) => setCalendarAppPassword(e.target.value)}
              placeholder="App Password"
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
            <button
              onClick={handleConnectCalendar}
              disabled={calendarConnecting || !calendarEmail || !calendarAppPassword}
              className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600 disabled:opacity-50"
            >
              {calendarConnecting ? t('settings.calendar_connecting') : t('settings.calendar_connect')}
            </button>
            {calendarError && <p className="text-sm text-red-600">{calendarError}</p>}
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl border p-5 space-y-3">
        <h2 className="text-lg font-semibold text-gray-800">{t('settings.notifications')}</h2>
        <p className="text-sm text-gray-500">{t('settings.notifications_desc')}</p>
        <div className="flex items-center gap-3">
          <button
            onClick={handleEnableNotifications}
            className="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm font-medium hover:bg-blue-600"
          >
            {t('settings.enable_notifications')}
          </button>
          {notificationPermission === 'granted' && (
            <span className="text-sm text-green-600">{t('settings.notifications_enabled')}</span>
          )}
          {notificationPermission === 'denied' && (
            <span className="text-sm text-red-600">{t('settings.notifications_blocked')}</span>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={handleSave}
          className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600"
        >
          {t('common.save')}
        </button>
        {saved && <span className="text-sm text-green-600">{t('settings.saved')}</span>}
      </div>
    </div>
  );
}
