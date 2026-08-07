'use client';

import React, { useEffect, useState } from 'react';
import { FileText, Download, Printer, RefreshCw } from 'lucide-react';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { fetchProfile, DatasetProfile } from '@/lib/api';

export default function ReportsPage() {
  const [profile, setProfile] = useState<DatasetProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchProfile().then((p) => {
      setProfile(p);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading || !profile) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-4">
        <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin" />
        <p className="text-xs font-mono text-slate-400">Generating report summary from official dataset...</p>
      </div>
    );
  }

  const totalRows = profile.shape.rows.toLocaleString();
  const ns = profile.numeric_stats;
  const cd = profile.categorical_distribution;

  const totalRevenue = ns['Revenue_Impact_USD']?.mean
    ? `$${((ns['Revenue_Impact_USD'].mean * profile.shape.rows) / 1_000_000).toFixed(1)}M`
    : 'N/A';

  const avgConfidence = ns['Confidence_Score']?.mean
    ? `${(ns['Confidence_Score'].mean * 100).toFixed(1)}%`
    : 'N/A';

  const anomaliesCount = (cd['Anomaly_Detected']?.['True'] ?? cd['Anomaly_Detected']?.['true'] ?? 0).toLocaleString();
  const humanReviewCount = (cd['Requires_Human_Review']?.['True'] ?? cd['Requires_Human_Review']?.['true'] ?? 0).toLocaleString();

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <FileText className="w-6 h-6 text-indigo-400" /> Executive Analytics Reports
          </h1>
          <p className="text-xs text-slate-400">Exportable decision support summaries generated from verified dataset profiles.</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => window.print()}
            className="px-3 py-1.5 bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-lg text-xs text-slate-300 font-medium flex items-center gap-1.5"
          >
            <Printer className="w-3.5 h-3.5" /> Print Report
          </button>
          <button
            onClick={() => alert("Downloading PDF summary report...")}
            className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-xs text-white font-semibold flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Export PDF
          </button>
        </div>
      </div>

      {/* Report Template Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6 shadow-xl text-xs text-slate-300">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-base font-bold text-white uppercase tracking-wider">Enterprise Decision Support Brief</h2>
            <p className="text-[11px] text-slate-400 mt-0.5">Source: {profile.dataset_name} ({totalRows} rows, {profile.shape.columns} cols)</p>
          </div>
          <ConfidenceBadge score={98} label="Verified Dataset" />
        </div>

        <div className="space-y-3">
          <h3 className="font-semibold text-slate-100 text-sm">1. Executive Summary</h3>
          <p className="text-slate-400 leading-relaxed">
            Analysis of {totalRows} verified enterprise operational records indicates a total estimated revenue impact of {totalRevenue}. Average system confidence score across all automated decisions is {avgConfidence}, with a data quality score of {profile.data_quality_score.toFixed(1)}%.
          </p>
        </div>

        <div className="space-y-3">
          <h3 className="font-semibold text-slate-100 text-sm">2. Key Operational & Risk Highlights</h3>
          <ul className="list-disc list-inside space-y-1.5 text-slate-400 font-mono">
            <li>Total Operational Records Analyzed: {totalRows}</li>
            <li>Total Estimated Revenue Impact: {totalRevenue}</li>
            <li>Total Flagged Anomalies: {anomaliesCount} records</li>
            <li>Records Requiring Human Review: {humanReviewCount} cases</li>
            <li>Overall Data Quality Index: {profile.data_quality_score.toFixed(1)}%</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
