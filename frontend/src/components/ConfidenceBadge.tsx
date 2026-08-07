import React from 'react';

interface ConfidenceBadgeProps {
  score?: number;
  label?: string;
}

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({
  score = 95,
  label,
}) => {
  let colorStyle = 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
  if (score < 70) {
    colorStyle = 'bg-rose-500/10 text-rose-400 border-rose-500/30';
  } else if (score < 85) {
    colorStyle = 'bg-amber-500/10 text-amber-400 border-amber-500/30';
  }

  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium border rounded-md ${colorStyle}`}>
      {label ? `${label} (${score}%)` : `${score}% Confidence`}
    </span>
  );
};
