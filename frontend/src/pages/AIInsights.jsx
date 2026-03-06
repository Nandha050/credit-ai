import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Brain, AlertTriangle, TrendingDown, TrendingUp, Info, Loader2, AlertCircle } from 'lucide-react';
import { useCompany } from '../context/CompanyContext';
import { getCompanyAnalysis, getRiskScore, runResearch } from '../services/api';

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

function buildInsights(riskData, financials, research) {
  const insights = [];

  if (!riskData && financials.length === 0) {
    return [{
      type: 'anomaly',
      title: 'No Data Available',
      detail: 'Upload documents and run risk analysis to generate AI insights.',
      severity: 'medium',
    }];
  }

  // ── Risk-score-based insights ──
  if (riskData) {
    const score = riskData.overall_score || 0;
    if (score >= 70) {
      insights.push({
        type: 'positive',
        title: 'Strong Overall Risk Score',
        detail: `Overall risk score of ${score.toFixed(1)}/100 (Grade: ${riskData.risk_grade || 'N/A'}) indicates a creditworthy borrower.`,
        severity: 'low',
      });
    } else if (score >= 50) {
      insights.push({
        type: 'anomaly',
        title: 'Moderate Risk Score',
        detail: `Overall risk score of ${score.toFixed(1)}/100 (Grade: ${riskData.risk_grade || 'N/A'}). Careful review recommended before approval.`,
        severity: 'medium',
      });
    } else {
      insights.push({
        type: 'risk',
        title: 'Low Risk Score — Caution',
        detail: `Overall risk score of ${score.toFixed(1)}/100 (Grade: ${riskData.risk_grade || 'N/A'}). The model recommends detailed manual review.`,
        severity: 'high',
      });
    }

    // Decision explanation
    if (riskData.decision_explanation) {
      insights.push({
        type: riskData.decision === 'approve' ? 'positive' : riskData.decision === 'reject' ? 'risk' : 'anomaly',
        title: `Decision: ${(riskData.decision || 'under_review').replace('_', ' ').toUpperCase()}`,
        detail: riskData.decision_explanation,
        severity: riskData.decision === 'approve' ? 'low' : riskData.decision === 'reject' ? 'high' : 'medium',
      });
    }

    // Risk reasons
    if (riskData.risk_reasons?.length > 0) {
      riskData.risk_reasons.forEach((reason) => {
        insights.push({
          type: 'risk',
          title: 'Risk Factor Identified',
          detail: reason,
          severity: 'high',
        });
      });
    }

    // GST risk
    if (riskData.gst_risk_flag) {
      insights.push({
        type: 'risk',
        title: 'GST Irregularity Detected',
        detail: 'The GST analysis flagged potential issues such as circular trading or ITC mismatch exceeding tolerance.',
        severity: 'high',
      });
    } else {
      insights.push({
        type: 'positive',
        title: 'GST Returns Consistent',
        detail: 'No circular trading patterns detected. ITC reconciliation is within acceptable limits.',
        severity: 'low',
      });
    }

    // Banking health
    if (riskData.banking_health_score != null) {
      const bhs = Number(riskData.banking_health_score);
      insights.push({
        type: bhs >= 70 ? 'positive' : bhs >= 50 ? 'anomaly' : 'risk',
        title: `Banking Health Score: ${bhs.toFixed(0)}/100`,
        detail: bhs >= 70
          ? 'Healthy banking patterns observed. Consistent inflows and low cheque return ratio.'
          : bhs >= 50
          ? 'Moderate banking health. Some inconsistencies in cash flows detected.'
          : 'Weak banking patterns. High cheque return ratio or circular fund flows detected.',
        severity: bhs >= 70 ? 'low' : bhs >= 50 ? 'medium' : 'high',
      });
    }

    // MCA flags
    if (riskData.mca_flag_count > 0) {
      insights.push({
        type: 'risk',
        title: `${riskData.mca_flag_count} MCA/Regulatory Flag(s)`,
        detail: 'Regulatory filings show potential compliance issues. Review MCA records for details.',
        severity: riskData.mca_flag_count > 2 ? 'high' : 'medium',
      });
    }

    // Five Cs analysis
    const fiveCs = [
      { name: 'Character', score: riskData.character_score },
      { name: 'Capacity', score: riskData.capacity_score },
      { name: 'Capital', score: riskData.capital_score },
      { name: 'Collateral', score: riskData.collateral_score },
      { name: 'Conditions', score: riskData.conditions_score },
    ];
    fiveCs.forEach(({ name, score }) => {
      if (score != null && score < 50) {
        insights.push({
          type: 'risk',
          title: `Weak ${name} Score: ${Number(score).toFixed(0)}/100`,
          detail: `${name} score is below the 50-point threshold, indicating a weakness in this credit dimension.`,
          severity: score < 30 ? 'high' : 'medium',
        });
      }
    });
  }

  // ── Financial-based insights ──
  if (financials.length >= 2) {
    const latest = financials[0];
    const prev = financials[1];
    if (latest.revenue && prev.revenue) {
      const growth = ((latest.revenue - prev.revenue) / prev.revenue) * 100;
      if (growth < -5) {
        insights.push({
          type: 'risk',
          title: 'Revenue Decline',
          detail: `Revenue declined by ${Math.abs(growth).toFixed(1)}% year-over-year (₹${(prev.revenue/1e7).toFixed(1)} Cr → ₹${(latest.revenue/1e7).toFixed(1)} Cr).`,
          severity: growth < -15 ? 'high' : 'medium',
        });
      } else if (growth > 30) {
        insights.push({
          type: 'anomaly',
          title: 'Unusual Revenue Spike',
          detail: `Revenue jumped ${growth.toFixed(1)}% YoY. Investigate whether this is sustainable growth or a one-time event.`,
          severity: 'medium',
        });
      }
    }
  }

  // ── Research-based insights ──
  if (research) {
    if (research.litigation?.length > 0) {
      insights.push({
        type: 'risk',
        title: `${research.litigation.length} Litigation Case(s) Found`,
        detail: research.litigation_summary || `Active litigation found during web research. Review the cases in detail.`,
        severity: research.litigation.length > 3 ? 'high' : 'medium',
      });
    }
    if (research.sector_risk) {
      const sr = research.sector_risk;
      insights.push({
        type: sr.risk_label === 'low' ? 'positive' : sr.risk_label === 'high' ? 'risk' : 'anomaly',
        title: `Sector Risk: ${(sr.risk_label || 'medium').toUpperCase()}`,
        detail: `${sr.sector || 'Sector'} risk factor: ${(sr.adjusted_risk || 0.5).toFixed(2)}. ${sr.risk_label === 'high' ? 'Sector headwinds may affect repayment capacity.' : 'Sector conditions are favorable.'}`,
        severity: sr.risk_label === 'high' ? 'high' : sr.risk_label === 'low' ? 'low' : 'medium',
      });
    }
  }

  return insights;
}

