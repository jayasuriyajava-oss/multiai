'use client';

import React from 'react';

const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

interface BarChartProps {
  data: Record<string, any>[];
  dataKey: string;      // the numeric value key
  labelKey: string;     // the category label key
  height?: number;
  layout?: 'vertical' | 'horizontal';
  colorIndex?: number;
  formatter?: (val: number) => string;
}

export function SimpleBarChart({
  data,
  dataKey,
  labelKey,
  height = 260,
  layout = 'horizontal',
  formatter,
}: BarChartProps) {
  if (!data || data.length === 0) return null;

  const values = data.map((d) => Number(d[dataKey]) || 0);
  const maxVal = Math.max(...values, 1);

  const fmt = formatter ?? ((v: number) => v.toLocaleString());

  if (layout === 'horizontal') {
    const barHeight = 28;
    const gap = 8;
    const labelWidth = 110;
    const chartWidth = 100; // percent used via viewBox
    const totalH = data.length * (barHeight + gap) + 16;

    return (
      <div style={{ width: '100%', overflowX: 'auto' }}>
        <svg viewBox={`0 0 500 ${totalH}`} width="100%" height={Math.max(height, totalH)}>
          {data.map((row, i) => {
            const val = Number(row[dataKey]) || 0;
            const barW = (val / maxVal) * (500 - labelWidth - 60);
            const y = i * (barHeight + gap) + 8;
            const color = COLORS[i % COLORS.length];
            return (
              <g key={i}>
                {/* Label */}
                <text
                  x={labelWidth - 6}
                  y={y + barHeight / 2 + 4}
                  textAnchor="end"
                  fontSize={10}
                  fill="#94a3b8"
                >
                  {String(row[labelKey]).length > 14
                    ? String(row[labelKey]).slice(0, 13) + '…'
                    : String(row[labelKey])}
                </text>
                {/* Bar background */}
                <rect
                  x={labelWidth}
                  y={y}
                  width={500 - labelWidth - 60}
                  height={barHeight}
                  rx={4}
                  fill="#1e293b"
                />
                {/* Bar fill */}
                <rect
                  x={labelWidth}
                  y={y}
                  width={barW}
                  height={barHeight}
                  rx={4}
                  fill={color}
                  opacity={0.9}
                />
                {/* Value label */}
                <text
                  x={labelWidth + barW + 6}
                  y={y + barHeight / 2 + 4}
                  fontSize={10}
                  fill="#e2e8f0"
                >
                  {fmt(val)}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    );
  }

  // vertical (grouped column chart)
  const barWidth = Math.min(48, Math.floor(400 / data.length) - 8);
  const chartH = height - 40;
  const svgW = data.length * (barWidth + 12) + 60;

  return (
    <div style={{ width: '100%', overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${svgW} ${height}`} width="100%" height={height}>
        {data.map((row, i) => {
          const val = Number(row[dataKey]) || 0;
          const barH = (val / maxVal) * (chartH - 20);
          const x = 40 + i * (barWidth + 12);
          const y = chartH - barH;
          const color = COLORS[i % COLORS.length];
          const label = String(row[labelKey]);
          return (
            <g key={i}>
              {/* Bar */}
              <rect x={x} y={y} width={barWidth} height={barH} rx={4} fill={color} opacity={0.9} />
              {/* Value above bar */}
              <text
                x={x + barWidth / 2}
                y={y - 4}
                textAnchor="middle"
                fontSize={9}
                fill="#e2e8f0"
              >
                {fmt(val)}
              </text>
              {/* X label below */}
              <text
                x={x + barWidth / 2}
                y={chartH + 14}
                textAnchor="middle"
                fontSize={9}
                fill="#94a3b8"
              >
                {label.length > 10 ? label.slice(0, 9) + '…' : label}
              </text>
            </g>
          );
        })}
        {/* Y-axis line */}
        <line x1={38} y1={4} x2={38} y2={chartH} stroke="#334155" strokeWidth={1} />
        {/* X-axis line */}
        <line x1={38} y1={chartH} x2={svgW - 8} y2={chartH} stroke="#334155" strokeWidth={1} />
      </svg>
    </div>
  );
}
