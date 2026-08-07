'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  Bot, 
  Database, 
  BarChart3, 
  AlertTriangle, 
  LineChart, 
  FileText,
  Activity,
  Users
} from 'lucide-react';
import { DatasetStatusBadge } from './DatasetStatusBadge';

const navItems = [
  { name: 'Overview', href: '/', icon: LayoutDashboard },
  { name: 'AI Analyst', href: '/analyst', icon: Bot },
  { name: 'Dataset Explorer', href: '/dataset', icon: Database },
  { name: 'Analytics', href: '/analytics', icon: BarChart3 },
  { name: 'Anomalies', href: '/anomalies', icon: AlertTriangle },
  { name: 'Forecasts', href: '/forecasts', icon: LineChart },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Customer Intelligence', href: '/customer-intelligence', icon: Users },
];

export const NavigationShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex font-sans antialiased">
      {/* Sidebar Navigation */}
      <aside className="w-64 bg-slate-900/90 border-r border-slate-800 flex flex-col justify-between p-4 sticky top-0 h-screen z-20">
        <div>
          {/* Header Branding */}
          <div className="flex items-center gap-3 px-2 py-3 mb-6 border-b border-slate-800">
            <div className="p-2 bg-indigo-600 rounded-lg text-white shadow-lg shadow-indigo-500/20">
              <Activity className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-bold text-sm text-white tracking-wide">Enterprise Analyst</h1>
              <p className="text-[11px] text-slate-400">Multi-Agent Support</p>
            </div>
          </div>

          {/* Nav List */}
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-xs font-medium transition-all ${
                    isActive
                      ? 'bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-indigo-400' : 'text-slate-400'}`} />
                  <span>{item.name}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Footer Official Dataset Status Badge */}
        <div className="pt-4 border-t border-slate-800">
          <DatasetStatusBadge />
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto min-h-screen bg-slate-950 p-8">
        {children}
      </main>
    </div>
  );
};
