'use client';

import { useTranslation } from '@/lib/i18n';

interface NewsCardData {
  id: string;
  title_original: string;
  snippet_original: string;
  source_name: string;
  source_url: string;
  source_type: string;
  state_relevance: string;
  category: string;
  published_at: string;
  is_translated_summary: boolean;
  official_score: number;
  trust_score: number;
  badges: string[];
  image_url?: string | null;
}

const BADGE_STYLES: Record<string, string> = {
  Official: 'bg-green-100 text-green-800 border border-green-200',
  'Public Broadcaster': 'bg-blue-100 text-blue-800 border border-blue-200',
  Breaking: 'bg-red-100 text-red-800 border border-red-200',
  Translated: 'bg-purple-100 text-purple-800 border border-purple-200',
  Policy: 'bg-indigo-100 text-indigo-800 border border-indigo-200',
  Scheme: 'bg-teal-100 text-teal-800 border border-teal-200',
  Notification: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
  Welfare: 'bg-pink-100 text-pink-800 border border-pink-200',
  Recruitment: 'bg-orange-100 text-orange-800 border border-orange-200',
  India: 'bg-gray-100 text-gray-600 border border-gray-200',
};

function getBadgeStyle(badge: string): string {
  return BADGE_STYLES[badge] || 'bg-orange-100 text-orange-700 border border-orange-200';
}

export default function NewsCard({ card }: { card: NewsCardData }) {
  const { t } = useTranslation();
  const isOfficial = card.source_type === 'official';

  return (
    <div
      className={`flex flex-col bg-white rounded-xl shadow-sm border overflow-hidden hover:shadow-md transition-shadow
        ${isOfficial ? 'border-l-4 border-l-green-500 border-gray-200' : 'border-gray-200'}`}
    >
      {/* Image strip */}
      {card.image_url && (
        <div className="h-36 w-full overflow-hidden bg-gray-100 flex-shrink-0">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={card.image_url}
            alt=""
            className="w-full h-full object-cover"
            loading="lazy"
            onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = 'none'; }}
          />
        </div>
      )}

      <div className="flex flex-col flex-1 p-4 gap-2">
        {/* Badges */}
        {card.badges.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {card.badges.map((badge) => (
              <span
                key={badge}
                className={`text-xs font-medium px-2 py-0.5 rounded-full ${getBadgeStyle(badge)}`}
              >
                {badge}
              </span>
            ))}
          </div>
        )}

        {/* Title */}
        <h3 className="text-sm font-semibold text-gray-900 line-clamp-2 leading-snug">
          {card.title_original}
        </h3>

        {/* Snippet */}
        {card.snippet_original && (
          <p className="text-xs text-gray-500 line-clamp-3 leading-relaxed flex-1">
            {card.snippet_original}
          </p>
        )}

        {/* Footer */}
        <div className="flex items-center justify-between pt-1 mt-auto">
          <div className="flex items-center gap-1.5 min-w-0 overflow-hidden">
            <span className="text-xs font-medium text-gray-600 truncate">
              {card.source_name}
            </span>
            {card.published_at && (
              <>
                <span className="text-gray-300">·</span>
                <span className="text-xs text-gray-400 flex-shrink-0">{card.published_at}</span>
              </>
            )}
          </div>
          {card.source_url && (
            <a
              href={card.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs text-seva-600 hover:text-seva-800 font-medium flex-shrink-0 ml-2"
            >
              {t('news.read_more')} →
            </a>
          )}
        </div>
      </div>
    </div>
  );
}
