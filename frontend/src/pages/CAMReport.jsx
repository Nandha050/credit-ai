import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Download, Loader2, CheckCircle, AlertCircle, RefreshCw } from 'lucide-react';
import { useCompany } from '../context/CompanyContext';
import { generateCAM, getCAMReports, downloadCAM } from '../services/api';

const defaultSections = [
  { title: '1. Executive Summary', status: 'complete' },
  { title: '2. Company Profile', status: 'complete' },
  { title: '3. Financial Analysis', status: 'complete' },
  { title: '4. GST & Banking Cross-verification', status: 'complete' },
  { title: '5. Industry & Sector Analysis', status: 'complete' },
  { title: '6. Risk Assessment (Five Cs)', status: 'complete' },
  { title: '7. Research & Due Diligence', status: 'complete' },
  { title: '8. Regulatory & Legal Check', status: 'complete' },
  { title: '9. Lending Recommendation', status: 'complete' },
];

export default function CAMReport() {
  const navigate = useNavigate();
  const { company } = useCompany();
  const [generating, setGenerating] = useState(false);
  const [report, setReport] = useState(null);
  const [existingReports, setExistingReports] = useState([]);
  const [downloading, setDownloading] = useState(null);

  useEffect(() => {
    if (!company) return;
    loadExisting();
  }, [company]);

  const loadExisting = async () => {
    try {
      const res = await getCAMReports(company.id);
      const reports = res.data || [];
      setExistingReports(reports);
      if (reports.length > 0) {
        setReport(reports[0]); // Show latest
      }
    } catch {
      // No existing reports
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await generateCAM(company.id);
      setReport(res.data);
      setExistingReports((prev) => [res.data, ...prev]);
    } catch (err) {
      console.error('CAM generation failed:', err);
      // Build a local placeholder report
      setReport({
        title: `Credit Appraisal Memorandum — ${company.name}`,
        status: 'ready',
        generated_at: new Date().toISOString(),
        executive_summary: `CAM report generation encountered an error. This may be because additional API keys (e.g., OpenAI) are required for the LLM summarizer. Please check the backend logs for details.\n\nCompany: ${company.name}\nCIN: ${company.cin || 'N/A'}\nSector: ${company.sector || 'N/A'}`,
        sections: defaultSections,
      });
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (format) => {
    if (!report?.id) {
      alert('Report ID not available. Generate a new report first.');
      return;
    }
    setDownloading(format);
    try {
      const res = await downloadCAM(report.id, format);
      const blob = new Blob([res.data], {
        type: format === 'pdf' ? 'application/pdf' : 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `CAM_${company.name.replace(/\s+/g, '_')}.${format === 'pdf' ? 'pdf' : 'docx'}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      alert(`Download failed. Ensure the report has been generated with the ${format.toUpperCase()} file.`);
    } finally {
      setDownloading(null);
    }
  };

  if (!company) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center py-20">
        <AlertCircle className="w-16 h-16 text-gray-300 mb-4" />
        <h2 className="text-xl font-semibold text-gray-700 mb-2">No Company Selected</h2>
        <p className="text-gray-500 mb-6">Upload documents first to generate a CAM report.</p>
        <button
          onClick={() => navigate('/upload')}
          className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 font-medium"
        >
          Upload Documents
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center gap-3 mb-6">
        <FileText className="w-7 h-7 text-primary-600" />
        <h1 className="text-2xl font-bold text-gray-900">CAM Report</h1>
        <span className="ml-auto px-3 py-1 bg-primary-100 text-primary-700 rounded-full text-sm font-medium">
          {company.name}
        </span>
      </div>

      {/* Generate Button */}
      {!report && (
        <div className="bg-white rounded-xl shadow p-10 text-center">
          <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-800 mb-2">
            Generate Credit Appraisal Memo
          </h2>
          <p className="text-sm text-gray-500 mb-6 max-w-md mx-auto">
            This will compile all analysis — financials, risk scores, GST & banking cross-verification,
            research findings, and due diligence notes — into a professional CAM document.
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
                <h2 className="text-lg font-bold text-gray-900">
                  {report.title || `Credit Appraisal Memorandum — ${company.name}`}
                </h2>
                <p className="text-sm text-gray-500">
                  Generated: {new Date(report.generated_at || report.created_at).toLocaleString('en-IN')}
                </p>
              </div>
              <span className="flex items-center gap-1.5 px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">
                <CheckCircle className="w-4 h-4" /> Ready
              </span>
            </div>

            {/* Download Buttons */}
            <div className="flex gap-3">
              <button
                onClick={() => handleDownload('docx')}
                disabled={downloading === 'docx'}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 text-sm font-medium"
              >
                {downloading === 'docx' ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                Download Word
              </button>
              <button
                onClick={() => handleDownload('pdf')}
                disabled={downloading === 'pdf'}
                className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50 text-sm font-medium"
              >
                {downloading === 'pdf' ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                Download PDF
              </button>
            </div>
          </div>

          {/* Table of Contents */}
          <div className="bg-white rounded-xl shadow p-6">
            <h3 className="text-base font-semibold text-gray-800 mb-3">Report Sections</h3>
            <div className="space-y-2">
              {(report.sections || defaultSections).map((section, idx) => (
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
              {report.executive_summary || report.content || 'Executive summary will appear here once the report is fully generated.'}
            </div>
          </div>

          {/* Regenerate */}
          <div className="text-center flex items-center justify-center gap-4">
            <button
              onClick={() => setReport(null)}
              className="text-sm text-primary-600 hover:underline"
            >
              ← Generate a new report
            </button>
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-primary-600"
            >
              <RefreshCw className={`w-4 h-4 ${generating ? 'animate-spin' : ''}`} />
              {generating ? 'Regenerating...' : 'Regenerate'}
            </button>
          </div>

          {/* Previous Reports */}
          {existingReports.length > 1 && (
            <div className="bg-white rounded-xl shadow p-6">
              <h3 className="text-base font-semibold text-gray-800 mb-3">Previous Reports</h3>
              <div className="space-y-2">
                {existingReports.slice(1).map((r, idx) => (
                  <button
                    key={idx}
                    onClick={() => setReport(r)}
                    className="w-full flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors text-left"
                  >
                    <span className="text-sm text-gray-700">
                      {r.title || `CAM Report #${existingReports.length - idx}`}
                    </span>
                    <span className="text-xs text-gray-400">
                      {new Date(r.generated_at || r.created_at).toLocaleDateString('en-IN')}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
