'use client';

import React, { useEffect, useState, useMemo } from 'react';
import {
  Database, RefreshCw, Search, ChevronLeft, ChevronRight,
  Columns, Eye, X, CheckSquare, Square, Filter, ArrowUpDown,
  Maximize2, ChevronDown, Check, Layers
} from 'lucide-react';
import { fetchSchema, fetchProfile, executeQuery, DatasetSchema, DatasetProfile, QueryResult } from '@/lib/api';

// Grouping categories mapping based on official schema fields

const DEFAULT_VISIBLE_COLS = [
  'Record_ID', 'Transaction_Date', 'Department', 'Business_Unit', 'Region',
  'Risk_Level', 'Decision_Outcome', 'Revenue_Impact_USD', 'Processing_Time_Sec',
  'Requires_Human_Review'
];

export default function DatasetExplorerPage() {
  const [schema, setSchema] = useState<DatasetSchema | null>(null);
  const [profile, setProfile] = useState<DatasetProfile | null>(null);
  const [data, setData] = useState<QueryResult | null>(null);
  
  // Controls & Filters
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [loading, setLoading] = useState(true);
  
  // Selected Columns
  const [visibleColumns, setVisibleColumns] = useState<string[]>(DEFAULT_VISIBLE_COLS);
  const [showColumnModal, setShowColumnModal] = useState(false);
  const [colSearch, setColSearch] = useState('');
  
  // Detail Modal
  const [selectedRecord, setSelectedRecord] = useState<Record<string, any> | null>(null);
  
  // Full Schema Modal
  const [showSchemaModal, setShowSchemaModal] = useState(false);
  
  // Filters & Sorting
  const [selectedDeptFilter, setSelectedDeptFilter] = useState<string>('ALL');
  const [selectedRiskFilter, setSelectedRiskFilter] = useState<string>('ALL');
  const [sortField, setSortField] = useState<string>('Record_ID');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');

  // Text Expansion Modal/Drawer
  const [expandedText, setExpandedText] = useState<{ title: string; content: string } | null>(null);

  const loadDataset = async () => {
    setLoading(true);
    try {
      const filters: any[] = [];
      if (selectedDeptFilter !== 'ALL') {
        filters.push({ field: 'Department', operator: 'eq', value: selectedDeptFilter });
      }
      if (selectedRiskFilter !== 'ALL') {
        filters.push({ field: 'Risk_Level', operator: 'eq', value: selectedRiskFilter });
      }

      const [schData, profData, rawData] = await Promise.all([
        schema ? Promise.resolve(schema) : fetchSchema(),
        profile ? Promise.resolve(profile) : fetchProfile(),
        executeQuery({
          limit: pageSize,
          offset: page * pageSize,
          filters: filters.length > 0 ? filters : undefined,
          sort: sortField ? [{ field: sortField, direction: sortDir }] : undefined
        })
      ]);
      setSchema(schData);
      setProfile(profData);
      setData(rawData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDataset();
  }, [page, pageSize, selectedDeptFilter, selectedRiskFilter, sortField, sortDir]);

  // Derived column metadata map
  const columnTypeMap = useMemo(() => {
    const map: Record<string, string> = {};
    if (schema) {
      schema.columns.forEach((col) => {
        map[col.name] = col.inferred_type.toUpperCase();
      });
    }
    return map;
  }, [schema]);

  if (!schema || !profile || !data) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-4">
        <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin" />
        <p className="text-xs font-mono text-slate-400">Loading 37-column official dataset explorer...</p>
      </div>
    );
  }

  const allColumnNames = schema.columns.map((c) => c.name);
  const COLUMN_GROUPS = { 'All Columns': allColumnNames };
  const totalPages = Math.ceil(schema.total_rows / pageSize);

  // Column Selector Filtering
  const filteredColumnsForSelector = allColumnNames.filter((col) =>
    col.toLowerCase().includes(colSearch.toLowerCase())
  );

  const toggleColumn = (colName: string) => {
    setVisibleColumns((prev) =>
      prev.includes(colName) ? prev.filter((c) => c !== colName) : [...prev, colName]
    );
  };

  const handleSelectAllCols = () => setVisibleColumns([...allColumnNames]);
  const handleClearAllCols = () => setVisibleColumns(['Record_ID']);
  const handleResetDefaultCols = () => setVisibleColumns([...DEFAULT_VISIBLE_COLS]);

  // Order visible columns according to schema order
  const activeColumnsInOrder = allColumnNames.filter((col) => visibleColumns.includes(col));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Database className="w-6 h-6 text-indigo-400" /> Dataset Explorer
          </h1>
          <p className="text-xs text-slate-400">
            Interactive multi-column inspector — {schema.total_rows.toLocaleString()} records across all {schema.total_columns} official dataset features.
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setShowColumnModal(true)}
            className="px-3 py-1.5 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/40 text-indigo-300 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <Columns className="w-4 h-4" /> Columns ({visibleColumns.length}/{schema.total_columns})
          </button>

          <button
            onClick={() => setShowSchemaModal(true)}
            className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition"
          >
            <Layers className="w-4 h-4 text-slate-400" /> View Full Schema
          </button>
        </div>
      </div>

      {/* Dataset Profile Summary Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
        <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-500 font-mono block">TOTAL RECORDS</span>
          <span className="text-base font-bold text-white">{profile.shape.rows.toLocaleString()}</span>
        </div>
        <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-500 font-mono block">TOTAL COLUMNS</span>
          <span className="text-base font-bold text-indigo-400">{profile.shape.columns} Features</span>
        </div>
        <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-500 font-mono block">DATA QUALITY SCORE</span>
          <span className="text-base font-bold text-emerald-400">{profile.data_quality_score.toFixed(1)}%</span>
        </div>
        <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl">
          <span className="text-[10px] text-slate-500 font-mono block">VISIBLE COLUMNS</span>
          <span className="text-base font-bold text-slate-300">{visibleColumns.length} Selected</span>
        </div>
      </div>

      {/* Controls Bar: Filters, Sorting, Page Size */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          {/* Department Filter */}
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400 font-mono text-[11px]">Dept:</span>
            <select
              value={selectedDeptFilter}
              onChange={(e) => { setSelectedDeptFilter(e.target.value); setPage(0); }}
              className="bg-slate-950 border border-slate-800 text-slate-200 rounded-lg px-2.5 py-1 text-xs focus:outline-none focus:border-indigo-500"
            >
              <option value="ALL">All Departments</option>
              {['Finance', 'HR', 'IT', 'Legal', 'Marketing', 'Operations', 'Procurement', 'Sales', 'Supply Chain'].map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          {/* Risk Level Filter */}
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400 font-mono text-[11px]">Risk:</span>
            <select
              value={selectedRiskFilter}
              onChange={(e) => { setSelectedRiskFilter(e.target.value); setPage(0); }}
              className="bg-slate-950 border border-slate-800 text-slate-200 rounded-lg px-2.5 py-1 text-xs focus:outline-none focus:border-indigo-500"
            >
              <option value="ALL">All Risk Levels</option>
              {['Low', 'Medium', 'High', 'Critical'].map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>

          {/* Sorting Control */}
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400 font-mono text-[11px]">Sort:</span>
            <select
              value={sortField}
              onChange={(e) => setSortField(e.target.value)}
              className="bg-slate-950 border border-slate-800 text-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-indigo-500"
            >
              {allColumnNames.map((col) => (
                <option key={col} value={col}>{col}</option>
              ))}
            </select>
            <button
              onClick={() => setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))}
              className="p-1 bg-slate-950 border border-slate-800 text-slate-300 hover:text-white rounded-lg flex items-center justify-center"
              title="Toggle Asc/Desc"
            >
              <ArrowUpDown className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Page Size & Pagination */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="text-slate-400 font-mono text-[11px]">Rows per page:</span>
            <select
              value={pageSize}
              onChange={(e) => { setPageSize(Number(e.target.value)); setPage(0); }}
              className="bg-slate-950 border border-slate-800 text-slate-200 rounded-lg px-2 py-1 text-xs focus:outline-none focus:border-indigo-500"
            >
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
          </div>

          <div className="flex items-center gap-1">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0 || loading}
              className="px-2.5 py-1 bg-slate-950 border border-slate-800 disabled:opacity-50 hover:border-slate-700 rounded-lg text-slate-300 flex items-center gap-1 font-mono text-xs"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <span className="text-slate-400 font-mono text-xs px-1">
              {page + 1} / {totalPages.toLocaleString()}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={page >= totalPages - 1 || loading}
              className="px-2.5 py-1 bg-slate-950 border border-slate-800 disabled:opacity-50 hover:border-slate-700 rounded-lg text-slate-300 flex items-center gap-1 font-mono text-xs"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Main Table with Fixed Sidebar Margin & Horizontal Scroll */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden shadow-xl">
        <div className="px-4 py-2.5 border-b border-slate-800 flex items-center justify-between text-xs text-slate-400 bg-slate-950/40">
          <span>
            Showing records <strong>{page * pageSize + 1}</strong> to <strong>{Math.min(schema.total_rows, (page + 1) * pageSize)}</strong> of <strong>{schema.total_rows.toLocaleString()}</strong>
          </span>
          <span className="font-mono text-[11px] text-indigo-400">
            {activeColumnsInOrder.length} of 37 Columns Displayed
          </span>
        </div>

        {/* Horizontal Scroll Container */}
        <div className="overflow-x-auto max-w-full">
          {loading ? (
            <div className="p-12 text-center text-slate-500 text-xs font-mono flex items-center justify-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-indigo-400" /> Loading server records...
            </div>
          ) : (
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 border-b border-slate-800 text-slate-400 font-mono text-[11px]">
                  {/* Fixed Sticky Action Header */}
                  <th className="p-3 sticky left-0 z-20 bg-slate-950 border-r border-slate-800 w-16 text-center">
                    ACTION
                  </th>

                  {/* Dynamic Column Headers */}
                  {activeColumnsInOrder.map((colName) => (
                    <th key={colName} className="p-3 font-semibold uppercase whitespace-nowrap min-w-[140px]">
                      <div className="flex flex-col gap-0.5">
                        <span className="text-slate-200">{colName}</span>
                        <span className="text-[9px] text-indigo-400 font-normal">
                          {columnTypeMap[colName] || 'TEXT'}
                        </span>
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.result.map((row, rIdx) => (
                  <tr key={rIdx} className="border-b border-slate-800/60 hover:bg-slate-800/40 text-slate-300">
                    {/* Fixed Sticky Row Action Column */}
                    <td className="p-2 sticky left-0 z-10 bg-slate-900 border-r border-slate-800 text-center">
                      <button
                        onClick={() => setSelectedRecord(row)}
                        className="px-2 py-1 bg-indigo-600/20 hover:bg-indigo-600/40 border border-indigo-500/30 text-indigo-300 rounded text-[10px] font-mono flex items-center gap-1 mx-auto transition"
                      >
                        <Eye className="w-3 h-3" /> View
                      </button>
                    </td>

                    {/* Dynamic Data Cells */}
                    {activeColumnsInOrder.map((colName) => {
                      const val = row[colName];
                      const valStr = val !== null && val !== undefined ? String(val) : '-';
                      const isLongText = valStr.length > 40;

                      return (
                        <td key={colName} className="p-3 whitespace-nowrap max-w-[260px] truncate">
                          {isLongText ? (
                            <div className="flex items-center gap-1">
                              <span className="truncate">{valStr}</span>
                              <button
                                onClick={() => setExpandedText({ title: colName, content: valStr })}
                                className="text-[10px] text-indigo-400 hover:underline font-mono shrink-0 ml-1"
                              >
                                [more]
                              </button>
                            </div>
                          ) : typeof val === 'boolean' ? (
                            <span
                              className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold ${
                                val ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' : 'bg-slate-800 text-slate-400'
                              }`}
                            >
                              {val ? 'TRUE' : 'FALSE'}
                            </span>
                          ) : colName === 'Risk_Level' ? (
                            <span
                              className={`px-1.5 py-0.5 rounded text-[10px] font-mono font-semibold ${
                                val === 'Critical' || val === 'High'
                                  ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20'
                                  : val === 'Medium'
                                  ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                                  : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                              }`}
                            >
                              {valStr}
                            </span>
                          ) : (
                            valStr
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* ========================================================================= */}
      {/* STEP 5 & 6 — COLUMN SELECTOR MODAL                                        */}
      {/* ========================================================================= */}
      {showColumnModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-3xl max-h-[85vh] flex flex-col shadow-2xl">
            {/* Modal Header */}
            <div className="p-4 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Columns className="w-5 h-5 text-indigo-400" />
                <h2 className="text-base font-bold text-white">Select Columns ({visibleColumns.length}/37)</h2>
              </div>
              <button
                onClick={() => setShowColumnModal(false)}
                className="p-1 text-slate-400 hover:text-white rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Subheader: Search + Actions */}
            <div className="p-4 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3 bg-slate-950/50">
              {/* Search Bar */}
              <div className="relative flex-1 min-w-[200px]">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="Search columns (e.g. risk, agent, kpi)..."
                  value={colSearch}
                  onChange={(e) => setColSearch(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                />
              </div>

              {/* Action Buttons */}
              <div className="flex items-center gap-2 text-xs">
                <button
                  onClick={handleSelectAllCols}
                  className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg font-mono text-[11px]"
                >
                  Select All
                </button>
                <button
                  onClick={handleClearAllCols}
                  className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg font-mono text-[11px]"
                >
                  Clear All
                </button>
                <button
                  onClick={handleResetDefaultCols}
                  className="px-2.5 py-1 bg-indigo-600/20 text-indigo-300 border border-indigo-500/30 rounded-lg font-mono text-[11px]"
                >
                  Reset Default
                </button>
              </div>
            </div>

            {/* Grouped Columns List */}
            <div className="p-4 overflow-y-auto space-y-5 flex-1">
              {Object.entries(COLUMN_GROUPS).map(([groupTitle, groupCols]) => {
                const matchingCols = groupCols.filter((col) =>
                  filteredColumnsForSelector.includes(col)
                );
                if (matchingCols.length === 0) return null;

                return (
                  <div key={groupTitle} className="space-y-2">
                    <h4 className="text-[11px] font-bold text-indigo-400 font-mono tracking-wider border-b border-slate-800/80 pb-1">
                      {groupTitle}
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2">
                      {matchingCols.map((colName) => {
                        const isChecked = visibleColumns.includes(colName);
                        return (
                          <label
                            key={colName}
                            onClick={() => toggleColumn(colName)}
                            className={`flex items-center justify-between p-2 rounded-lg border text-xs cursor-pointer transition ${
                              isChecked
                                ? 'bg-indigo-950/40 border-indigo-500/50 text-white'
                                : 'bg-slate-950 border-slate-800 text-slate-400 hover:border-slate-700'
                            }`}
                          >
                            <span className="font-semibold truncate mr-1">{colName}</span>
                            <span className="px-1.5 py-0.5 bg-slate-900 text-[9px] font-mono text-slate-400 rounded">
                              {columnTypeMap[colName]}
                            </span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Modal Footer */}
            <div className="p-4 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setShowColumnModal(false)}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
              >
                Apply Selection
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* STEP 13 — RECORD DETAIL MODAL (DRAWER) SHOWING ALL 37 COLUMNS             */}
      {/* ========================================================================= */}
      {selectedRecord && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl">
            <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/50">
              <div>
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <Database className="w-5 h-5 text-indigo-400" />
                  Record Inspection — {selectedRecord['Record_ID'] || 'ENT-RECORD'}
                </h2>
                <p className="text-xs text-slate-400">Complete raw 37-column breakdown</p>
              </div>
              <button
                onClick={() => setSelectedRecord(null)}
                className="p-1 text-slate-400 hover:text-white rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6">
              {Object.entries(COLUMN_GROUPS).map(([groupTitle, groupCols]) => (
                <div key={groupTitle} className="space-y-3">
                  <h3 className="text-xs font-bold text-indigo-400 font-mono tracking-wider border-b border-slate-800 pb-1">
                    {groupTitle}
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
                    {groupCols.map((colName) => {
                      const val = selectedRecord[colName];
                      const valStr = val !== null && val !== undefined ? String(val) : '-';
                      return (
                        <div key={colName} className="p-2.5 bg-slate-950 border border-slate-800/80 rounded-lg space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="text-[10px] text-slate-500 font-mono uppercase">{colName}</span>
                            <span className="text-[9px] px-1 py-0.2 bg-slate-900 text-slate-400 rounded">
                              {columnTypeMap[colName]}
                            </span>
                          </div>
                          <div className="text-slate-200 font-semibold break-words">
                            {typeof val === 'boolean' ? (
                              <span className={val ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                                {val ? 'TRUE' : 'FALSE'}
                              </span>
                            ) : (
                              valStr
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>

            <div className="p-4 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setSelectedRecord(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-xs font-semibold"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* STEP 16 — COMPLETE SCHEMA MODAL                                           */}
      {/* ========================================================================= */}
      {showSchemaModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-5xl max-h-[85vh] flex flex-col shadow-2xl">
            <div className="p-4 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white flex items-center gap-2">
                  <Layers className="w-5 h-5 text-indigo-400" /> Official Dataset 37-Column Schema Directory
                </h2>
                <p className="text-xs text-slate-400">Complete metadata & classification list</p>
              </div>
              <button onClick={() => setShowSchemaModal(false)} className="p-1 text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-4 overflow-y-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
              {schema.columns.map((col) => (
                <div key={col.name} className="p-3 bg-slate-950 border border-slate-800 rounded-xl space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-200">{col.name}</span>
                    <span className="px-1.5 py-0.5 bg-indigo-500/10 text-indigo-300 rounded text-[10px] uppercase font-mono font-semibold">
                      {col.inferred_type}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-400 flex justify-between font-mono">
                    <span>DataType: {col.dtype}</span>
                    <span>Unique: {col.unique_values_count}</span>
                  </div>
                  <div className="text-[10px] text-slate-500 flex justify-between font-mono">
                    <span>Null Count: {col.null_count}</span>
                    <span>Null %: {col.null_percentage}%</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="p-4 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setShowSchemaModal(false)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white rounded-lg text-xs font-semibold"
              >
                Close Directory
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ========================================================================= */}
      {/* LONG TEXT EXPANSION MODAL                                                 */}
      {/* ========================================================================= */}
      {expandedText && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl w-full max-w-xl p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white font-mono uppercase">{expandedText.title}</h3>
              <button onClick={() => setExpandedText(null)} className="p-1 text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed bg-slate-950 border border-slate-800 p-4 rounded-xl font-mono whitespace-pre-wrap">
              {expandedText.content}
            </p>
            <div className="flex justify-end">
              <button
                onClick={() => setExpandedText(null)}
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
