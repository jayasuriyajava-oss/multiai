import React from 'react';
import { Database, ShieldCheck, Hash, Cpu } from 'lucide-react';

interface EvidenceCardProps {
  dataSource: string;
  datasetVersion: string;
  recordCount: number;
  fieldsUsed: string[];
  executionTimeMs?: number;
}

export const EvidenceCard: React.FC<EvidenceCardProps> = ({
  dataSource,
  datasetVersion,
  recordCount,
  fieldsUsed,
  executionTimeMs = 12,
}) => {
  return (
    <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4 text-xs font-mono text-slate-300 space-y-2">
      <div className="flex items-center justify-between border-b border-slate-800 pb-2">
        <div className="flex items-center gap-1.5 text-indigo-400 font-semibold">
          <ShieldCheck className="w-4 h-4" />
          <span>VERIFIED DATA EVIDENCE</span>
        </div>
        <span className="text-[10px] bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 px-2 py-0.5 rounded">
          {executionTimeMs}ms
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-slate-400">
        <div className="flex items-center gap-1">
          <Database className="w-3.5 h-3.5 text-slate-500" />
          <span>Source: <strong className="text-slate-200">{dataSource}</strong></span>
        </div>
        <div className="flex items-center gap-1">
          <Hash className="w-3.5 h-3.5 text-slate-500" />
          <span>Records: <strong className="text-slate-200">{recordCount}</strong></span>
        </div>
      </div>

      <div className="pt-1 border-t border-slate-900 flex flex-wrap items-center gap-1 text-[11px]">
        <span className="text-slate-500 flex items-center gap-1">
          <Cpu className="w-3 h-3" /> Fields:
        </span>
        {fieldsUsed.map((field) => (
          <span
            key={field}
            className="px-1.5 py-0.5 bg-slate-900 text-slate-300 border border-slate-800 rounded font-sans"
          >
            {field}
          </span>
        ))}
      </div>
    </div>
  );
};
