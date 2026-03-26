'use client';

import { useState, useEffect } from 'react';
import { useTranslation } from '@/lib/i18n';
import { emailAPI } from '@/lib/api';
import type { EmailItem } from '@/lib/types';
import SpeakButton from '@/components/SpeakButton';

export default function EmailPage() {
  const { t, locale } = useTranslation();
  const [configured, setConfigured] = useState<boolean | null>(null);
  const [emails, setEmails] = useState<EmailItem[]>([]);
  const [summary, setSummary] = useState('');
  const [loading, setLoading] = useState(false);
  const [summarizing, setSummarizing] = useState(false);
  const [days, setDays] = useState(7);
  const [form, setForm] = useState({ email: '', app_password: '', imap_host: 'imap.gmail.com' });
  const [configError, setConfigError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    emailAPI.checkCredentials().then(r => {
      setConfigured(r.configured);
      if (r.configured) fetchInbox(days);
    }).catch(() => setConfigured(false));
  }, []);

  const fetchInbox = async (d: number) => {
    setLoading(true);
    try {
      const r = await emailAPI.getInbox(d, 20);
      setEmails(r.emails);
    } catch { /* ignore */ }
    setLoading(false);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setConfigError('');
    try {
      await emailAPI.saveCredentials(form.email, form.app_password, form.imap_host);
      setConfigured(true);
      fetchInbox(days);
    } catch (err: unknown) {
      setConfigError(err instanceof Error ? err.message : 'Connection failed');
    }
    setSaving(false);
  };

  const handleDisconnect = async () => {
    await emailAPI.removeCredentials();
    setConfigured(false);
    setEmails([]);
    setSummary('');
  };

  const handleSummarize = async () => {
    setSummarizing(true);
    try {
      const r = await emailAPI.getSummary(days, locale);
      setSummary(r.summary);
    } catch { setSummary('Failed to generate summary.'); }
    setSummarizing(false);
  };

  const handleDaysChange = (d: number) => {
    setDays(d);
    if (configured) fetchInbox(d);
  };

  if (configured === null) {
    return <div className="text-center py-12 text-gray-400">{t('common.loading')}</div>;
  }

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('email.title')}</h1>
          <p className="text-sm text-gray-500">{t('email.subtitle')}</p>
        </div>
        {configured && (
          <div className="flex items-center gap-2">
            <span className="text-xs px-2 py-1 bg-green-100 text-green-700 rounded-full">{t('email.connected')}</span>
            <button onClick={handleDisconnect} className="text-xs text-red-500 hover:underline">{t('email.remove_credentials')}</button>
          </div>
        )}
      </div>

      {!configured ? (
        <div className="bg-white rounded-xl border p-6 max-w-md mx-auto">
          <h2 className="text-lg font-semibold mb-2">{t('email.configure')}</h2>
          <p className="text-sm text-gray-500 mb-4">{t('email.configure_desc')}</p>
          <form onSubmit={handleSave} className="space-y-3">
            <input type="email" required placeholder={t('email.email_address')} value={form.email}
              onChange={e => setForm({ ...form, email: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            <div>
              <input type="password" required placeholder={t('email.app_password')} value={form.app_password}
                onChange={e => setForm({ ...form, app_password: e.target.value })}
                className="w-full border rounded-lg px-3 py-2 text-sm" />
              <p className="text-xs text-gray-400 mt-1">{t('email.app_password_hint')}</p>
            </div>
            <input type="text" placeholder={t('email.imap_host')} value={form.imap_host}
              onChange={e => setForm({ ...form, imap_host: e.target.value })}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            {configError && <p className="text-sm text-red-500">{configError}</p>}
            <button type="submit" disabled={saving}
              className="w-full px-4 py-2 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700 disabled:opacity-50">
              {saving ? t('common.loading') : t('email.save_credentials')}
            </button>
          </form>
        </div>
      ) : (
        <>
          <div className="flex items-center gap-3 flex-wrap">
            <div className="flex gap-1">
              {[1, 3, 7, 14, 30].map(d => (
                <button key={d} onClick={() => handleDaysChange(d)}
                  className={`px-3 py-1 text-xs rounded-lg ${days === d ? 'bg-seva-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}>
                  {d}d
                </button>
              ))}
            </div>
            <button onClick={handleSummarize} disabled={summarizing}
              className="px-4 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-medium hover:bg-blue-700 disabled:opacity-50">
              {summarizing ? t('email.summarizing') : t('email.summarize')}
            </button>
          </div>

          {summary && (
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
              <div className="flex justify-between items-start">
                <h3 className="font-semibold text-blue-900 text-sm">{t('email.summarize')}</h3>
                <SpeakButton text={summary} lang={locale} />
              </div>
              <p className="text-sm text-blue-800 mt-2 whitespace-pre-wrap">{summary}</p>
            </div>
          )}

          {loading ? (
            <div className="text-center py-8 text-gray-400">{t('common.loading')}</div>
          ) : emails.length === 0 ? (
            <div className="text-center py-12 text-gray-400">{t('email.no_emails')}</div>
          ) : (
            <div className="space-y-2">
              {emails.map((em, i) => (
                <div key={i} className="bg-white rounded-xl border p-4">
                  <div className="flex justify-between items-start">
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-gray-900 text-sm truncate">{em.subject || '(no subject)'}</h3>
                      <p className="text-xs text-gray-500 mt-0.5">{em.from_addr}</p>
                      <p className="text-xs text-gray-400">{em.date}</p>
                      {em.preview && <p className="text-sm text-gray-600 mt-2 line-clamp-2">{em.preview}</p>}
                    </div>
                    <SpeakButton text={`${em.subject}. From ${em.from_addr}. ${em.preview}`} lang={locale} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
