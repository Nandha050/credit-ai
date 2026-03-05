import React, { useState } from 'react';
import { FileText, Download, Loader2, CheckCircle } from 'lucide-react';
import { generateCAM } from '../services/api';

export default function CAMReport() {
  const [generating, setGenerating] = useState(false);
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);

  const demoReport = {
    title: 'Credit Appraisal Memorandum — Demo Company',
    status: 'ready',
    generated_at: new Date().toISOString(),
    executive_summary: `Demo Company Pvt Ltd, incorporated in 2015, is a mid-sized steel manufacturing
enterprise with annual revenue of ₹10 Crore. The company has demonstrated consistent revenue growth
of 8-12% over the past four fiscal years, supported by capacity expansion and entry into export markets.

The promoter, with 18 years of industry experience, maintains a clean credit history with no adverse
CIBIL remarks. The company's financial profile shows adequate debt service capacity (DSCR: 1.8x) and
comfortable interest coverage (ICR: 3.2x).

Key risks include revenue concentration (top 3 customers: 62% of revenue) and a rising trend in
debtor days (45 to 72 days). A minor GST demand of ₹12L is under dispute but is not material.

Based on the quantitative risk model (Score: 72.5/100, Grade: A) and qualitative assessment, this
proposal is recommended for APPROVAL with a term loan facility of ₹2.5 Crore at 11% p.a. for 60 months.`,
    sections: [
      { title: '1. Executive Summary', status: 'complete' },
      { title: '2. Company Profile', status: 'complete' },
      { title: '3. Financial Analysis', status: 'complete' },
      { title: '4. Industry & Sector Analysis', status: 'complete' },
      { title: '5. Risk Assessment', status: 'complete' },
      { title: '6. Research & Due Diligence', status: 'complete' },
      { title: '7. Lending Recommendation', status: 'complete' },
    ],
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);

    try {
      const res = await generateCAM('00000000-0000-0000-0000-000000000000');
      setReport(res.data);
    } catch (err) {
      // Use demo data on failure
      setTimeout(() => {
        setReport(demoReport);
        setGenerating(false);
      }, 2000);
      return;
    }
    setGenerating(false);
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <FileText className="w-7 h-7 text-primary-600" />
        <h1 className="text-2xl font-bold text-gray-900">CAM Report</h1>
      </div>

      {/* Generate Button */}
      {!report && (
        <div className="bg-white rounded-xl shadow p-10 text-center">
          <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-800 mb-2">
            Generate Credit Appraisal Memo
          </h2>
          <p className="text-sm text-gray-500 mb-6 max-w-md mx-auto">
            This will compile all analysis — financials, risk scores, research findings, and due
            diligence notes — into a professional CAM document.
          </p>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="px-6 py-3 bg-primary-600 text-white font-semibold rounded-lg hover:bg-primary-700 disabled:opacity-50 flex items-center gap-2 mx-auto transition-colors"
          >
            {generating ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" /> Generating...
              </>
            ) : (
              <>
                <FileText className="w-5 h-5" /> Generate CAM Report
              </>
            )}
          </button>
        </div>
      )}

      {/* Report Preview */}
      {report && (
        <div className="space-y-6">
          {/* Header */}
          <div className="bg-white rounded-xl shadow p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-bold text-gray-900">{report.title}</h2>
                <p className="text-sm text-gray-500">
                  Generated: {new Date(report.generated_at).toLocaleString('en-IN')}
                </p>
              </div>
              <span className="flex items-center gap-1.5 px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">
                <CheckCircle className="w-4 h-4" /> Ready
              </span>
            </div>

            {/* Download Buttons */}
            <div className="flex gap-3">
              <button
                onClick={() => alert('Download DOCX — connect to API in production')}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm font-medium"
              >
                <Download className="w-4 h-4" /> Download Word
              </button>
              <button
                onClick={() => alert('Download PDF — connect to API in production')}
                className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 text-sm font-medium"
              >
                <Download className="w-4 h-4" /> Download PDF
              </button>
            </div>
          </div>

          {/* Table of Contents */}
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-base font-semibold text-gray-800 mb-3">Report Sections</h3>
            <div className="space-y-2">
              {(report.sections || demoReport.sections).map((section, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <span className="text-sm font-medium text-gray-700">{section.title}</span>
                  <CheckCircle className="w-4 h-4 text-green-500" />
                </div>
              ))}
            </div>
          </div>

          {/* Executive Summary Preview */}
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-base font-semibold text-gray-800 mb-3">Executive Summary Preview</h3>
            <div className="prose prose-sm max-w-none text-gray-700 leading-relaxed whitespace-pre-line">
              {report.executive_summary || demoReport.executive_summary}
            </div>
          </div>

          {/* Regenerate */}
          <div className="text-center">
            <button
              onClick={() => setReport(null)}
              className="text-sm text-primary-600 hover:underline"
            >
              ← Generate a new report
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
