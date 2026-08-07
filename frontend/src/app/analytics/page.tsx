'use client';

import React, { useEffect, useState } from 'react';
import { BarChart3, Play, RefreshCw } from 'lucide-react';
import { fetchSchema, executeQuery, DatasetSchema, QueryResult } from '@/lib/api';
import { ChartCard } from '@/components/ChartCard';
import { EvidenceCard } from '@/components/EvidenceCard';
import { SimpleBarChart } from '@/components/SimpleBarChart';

// Real official dataset columns
const OFFICIAL_DIMENSIONS = [
  'Department', 'Business_Unit', 'Region', 'Risk_Level', 'Priority_Level',
  'Decision_Outcome', 'Escalation_Level', 'Assigned_Agent', 'Query_Type',
  'Data_Source_System', 'Customer_Segment', 'KPI_Metric_Name', 'Root_Cause_Category',
  'Recommended_Action', 'Anomaly_Detected', 'SLA_Breached', 'Requires_Human_Review',
];

const OFFICIAL_METRICS = [
  'Revenue_Impact_USD', 'Cost_Savings_Potential_USD', 'Transaction_Amount_USD',
  'Processing_Time_Sec', 'Anomaly_Score', 'Confidence_Score', 'Data_Quality_Score',
  'KPI_Current_Value', 'KPI_Target_Value', 'Deviation_Percentage',
  'Query_Complexity_Score', 'Num_Agents_Involved', 'Input_Tokens', 'Output_Tokens',
  'Agent_Accuracy_Feedback',
];

const SUGGESTED_QUERIES = [
  { label: 'Revenue Impact by Department', dim: 'Department', met: 'Revenue_Impact_USD', agg: 'sum' },
  { label: 'Avg Anomaly Score by Business Unit', dim: 'Business_Unit', met: 'Anomaly_Score', agg: 'avg' },
  { label: 'Processing Time by Region', dim: 'Region', met: 'Processing_Time_Sec', agg: 'avg' },
  { label: 'Cost Savings by Department', dim: 'Department', met: 'Cost_Savings_Potential_USD', agg: 'sum' },
  { label: 'Confidence Score by Risk Level', dim: 'Risk_Level', met: 'Confidence_Score', agg: 'avg' },
  { label: 'Transaction Amount by Priority', dim: 'Priority_Level', met: 'Transaction_Amount_USD', agg: 'sum' },
];

export default function AnalyticsPage() {
  const [schema, setSchema] = useState<DatasetSchema | null>(null);
  const [dimension, setDimension] = useState<string>('Department');
  const [metric, setMetric] = useState<string>('Revenue_Impact_USD');
  const [aggregation, setAggregation] = useState<string>('sum');
  const [sortOrder, setSortOrder] = useState<string>('descending');
  const [queryResult, setQueryResult] = useState<QueryResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [queryError, setQueryError] = useState<string | null>(null);

  useEffect(() => {
    fetchSchema().then((s) => {
      setSchema(s);
      runAnalytics('Department', 'Revenue_Impact_USD', 'sum', 'descending');
    });
  }, []);

  const runAnalytics = async (dim: string, met: string, agg: string, sOrder: string) => {
    setLoading(true);
    setQueryError(null);
    try {
      const res = await executeQuery({
        dimension: dim,
        metric: met,
        aggregation: agg,
        sort: [{ field: met, direction: sOrder === 'descending' ? 'desc' : 'asc' }],
        limit: 15,
      });
      setQueryResult(res);
    } catch (err: any) {
      setQueryError(err.message || 'Query failed');
    } finally {
      setLoading(false);
    }
  };

  const handleRun = (e: React.FormEvent) => {
    e.preventDefault();
    runAnalytics(dimension, metric, aggregation, sortOrder);
  };

  const applySuggested = (q: typeof SUGGESTED_QUERIES[0]) => {
    setDimension(q.dim);
    setMetric(q.met);
    setAggregation(q.agg);
    runAnalytics(q.dim, q.met, q.agg, sortOrder);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
          <BarChart3 className="w-6 h-6 text-indigo-400" /> Interactive Analytics Engine
        </h1>
        <p className="text-xs text-slate-400">
          Query the official 200K-record enterprise dataset — all columns are real and validated.
        </p>
      </div>

      {/* Suggested Queries */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUERIES.map((q) => (
          <button
            key={q.label}
            onClick={() => applySuggested(q)}
            className="px-3 py-1.5 bg-slate-900 border border-slate-700 hover:border-indigo-500 text-slate-300 hover:text-white rounded-lg text-xs transition"
          >
            {q.label}
          </button>
        ))}
      </div>

      {/* Query Config Panel */}
      <form onSubmit={handleRun} className="bg-slate-900 border border-slate-800 rounded-xl p-4 grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
        {/* Dimension */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Dimension (Group By)</label>
          <select
            value={dimension}
            onChange={(e) => setDimension(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            {OFFICIAL_DIMENSIONS.map((d) => (
              <option key={d} value={d}>{d.replace(/_/g, ' ')}</option>
            ))}
          </select>
        </div>

        {/* Metric */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Metric Column</label>
          <select
            value={metric}
            onChange={(e) => setMetric(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            {OFFICIAL_METRICS.map((m) => (
              <option key={m} value={m}>{m.replace(/_/g, ' ')}</option>
            ))}
          </select>
        </div>

        {/* Aggregation */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Aggregation</label>
          <select
            value={aggregation}
            onChange={(e) => setAggregation(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            <option value="sum">SUM</option>
            <option value="avg">AVERAGE / MEAN</option>
            <option value="count">COUNT</option>
            <option value="min">MINIMUM</option>
            <option value="max">MAXIMUM</option>
          </select>
        </div>

        {/* Sort */}
        <div>
          <label className="block text-[11px] font-medium text-slate-400 mb-1">Sort Order</label>
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            className="w-full bg-slate-950 border border-slate-800 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          >
            <option value="descending">Descending (High to Low)</option>
            <option value="ascending">Ascending (Low to High)</option>
          </select>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition"
        >
          {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />} Execute Query
        </button>
      </form>

      {/* Error */}
      {queryError && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-300 text-xs">
          {queryError}
        </div>
      )}

      {/* Chart Output */}
      {queryResult && (
        <ChartCard
          title={`${aggregation.toUpperCase()}(${metric.replace(/_/g, ' ')}) by ${dimension.replace(/_/g, ' ')}`}
          subtitle={`${queryResult.record_count} group(s) — official dataset`}
        >
          <SimpleBarChart
            data={queryResult.result}
            dataKey={metric}
            labelKey={dimension}
            height={320}
            layout="horizontal"
          />
        </ChartCard>
      )}

      {/* Evidence */}
      {queryResult && (
        <EvidenceCard
          dataSource={queryResult.data_source}
          datasetVersion={queryResult.dataset_version}
          recordCount={queryResult.record_count}
          fieldsUsed={queryResult.fields_used}
        />
      )}
    </div>
  );
}
