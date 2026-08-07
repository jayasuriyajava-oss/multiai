'use client';

import React from 'react';

type RiskLevel = 'Low' | 'Medium' | 'High' | 'Critical' | 'Not_Escalated' | string;

interface RiskBadgeProps {
  level: RiskLevel;
  small?: boolean;
}

const BADGE_STYLES: Record<string, string> = {
  low:           'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  medium:        'bg-amber-500/15   text-amber-400   border-amber-500/30',
  high:          'bg-orange-500/15  text-orange-400  border-orange-500/30',
  critical:      'bg-rose-500/15    text-rose-400    border-rose-500/30',
  not_escalated: 'bg-slate-700/40   text-slate-400   border-slate-600/30',
  escalated:     'bg-orange-500/15  text-orange-400  border-orange-500/30',
};

export const RiskBadge: React.FC<RiskBadgeProps> = ({ level, small = false }) => {
  const key = level.toLowerCase().replace(/[^a-z_]/g, '_');
  const style = BADGE_STYLES[key] ?? 'bg-slate-700/40 text-slate-400 border-slate-600/30';
  const sizeClass = small ? 'px-1.5 py-0.5 text-[10px]' : 'px-2.5 py-1 text-xs';

  return (
    <span className={`inline-flex items-center font-semibold border rounded-md uppercase tracking-wide ${style} ${sizeClass}`}>
      {level.replace(/_/g, ' ')}
    </span>
  );
};
