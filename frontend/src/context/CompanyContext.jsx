import React, { createContext, useContext, useState, useCallback } from 'react';

const CompanyContext = createContext(null);

export function CompanyProvider({ children }) {
  const [company, setCompany] = useState(() => {
    // Restore from sessionStorage if available
    try {
      const saved = sessionStorage.getItem('credit_ai_company');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const selectCompany = useCallback((companyData) => {
    setCompany(companyData);
    try {
      sessionStorage.setItem('credit_ai_company', JSON.stringify(companyData));
    } catch {
      // ignore storage errors
    }
  }, []);

  const clearCompany = useCallback(() => {
    setCompany(null);
    try {
      sessionStorage.removeItem('credit_ai_company');
    } catch {
      // ignore
    }
  }, []);

  return (
    <CompanyContext.Provider value={{ company, selectCompany, clearCompany }}>
      {children}
    </CompanyContext.Provider>
  );
}

export function useCompany() {
  const ctx = useContext(CompanyContext);
  if (!ctx) throw new Error('useCompany must be used within CompanyProvider');
  return ctx;
}
