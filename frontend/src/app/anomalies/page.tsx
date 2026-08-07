'use client';

import React, { useEffect, useState } from 'react';
import { AlertTriangle, ShieldAlert, RefreshCw } from 'lucide-react';
import { executeQuery, QueryResult } from '@/lib/api';
import { EvidenceCard } from '@/components/EvidenceCard';
import { RiskBadge } from '@/components/RiskBadge';

export default function AnomaliesPage() {
  const [anomalies, setAnomalies] = useState<QueryResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnomalies = async () => {
    setLoading(true);
    setError(null);
    try {
      // Query official dataset where Anomaly_Detected == true
      const res = await executeQuery({
        filters: [
          { field: "Anomaly_Detected", operator: "eq", value: true }
        ],
        limit: 50
      });
      setAnomalies(res);
    } catch (err: any) {
      setError(err.message || 'Failed to query anomalies');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnomalies();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-4">
        <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin" />
        <p className="text-xs font-mono text-slate-400">Scanning official dataset for Anomaly_Detected = True...</p>
      </div>
    );
  }

  if (error || !anomalies) {
    return (
      <div className="p-6 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-300 text-sm">
        <h2 className="font-bold text-base mb-2">Anomaly Query Warning</h2>
        <p>{error || 'Dataset query service unreachable.'}</p>
        <button onClick={fetchAnomalies} className="mt-4 px-4 py-2 bg-rose-600 text-white rounded-lg text-xs">Retry</button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <AlertTriangle className="w-6 h-6 text-rose-400" /> Anomaly & Outlier Inspector
          </h1>
          <p className="text-xs text-slate-400">Flagged records requiring human review or risk mitigation (Anomaly_Detected = True).</p>
        </div>
        <span className="px-3 py-1 bg-rose-500/10 text-rose-400 border border-rose-500/30 rounded-lg text-xs font-semibold">
          {anomalies.record_count} Records Flagged
        </span>
      </div>

      {/* Anomalous Records Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between text-xs text-slate-400">
          <span className="flex items-center gap-1.5 text-slate-200">
            <ShieldAlert className="w-4 h-4 text-rose-400" /> Detected Anomaly Subset (Official Dataset)
          </span>
          <span className="font-mono text-[11px] text-slate-500">Anomaly_Detected = True</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 font-mono text-[11px]">
                <th className="p-3">Record ID</th>
                <th className="p-3">Department</th>
                <th className="p-3">Business Unit</th>
                <th className="p-3">Risk Level</th>
                <th className="p-3">Anomaly Score</th>
                <th className="p-3">Revenue Impact</th>
                <th className="p-3">Processing Time</th>
                <th className="p-3">Human Review</th>
              </tr>
            </thead>
            <tbody>
              {anomalies.result.map((row, idx) => (
                <tr key={idx} className="border-b border-slate-800/60 hover:bg-slate-800/40 text-slate-300">
                  <td className="p-3 font-mono text-indigo-400 font-semibold">{row.Record_ID}</td>
                  <td className="p-3">{row.Department}</td>
                  <td className="p-3">{row.Business_Unit}</td>
                  <td className="p-3"><RiskBadge level={row.Risk_Level || 'Low'} small /></td>
                  <td className="p-3 font-mono text-amber-400">{Number(row.Anomaly_Score || 0).toFixed(3)}</td>
                  <td className="p-3 font-medium text-white">${Number(row.Revenue_Impact_USD || 0).toLocaleString()}</td>
                  <td className="p-3 font-mono text-slate-400">{Number(row.Processing_Time_Sec || 0).toFixed(2)}s</td>
                  <td className="p-3">
                    <span className={`px-2 py-0.5 text-[10px] font-semibold border rounded ${
                      row.Requires_Human_Review ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' : 'bg-slate-800 text-slate-400 border-slate-700'
                    }`}>
                      {row.Requires_Human_Review ? 'REQUIRED' : 'AUTO-RESOLVED'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <EvidenceCard
        dataSource={anomalies.data_source}
        datasetVersion={anomalies.dataset_version}
        recordCount={anomalies.record_count}
        fieldsUsed={anomalies.fields_used}
      />
    </div>
  );
}
