import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// ── Documents ────────────────────────────────────────────
export const uploadDocuments = (companyId, files) => {
  const formData = new FormData();
  formData.append('company_id', companyId);
  files.forEach((file) => formData.append('files', file));
  return api.post('/upload-documents', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

export const getDocuments = (companyId) =>
  api.get(`/documents/${companyId}`);

export const getDocumentsStatus = (companyId) =>
  api.get(`/documents-status/${companyId}`);

// ── Company / Analysis ───────────────────────────────────
export const createCompany = (data) =>
  api.post('/companies', data);

export const listCompanies = () =>
  api.get('/companies');

export const getCompany = (companyId) =>
  api.get(`/companies/${companyId}`);

export const getCompanyAnalysis = (companyId) =>
  api.get(`/company-analysis/${companyId}`);

// ── Risk ─────────────────────────────────────────────────
export const getRiskScore = (companyId) =>
  api.get(`/risk-score/${companyId}`);

export const computeRiskScore = (data) =>
  api.post('/risk-score', data);

// ── Research ─────────────────────────────────────────────
export const runResearch = (data) =>
  api.post('/research', data);

export const searchNews = (companyName) =>
  api.get(`/research/news/${companyName}`);

export const searchLitigation = (companyName) =>
  api.get(`/research/litigation/${companyName}`);

export const analyzeSector = (sector) =>
  api.get(`/research/sector/${sector}`);

// ── CAM Reports ──────────────────────────────────────────
export const generateCAM = (companyId) =>
  api.post('/generate-cam', { company_id: companyId });

export const getCAMReports = (companyId) =>
  api.get(`/cam-reports/${companyId}`);

export const downloadCAM = (reportId, format = 'pdf') =>
  api.get(`/cam-report/download/${reportId}?format=${format}`, { responseType: 'blob' });

// ── Due Diligence ────────────────────────────────────────
export const createNote = (data) =>
  api.post('/due-diligence-notes', data);

export const getNotes = (companyId) =>
  api.get(`/due-diligence-notes/${companyId}`);

export const deleteNote = (noteId) =>
  api.delete(`/due-diligence-notes/${noteId}`);

export default api;
