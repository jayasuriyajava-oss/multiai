'use client';

import React, { useEffect, useState } from 'react';
import {
  Database,
  DollarSign,
  AlertTriangle,
  ShieldAlert,
  Clock,
  UserCheck,
  TrendingUp,
  RefreshCw,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import { SimpleBarChart } from '@/components/SimpleBarChart';
import { fetchProfile, executeQuery, DatasetProfile, QueryResult } from '@/lib/api';
import { InsightCard } from '@/components/InsightCard';
import { ChartCard } from '@/components/ChartCard';
import { DataSourceCard } from '@/components/DataSourceCard';
import { EvidenceCard } from '@/components/EvidenceCard';

export default function OverviewPage() {
  const [profile, setProfile] = useState<DatasetProfile | null>(null);
  const [deptRevenue, setDeptRevenue] = useState<QueryResult | null>(null);
  const [deptAnomaly, setDeptAnomaly] = useState<QueryResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [profData, revData, anomData] = await Promise.all([
        fetchProfile(),
        executeQuery({
          dimension: 'Department',
          metric: 'Revenue_Impact_USD',
          aggregation: 'sum',
          sort: [{ field: 'Revenue_Impact_USD', direction: 'desc' }],
          limit: 8,
        }),
        executeQuery({
          dimension: 'Department',
          metric: 'Anomaly_Score',
          aggregation: 'avg',
          sort: [{ field: 'Anomaly_Score', direction: 'desc' }],
          limit: 8,
        }),
      ]);
      setProfile(profData);
      setDeptRevenue(revData);
      setDeptAnomaly(anomData);
    } catch (err: any) {
      setError(err.message || 'Failed to connect to backend dataset service');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-4">
        <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin" />
        <p className="text-xs font-mono text-slate-400">Loading official dataset...</p>
      </div>
    );
  }

  if (error || !profile) {
    return (
      <div className="p-6 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-300 text-sm">
        <h2 className="font-bold text-base mb-2">Dataset loading failed</h2>
        <p>{error || 'Dataset service is currently unreachable. Make sure the FastAPI backend is running.'}</p>
        <button
          onClick={loadData}
          className="mt-4 px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-semibold"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  // ── Real dataset KPI values ────────────────────────────────────────────
  const ns = profile.numeric_stats;
  const cd = profile.categorical_distribution;

  const totalRecords   = profile.shape.rows.toLocaleString();
  const totalCols      = profile.shape.columns;

  const avgConfidence  = ns['Confidence_Score']?.mean
    ? `${(ns['Confidence_Score'].mean * 100).toFixed(1)}%` : 'N/A';

  const avgProcessing  = ns['Processing_Time_Sec']?.mean
    ? `${ns['Processing_Time_Sec'].mean.toFixed(2)}s` : 'N/A';

  const totalRevenue   = ns['Revenue_Impact_USD']?.mean && profile.shape.rows
    ? `$${((ns['Revenue_Impact_USD'].mean * profile.shape.rows) / 1_000_000).toFixed(1)}M` : 'N/A';

  const totalAnomalies = (cd['Anomaly_Detected']?.['True'] ?? cd['Anomaly_Detected']?.['true'] ?? 0).toLocaleString();

  const highRiskCount  = (cd['Risk_Level']?.['High'] ?? 0 + (cd['Risk_Level']?.['Critical'] ?? 0)).toLocaleString();

  const humanReview    = (cd['Requires_Human_Review']?.['True'] ?? cd['Requires_Human_Review']?.['true'] ?? 0).toLocaleString();

  const slaBreached    = (cd['SLA_Breached']?.['True'] ?? cd['SLA_Breached']?.['true'] ?? 0).toLocaleString();

  const qualityScore   = profile.data_quality_score.toFixed(1);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight">Enterprise Decision Support Overview</h1>
          <p className="text-xs text-slate-400">
            Real-time analytics powered by the official hackathon dataset — {totalRecords} records, {totalCols} features.
          </p>
        </div>
        <button
          onClick={loadData}
          className="flex items-center gap-2 px-3 py-1.5 bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-lg text-xs text-slate-300 font-medium transition"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {/* Data source badge */}
      <DataSourceCard
        datasetName={profile.dataset_name}
        totalRows={profile.shape.rows}
        totalColumns={profile.shape.columns}
        qualityScore={profile.data_quality_score}
      />

      {/* KPI Grid — all values from official dataset */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <InsightCard title="Total Records"         value={totalRecords}   subtext="Official dataset rows"        icon={Database}     badgeText="Live" />
        <InsightCard title="Total Revenue Impact"  value={totalRevenue}   subtext="Sum Revenue_Impact_USD"       icon={DollarSign}   badgeText="Real" />
        <InsightCard title="Avg Confidence Score"  value={avgConfidence}  subtext="Avg Confidence_Score"         icon={TrendingUp}   badgeText="Actual" />
        <InsightCard title="Avg Processing Time"   value={avgProcessing}  subtext="Avg Processing_Time_Sec"      icon={Clock}        badgeText="Measured" />
        <InsightCard title="Total Anomalies"        value={totalAnomalies} subtext="Anomaly_Detected = True"      icon={AlertTriangle} badgeText="Flagged" />
        <InsightCard title="High / Critical Risk"  value={highRiskCount}  subtext="Risk_Level ∈ {High, Critical}" icon={ShieldAlert}  badgeText="Risk" />
        <InsightCard title="Human Review Needed"   value={humanReview}    subtext="Requires_Human_Review = True"  icon={UserCheck}    badgeText="Queue" />
        <InsightCard title="SLA Breached"          value={slaBreached}    subtext="SLA_Breached = True"          icon={XCircle}      badgeText="Breach" />
      </div>

      {/* Charts — real aggregated backend results */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard
          title="Revenue Impact by Department"
          subtitle="SUM(Revenue_Impact_USD) — official dataset"
        >
          {deptRevenue ? (
            <SimpleBarChart
              data={deptRevenue.result}
              dataKey="Revenue_Impact_USD"
              labelKey="Department"
              height={280}
              layout="horizontal"
              formatter={(v) => `$${(v / 1_000).toFixed(0)}K`}
            />
          ) : <p className="text-xs text-slate-500 p-4">No data available</p>}
        </ChartCard>

        <ChartCard
          title="Average Anomaly Score by Department"
          subtitle="AVG(Anomaly_Score) — official dataset"
        >
          {deptAnomaly ? (
            <SimpleBarChart
              data={deptAnomaly.result}
              dataKey="Anomaly_Score"
              labelKey="Department"
              height={280}
              layout="horizontal"
              formatter={(v) => v.toFixed(3)}
            />
          ) : <p className="text-xs text-slate-500 p-4">No data available</p>}
        </ChartCard>
      </div>

      {/* Evidence footer */}
      {deptRevenue && (
        <EvidenceCard
          dataSource={deptRevenue.data_source}
          datasetVersion={deptRevenue.dataset_version}
          recordCount={deptRevenue.record_count}
          fieldsUsed={deptRevenue.fields_used}
        />
      )}
    </div>
  );
}
