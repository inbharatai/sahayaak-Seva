'use client';

import { useState, useEffect } from 'react';
import { schemesAPI } from '@/lib/api';
import { useTranslation } from '@/lib/i18n';
import { getPreferredSchemeState } from '@/lib/settings';
import ReactMarkdown from 'react-markdown';
import SpeakButton from '@/components/SpeakButton';
import ShareSheet from '@/components/ShareSheet';

export default function SchemesPage() {
  const [selected, setSelected] = useState<string | null>(null);
  const [info, setInfo] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [customQuery, setCustomQuery] = useState('');
  const [state, setState] = useState('');
  const { t, locale } = useTranslation();
  const [shareText, setShareText] = useState('');

  useEffect(() => {
    setState(getPreferredSchemeState());
  }, []);

  const schemeCards = [
    { id: 'poshan', name: t('schemes.poshan'), desc: t('schemes.poshan_desc'), icon: '🍎', color: 'bg-green-50 border-green-200' },
    { id: 'pmmvy', name: t('schemes.pmmvy'), desc: t('schemes.pmmvy_desc'), icon: '🤰', color: 'bg-pink-50 border-pink-200' },
    { id: 'jsy', name: t('schemes.jsy'), desc: t('schemes.jsy_desc'), icon: '🏥', color: 'bg-blue-50 border-blue-200' },
    { id: 'pmay', name: t('schemes.pmay'), desc: t('schemes.pmay_desc'), icon: '🏠', color: 'bg-orange-50 border-orange-200' },
    { id: 'icds', name: t('schemes.icds'), desc: t('schemes.icds_desc'), icon: '👶', color: 'bg-purple-50 border-purple-200' },
    { id: 'jssk', name: t('schemes.jssk'), desc: t('schemes.jssk_desc'), icon: '💊', color: 'bg-teal-50 border-teal-200' },
  ];

  async function loadScheme(id: string) {
    setSelected(id);
    setLoading(true);
    try {
      const data = await schemesAPI.getById(id);
      setInfo(data.information);
    } catch (e) {
      console.error('Failed to load scheme:', e);
      setInfo(t('schemes.error_load'));
    } finally {
      setLoading(false);
    }
  }

  async function handleCustomQuery() {
    if (!customQuery.trim()) return;
    setSelected(null);
    setLoading(true);
    try {
      const data = await schemesAPI.getInfo(undefined, customQuery, state);
      setInfo(data.information);
    } catch (e) {
      console.error('Failed to query scheme:', e);
      setInfo(t('schemes.error_query'));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">🏛️ {t('schemes.title')}</h1>
        <p className="text-gray-500 text-sm">{t('schemes.subtitle')}</p>
      </div>

      {/* Custom Query */}
      <div className="bg-white rounded-xl border p-4">
        <h3 className="text-sm font-medium text-gray-700 mb-2">{t('schemes.ask_about')}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2 mb-2">
          <input
            type="text"
            value={state}
            onChange={e => setState(e.target.value)}
            placeholder={t('settings.state_placeholder')}
            className="md:col-span-1 border rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="text"
            value={customQuery}
            onChange={e => setCustomQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleCustomQuery()}
            placeholder={t('schemes.ask_placeholder')}
            className="md:col-span-3 border rounded-lg px-3 py-2 text-sm"
          />
        </div>
        <div className="flex flex-wrap gap-2 items-center">
          <span className="text-xs text-gray-500 flex-shrink-0">
            {state ? `${t('schemes.state_filter')}: ${state}` : `${t('schemes.state_filter')}: ${t('schemes.india_wide')}`}
          </span>
          <button onClick={handleCustomQuery}
            className="px-4 py-2 bg-seva-500 text-white rounded-lg text-sm font-medium hover:bg-seva-600 min-h-[44px]">
            {t('schemes.ask_ai')}
          </button>
        </div>
      </div>

      {/* Scheme Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
        {schemeCards.map(scheme => (
          <button
            key={scheme.id}
            onClick={() => loadScheme(scheme.id)}
            className={`${scheme.color} border rounded-xl p-4 text-left card-hover ${selected === scheme.id ? 'ring-2 ring-seva-500' : ''}`}
          >
            <div className="text-2xl mb-2">{scheme.icon}</div>
            <div className="font-medium text-gray-800 text-sm">{scheme.name}</div>
            <div className="text-xs text-gray-500 mt-0.5">{scheme.desc}</div>
          </button>
        ))}
      </div>

      {loading && (
        <div className="flex justify-center py-8">
          <div className="animate-spin w-8 h-8 border-4 border-seva-500 border-t-transparent rounded-full" />
        </div>
      )}

      {info && !loading && (
        <div className="bg-white rounded-xl border p-6">
          <div className="flex justify-end gap-2 mb-2">
            <SpeakButton text={info} lang={locale} />
            <button onClick={() => setShareText(info)} className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-md bg-gray-100 text-gray-600 hover:bg-gray-200">📤</button>
          </div>
          <div className="prose prose-sm max-w-none text-gray-700">
            <ReactMarkdown>{info}</ReactMarkdown>
          </div>
        </div>
      )}

      <ShareSheet isOpen={!!shareText} onClose={() => setShareText('')} text={shareText} title={t('schemes.title')} />

      {!info && !loading && (
        <div className="text-center py-12 text-gray-400">
          <div className="text-5xl mb-3">🏛️</div>
          <p>{t('schemes.select_scheme')}</p>
        </div>
      )}
    </div>
  );
}
