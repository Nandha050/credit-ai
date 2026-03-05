import React from 'react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

const sentimentConfig = {
  positive: { icon: TrendingUp, color: 'text-green-600', bg: 'bg-green-50' },
  negative: { icon: TrendingDown, color: 'text-red-600', bg: 'bg-red-50' },
  neutral: { icon: Minus, color: 'text-gray-600', bg: 'bg-gray-50' },
};

export default function NewsSentiment({ articles }) {
  if (!articles || articles.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow p-6">
        <h3 className="text-lg font-semibold text-gray-800 mb-2">News Sentiment</h3>
        <p className="text-sm text-gray-500">No news articles found.</p>
      </div>
    );
  }

  const counts = { positive: 0, negative: 0, neutral: 0 };
  articles.forEach((a) => {
    const s = a.sentiment || 'neutral';
    counts[s] = (counts[s] || 0) + 1;
  });

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <h3 className="text-lg font-semibold text-gray-800 mb-4">News Sentiment</h3>

      {/* Summary chips */}
      <div className="flex gap-3 mb-4">
        {Object.entries(counts).map(([key, count]) => {
          const cfg = sentimentConfig[key];
          const Icon = cfg.icon;
          return (
            <div key={key} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full ${cfg.bg}`}>
              <Icon className={`w-4 h-4 ${cfg.color}`} />
              <span className={`text-sm font-medium ${cfg.color}`}>
                {count} {key}
              </span>
            </div>
          );
        })}
      </div>

      {/* Article list */}
      <div className="space-y-2 max-h-60 overflow-y-auto">
        {articles.slice(0, 10).map((art, idx) => {
          const s = art.sentiment || 'neutral';
          const cfg = sentimentConfig[s];
          const Icon = cfg.icon;

          return (
            <div key={idx} className="flex items-start gap-2 p-2 rounded-lg hover:bg-gray-50">
              <Icon className={`w-4 h-4 mt-0.5 ${cfg.color}`} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-800 truncate">{art.title}</p>
                <p className="text-xs text-gray-500">{art.source}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
