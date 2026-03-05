import React from 'react';
import { AlertTriangle, CheckCircle, AlertCircle, XCircle } from 'lucide-react';

const impactConfig = {
  low: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50', border: 'border-green-200' },
  medium: { icon: AlertCircle, color: 'text-yellow-600', bg: 'bg-yellow-50', border: 'border-yellow-200' },
  high: { icon: AlertTriangle, color: 'text-orange-600', bg: 'bg-orange-50', border: 'border-orange-200' },
  critical: { icon: XCircle, color: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200' },
};

export default function LitigationCard({ cases }) {
  if (!cases || cases.length === 0) {
    return (
      <div className="bg-white rounded-xl shadow p-6">
        <h3 className="text-lg font-semibold text-gray-800 mb-2">Litigation Alerts</h3>
        <p className="text-sm text-gray-500">No litigation cases found.</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <h3 className="text-lg font-semibold text-gray-800 mb-4">
        Litigation Alerts ({cases.length})
      </h3>
      <div className="space-y-3 max-h-80 overflow-y-auto">
        {cases.map((c, idx) => {
          const impact = c.risk_impact || 'medium';
          const cfg = impactConfig[impact] || impactConfig.medium;
          const Icon = cfg.icon;

          return (
            <div
              key={idx}
              className={`flex items-start gap-3 p-3 rounded-lg border ${cfg.bg} ${cfg.border}`}
            >
              <Icon className={`w-5 h-5 mt-0.5 ${cfg.color}`} />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className={`text-xs font-semibold uppercase ${cfg.color}`}>{impact}</span>
                  {c.case_type && (
                    <span className="text-xs bg-gray-200 text-gray-700 px-2 py-0.5 rounded">
                      {c.case_type}
                    </span>
                  )}
                </div>
                <p className="text-sm text-gray-700 line-clamp-2">
                  {c.summary || 'No summary available'}
                </p>
                {c.source_url && (
                  <a
                    href={c.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-primary-600 hover:underline mt-1 inline-block"
                  >
                    View source →
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
