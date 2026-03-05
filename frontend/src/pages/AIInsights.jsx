import React, { useState } from 'react';
import { Brain, AlertTriangle, TrendingDown, TrendingUp, Info } from 'lucide-react';

const demoInsights = [
  {
    type: 'risk',
    title: 'Revenue Concentration Risk',
    detail: 'Top 3 customers account for 62% of revenue. Loss of any major customer could significantly impact cash flows.',
    severity: 'high',
  },
  {
    type: 'positive',
    title: 'Strong Debt Service Capacity',
    detail: 'Interest coverage ratio of 3.2x indicates comfortable ability to service debt obligations. EBITDA has grown consistently over 4 years.',
    severity: 'low',
  },
  {
    type: 'risk',
    title: 'Working Capital Stress',
    detail: 'Debtor days increased from 45 to 72 days over the last FY. Inventory build-up observed in Q3 — potential demand softening.',
    severity: 'medium',
  },
  {
    type: 'anomaly',
    title: 'Unusual Revenue Spike in Q2',
    detail: 'Revenue jumped 38% QoQ in Q2 FY25 without corresponding increase in operating costs. Possible channel stuffing or one-time order.',
    severity: 'high',
  },
  {
    type: 'positive',
    title: 'Diversifying Revenue Streams',
    detail: 'Company has entered export markets contributing 18% of FY25 revenue. Geographic diversification reduces domestic cyclicality risk.',
    severity: 'low',
  },
  {
    type: 'risk',
    title: 'Promoter Pledge Increase',
    detail: 'Promoter shareholding pledged increased from 12% to 28% in the last quarter. Indicates potential liquidity pressure on promoters.',
    severity: 'high',
  },
  // ── New: GST / Banking / Regulatory insights ──
  {
    type: 'positive',
    title: 'GST Returns Consistent',
    detail: 'GSTR-2A vs GSTR-3B reconciliation shows ITC mismatch of only 4.2% — well within tolerance. No circular trading patterns detected.',
    severity: 'low',
  },
  {
    type: 'positive',
    title: 'Healthy Banking Patterns',
    detail: 'Banking health score: 78/100. Average bank balance of ₹52L. Cheque return ratio is low at 1.2%. No circular fund flows detected.',
    severity: 'low',
  },
  {
    type: 'anomaly',
    title: 'MCA Filing Gap',
    detail: 'Annual return (MGT-7) for FY 2023-24 has not yet been filed. Potential compliance issue — may indicate governance gaps.',
    severity: 'medium',
  },
  {
    type: 'risk',
    title: 'NCLT Petition Pending',
    detail: 'One NCLT petition filed by a creditor for ₹45L outstanding. Case is at hearing stage — could signal cash-flow stress.',
    severity: 'high',
  },
];

const severityConfig = {
  low: { color: 'text-green-600', bg: 'bg-green-50', border: 'border-green-200' },
  medium: { color: 'text-yellow-600', bg: 'bg-yellow-50', border: 'border-yellow-200' },
  high: { color: 'text-red-600', bg: 'bg-red-50', border: 'border-red-200' },
};

const typeIcons = {
  risk: AlertTriangle,
  positive: TrendingUp,
  anomaly: TrendingDown,
};

export default function AIInsights() {
  const [filter, setFilter] = useState('all');

  const filtered =
    filter === 'all' ? demoInsights : demoInsights.filter((i) => i.type === filter);

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <Brain className="w-7 h-7 text-primary-600" />
        <h1 className="text-2xl font-bold text-gray-900">AI Insights</h1>
      </div>

      {/* Filters */}
      <div className="flex gap-2 mb-6 flex-wrap">
        {['all', 'risk', 'positive', 'anomaly'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
              filter === f
                ? 'bg-primary-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
        ))}
      </div>

      {/* Insight summary */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-red-600">
            {demoInsights.filter((i) => i.type === 'risk').length}
          </p>
          <p className="text-sm text-red-500">Risks Identified</p>
        </div>
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-yellow-600">
            {demoInsights.filter((i) => i.type === 'anomaly').length}
          </p>
          <p className="text-sm text-yellow-500">Anomalies</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-green-600">
            {demoInsights.filter((i) => i.type === 'positive').length}
          </p>
          <p className="text-sm text-green-500">Positive Signals</p>
        </div>
      </div>

      {/* Insight cards */}
      <div className="space-y-4">
        {filtered.map((insight, idx) => {
          const cfg = severityConfig[insight.severity];
          const Icon = typeIcons[insight.type] || Info;

          return (
            <div
              key={idx}
              className={`bg-white rounded-xl shadow border-l-4 ${cfg.border} p-5 card-hover`}
            >
              <div className="flex items-start gap-3">
                <div className={`p-2 rounded-lg ${cfg.bg}`}>
                  <Icon className={`w-5 h-5 ${cfg.color}`} />
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h3 className="text-base font-semibold text-gray-800">{insight.title}</h3>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full font-medium ${cfg.bg} ${cfg.color}`}
                    >
                      {insight.severity}
                    </span>
                  </div>
                  <p className="text-sm text-gray-600 leading-relaxed">{insight.detail}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
