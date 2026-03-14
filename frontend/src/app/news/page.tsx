'use client';

import { useState, useEffect, useCallback } from 'react';
import { useTranslation } from '@/lib/i18n';
import { newsAPI } from '@/lib/api';
import { getPreferredSchemeState } from '@/lib/settings';
import FeedControls from '@/components/FeedControls';
import NewsCard from '@/components/NewsCard';
import type { NewsCardData, FeedMeta } from '@/lib/types';

function CardSkeleton() {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 animate-pulse">
      <div className="h-3 bg-gray-200 rounded w-1/3 mb-3" />
      <div className="h-4 bg-gray-200 rounded w-full mb-2" />
      <div className="h-4 bg-gray-200 rounded w-4/5 mb-4" />
      <div className="h-3 bg-gray-100 rounded w-2/3 mb-1" />
      <div className="h-3 bg-gray-100 rounded w-1/2" />
    </div>
  );
}

export default function NewsPage() {
  const { t, locale } = useTranslation();

  const [activeTab, setActiveTab] = useState('news');
  const [activeCategory, setActiveCategory] = useState('top');
  const [displayLang, setDisplayLang] = useState(locale);
  const [displayState, setDisplayState] = useState('');
  const [cards, setCards] = useState<NewsCardData[]>([]);
  const [meta, setMeta] = useState<FeedMeta | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialise state from settings on mount
  useEffect(() => {
    const savedState = getPreferredSchemeState();
    if (savedState) setDisplayState(savedState);
  }, []);

  // Keep displayLang in sync with locale changes
  useEffect(() => {
    setDisplayLang(locale);
  }, [locale]);

  const fetchFeed = useCallback(
    async (lang: string, state: string, category: string, tab: string) => {
      setLoading(true);
      setError(null);
      try {
        const data = await newsAPI.getFeed(lang, state, category, tab);
        setCards(data.cards || []);
        setMeta(data.meta || null);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : t('news.feed_error'));
        setCards([]);
      } finally {
        setLoading(false);
      }
    },
    [],
  );

  // Refetch whenever any filter changes
  useEffect(() => {
    fetchFeed(displayLang, displayState, activeCategory, activeTab);
  }, [displayLang, displayState, activeCategory, activeTab, fetchFeed]);

  const handleTabChange = (tab: string) => {
    setActiveTab(tab);
    // Reset to first category of the new tab
    setActiveCategory(tab === 'seva' ? 'schemes' : 'top');
  };

  const handleRefresh = async () => {
    try {
      await newsAPI.clearCache();
    } catch (e) {
      console.error('Failed to clear news cache:', e);
    }
    fetchFeed(displayLang, displayState, activeCategory, activeTab);
  };

  return (
    <div className="p-4 md:p-6 max-w-7xl mx-auto space-y-5">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">📰 {t('news.title')}</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            {activeTab === 'seva' ? t('news.subtitle_seva') : t('news.subtitle_news')}
          </p>
        </div>
        <button
          onClick={handleRefresh}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-gray-600 border border-gray-200 rounded-lg
            hover:bg-gray-50 disabled:opacity-50 transition-colors"
          title={t('news.refresh')}
        >
          <span className={loading ? 'animate-spin' : ''}>↻</span>
          <span className="hidden sm:inline">{t('news.refresh')}</span>
        </button>
      </div>

      {/* Controls */}
      <FeedControls
        activeTab={activeTab}
        activeCategory={activeCategory}
        displayLang={displayLang}
        displayState={displayState}
        onTabChange={handleTabChange}
        onCategoryChange={setActiveCategory}
        onLangChange={setDisplayLang}
        onStateChange={setDisplayState}
      />

      {/* Fallback note */}
      {!loading && meta?.fallback_used && meta.fallback_note && (
        <div className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 text-sm text-amber-800">
          <span className="flex-shrink-0 mt-0.5">ℹ️</span>
          <span>{meta.fallback_note}</span>
        </div>
      )}

      {/* Cache indicator */}
      {!loading && meta?.cached && (
        <p className="text-xs text-gray-400 text-right -mt-2">Cached results · {t('news.refresh')} to update</p>
      )}

      {/* Error state */}
      {error && !loading && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-center">
          <p className="text-red-700 font-medium mb-2">{t('news.feed_error')}</p>
          <p className="text-sm text-red-500">{error}</p>
          <button
            onClick={handleRefresh}
            className="mt-3 px-4 py-2 bg-red-100 text-red-700 rounded-lg text-sm font-medium hover:bg-red-200"
          >
            {t('news.try_again')}
          </button>
        </div>
      )}

      {/* Loading skeletons */}
      {loading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => <CardSkeleton key={i} />)}
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && cards.length === 0 && (
        <div className="text-center py-16">
          <p className="text-4xl mb-3">📭</p>
          <p className="text-gray-500 font-medium">{t('news.no_results')}</p>
          <p className="text-sm text-gray-400 mt-1">{t('news.try_different')}</p>
        </div>
      )}

      {/* Cards grid */}
      {!loading && cards.length > 0 && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {cards.map((card) => (
            <NewsCard key={card.id} card={card} />
          ))}
        </div>
      )}

      {/* Footer count */}
      {!loading && cards.length > 0 && meta && (
        <p className="text-xs text-center text-gray-400 pb-4">
          {t('news.showing')} {cards.length} {t('news.results')}
          {meta.state !== 'All India' ? ` · ${meta.state}` : ''}
          {meta.cached ? ' · cached' : ' · live'}
        </p>
      )}
    </div>
  );
}
