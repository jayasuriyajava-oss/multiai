'use client';

import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Database, Calculator, ShieldCheck, AlertCircle, FileText } from 'lucide-react';

interface ExplainabilityPanelProps {
  summary?: string;
  fieldsUsed?: string[];
  filtersUsed?: Record<string, any>[];
  calculationMethod?: string;
  confidenceScore?: number;
  caveats?: string[];
  dataSource?: string;
  datasetVersion?: string;
}

export const ExplainabilityPanel: React.FC<ExplainabilityPanelProps> = ({
  summary,
  fieldsUsed = [],
  filtersUsed = [],
  calculationMethod = "Deterministic pandas aggregation over validated official dataset",
  confidenceScore = 95,
  caveats = [],
  dataSource = "enterprise_multiagent_decision_support (official)",
  datasetVersion = "2.0.0-official"
}) => {
  const [openSection, setOpenSection] = useState<string | null>('summary');

  const toggle = (sec: string) => {
    setOpenSection(openSection === sec ? null : sec);
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden text-xs">
      <div className="px-4 py-2.5 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between font-semibold text-slate-300">
        <span className="flex items-center gap-1.5">
          <ShieldCheck className="w-4 h-4 text-emerald-400" /> Explainability & Evidence Audit Trail
        </span>
        <span className="text-[10px] font-mono text-emerald-400 px-2 py-0.5 bg-emerald-500/10 rounded border border-emerald-500/20">
          {confidenceScore}% Verified
        </span>
      </div>

      <div className="divide-y divide-slate-800/60">
        {/* 1. Data Used */}
        <div>
          <button
            onClick={() => toggle('data')}
            className="w-full px-4 py-2 flex items-center justify-between text-left text-slate-300 hover:bg-slate-800/40"
          >
            <span className="flex items-center gap-2 font-medium">
              <Database className="w-3.5 h-3.5 text-indigo-400" /> Data Source & Fields Used
            </span>
            {openSection === 'data' ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
          {openSection === 'data' && (
            <div className="px-4 py-2.5 bg-slate-950/40 text-slate-400 space-y-1.5 font-mono text-[11px]">
              <div><strong>Source:</strong> {dataSource}</div>
              <div><strong>Version:</strong> {datasetVersion}</div>
              <div><strong>Columns Referenced:</strong> {fieldsUsed.length > 0 ? fieldsUsed.join(', ') : 'None'}</div>
              <div><strong>Active Filters:</strong> {filtersUsed.length > 0 ? JSON.stringify(filtersUsed) : 'None'}</div>
            </div>
          )}
        </div>

        {/* 2. Calculation Method */}
        <div>
          <button
            onClick={() => toggle('calc')}
            className="w-full px-4 py-2 flex items-center justify-between text-left text-slate-300 hover:bg-slate-800/40"
          >
            <span className="flex items-center gap-2 font-medium">
              <Calculator className="w-3.5 h-3.5 text-indigo-400" /> Calculation Engine
            </span>
            {openSection === 'calc' ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
          {openSection === 'calc' && (
            <div className="px-4 py-2.5 bg-slate-950/40 text-slate-400 text-[11px] leading-relaxed">
              {calculationMethod}
            </div>
          )}
        </div>

        {/* 3. Limitations & Guardrails */}
        <div>
          <button
            onClick={() => toggle('limitations')}
            className="w-full px-4 py-2 flex items-center justify-between text-left text-slate-300 hover:bg-slate-800/40"
          >
            <span className="flex items-center gap-2 font-medium">
              <AlertCircle className="w-3.5 h-3.5 text-amber-400" /> Limitations & Audit Caveats
            </span>
            {openSection === 'limitations' ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
          {openSection === 'limitations' && (
            <div className="px-4 py-2.5 bg-slate-950/40 text-slate-400 text-[11px] space-y-1">
              {caveats.length > 0 ? (
                caveats.map((c, i) => <div key={i}>• {c}</div>)
              ) : (
                <div>• Analysis performed deterministically over validated official enterprise dataset.</div>
              )}
              <div>• Correlation measures linear association ONLY; physical causation is NOT proven without experimental control.</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