export default function AIInsights() {
  const navigate = useNavigate();
  const { company } = useCompany();
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [insights, setInsights] = useState([]);

  useEffect(() => {
    if (!company) {
      setLoading(false);
      return;
    }
    loadInsights();
  }, [company]);

  const loadInsights = async () => {
    setLoading(true);
    try {
      let riskData = null;
      let financials = [];
      let research = null;

      // Load analysis + risk in parallel (fast DB reads)
      const [analysisResult, riskResult] = await Promise.allSettled([
        getCompanyAnalysis(company.id),
        getRiskScore(company.id),
      ]);

      if (analysisResult.status === 'fulfilled') {
        financials = analysisResult.value.data.financials || [];
        if (analysisResult.value.data.risk_score) riskData = analysisResult.value.data.risk_score;
      }
      if (!riskData && riskResult.status === 'fulfilled') {
        riskData = riskResult.value.data;
      }

      // Show insights immediately from DB data, then try research in background
      setInsights(buildInsights(riskData, financials, null));
      setLoading(false);

      // Research is slow — run with a 30s timeout, update insights when done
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
        research = researchRes.data;
        setInsights(buildInsights(riskData, financials, research));
      } catch { /* research timed out or failed — page already shows DB insights */ }
    } catch {
      setInsights([{
        type: 'anomaly',
        title: 'Failed to Load Insights',
        detail: 'Could not fetch data from the backend. Make sure the backend is running.',
        severity: 'medium',
      }]);
      setLoading(false);
    }
  };

  if (!company) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center py-20">
        <AlertCircle className="w-16 h-16 text-gray-300 mb-4" />
        <h2 className="text-xl font-semibold text-gray-700 mb-2">No Company Selected</h2>
        <p className="text-gray-500 mb-6">Upload documents first to generate AI insights.</p>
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
        <span className="text-gray-600">Generating AI insights...</span>
      </div>
    );
  }

  const filtered =
    filter === 'all' ? insights : insights.filter((i) => i.type === filter);

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <Brain className="w-7 h-7 text-primary-600" />
        <h1 className="text-2xl font-bold text-gray-900">AI Insights</h1>
        <span className="ml-auto px-3 py-1 bg-primary-100 text-primary-700 rounded-full text-sm font-medium">
          {company.name}
        </span>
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
            {insights.filter((i) => i.type === 'risk').length}
          </p>
          <p className="text-sm text-red-500">Risks Identified</p>
        </div>
        <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-yellow-600">
            {insights.filter((i) => i.type === 'anomaly').length}
          </p>
          <p className="text-sm text-yellow-500">Anomalies</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 text-center">
          <p className="text-2xl font-bold text-green-600">
            {insights.filter((i) => i.type === 'positive').length}
          </p>
          <p className="text-sm text-green-500">Positive Signals</p>
        </div>
      </div>

      {/* Insight cards */}
      <div className="space-y-4">
        {filtered.map((insight, idx) => {
          const cfg = severityConfig[insight.severity] || severityConfig.medium;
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

        {filtered.length === 0 && (
          <div className="text-center py-12 text-gray-400">
            <Info className="w-12 h-12 mx-auto mb-3" />
            <p>No insights matching this filter.</p>
          </div>
        )}
      </div>
    </div>
  );
}
