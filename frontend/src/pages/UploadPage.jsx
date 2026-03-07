import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, CheckCircle, Loader2, AlertCircle, Plus, Trash2 } from 'lucide-react';
import { uploadDocuments, createCompany, computeRiskScore, runResearch, getDocumentsStatus, createNote } from '../services/api';
import { useCompany } from '../context/CompanyContext';

const DD_CATEGORIES = ['management', 'market', 'financial', 'legal', 'operational', 'other'];

export default function UploadPage() {
  const navigate = useNavigate();
  const { selectCompany } = useCompany();
  const [companyName, setCompanyName] = useState('');
  const [cin, setCin] = useState('');
  const [industry, setIndustry] = useState('');
  const [sector, setSector] = useState('');
  const [promoters, setPromoters] = useState('');
  const [loanAmount, setLoanAmount] = useState('');
  const [loanPurpose, setLoanPurpose] = useState('');
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState('');
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  // Due diligence notes
  const [ddNotes, setDdNotes] = useState([]);
  const [newNote, setNewNote] = useState({ author: '', category: 'other', content: '' });
  const [showNoteForm, setShowNoteForm] = useState(false);

  const addNote = () => {
    if (!newNote.content.trim()) return;
    setDdNotes((prev) => [...prev, { ...newNote, id: Date.now() }]);
    setNewNote({ author: '', category: 'other', content: '' });
    setShowNoteForm(false);
  };

  const removeNote = (id) => {
    setDdNotes((prev) => prev.filter((n) => n.id !== id));
  };

  const onDrop = useCallback((acceptedFiles) => {
    setFiles((prev) => [...prev, ...acceptedFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg', '.tiff'],
    },
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!companyName || files.length === 0) return;

    setUploading(true);
    setError(null);
    setStatus('Creating company record...');

    try {
      // Step 1: Create or find company
      const promoterList = promoters ? promoters.split(',').map((s) => s.trim()) : [];
      const companyRes = await createCompany({
        name: companyName,
        cin: cin || undefined,
        industry: industry || undefined,
        sector: sector || undefined,
        promoter_names: promoterList,
        loan_amount_requested: loanAmount ? parseFloat(loanAmount) : undefined,
        loan_purpose: loanPurpose || undefined,
      });
      const companyData = companyRes.data;
      const companyId = companyData.id;

      // Save company to context
      selectCompany(companyData);

      // Step 1b: Save due diligence notes
      if (ddNotes.length > 0) {
        setStatus('Saving due diligence notes...');
        for (const note of ddNotes) {
          try {
            await createNote({
              company_id: companyId,
              author: note.author || 'Credit Officer',
              category: note.category,
              content: note.content,
            });
          } catch { /* non-critical */ }
        }
      }

      // Step 2: Upload documents
      setStatus('Uploading and processing documents...');
      const uploadRes = await uploadDocuments(companyId, files);
      setResults(uploadRes.data);

      // Step 3: Wait for document processing to complete (poll every 2s, max 90s)
      setStatus('Extracting financial data from documents ( Tesseract OCR + LLM)...');
      let extractedFinancials = {};
      for (let i = 0; i < 45; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        try {
          const statusRes = await getDocumentsStatus(companyId);
          const docStatus = statusRes.data;
          if (docStatus.status !== 'processing') {
            extractedFinancials = docStatus.extracted_financials || {};
            break;
          }
        } catch {
          break;
        }
      }

      // Step 4: Run risk scoring with extracted financials
      setStatus('Running AI risk analysis...');
      try {
        await computeRiskScore({
          company_id: companyId,
          financials: extractedFinancials,
          sector: sector || 'other',
          company_name: companyName,
          promoter_names: promoterList,
          requested_amount: loanAmount ? parseFloat(loanAmount) : 0,
          due_diligence_notes: ddNotes.map((n) => ({ category: n.category, content: n.content })),
        });
      } catch {
        // Risk scoring may fail if model not trained — that's ok
      }

      // Step 5: Run research and persist to DB
      setStatus('Running deep research — news, litigation, regulatory...');
      try {
        await runResearch({
          company_name: companyName,
          company_id: companyId,
          promoters: promoterList,
          sector: sector || 'other',
        });
      } catch {
        // Research may fail without API keys — that's ok
      }

      setStatus('Complete! Redirecting to dashboard...');

      // Navigate to dashboard after short delay
      setTimeout(() => {
        navigate('/dashboard');
      }, 1500);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed. Please try again.');
      setStatus('');
    } finally {
      setUploading(false);
    }
  };

  const removeFile = (idx) => {
    setFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Upload & Analyze Company</h1>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Company Info */}
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Company Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Company Name *
              </label>
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="Acme Corp Pvt Ltd"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">CIN</label>
              <input
                type="text"
                value={cin}
                onChange={(e) => setCin(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="U12345MH2020PLC123456"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Industry</label>
              <input
                type="text"
                value={industry}
                onChange={(e) => setIndustry(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="Manufacturing"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Sector</label>
              <input
                type="text"
                value={sector}
                onChange={(e) => setSector(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="Steel"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Promoter Names (comma-separated)
              </label>
              <input
                type="text"
                value={promoters}
                onChange={(e) => setPromoters(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="John Doe, Jane Doe"
              />
            </div>
          </div>
        </div>

        {/* Loan Request Details */}
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Loan Request Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Loan Amount Requested (₹)
              </label>
              <input
                type="number"
                value={loanAmount}
                onChange={(e) => setLoanAmount(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="25000000"
                min="0"
                step="any"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Loan Purpose
              </label>
              <select
                value={loanPurpose}
                onChange={(e) => setLoanPurpose(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <option value="">Select purpose</option>
                <option value="working_capital">Working Capital</option>
                <option value="term_loan">Term Loan — Expansion</option>
                <option value="capex">Capital Expenditure</option>
                <option value="project_finance">Project Finance</option>
                <option value="debt_refinance">Debt Refinancing</option>
                <option value="acquisition">Acquisition Finance</option>
                <option value="export_credit">Export Credit</option>
                <option value="other">Other</option>
              </select>
            </div>
          </div>
        </div>

        {/* File Drop Zone */}
        <div className="bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Upload Documents</h2>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
              isDragActive
                ? 'border-primary-500 bg-primary-50'
                : 'border-gray-300 hover:border-primary-400'
            }`}
          >
            <input {...getInputProps()} />
            <Upload className="w-12 h-12 text-gray-400 mx-auto mb-3" />
            <p className="text-sm text-gray-600">
              {isDragActive
                ? 'Drop files here...'
                : 'Drag & drop PDFs or images, or click to browse'}
            </p>
            <p className="text-xs text-gray-400 mt-1">
              Balance sheets, P&L, cash flow, GST returns, bank statements, audit reports
            </p>
          </div>

          {/* File list */}
          {files.length > 0 && (
            <div className="mt-4 space-y-2">
              {files.map((file, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <div className="flex items-center gap-3">
                    <FileText className="w-5 h-5 text-primary-600" />
                    <div>
                      <p className="text-sm font-medium text-gray-800">{file.name}</p>
                      <p className="text-xs text-gray-500">
                        {(file.size / 1024).toFixed(1)} KB
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => removeFile(idx)}
                    className="text-red-400 hover:text-red-600 text-sm"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Due Diligence Notes */}
        <div className="bg-white rounded-xl shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-800">Due Diligence Notes</h2>
            <button
              type="button"
              onClick={() => setShowNoteForm(!showNoteForm)}
              className="flex items-center gap-1 px-3 py-1.5 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm font-medium"
            >
              <Plus className="w-4 h-4" /> Add Note
            </button>
          </div>
          <p className="text-xs text-gray-400 mb-3">
            Add qualitative observations about management quality, market position, legal risks, or operational concerns.
          </p>

          {showNoteForm && (
            <div className="border-l-4 border-primary-500 bg-gray-50 rounded-lg p-4 mb-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-3">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Author</label>
                  <input
                    type="text"
                    value={newNote.author}
                    onChange={(e) => setNewNote({ ...newNote, author: e.target.value })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                    placeholder="Your name"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Category</label>
                  <select
                    value={newNote.category}
                    onChange={(e) => setNewNote({ ...newNote, category: e.target.value })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                  >
                    {DD_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c.charAt(0).toUpperCase() + c.slice(1)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <textarea
                value={newNote.content}
                onChange={(e) => setNewNote({ ...newNote, content: e.target.value })}
                rows={3}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 mb-3"
                placeholder="Enter your qualitative observation about the company, management, or market..."
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={addNote}
                  disabled={!newNote.content.trim()}
                  className="px-3 py-1.5 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 text-sm font-medium"
                >
                  Save Note
                </button>
                <button
                  type="button"
                  onClick={() => setShowNoteForm(false)}
                  className="px-3 py-1.5 bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 text-sm"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}

          {ddNotes.length > 0 ? (
            <div className="space-y-2">
              {ddNotes.map((note) => (
                <div key={note.id} className="flex items-start justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs bg-primary-100 text-primary-700 px-2 py-0.5 rounded-full font-medium">
                        {note.category}
                      </span>
                      {note.author && (
                        <span className="text-xs text-gray-500">by {note.author}</span>
                      )}
                    </div>
                    <p className="text-sm text-gray-700">{note.content}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => removeNote(note.id)}
                    className="text-gray-400 hover:text-red-500 ml-2"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-gray-400 text-center py-4">
              No notes added yet. Click "Add Note" to record observations.
            </p>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="flex items-center gap-2 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            <AlertCircle className="w-5 h-5" />
            <span className="text-sm">{error}</span>
          </div>
        )}

        {/* Submit */}
        <button
          type="submit"
          disabled={uploading || !companyName || files.length === 0}
          className="w-full py-3 bg-primary-600 text-white font-semibold rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 transition-colors"
        >
          {uploading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" /> {status || 'Processing...'}
            </>
          ) : (
            <>
              <Upload className="w-5 h-5" /> Upload & Analyze
            </>
          )}
        </button>
      </form>

      {/* Results */}
      {results && (
        <div className="mt-8 bg-white rounded-xl shadow p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
            <CheckCircle className="w-5 h-5 text-green-500" />
            Upload Complete
          </h2>
          <div className="space-y-2">
            {results.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center justify-between p-3 bg-green-50 rounded-lg"
              >
                <span className="text-sm font-medium text-gray-800">{doc.file_name}</span>
                <span className="text-xs bg-green-200 text-green-800 px-2 py-1 rounded">
                  {doc.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
