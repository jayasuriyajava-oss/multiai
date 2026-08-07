import React from 'react';
import { Database, Table, HardDrive, CheckCircle2 } from 'lucide-react';

interface DataSourceCardProps {
  datasetName: string;
  totalRows: number;
  totalColumns: number;
  qualityScore: number;
}

export const DataSourceCard: React.FC<DataSourceCardProps> = ({
  datasetName,
  totalRows,
  totalColumns,
  qualityScore,
}) => {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex items-center justify-between text-xs">
      <div className="flex items-center gap-3">
        <div className="p-2.5 bg-indigo-500/10 text-indigo-400 rounded-lg">
          <Database className="w-5 h-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-200 text-sm">{datasetName}</span>
            <span className="flex items-center gap-1 text-[11px] text-emerald-400 font-medium bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
              <CheckCircle2 className="w-3 h-3" /> Cleaned & Verified
            </span>
          </div>
          <div className="flex items-center gap-3 text-slate-400 mt-1">
            <span className="flex items-center gap-1"><Table className="w-3.5 h-3.5" /> {totalRows} Rows</span>
            <span className="flex items-center gap-1"><HardDrive className="w-3.5 h-3.5" /> {totalColumns} Columns</span>
          </div>
        </div>
      </div>

      <div className="text-right">
        <span className="text-[11px] text-slate-400 block">Data Quality</span>
        <span className="text-base font-bold text-emerald-400">{qualityScore}%</span>
      </div>
    </div>
  );
};
