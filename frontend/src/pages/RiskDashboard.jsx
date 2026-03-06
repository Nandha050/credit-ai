import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { TrendingUp, DollarSign, Shield, BarChart3, Loader2, AlertCircle } from 'lucide-react';
import ScoreGauge from '../components/ScoreGauge';
import FiveCsChart from '../components/FiveCsChart';
import FinancialChart from '../components/FinancialChart';
import LitigationCard from '../components/LitigationCard';
import NewsSentiment from '../components/NewsSentiment';
import { useCompany } from '../context/CompanyContext';
import { getCompanyAnalysis, getRiskScore, runResearch } from '../services/api';

export default function RiskDashboard() {
  const navigate = useNavigate();
  const { company } = useCompany();
  const [loading, setLoading] = useState(true);
  const [risk, setRisk] = useState(null);
  const [financials, setFinancials] = useState([]);
  const [litigation, setLitigation] = useState([]);
  const [news, setNews] = useState([]);
  const [research, setResearch] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!company) {
      setLoading(false);
      return;
    }
    loadData();
  }, [company]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      // Load company analysis (financials, risk, litigation, news from DB)
      const analysisRes = await getCompanyAnalysis(company.id);
      const data = analysisRes.data;

      if (data.financials) setFinancials(data.financials);
      if (data.litigation) setLitigation(data.litigation);
      if (data.news) setNews(data.news);

      // Load risk score
      if (data.risk_score) {
        setRisk(data.risk_score);
      } else {
        try {
          const riskRes = await getRiskScore(company.id);
          setRisk(riskRes.data);
        } catch {
          setRisk(null);
        }
      }

      // Show dashboard immediately with DB data
      setLoading(false);

      // Research is slow — run in background with 30s timeout, don't block UI
      if ((!data.news || data.news.length === 0) && company.name) {
        try {
          const researchPromise = runResearch({
            company_name: company.name,
            company_id: company.id,
            promoters: company.promoter_names || [],
            sector: company.sector || 'other',
          });
          const timeoutPromise = new Promise((_, reject) =>
            setTimeout(() => reject(new Error('timeout')), 30000)
          );
          const researchRes = await Promise.race([researchPromise, timeoutPromise]);
          if (researchRes.data.news) setNews(researchRes.data.news.slice(0, 10));
          if (researchRes.data.litigation) setLitigation(researchRes.data.litigation);
          setResearch(researchRes.data);
        } catch {
          // Research timed out or failed — dashboard already shows DB data
        }
      }
    } catch (err) {
      setError('Failed to load dashboard data.');
      setLoading(false);
    }
  };

  if (!company) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center py-20">
        <AlertCircle className="w-16 h-16 text-gray-300 mb-4" />
        <h2 className="text-xl font-semibold text-gray-700 mb-2">No Company Selected</h2>
        <p className="text-gray-500 mb-6">Upload documents for a company to see the risk dashboard.</p>
        <button
          onClick={() => navigate('/upload')}
          className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 font-medium"
        >
          Upload Documents
        </button>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full py-20">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600 mr-3" />
        <span className="text-gray-600">Loading dashboard...</span>
      </div>
    );
  }

  // Derive metrics from risk score or financials
  const latestFin = financials[0] || {};
  const prevFin = financials[1] || {};
  const revenueGrowth = latestFin.revenue && prevFin.revenue
    ? (((latestFin.revenue - prevFin.revenue) / prevFin.revenue) * 100).toFixed(1)
    : 'N/A';
  const ebitdaMargin = latestFin.revenue && latestFin.ebitda
    ? ((latestFin.ebitda / latestFin.revenue) * 100).toFixed(1)
    : 'N/A';

  const riskData = risk || {
    overall_score: 0,
    risk_grade: 'N/A',
    character_score: 0,
    capacity_score: 0,
    capital_score: 0,
    collateral_score: 0,
    conditions_score: 0,
    decision: 'under_review',
    recommended_amount: 0,
    recommended_rate: 0,
    recommended_tenure: 0,
    decision_explanation: 'Risk score has not been computed yet.',
    loan_limit_methodology: 'Not available — run risk analysis first.',
    risk_reasons: [],
    gst_risk_flag: false,
    banking_health_score: null,
  };

  const metrics = [
    {
      label: 'Revenue',
      value: latestFin.revenue ? `₹${(latestFin.revenue / 1e7).toFixed(1)} Cr` : 'N/A',
      icon: DollarSign,
      trend: revenueGrowth !== 'N/A' ? `${revenueGrowth > 0 ? '+' : ''}${revenueGrowth}%` : 'N/A',
      up: revenueGrowth !== 'N/A' && parseFloat(revenueGrowth) > 0,
    },
    {
      label: 'EBITDA Margin',
      value: ebitdaMargin !== 'N/A' ? `${ebitdaMargin}%` : 'N/A',
      icon: BarChart3,
      trend: '',
      up: true,
    },
    {
      label: 'Debt/Equity',
      value: latestFin.debt_equity_ratio ? `${Number(latestFin.debt_equity_ratio).toFixed(2)}x` : 'N/A',
      icon: TrendingUp,
      trend: '',
      up: true,
    },
    {
      label: 'Interest Coverage',
      value: latestFin.interest_coverage ? `${Number(latestFin.interest_coverage).toFixed(1)}x` : 'N/A',
      icon: Shield,
      trend: '',
      up: true,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Risk Dashboard</h1>
        <span className="px-3 py-1 bg-primary-100 text-primary-700 rounded-full text-sm font-medium">
          {company.name} • {company.sector || company.industry || 'N/A'}
        </span>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
          <AlertCircle className="w-5 h-5" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {metrics.map((m) => {
          const Icon = m.icon;
          return (
            <div key={m.label} className="bg-white rounded-xl shadow p-5 card-hover">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-500">{m.label}</span>
                <Icon className="w-5 h-5 text-primary-400" />
              </div>
              <div className="text-2xl font-bold text-gray-900">{m.value}</div>
              {m.trend && (
                <span
                  className={`text-xs font-medium ${m.up ? 'text-green-600' : 'text-red-600'}`}
                >
                  {m.trend} YoY
                </span>
              )}
            </div>
          );
        })}
      </div>

      {/* Score + Five Cs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl shadow p-6 flex flex-col items-center justify-center">
          <ScoreGauge score={riskData.overall_score} grade={riskData.risk_grade} />
          <div className="mt-4 text-center">
            <span
              className={`inline-block px-4 py-1.5 rounded-full text-sm font-bold ${
                riskData.decision === 'approve'
                  ? 'bg-green-100 text-green-700'
                  : riskData.decision === 'refer'
                  ? 'bg-yellow-100 text-yellow-700'
                  : riskData.decision === 'under_review'
                  ? 'bg-gray-100 text-gray-700'
                  : 'bg-red-100 text-red-700'
              }`}
            >
              {riskData.decision?.toUpperCase().replace('_', ' ')}
            </span>
          </div>
          <div className="mt-3 text-sm text-gray-600 text-center space-y-1">
            <p>Recommended: <strong>₹{((riskData.recommended_amount || 0) / 1e7).toFixed(1)} Cr</strong></p>
            <p>Rate: <strong>{riskData.recommended_rate || 'N/A'}%</strong> | Tenure: <strong>{riskData.recommended_tenure || 'N/A'}m</strong></p>
          </div>
        </div>

        <div className="lg:col-span-2">
          <FiveCsChart
            scores={{
              character: riskData.character_score || 0,
              capacity: riskData.capacity_score || 0,
              capital: riskData.capital_score || 0,
              collateral: riskData.collateral_score || 0,
              conditions: riskData.conditions_score || 0,
            }}
          />
        </div>
      </div>

      {/* Financial Chart */}
      {financials.length > 0 && <FinancialChart data={financials} />}

      {/* Decision Explanation & Loan Methodology */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-3">Decision Rationale</h2>
          <p className="text-sm text-gray-600 leading-relaxed">
            {riskData.decision_explanation || riskData.explanation || 'No decision rationale available yet.'}
          </p>
          {riskData.risk_reasons?.length > 0 && (
            <div className="mt-4">
              <h3 className="text-sm font-medium text-gray-700 mb-2">Key Risk Factors</h3>
              <ul className="space-y-1">
                {riskData.risk_reasons.map((r, i) => (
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
          <p className="text-sm text-gray-600 leading-relaxed">
            {riskData.loan_limit_methodology || 'Not available.'}
          </p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <div className="bg-blue-50 rounded-lg p-3 text-center">
              <p className="text-xs text-blue-500">GST Risk</p>
              <p className={`text-sm font-bold ${riskData.gst_risk_flag ? 'text-red-600' : 'text-green-600'}`}>
                {riskData.gst_risk_flag ? 'Flagged' : 'Clear'}
              </p>
            </div>
            <div className="bg-blue-50 rounded-lg p-3 text-center">
              <p className="text-xs text-blue-500">Banking Health</p>
              <p className="text-sm font-bold text-primary-700">
                {riskData.banking_health_score ?? 'N/A'}/100
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Litigation + News */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <LitigationCard cases={litigation.length > 0 ? litigation : (research?.litigation || [])} />
        <NewsSentiment articles={news.length > 0 ? news : (research?.news || [])} />
      </div>
    </div>
  );
}
