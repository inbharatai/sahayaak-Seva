'use client';

import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { chatAPI, voiceAPI, translationAPI, notesAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import { getLanguageQualityMode } from '@/lib/settings';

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
  const [ttsLoading, setTtsLoading] = useState<number | null>(null);
  const [ttsPlaying, setTtsPlaying] = useState<number | null>(null);
  const ttsAudioRef = useRef<HTMLAudioElement | null>(null);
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

  async function sendMessage() {
    if (!input.trim() || loading) return;
    const userMsg: Message = { role: 'user', content: input.trim(), timestamp: new Date() };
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
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => chunksRef.current.push(e.data);
      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        const file = new File([blob], 'recording.webm', { type: 'audio/webm' });
        stream.getTracks().forEach(t => t.stop());

        setLoading(true);
        try {
          const res = await voiceAPI.ask(file);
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
      alert(t('chat.error_mic'));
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
      alert(t('chat.saved'));
    } catch (e) {
      console.error('Failed to save note:', e);
      alert(t('chat.error_save_note'));
    }
  }

  function stopTts() {
    if (ttsAudioRef.current) {
      ttsAudioRef.current.pause();
      ttsAudioRef.current.currentTime = 0;
      ttsAudioRef.current = null;
    }
    setTtsPlaying(null);
    setTtsLoading(null);
  }

  async function speakMessage(text: string, index: number) {
    // If already playing this message, stop it
    if (ttsPlaying === index) {
      stopTts();
      return;
    }
    // Stop any currently playing audio
    stopTts();
    setTtsLoading(index);
    try {
      const res = await voiceAPI.speak(text, locale || 'en') as { audio_base64?: string; format?: string; error?: string };
      if (res.audio_base64) {
        const audioSrc = `data:audio/${res.format || 'mp3'};base64,${res.audio_base64}`;
        const audio = new Audio(audioSrc);
        ttsAudioRef.current = audio;
        audio.onended = () => { setTtsPlaying(null); ttsAudioRef.current = null; };
        audio.onerror = () => { setTtsPlaying(null); ttsAudioRef.current = null; };
        setTtsLoading(null);
        setTtsPlaying(index);
        audio.play();
      } else if (res.error) {
        console.warn('TTS error:', res.error);
        setTtsLoading(null);
      }
    } catch (e) {
      console.error('TTS failed:', e);
      setTtsLoading(null);
    }
  }

  return (
    <div className="max-w-4xl mx-auto flex flex-col" style={{ height: 'calc(100dvh - 120px)' }}>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('chat.title')}</h1>
          <p className="text-gray-500 text-sm">{t('chat.subtitle')}</p>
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
        <div className="bg-white rounded-xl border p-4 mb-4 space-y-3">
          <h3 className="font-medium text-gray-800">{t('chat.translation')}</h3>
          <textarea
            value={translateText}
            onChange={(e) => setTranslateText(e.target.value)}
            placeholder={t('chat.enter_text')}
            className="w-full border rounded-lg p-2 text-sm resize-none h-20"
          />
          <div className="flex gap-2 items-center">
            <select
              value={targetLang}
              onChange={(e) => setTargetLang(e.target.value)}
              className="border rounded-lg px-2 py-1.5 text-sm"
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
            <div className="bg-gray-50 rounded-lg p-3 text-sm">{translatedResult}</div>
          )}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 bg-white rounded-xl border overflow-y-auto p-4 space-y-4 scrollbar-thin">
        {messages.length === 0 && (
          <div className="text-center text-gray-400 py-12">
            <div className="text-5xl mb-3">🙏</div>
            <p className="text-lg font-medium">{t('chat.greeting')}</p>
            <p className="text-sm mt-1">{t('chat.greeting_sub')}</p>
            <div className="flex flex-wrap justify-center gap-2 mt-4">
              {[t('chat.suggestion1'), t('chat.suggestion2'), t('chat.suggestion3'), t('chat.suggestion4')].map(q => (
                <button
                  key={q}
                  onClick={() => { setInput(q); }}
                  className="px-3 py-1.5 bg-gray-100 text-gray-600 rounded-full text-xs hover:bg-gray-200"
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
                : 'bg-gray-100 text-gray-800 rounded-bl-md'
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
                    onClick={() => speakMessage(msg.content, i)}
                    disabled={ttsLoading === i && ttsPlaying !== i}
                    className={`text-xs min-h-[44px] flex items-center ${ttsPlaying === i ? 'text-red-500 hover:text-red-700' : 'text-gray-400 hover:text-gray-600'}`}
                  >
                    {ttsLoading === i ? '⏳' : ttsPlaying === i ? '⏹️' : '🔊'} {ttsPlaying === i ? (t('chat.stop_audio') || 'Stop') : (t('chat.read_aloud') || 'Read Aloud')}
                  </button>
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
            <div className="bg-gray-100 rounded-2xl px-4 py-3 rounded-bl-md">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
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
          className="flex-1 border rounded-xl px-4 py-3 text-base focus:outline-none focus:ring-2 focus:ring-seva-500"
          disabled={loading}
        />
        <button
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          className="px-5 py-3 bg-seva-500 text-white rounded-xl font-medium hover:bg-seva-600 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {t('chat.send')}
        </button>
      </div>
    </div>
  );
}
