'use client';

import { useState, useEffect, useRef } from 'react';
import { useTranslation } from '@/lib/i18n';
import { emailAPI, voiceAPI } from '@/lib/api';
import { getAudioExtension, getBestMimeType, resolveRecordedMimeType } from '@/hooks/useAudioRecorder';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';
import type { EmailItem, EmailFull } from '@/lib/types';

type View = 'inbox' | 'read' | 'compose';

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

  // View state
  const [view, setView] = useState<View>('inbox');
  const [openEmail, setOpenEmail] = useState<EmailFull | null>(null);
  const [emailLoading, setEmailLoading] = useState(false);

  // Compose state
  const [composeTo, setComposeTo] = useState('');
  const [composeSubject, setComposeSubject] = useState('');
  const [composeBody, setComposeBody] = useState('');
  const [replyMessageId, setReplyMessageId] = useState<string | null>(null);
  const [sending, setSending] = useState(false);
  const [sendStatus, setSendStatus] = useState('');

  // AI compose state
  const [aiPrompt, setAiPrompt] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [showAi, setShowAi] = useState(false);
  const [aiRecording, setAiRecording] = useState(false);
  const [aiTranscribing, setAiTranscribing] = useState(false);
  const aiMediaRecorderRef = useRef<MediaRecorder | null>(null);
  const aiChunksRef = useRef<Blob[]>([]);
  const aiStreamRef = useRef<MediaStream | null>(null);

  // Stop mic stream on unmount
  useEffect(() => {
    return () => {
      aiStreamRef.current?.getTracks().forEach(t => t.stop());
    };
  }, []);

  useEffect(() => {
    emailAPI.checkCredentials().then(r => {
      setConfigured(r.configured);
      if (r.configured) fetchInbox(7);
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
      setConfigError(err instanceof Error ? err.message : t('errors.connection_failed'));
    }
    setSaving(false);
  };

  const handleDisconnect = async () => {
    await emailAPI.removeCredentials();
    setConfigured(false);
    setEmails([]);
    setSummary('');
    setView('inbox');
  };

  const handleSummarize = async () => {
    setSummarizing(true);
    try {
      const r = await emailAPI.getSummary(days, locale);
      setSummary(r.summary);
    } catch { setSummary(t('errors.summary_failed')); }
    setSummarizing(false);
  };

  const handleDaysChange = (d: number) => {
    setDays(d);
    if (configured) fetchInbox(d);
  };

  // Open full email
  const handleOpenEmail = async (em: EmailItem) => {
    setEmailLoading(true);
    setView('read');
    try {
      const full = await emailAPI.getMessage(em.uid);
      setOpenEmail(full);
    } catch {
      setOpenEmail(null);
    }
    setEmailLoading(false);
  };

  // Stop any active recording and clean up mic
  const stopAiRecordingClean = () => {
    aiMediaRecorderRef.current?.stop();
    aiStreamRef.current?.getTracks().forEach(t => t.stop());
    aiStreamRef.current = null;
    setAiRecording(false);
    setAiTranscribing(false);
  };

  // Start composing
  const startCompose = () => {
    stopAiRecordingClean();
    setComposeTo('');
    setComposeSubject('');
    setComposeBody('');
    setReplyMessageId(null);
    setSendStatus('');
    setShowAi(false);
    setAiPrompt('');
    setView('compose');
  };

  // Reply to open email
  const startReply = () => {
    if (!openEmail) return;
    stopAiRecordingClean();
    // Extract email from "Name <email>" format
    const fromMatch = openEmail.from_addr.match(/<(.+?)>/);
    setComposeTo(fromMatch ? fromMatch[1] : openEmail.from_addr);
    setComposeSubject(
      openEmail.subject.startsWith('Re:') ? openEmail.subject : `Re: ${openEmail.subject}`
    );
    setComposeBody('');
    setReplyMessageId(openEmail.message_id);
    setSendStatus('');
    setShowAi(false);
    setAiPrompt('');
    setView('compose');
  };

  // Send email
  const handleSend = async () => {
    if (!composeTo || !composeSubject || !composeBody) return;
    setSending(true);
    setSendStatus('');
    try {
      await emailAPI.sendEmail(composeTo, composeSubject, composeBody, replyMessageId || undefined);
      setSendStatus('success');
      setTimeout(() => {
        setView('inbox');
        fetchInbox(days);
      }, 1500);
    } catch {
      setSendStatus('error');
    }
    setSending(false);
  };

  // AI compose / edit
  const handleAiCompose = async (action: 'compose' | 'reply' | 'edit') => {
    if (!aiPrompt.trim()) return;
    setAiLoading(true);
    try {
      const context = action === 'reply' && openEmail
        ? `From: ${openEmail.from_addr}\nSubject: ${openEmail.subject}\n\n${openEmail.body}`
        : action === 'edit'
          ? `Subject: ${composeSubject}\n\n${composeBody}`
          : '';
      const result = await emailAPI.aiCompose(aiPrompt, locale, context || undefined, action);
      if (result.subject) setComposeSubject(result.subject);
      if (result.body) setComposeBody(result.body);
      setAiPrompt('');
      setShowAi(false);
    } catch { /* ignore */ }
    setAiLoading(false);
  };

  async function startAiRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      aiStreamRef.current = stream;
      const mimeType = getBestMimeType();
      const mediaRecorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      aiMediaRecorderRef.current = mediaRecorder;
      aiChunksRef.current = [];
      mediaRecorder.ondataavailable = (e) => aiChunksRef.current.push(e.data);
      mediaRecorder.onstop = async () => {
        const recordedMimeType = resolveRecordedMimeType(mediaRecorder.mimeType, mimeType);
        const blob = new Blob(aiChunksRef.current, { type: recordedMimeType });
        const ext = getAudioExtension(recordedMimeType);
        const file = new File([blob], `recording-${Date.now()}.${ext}`, { type: recordedMimeType });
        aiStreamRef.current?.getTracks().forEach(tr => tr.stop());
        aiStreamRef.current = null;
        setAiTranscribing(true);
        try {
          const res = await voiceAPI.transcribe(file, {
            language: getSupportedTranscriptionLanguage(locale),
            translate_to_english: true,
          });
          if (res.text) setAiPrompt(prev => prev ? `${prev} ${res.text}` : res.text);
        } catch { /* ignore */ }
        setAiTranscribing(false);
      };
      mediaRecorder.start();
      setAiRecording(true);
    } catch { /* microphone access denied */ }
  }

  function stopAiRecording() {
    aiMediaRecorderRef.current?.stop();
    setAiRecording(false);
  }

  if (configured === null) {
    return <div className="text-center py-12 text-gray-400">{t('common.loading')}</div>;
  }

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      {/* Header */}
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

      {/* Config form */}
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
      ) : view === 'read' ? (
        /* ─── Full Email View ─── */
        <div className="bg-white rounded-xl border">
          <div className="flex items-center gap-2 p-4 border-b">
            <button onClick={() => { setView('inbox'); setOpenEmail(null); }}
              className="px-3 py-1 text-xs bg-gray-100 hover:bg-gray-200 rounded-lg">
              ← {t('email.back_to_inbox')}
            </button>
            <button onClick={startReply}
              className="px-3 py-1 text-xs bg-seva-600 text-white hover:bg-seva-700 rounded-lg">
              {t('email.reply')}
            </button>
          </div>
          {emailLoading ? (
            <div className="text-center py-12 text-gray-400">{t('common.loading')}</div>
          ) : openEmail ? (
            <div className="p-4 space-y-3">
              <h2 className="text-lg font-semibold text-gray-900">{openEmail.subject || '(no subject)'}</h2>
              <div className="flex justify-between items-start text-xs text-gray-500">
                <div>
                  <p><span className="font-medium text-gray-700">{t('email.from')}:</span> {openEmail.from_addr}</p>
                  <p><span className="font-medium text-gray-700">{t('email.to')}:</span> {openEmail.to_addr}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span>{openEmail.date}</span>
                </div>
              </div>
              <hr />
              <div className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed min-h-[200px]">
                {openEmail.body}
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-400">{t('email.fetch_error')}</div>
          )}
        </div>
      ) : view === 'compose' ? (
        /* ─── Compose / Reply View ─── */
        <div className="bg-white rounded-xl border">
          <div className="flex items-center justify-between p-4 border-b">
            <h2 className="text-lg font-semibold text-gray-900">
              {replyMessageId ? t('email.reply') : t('email.compose_new')}
            </h2>
            <button onClick={() => setView('inbox')}
              className="px-3 py-1 text-xs bg-gray-100 hover:bg-gray-200 rounded-lg">
              ← {t('email.back_to_inbox')}
            </button>
          </div>
          <div className="p-4 space-y-3">
            <input type="email" required placeholder={t('email.to')} value={composeTo}
              onChange={e => setComposeTo(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            <input type="text" required placeholder={t('email.subject')} value={composeSubject}
              onChange={e => setComposeSubject(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm" />
            <textarea placeholder={t('email.body')} value={composeBody}
              onChange={e => setComposeBody(e.target.value)}
              rows={10}
              className="w-full border rounded-lg px-3 py-2 text-sm resize-y" />

            {/* AI Assist Section */}
            <div className="border rounded-lg p-3 bg-purple-50 space-y-2">
              <button onClick={() => setShowAi(!showAi)}
                className="text-xs font-medium text-purple-700 hover:text-purple-900 flex items-center gap-1">
                <span>✨</span> {t('email.ai_compose')} / {t('email.ai_edit')}
              </button>
              {showAi && (
                <div className="space-y-2">
                  <div className="relative">
                    <textarea
                      placeholder={replyMessageId ? t('email.ai_compose_placeholder') : t('email.ai_compose_hint')}
                      value={aiPrompt}
                      onChange={e => setAiPrompt(e.target.value)}
                      rows={2}
                      className={`w-full border rounded-lg px-3 py-2 text-sm pr-10 transition-all ${
                        aiRecording ? 'border-red-400 ring-2 ring-red-200' : ''
                      }`}
                    />
                    <button
                      type="button"
                      onClick={aiRecording ? stopAiRecording : startAiRecording}
                      disabled={aiTranscribing || aiLoading}
                      className={`absolute right-2 bottom-2 p-1.5 rounded-lg transition-all ${
                        aiRecording
                          ? 'bg-red-500 text-white animate-pulse shadow-md'
                          : aiTranscribing
                            ? 'bg-gray-200 text-gray-400 cursor-wait'
                            : 'bg-gray-100 text-gray-500 hover:bg-purple-100 hover:text-purple-600'
                      }`}
                      title={aiRecording ? t('chat.stop_recording') : t('chat.start_recording')}
                      aria-label={aiRecording ? t('chat.stop_recording') : t('chat.start_recording')}
                    >
                      {aiTranscribing
                        ? <span className="text-xs leading-none">⏳</span>
                        : <span className="text-sm leading-none">🎤</span>}
                    </button>
                  </div>
                  <div className="flex gap-2">
                    {replyMessageId ? (
                      <button onClick={() => handleAiCompose('reply')} disabled={aiLoading || !aiPrompt.trim()}
                        className="px-3 py-1 text-xs bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50">
                        {aiLoading ? t('email.ai_composing') : `✨ ${t('email.ai_compose')} ${t('email.reply')}`}
                      </button>
                    ) : (
                      <button onClick={() => handleAiCompose('compose')} disabled={aiLoading || !aiPrompt.trim()}
                        className="px-3 py-1 text-xs bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:opacity-50">
                        {aiLoading ? t('email.ai_composing') : `✨ ${t('email.ai_compose')}`}
                      </button>
                    )}
                    {composeBody && (
                      <button onClick={() => handleAiCompose('edit')} disabled={aiLoading || !aiPrompt.trim()}
                        className="px-3 py-1 text-xs bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50">
                        {aiLoading ? t('email.ai_composing') : `✨ ${t('email.ai_edit')}`}
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Send Controls */}
            <div className="flex items-center gap-3">
              <button onClick={handleSend}
                disabled={sending || !composeTo || !composeSubject || !composeBody}
                className="px-6 py-2 bg-seva-600 text-white rounded-lg text-sm font-medium hover:bg-seva-700 disabled:opacity-50">
                {sending ? t('email.sending') : t('email.send')}
              </button>
              {sendStatus === 'success' && (
                <span className="text-sm text-green-600 font-medium">{t('email.sent_success')}</span>
              )}
              {sendStatus === 'error' && (
                <span className="text-sm text-red-500">{t('email.send_error')}</span>
              )}
            </div>
          </div>
        </div>
      ) : (
        /* ─── Inbox View ─── */
        <>
          <div className="flex items-center gap-3 flex-wrap">
            <button onClick={startCompose}
              className="px-4 py-1.5 bg-seva-600 text-white rounded-lg text-xs font-medium hover:bg-seva-700">
              + {t('email.compose')}
            </button>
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
                <div key={i} onClick={() => handleOpenEmail(em)}
                  className="bg-white rounded-xl border p-4 cursor-pointer hover:border-seva-300 hover:shadow-sm transition-all">
                  <div className="flex justify-between items-start">
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-gray-900 text-sm truncate">{em.subject || '(no subject)'}</h3>
                      <p className="text-xs text-gray-500 mt-0.5">{em.from_addr}</p>
                      <p className="text-xs text-gray-400">{em.date}</p>
                      {em.preview && <p className="text-sm text-gray-600 mt-2 line-clamp-2">{em.preview}</p>}
                    </div>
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
