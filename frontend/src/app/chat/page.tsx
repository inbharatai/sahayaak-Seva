'use client';

import Image from 'next/image';
import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { chatAPI, voiceAPI, translationAPI, notesAPI } from '@/lib/api';
import { getAudioExtension, getBestMimeType } from '@/hooks/useAudioRecorder';
import { useTranslation } from '@/lib/i18n';
import { getLanguageQualityMode } from '@/lib/settings';
import { getSupportedTranscriptionLanguage } from '@/lib/transcription';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [recording, setRecording] = useState(false);
  const [showTranslate, setShowTranslate] = useState(false);
  const [translateText, setTranslateText] = useState('');
  const [targetLang, setTargetLang] = useState('hi');
  const [translatedResult, setTranslatedResult] = useState('');
  const { t, locale } = useTranslation();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function sendMessage(text?: string) {
    const messageText = (text ?? input).trim();
    if (!messageText || loading) return;
    const userMsg: Message = { role: 'user', content: messageText, timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await chatAPI.send(userMsg.content);
      setMessages(prev => [...prev, { role: 'assistant', content: res.response, timestamp: new Date() }]);
    } catch (e: unknown) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: t('chat.error_backend'),
        timestamp: new Date()
      }]);
    } finally {
      setLoading(false);
    }
  }

  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = getBestMimeType();
      const mediaRecorder = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => chunksRef.current.push(e.data);
      mediaRecorder.onstop = async () => {
        const recordedMimeType = mediaRecorder.mimeType || mimeType || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type: recordedMimeType });
        const ext = getAudioExtension(recordedMimeType);
        const file = new File([blob], `recording-${Date.now()}.${ext}`, { type: recordedMimeType });
        stream.getTracks().forEach(t => t.stop());

        setLoading(true);
        try {
          const res = await voiceAPI.ask(file, { language: getSupportedTranscriptionLanguage(locale) });
          if (res.question) {
            setMessages(prev => [
              ...prev,
              { role: 'user', content: `🎤 ${res.question}`, timestamp: new Date() },
              { role: 'assistant', content: res.answer, timestamp: new Date() }
            ]);
          }
        } catch (e) {
          console.error('Voice transcription failed:', e);
          setMessages(prev => [...prev, {
            role: 'assistant',
            content: t('chat.voice_failed'),
            timestamp: new Date()
          }]);
        } finally {
          setLoading(false);
        }
      };

      mediaRecorder.start();
      setRecording(true);
    } catch (e) {
      console.error('Microphone access failed:', e);
      setMessages(prev => [...prev, { role: 'assistant', content: `⚠️ ${t('chat.error_mic')}`, timestamp: new Date() }]);
    }
  }

  function stopRecording() {
    mediaRecorderRef.current?.stop();
    setRecording(false);
  }

  async function handleTranslate() {
    if (!translateText.trim()) return;
    try {
      const res = await translationAPI.translate(translateText, targetLang, 'auto', getLanguageQualityMode());
      setTranslatedResult(res.translated_text);
    } catch (e) {
      console.error('Translation failed:', e);
      setTranslatedResult(t('chat.error_translate'));
    }
  }

  async function saveAsNote(content: string) {
    try {
      await notesAPI.create({
        title: `Chat note - ${new Date().toLocaleDateString()}`,
        content,
        category: 'chat'
      });
      setMessages(prev => [...prev, { role: 'assistant', content: `✅ ${t('chat.saved')}`, timestamp: new Date() }]);
    } catch (e) {
      console.error('Failed to save note:', e);
      setMessages(prev => [...prev, { role: 'assistant', content: `⚠️ ${t('chat.error_save_note')}`, timestamp: new Date() }]);
    }
  }

  return (
    <div className="max-w-4xl mx-auto flex flex-col" style={{ height: 'calc(100% - 16px)' }}>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-gray-100">{t('chat.title')}</h1>
          <p className="text-gray-500 dark:text-gray-400 text-sm">{t('chat.subtitle')}</p>
        </div>
        <button
          onClick={() => setShowTranslate(!showTranslate)}
          className="px-3 py-2.5 bg-seva-100 text-seva-700 rounded-lg text-sm font-medium hover:bg-seva-200 min-h-[44px] flex items-center"
        >
          🌐 {t('chat.translate')}
        </button>
      </div>

      {/* Translation Panel */}
      {showTranslate && (
        <div className="bg-white dark:bg-gray-900 rounded-xl border dark:border-gray-700 p-4 mb-4 space-y-3">
          <h3 className="font-medium text-gray-800 dark:text-gray-200">{t('chat.translation')}</h3>
          <textarea
            value={translateText}
            onChange={(e) => setTranslateText(e.target.value)}
            placeholder={t('chat.enter_text')}
            className="w-full border dark:border-gray-600 rounded-lg p-2 text-sm resize-none h-20 bg-white dark:bg-gray-800 dark:text-gray-100"
          />
          <div className="flex gap-2 items-center">
            <select
              value={targetLang}
              onChange={(e) => setTargetLang(e.target.value)}
              className="border dark:border-gray-600 rounded-lg px-2 py-1.5 text-sm bg-white dark:bg-gray-800 dark:text-gray-100"
            >
              <option value="hi">हिंदी</option>
              <option value="en">English</option>
              <option value="ta">தமிழ்</option>
              <option value="te">తెలుగు</option>
              <option value="kn">ಕನ್ನಡ</option>
              <option value="mr">मराठी</option>
              <option value="bn">বাংলা</option>
              <option value="gu">ગુજરાતી</option>
              <option value="ml">മലയാളം</option>
              <option value="pa">ਪੰਜਾਬੀ</option>
              <option value="or">ଓଡ଼ିଆ</option>
              <option value="as">অসমীয়া</option>
            </select>
            <button onClick={handleTranslate} className="px-3 py-1.5 bg-seva-500 text-white rounded-lg text-sm hover:bg-seva-600">
              {t('chat.translate')}
            </button>
          </div>
          {translatedResult && (
            <div className="bg-gray-50 dark:bg-gray-800 dark:text-gray-200 rounded-lg p-3 text-sm">{translatedResult}</div>
          )}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 bg-white dark:bg-gray-900 rounded-xl border dark:border-gray-700 overflow-y-auto p-4 space-y-4 scrollbar-thin">
        {messages.length === 0 && (
          <div className="text-center text-gray-400 py-12">
            <Image src="/icons/logo-192.png" alt="" width={48} height={48} className="rounded-xl mx-auto mb-3" />
            <p className="text-lg font-medium">{t('chat.greeting')}</p>
            <p className="text-sm mt-1">{t('chat.greeting_sub')}</p>
            <div className="flex flex-wrap justify-center gap-2 mt-4">
              {[t('chat.suggestion1'), t('chat.suggestion2'), t('chat.suggestion3'), t('chat.suggestion4')].map(q => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  className="px-3 py-1.5 bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300 rounded-full text-xs hover:bg-gray-200 dark:hover:bg-gray-700"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={`${msg.role}-${i}-${msg.timestamp.getTime()}`} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[85%] sm:max-w-[80%] rounded-2xl px-4 py-2.5 ${
              msg.role === 'user'
                ? 'bg-seva-500 text-white rounded-br-md'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-200 rounded-bl-md'
            }`}>
              <div className="text-sm whitespace-pre-wrap prose prose-sm max-w-none">
                {msg.role === 'assistant' ? (
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                ) : (
                  msg.content
                )}
              </div>
              <div className={`text-xs mt-1 ${msg.role === 'user' ? 'text-seva-100' : 'text-gray-400'}`}>
                {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </div>
              {msg.role === 'assistant' && (
                <div className="flex items-center gap-2 mt-1">
                  <button
                    onClick={() => saveAsNote(msg.content)}
                    className="text-xs text-gray-400 hover:text-gray-600 min-h-[44px] flex items-center"
                  >
                    📌 {t('chat.save_note')}
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 dark:bg-gray-800 rounded-2xl px-4 py-3 rounded-bl-md">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                <span className="w-2 h-2 bg-gray-400 dark:bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="mt-3 flex gap-2">
        <button
          onClick={recording ? stopRecording : startRecording}
          className={`p-3 rounded-xl font-medium transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center ${
            recording
              ? 'bg-red-500 text-white animate-pulse'
              : 'bg-gray-200 text-gray-600 hover:bg-gray-300'
          }`}
          title={recording ? t('chat.stop_recording') : t('chat.start_recording')}
          aria-label={recording ? t('chat.stop_recording') : t('chat.start_recording')}
        >
          🎤
        </button>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
          placeholder={t('chat.placeholder')}
          className="flex-1 border dark:border-gray-600 rounded-xl px-4 py-3 text-base bg-white dark:bg-gray-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-seva-500"
          disabled={loading}
        />
        <button
          onClick={() => sendMessage()}
          disabled={loading || !input.trim()}
          className="px-5 py-3 bg-seva-500 text-white rounded-xl font-medium hover:bg-seva-600 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {t('chat.send')}
        </button>
      </div>
    </div>
  );
}
