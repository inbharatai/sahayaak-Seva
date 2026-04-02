'use client';

import { useState, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { nutritionAPI, voiceAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import type { QuickGuide } from '@/lib/types';

export default function NutritionPage() {
  const [selected, setSelected] = useState<string | null>(null);
  const [vegetarian, setVegetarian] = useState(false);
  const [advice, setAdvice] = useState<string>('');
  const [quickGuide, setQuickGuide] = useState<QuickGuide | null>(null);
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<'quick' | 'ai'>('quick');
  const [ttsLoading, setTtsLoading] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const { t, locale } = useTranslation();

  const categories = [
    { id: 'infant', name: t('nutrition.infant'), icon: '👶', color: 'bg-blue-50 border-blue-200' },
    { id: 'toddler', name: t('nutrition.toddler'), icon: '🧒', color: 'bg-green-50 border-green-200' },
    { id: 'pregnant', name: t('nutrition.pregnant'), icon: '🤰', color: 'bg-pink-50 border-pink-200' },
    { id: 'lactating', name: t('nutrition.lactating'), icon: '🤱', color: 'bg-purple-50 border-purple-200' },
  ];

  async function loadQuickGuide(cat: string) {
    setSelected(cat);
    setLoading(true);
    try {
      const data = await nutritionAPI.quickGuide(cat);
      setQuickGuide(data);
      setAdvice('');
    } catch (e) {
      console.error('Failed to load quick guide:', e);
      setQuickGuide(null);
    } finally {
      setLoading(false);
    }
  }

  async function loadAIAdvice(cat: string) {
    setSelected(cat);
    setLoading(true);
    try {
      const data = await nutritionAPI.getAdvice(cat, vegetarian, locale);
      setAdvice(data.advice);
      setQuickGuide(null);
    } catch (e) {
      console.error('Failed to get AI advice:', e);
      setAdvice(t('nutrition.error_ai'));
    } finally {
      setLoading(false);
    }
  }

  async function handleReadAloud() {
    if (!advice || ttsLoading) return;
    setTtsLoading(true);
    try {
      const data = await voiceAPI.speak(advice, locale) as { audio_base64: string; format: string };
      const audioBytes = Uint8Array.from(atob(data.audio_base64), c => c.charCodeAt(0));
      const blob = new Blob([audioBytes], { type: `audio/${data.format || 'mp3'}` });
      const url = URL.createObjectURL(blob);
      if (audioRef.current) {
        audioRef.current.pause();
        URL.revokeObjectURL(audioRef.current.src);
      }
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.play();
    } catch (e) {
      console.error('TTS failed:', e);
    } finally {
      setTtsLoading(false);
    }
  }

  function handleSelect(cat: string) {
    if (mode === 'quick') loadQuickGuide(cat);
    else loadAIAdvice(cat);
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">🥗 {t('nutrition.title')}</h1>
          <p className="text-gray-500 text-sm">{t('nutrition.subtitle')}</p>
        </div>
        <div className="flex gap-2 items-center">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={vegetarian} onChange={e => setVegetarian(e.target.checked)}
              className="rounded text-seva-500" />
            🥬 {t('nutrition.vegetarian')}
          </label>
          <div className="flex bg-gray-100 rounded-lg p-0.5">
            <button onClick={() => setMode('quick')}
              className={`px-3 py-1 rounded-md text-sm ${mode === 'quick' ? 'bg-white shadow text-seva-700 font-medium' : 'text-gray-500'}`}>
              {t('nutrition.quick_guide')}
            </button>
            <button onClick={() => setMode('ai')}
              className={`px-3 py-1 rounded-md text-sm ${mode === 'ai' ? 'bg-white shadow text-seva-700 font-medium' : 'text-gray-500'}`}>
              {t('nutrition.ai_advice')}
            </button>
          </div>
        </div>
      </div>

      {/* Category Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {categories.map(cat => (
          <button
            key={cat.id}
            onClick={() => handleSelect(cat.id)}
            className={`${cat.color} border rounded-xl p-4 text-center card-hover ${selected === cat.id ? 'ring-2 ring-seva-500' : ''}`}
          >
            <div className="text-3xl mb-2">{cat.icon}</div>
            <div className="text-sm font-medium text-gray-700">{cat.name}</div>
          </button>
        ))}
      </div>

      {loading && (
        <div className="flex justify-center py-8">
          <div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full" />
        </div>
      )}

      {/* Quick Guide */}
      {quickGuide && !loading && (
        <div className="bg-white rounded-xl border p-6 space-y-4">
          <h2 className="text-lg font-semibold text-gray-800">{quickGuide.title}</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-red-50 rounded-lg p-4">
              <h3 className="font-medium text-red-800 mb-2">🥩 {t('nutrition.protein_foods')}</h3>
              <ul className="text-sm text-red-700 space-y-1">
                {quickGuide.protein_foods?.map((f: string, i: number) => <li key={`protein-${f}`}>• {f}</li>)}
              </ul>
            </div>
            <div className="bg-orange-50 rounded-lg p-4">
              <h3 className="font-medium text-orange-800 mb-2">🩸 {t('nutrition.iron_foods')}</h3>
              <ul className="text-sm text-orange-700 space-y-1">
                {quickGuide.iron_foods?.map((f: string, i: number) => <li key={`iron-${f}`}>• {f}</li>)}
              </ul>
            </div>
            <div className="bg-yellow-50 rounded-lg p-4">
              <h3 className="font-medium text-yellow-800 mb-2">🍊 {t('nutrition.vitamin_c')}</h3>
              <ul className="text-sm text-yellow-700 space-y-1">
                {quickGuide.vitamin_c_foods?.map((f: string, i: number) => <li key={`vitc-${f}`}>• {f}</li>)}
              </ul>
            </div>
            <div className="bg-green-50 rounded-lg p-4">
              <h3 className="font-medium text-green-800 mb-2">🥬 {t('nutrition.veg_alt')}</h3>
              <ul className="text-sm text-green-700 space-y-1">
                {quickGuide.vegetarian_alternatives?.map((f: string, i: number) => <li key={`veg-${f}`}>• {f}</li>)}
              </ul>
            </div>
          </div>

          {quickGuide.meal_schedule && (
            <div className="bg-blue-50 rounded-lg p-4">
              <h3 className="font-medium text-blue-800 mb-1">📅 {t('nutrition.meal_schedule')}</h3>
              <p className="text-sm text-blue-700">{quickGuide.meal_schedule}</p>
            </div>
          )}

          {quickGuide.avoid && quickGuide.avoid.length > 0 && (
            <div className="bg-gray-50 rounded-lg p-4">
              <h3 className="font-medium text-gray-800 mb-1">⚠️ {t('nutrition.foods_to_avoid')}</h3>
              <ul className="text-sm text-gray-600 space-y-1">
                {quickGuide.avoid.map((f: string, i: number) => <li key={`avoid-${f}`}>• {f}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* AI Advice */}
      {advice && !loading && (
        <div className="bg-white rounded-xl border p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-gray-800">🤖 {t('nutrition.ai_nutrition')}</h2>
            <button
              onClick={handleReadAloud}
              disabled={ttsLoading}
              className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg bg-seva-50 text-seva-700 hover:bg-seva-100 disabled:opacity-50 transition-colors"
            >
              {ttsLoading ? (
                <span className="animate-spin inline-block w-4 h-4 border-2 border-seva-500 border-t-transparent rounded-full" />
              ) : (
                <span>🔊</span>
              )}
              {ttsLoading ? t('nutrition.reading_aloud') : t('nutrition.read_aloud')}
            </button>
          </div>
          <div className="prose prose-sm max-w-none text-gray-700">
            <ReactMarkdown>{advice}</ReactMarkdown>
          </div>
        </div>
      )}

      {!selected && !loading && (
        <div className="text-center py-12 text-gray-400">
          <div className="text-5xl mb-3">🥗</div>
          <p>{t('nutrition.select_category')}</p>
        </div>
      )}
    </div>
  );
}
