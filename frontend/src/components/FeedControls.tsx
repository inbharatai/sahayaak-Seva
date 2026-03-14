'use client';

import { useState } from 'react';
import { useTranslation, LANGUAGES } from '@/lib/i18n';

interface FeedControlsProps {
  activeTab: string;
  activeCategory: string;
  displayLang: string;
  displayState: string;
  onTabChange: (tab: string) => void;
  onCategoryChange: (cat: string) => void;
  onLangChange: (lang: string) => void;
  onStateChange: (state: string) => void;
}

const NEWS_CATEGORIES = ['top', 'finance', 'jobs', 'education'] as const;
const SEVA_CATEGORIES = ['schemes', 'notifications', 'welfare', 'recruitment'] as const;

const CATEGORY_KEYS: Record<string, string> = {
  top: 'news.cat_top',
  finance: 'news.cat_finance',
  jobs: 'news.cat_jobs',
  education: 'news.cat_education',
  schemes: 'news.cat_schemes',
  notifications: 'news.cat_notifications',
  welfare: 'news.cat_welfare',
  recruitment: 'news.cat_recruitment',
};

export default function FeedControls({
  activeTab,
  activeCategory,
  displayLang,
  displayState,
  onTabChange,
  onCategoryChange,
  onLangChange,
  onStateChange,
}: FeedControlsProps) {
  const { t } = useTranslation();
  const [showLangPicker, setShowLangPicker] = useState(false);
  const [stateInput, setStateInput] = useState(displayState);

  const categories = activeTab === 'seva' ? SEVA_CATEGORIES : NEWS_CATEGORIES;
  const currentLang = LANGUAGES.find((l) => l.code === displayLang) || LANGUAGES[0];

  const handleStateCommit = () => {
    onStateChange(stateInput.trim());
  };

  return (
    <div className="flex flex-col gap-3 bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
      {/* Row 1: Tab switcher */}
      <div className="flex gap-1 bg-gray-100 rounded-lg p-1 w-fit">
        <button
          onClick={() => onTabChange('news')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-all min-h-[44px] ${
            activeTab === 'news'
              ? 'bg-white text-seva-700 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          📰 {t('news.tab_news')}
        </button>
        <button
          onClick={() => onTabChange('seva')}
          className={`px-4 py-2 rounded-md text-sm font-medium transition-all min-h-[44px] ${
            activeTab === 'seva'
              ? 'bg-white text-seva-700 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          🏛️ {t('news.tab_seva')}
        </button>
      </div>

      {/* Row 2: Language + Region selectors */}
      <div className="flex flex-wrap gap-2 items-center">
        {/* Language pill */}
        <div className="relative">
          <button
            onClick={() => setShowLangPicker((v) => !v)}
            className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 min-h-[44px]
              text-sm font-medium text-gray-700 hover:bg-gray-100 transition-colors"
          >
            🌐 {currentLang.nativeName}
            <span className="text-gray-400 text-xs ml-1">▾</span>
          </button>
          {showLangPicker && (
            <div className="absolute top-full left-0 mt-1 z-50 bg-white border border-gray-200 rounded-xl shadow-lg
              py-1 min-w-[180px] max-h-72 overflow-y-auto">
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  onClick={() => {
                    onLangChange(lang.code);
                    setShowLangPicker(false);
                  }}
                  className={`w-full text-left px-4 py-2 text-sm hover:bg-gray-50 flex items-center justify-between ${
                    lang.code === displayLang ? 'text-seva-700 font-medium bg-seva-50' : 'text-gray-700'
                  }`}
                >
                  <span>{lang.nativeName}</span>
                  <span className="text-xs text-gray-400 ml-2">{lang.name}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* State input */}
        <div className="flex items-center gap-1">
          <span className="text-sm text-gray-500">📍</span>
          <input
            type="text"
            value={stateInput}
            onChange={(e) => setStateInput(e.target.value)}
            onBlur={handleStateCommit}
            onKeyDown={(e) => e.key === 'Enter' && handleStateCommit()}
            placeholder={t('news.region_all')}
            className="w-36 px-2 py-2 text-base border border-gray-200 rounded-lg bg-gray-50 min-h-[44px]
              focus:outline-none focus:ring-2 focus:ring-seva-300 text-gray-700 placeholder-gray-400"
          />
          {stateInput && (
            <button
              onClick={() => { setStateInput(''); onStateChange(''); }}
              className="text-gray-400 hover:text-gray-600 text-xs p-2 min-w-[44px] min-h-[44px]"
              aria-label="Clear state"
            >
              ✕
            </button>
          )}
        </div>
      </div>

      {/* Row 3: Category tabs */}
      <div className="flex flex-wrap gap-1.5">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => onCategoryChange(cat)}
            className={`px-3 py-2 rounded-full text-xs font-medium transition-all border min-h-[44px] ${
              activeCategory === cat
                ? 'bg-seva-600 text-white border-seva-600'
                : 'bg-white text-gray-600 border-gray-200 hover:border-seva-300 hover:text-seva-700'
            }`}
          >
            {t(CATEGORY_KEYS[cat])}
          </button>
        ))}
      </div>

      {/* Row 4: Routing summary bar */}
      <p className="text-xs text-gray-400">
        {t('news.language_priority')}: <span className="text-gray-600 font-medium">{currentLang.nativeName}</span>
        {' · '}
        {t('news.region_priority')}: <span className="text-gray-600 font-medium">{displayState || t('news.region_all')}</span>
        {' · '}
        <span className="text-green-700 font-medium">{t('news.official_first')}</span>
      </p>
    </div>
  );
}
