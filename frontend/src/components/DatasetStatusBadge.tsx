'use client';

import React, { useEffect, useState } from 'react';
import { Database, CheckCircle2, AlertTriangle, XCircle, RefreshCw } from 'lucide-react';
import { fetchDatasetStatus, DatasetStatus } from '@/lib/api';

export const DatasetStatusBadge: React.FC = () => {
  const [statusInfo, setStatusInfo] = useState<DatasetStatus | null>(null);

  const loadStatus = async () => {
    try {
      const data = await fetchDatasetStatus();
      setStatusInfo(data);
    } catch {
      setStatusInfo({ status: 'ERROR', error: 'Service unreachable' });
    }
  };

  useEffect(() => {
    loadStatus();
    const interval = setInterval(loadStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  if (!statusInfo) {
    return (
      <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-900 border border-slate-800 rounded-lg text-slate-400 text-xs">
        <RefreshCw className="w-3 h-3 animate-spin" /> Loading dataset status...
      </div>
    );
  }

  const isReady = statusInfo.status === 'READY';

  return (
    <div className={`p-3 rounded-xl border transition-all ${
      isReady ? 'bg-slate-900/90 border-slate-800' : 'bg-rose-950/40 border-rose-800'
    }`}>
      <div className="flex items-center justify-between mb-1.5">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-200">
          <Database className="w-3.5 h-3.5 text-indigo-400" />
          <span>OFFICIAL DATASET</span>
        </div>
        <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
          isReady ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
        }`}>
          {isReady ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
          {statusInfo.status}
        </span>
      </div>

      {isReady ? (
        <div className="space-y-0.5 text-[11px] font-mono text-slate-400">
          <div className="truncate text-slate-300 font-semibold">{statusInfo.filename}</div>
          <div>Rows: <span className="text-white font-bold">{statusInfo.rows?.toLocaleString()}</span> | Cols: <span className="text-white font-bold">{statusInfo.columns}</span></div>
          <div>Missing: {statusInfo.missing_values?.toLocaleString()} | Dups: {statusInfo.duplicate_rows}</div>
        </div>
      ) : (
        <div className="text-[10px] text-rose-300 leading-tight">
          {statusInfo.error || 'Official dataset not found in data/official/'}
        </div>
      )}
    </div>
  );
};
