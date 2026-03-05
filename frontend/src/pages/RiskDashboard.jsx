import React, { useState } from 'react';
import { TrendingUp, DollarSign, Shield, BarChart3 } from 'lucide-react';
import ScoreGauge from '../components/ScoreGauge';
import FiveCsChart from '../components/FiveCsChart';
import FinancialChart from '../components/FinancialChart';
import LitigationCard from '../components/LitigationCard';
import NewsSentiment from '../components/NewsSentiment';

// Demo data — replaced by API calls in production
const demoRisk = {
  overall_score: 72.5,
  risk_grade: 'A',
  character_score: 70,
  capacity_score: 80,
  capital_score: 75,
  collateral_score: 50,
  conditions_score: 65,
  decision: 'approve',
  recommended_amount: 25000000,
  recommended_rate: 11.0,
  recommended_tenure: 60,
  decision_explanation:
    'Approved based on strong capacity and capital scores despite moderate collateral coverage. ' +
    'DSCR of 2.1× supports the recommended facility size.',
  loan_limit_methodology:
    'DSCR-based limit: ₹3.0 Cr (DSCR 2.1× at 11%). Revenue-based limit: ₹2.5 Cr (25% of annual revenue). ' +
    'Final limit: conservative of the two.',
  risk_reasons: [
    'Promoter pledge increase is a concern',
    'Collateral coverage at 1.1× is thin',
  ],
  gst_risk: false,
  banking_health_score: 78.0,
};

const demoFinancials = [
  { fiscal_year: '2021-22', revenue: 65000000, ebitda: 9000000, net_profit: 4500000 },
  { fiscal_year: '2022-23', revenue: 78000000, ebitda: 11500000, net_profit: 5800000 },
  { fiscal_year: '2023-24', revenue: 92000000, ebitda: 14000000, net_profit: 7200000 },
  { fiscal_year: '2024-25', revenue: 100000000, ebitda: 15000000, net_profit: 8000000 },
];

const demoLitigation = [
  { case_type: 'tax', risk_impact: 'medium', summary: 'GST demand notice for FY 2022-23 — disputed amount ₹12L.' },
  { case_type: 'civil', risk_impact: 'low', summary: 'Minor contract dispute with a supplier — under arbitration.' },
];

const demoNews = [
  { title: 'Company expands capacity in Q3', source: 'Economic Times', sentiment: 'positive' },
  { title: 'Promoter pledges additional shares', source: 'Mint', sentiment: 'negative' },
  { title: 'Industry output unchanged in November', source: 'Livemint', sentiment: 'neutral' },
  { title: 'Steel sector faces headwinds from China', source: 'Reuters', sentiment: 'negative' },
  { title: 'Firm wins new export contract', source: 'Business Standard', sentiment: 'positive' },
];

const demoMetrics = [
  { label: 'Revenue', value: '₹10.0 Cr', icon: DollarSign, trend: '+8.7%', up: true },
  { label: 'EBITDA Margin', value: '15.0%', icon: BarChart3, trend: '+1.2%', up: true },
  { label: 'Debt/Equity', value: '1.50x', icon: TrendingUp, trend: '-0.3x', up: true },
  { label: 'Interest Coverage', value: '3.2x', icon: Shield, trend: '+0.4x', up: true },
];

export default function RiskDashboard() {
  const [risk] = useState(demoRisk);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Risk Dashboard</h1>
        <span className="px-3 py-1 bg-primary-100 text-primary-700 rounded-full text-sm font-medium">
          Demo Company • Steel Manufacturing
        </span>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {demoMetrics.map((m) => {
          const Icon = m.icon;
          return (
            <div key={m.label} className="bg-white rounded-xl shadow p-5 card-hover">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-500">{m.label}</span>
                <Icon className="w-5 h-5 text-primary-400" />
              </div>
              <div className="text-2xl font-bold text-gray-900">{m.value}</div>
              <span
                className={`text-xs font-medium ${m.up ? 'text-green-600' : 'text-red-600'}`}
              >
                {m.trend} YoY
              </span>
            </div>
          );
        })}
      </div>

      {/* Score + Five Cs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl shadow p-6 flex flex-col items-center justify-center">
          <ScoreGauge score={risk.overall_score} grade={risk.risk_grade} />
          <div className="mt-4 text-center">
            <span
              className={`inline-block px-4 py-1.5 rounded-full text-sm font-bold ${
                risk.decision === 'approve'
                  ? 'bg-green-100 text-green-700'
                  : risk.decision === 'refer'
                  ? 'bg-yellow-100 text-yellow-700'
                  : 'bg-red-100 text-red-700'
              }`}
            >
              {risk.decision?.toUpperCase()}
            </span>
          </div>
          <div className="mt-3 text-sm text-gray-600 text-center space-y-1">
            <p>Recommended: <strong>₹{(risk.recommended_amount / 1e7).toFixed(1)} Cr</strong></p>
            <p>Rate: <strong>{risk.recommended_rate}%</strong> | Tenure: <strong>{risk.recommended_tenure}m</strong></p>
          </div>
        </div>

        <div className="lg:col-span-2">
          <FiveCsChart
            scores={{
              character: risk.character_score,
              capacity: risk.capacity_score,
              capital: risk.capital_score,
              collateral: risk.collateral_score,
              conditions: risk.conditions_score,
            }}
          />
        </div>
      </div>

      {/* Financial Chart */}
      <FinancialChart data={demoFinancials} />

      {/* Decision Explanation & Loan Methodology */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">Decision Rationale</h2>
          <p className="text-sm text-gray-600 leading-relaxed">{risk.decision_explanation}</p>
          {risk.risk_reasons?.length > 0 && (
            <div className="mt-4">
              <h3 className="text-sm font-medium text-gray-700 mb-2">Key Risk Factors</h3>
              <ul className="space-y-1">
                {risk.risk_reasons.map((r, i) => (
                  <li key={i} className="text-sm text-red-600 flex items-start gap-2">
                    <span className="mt-1 w-1.5 h-1.5 rounded-full bg-red-400 flex-shrink-0" />
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">Loan Limit Methodology</h2>
          <p className="text-sm text-gray-600 leading-relaxed">{risk.loan_limit_methodology}</p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="bg-blue-50 rounded-lg p-3 text-center">
              <p className="text-xs text-blue-500">GST Risk</p>
              <p className={`text-sm font-bold ${risk.gst_risk ? 'text-red-600' : 'text-green-600'}`}>
                {risk.gst_risk ? 'Flagged' : 'Clear'}
              </p>
            </div>
            <div className="bg-blue-50 rounded-lg p-3 text-center">
              <p className="text-xs text-blue-500">Banking Health</p>
              <p className="text-sm font-bold text-primary-700">
                {risk.banking_health_score ?? 'N/A'}/100
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Litigation + News */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <LitigationCard cases={demoLitigation} />
        <NewsSentiment articles={demoNews} />
      </div>
    </div>
  );
}
