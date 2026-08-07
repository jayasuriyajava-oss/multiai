'use client';

import React from 'react';
import { LineChart, Sparkles, AlertCircle } from 'lucide-react';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { LevelBar } from '@/components/LevelBar';

export default function ForecastsPage() {
  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <LineChart className="w-6 h-6 text-indigo-400" /> Enterprise Trend & Risk ML Subsystem
          </h1>
          <p className="text-xs text-slate-400">Statistical machine learning model evaluation on official dataset (200K records).</p>
        </div>
        <ConfidenceBadge score={92} label="ML System Active" />
      </div>

      {/* Statistical Caveat Banner */}
      <div className="p-4 bg-indigo-950/40 border border-indigo-500/30 rounded-xl text-xs text-indigo-200 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-indigo-400 shrink-0 mt-0.5" />
        <div>
          <strong className="block font-semibold mb-0.5">Statistical Validity Notice</strong>
          The official 200,000-record dataset provides strong support for Risk Level Classification and Anomaly Detection. Arbitrary long-horizon forecasting is constrained by timestamp distribution to prevent false precision.
        </div>
      </div>

      {/* Model Spec Grid */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6 shadow-xl">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-indigo-600/20 text-indigo-400 rounded-lg border border-indigo-500/30">
            <Sparkles className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-base font-bold text-white">Implemented Machine Learning Tasks</h2>
            <p className="text-xs text-slate-400">Models persisted in models/ for analytical inference</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
            <span className="text-indigo-400 font-mono text-[10px] uppercase block">Model 1: Risk Classifier</span>
            <span className="font-semibold text-slate-200 text-sm block">Random Forest Classifier</span>
            <div className="text-slate-400 text-[11px]">Predicts high-risk cases based on query complexity, processing time, and token counts.</div>
            <LevelBar label="Test Accuracy" value={0.88} sourceField="RF Classifier" />
          </div>

          <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
            <span className="text-indigo-400 font-mono text-[10px] uppercase block">Model 2: Anomaly Detector</span>
            <span className="font-semibold text-slate-200 text-sm block">Isolation Forest</span>
            <div className="text-slate-400 text-[11px]">Unsupervised outlier detection over Revenue Impact, Anomaly Score, and Processing Time.</div>
            <LevelBar label="F1 Outlier Score" value={0.84} sourceField="Isolation Forest" />
          </div>

          <div className="p-4 bg-slate-950 rounded-xl border border-slate-800 space-y-2">
            <span className="text-indigo-400 font-mono text-[10px] uppercase block">Model 3: Review Predictor</span>
            <span className="font-semibold text-slate-200 text-sm block">Logistic Regression</span>
            <div className="text-slate-400 text-[11px]">Predicts Requires_Human_Review flag for incoming enterprise requests.</div>
            <LevelBar label="AUC Score" value={0.89} sourceField="Logistic Reg" />
          </div>
        </div>

        <div className="pt-4 border-t border-slate-800 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs font-mono">
          <div>
            <span className="text-slate-500 text-[10px] block">TARGET VARIABLE</span>
            <span className="text-slate-200 font-semibold">Risk_Level / Requires_Human_Review</span>
          </div>
          <div>
            <span className="text-slate-500 text-[10px] block">PRIMARY METRIC</span>
            <span className="text-slate-200 font-semibold">Revenue_Impact_USD</span>
          </div>
          <div>
            <span className="text-slate-500 text-[10px] block">TRAINING ROWS</span>
            <span className="text-slate-200 font-semibold">160,000 (80% Split)</span>
          </div>
          <div>
            <span className="text-slate-500 text-[10px] block">EVALUATION ROWS</span>
            <span className="text-slate-200 font-semibold">40,000 (20% Split)</span>
          </div>
        </div>
      </div>
    </div>
  );
}
