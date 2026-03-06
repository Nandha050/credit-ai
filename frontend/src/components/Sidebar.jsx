import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Upload,
  Brain,
  FileSearch,
  FileText,
  ShieldCheck,
} from 'lucide-react';

const links = [
  { to: '/dashboard', label: 'Risk Dashboard', icon: LayoutDashboard },
  { to: '/upload', label: 'Upload & Analyze', icon: Upload },
  { to: '/insights', label: 'AI Insights', icon: Brain },
  { to: '/due-diligence', label: 'Due Diligence', icon: FileSearch },
  { to: '/cam-report', label: 'CAM Report', icon: FileText },
];

export default function Sidebar() {
  return (
    <aside className="w-64 bg-primary-900 text-white flex flex-col min-h-screen">
      {/* Logo */}
      <div className="flex items-center gap-2 px-6 py-5 border-b border-primary-700">
        <ShieldCheck className="w-8 h-8 text-primary-300" />
        <span className="text-xl font-bold tracking-tight">Credit AI</span>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-700 text-white'
                  : 'text-primary-200 hover:bg-primary-800 hover:text-white'
              }`
            }
          >
            <Icon className="w-5 h-5" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-6 py-4 border-t border-primary-700 text-xs text-primary-400">
        Credit AI Platform v1.0
      </div>
    </aside>
  );
}
