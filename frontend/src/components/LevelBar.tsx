'use client';

import React from 'react';

interface LevelBarProps {
  label: string;
  value: number;        // 0–1 (fraction) OR 0–100 (percent) — auto-detected
  sourceField?: string; // e.g. "Confidence_Score"
  colorClass?: string;  // Tailwind color override
}

export const LevelBar: React.FC<LevelBarProps> = ({
  label,
  value,
  sourceField,
  colorClass,
}) => {
  // Normalise to 0–100
  const pct = Math.min(100, Math.max(0, value > 1 ? value : value * 100));

  // Auto-colour by percentage
  let barColor = colorClass;
  if (!barColor) {
    if (pct >= 80) barColor = 'bg-emerald-500';
    else if (pct >= 60) barColor = 'bg-amber-500';
    else if (pct >= 40) barColor = 'bg-orange-500';
    else barColor = 'bg-rose-500';
  }

  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-1">
        <span className="text-[11px] font-medium text-slate-300">{label}</span>
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-mono text-slate-400">{pct.toFixed(1)}%</span>
          {sourceField && (
            <span className="text-[10px] text-slate-500 font-mono">{sourceField}</span>
          )}
        </div>
      </div>
      <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
};
