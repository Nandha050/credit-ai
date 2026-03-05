import React from 'react';
import { Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import UploadPage from './pages/UploadPage';
import RiskDashboard from './pages/RiskDashboard';
import AIInsights from './pages/AIInsights';
import DueDiligence from './pages/DueDiligence';
import CAMReport from './pages/CAMReport';

export default function App() {
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex-1 overflow-y-auto p-6">
        <Routes>
          <Route path="/" element={<RiskDashboard />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/dashboard" element={<RiskDashboard />} />
          <Route path="/insights" element={<AIInsights />} />
          <Route path="/due-diligence" element={<DueDiligence />} />
          <Route path="/cam-report" element={<CAMReport />} />
        </Routes>
      </main>
    </div>
  );
}
