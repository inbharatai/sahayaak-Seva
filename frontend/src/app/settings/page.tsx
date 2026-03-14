'use client';

import { useEffect, useState } from 'react';
import { useTranslation } from '@/lib/i18n';
import {
  getLanguageQualityMode,
  getPreferredSchemeState,
  getPreferredWhatsAppNumber,
  setLanguageQualityMode,
  setPreferredSchemeState,
  setPreferredWhatsAppNumber,
  type LanguageQualityMode,
} from '@/lib/settings';
import { getNotificationPermission, requestNotificationPermission } from '@/lib/notifications';
import { canPickContacts, pickContactPhoneNumber } from '@/lib/share';

export default function SettingsPage() {
  const { t } = useTranslation();
  const [qualityMode, setQualityMode] = useState<LanguageQualityMode>('natural');
  const [schemeState, setSchemeState] = useState('');
  const [whatsAppNumber, setWhatsAppNumber] = useState('');
  const [saved, setSaved] = useState(false);
  const [notificationPermission, setNotificationPermission] = useState<'default' | 'granted' | 'denied'>('default');
  const [contactPickerSupported, setContactPickerSupported] = useState(false);
  const [contactStatus, setContactStatus] = useState('');

  useEffect(() => {
    setQualityMode(getLanguageQualityMode());
    setSchemeState(getPreferredSchemeState());
    setWhatsAppNumber(getPreferredWhatsAppNumber());
    setNotificationPermission(getNotificationPermission());
    setContactPickerSupported(canPickContacts());
  }, []);

  function handleSave() {
    setLanguageQualityMode(qualityMode);
    setPreferredSchemeState(schemeState);
    setPreferredWhatsAppNumber(whatsAppNumber);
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

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('settings.title')}</h1>
        <p className="text-gray-500 text-sm">{t('settings.subtitle')}</p>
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
        <h2 className="text-lg font-semibold text-gray-800">{t('settings.scheme_state')}</h2>
        <p className="text-sm text-gray-500">{t('settings.scheme_state_desc')}</p>
        <input
          type="text"
          value={schemeState}
          onChange={(e) => setSchemeState(e.target.value)}
          placeholder={t('settings.state_placeholder')}
          className="w-full border rounded-lg px-3 py-2 text-sm"
        />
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
