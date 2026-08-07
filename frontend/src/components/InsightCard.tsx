import React from 'react';
import { LucideIcon } from 'lucide-react';

interface InsightCardProps {
  title: string;
  value: string | number;
  subtext?: string;
  icon: LucideIcon;
  trend?: {
    value: string;
    isPositive: boolean;
  };
  badgeText?: string;
}

export const InsightCard: React.FC<InsightCardProps> = ({
  title,
  value,
  subtext,
  icon: Icon,
  trend,
  badgeText,
}) => {
  return (
    <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-lg backdrop-blur-sm hover:border-slate-700 transition-all">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          {title}
        </span>
        <div className="p-2 bg-indigo-500/10 rounded-lg text-indigo-400">
          <Icon className="w-5 h-5" />
        </div>
      </div>
      <div className="mt-3 flex items-baseline justify-between">
        <span className="text-2xl font-bold text-white tracking-tight">{value}</span>
        {badgeText && (
          <span className="px-2 py-0.5 text-xs font-medium bg-slate-800 text-slate-300 rounded-full border border-slate-700">
            {badgeText}
          </span>
        )}
      </div>
      {(subtext || trend) && (
        <div className="mt-2 flex items-center justify-between text-xs text-slate-400">
          {subtext && <span>{subtext}</span>}
          {trend && (
            <span className={trend.isPositive ? 'text-emerald-400 font-medium' : 'text-rose-400 font-medium'}>
              {trend.value}
            </span>
          )}
        </div>
      )}
    </div>
  );
};
