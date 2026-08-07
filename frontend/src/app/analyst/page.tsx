'use client';

import React, { useState, useRef, useEffect } from 'react';
import {
  Bot, Send, Sparkles, MessageSquare, ShieldCheck,
  Database, BarChart2, AlertTriangle, CheckCircle2,
  Info, Loader2, User,
} from 'lucide-react';
import { sendChatMessage, ChatResponse, executeQuery } from '@/lib/api';
import { EvidenceCard } from '@/components/EvidenceCard';
import { ConfidenceBadge } from '@/components/ConfidenceBadge';
import { SimpleBarChart } from '@/components/SimpleBarChart';

// ─── Types ─────────────────────────────────────────────────────────────────

interface Message {
  id: number;
  sender: 'user' | 'agent';
  text: string;
  response?: ChatResponse;
  // For suggested-question fast-path
  queryResult?: any;
  metricKey?: string;
  dimKey?: string;
}

// ─── Suggested questions (fast-path, bypass orchestrator) ─────────────────

const SUGGESTED_QUESTIONS = [
  {
    label: 'Which department has the highest revenue impact?',
    query: {
      dimension: 'Department',
      metric: 'Revenue_Impact_USD',
      aggregation: 'sum',
      sort: [{ field: 'Revenue_Impact_USD', direction: 'desc' }],
      limit: 7,
    },
    dimKey: 'Department',
    metricKey: 'Revenue_Impact_USD',
  },
  {
    label: 'Show anomalies by department.',
    query: {
      dimension: 'Department',
      filters: [{ field: 'Anomaly_Detected', operator: 'eq', value: true }],
      aggregation: 'count',
    },
    dimKey: 'Department',
    metricKey: 'count',
  },
  {
    label: 'Which region has the highest processing time?',
    query: {
      dimension: 'Region',
      metric: 'Processing_Time_Sec',
      aggregation: 'avg',
      sort: [{ field: 'Processing_Time_Sec', direction: 'desc' }],
      limit: 7,
    },
    dimKey: 'Region',
    metricKey: 'Processing_Time_Sec',
  },
  {
    label: 'Which cases require human review?',
    query: {
      dimension: 'Department',
      filters: [{ field: 'Requires_Human_Review', operator: 'eq', value: true }],
      aggregation: 'count',
    },
    dimKey: 'Department',
    metricKey: 'count',
  },
];

// ─── Renderers ────────────────────────────────────────────────────────────

function AnalyticsResult({ response, queryResult, metricKey, dimKey }: {
  response?: ChatResponse;
  queryResult?: any;
  metricKey?: string;
  dimKey?: string;
}) {
  // Suggested-question fast-path (direct query result)
  if (queryResult && !response) {
    const data = queryResult.result ?? [];
    const metric = metricKey || 'count';
    const dim = dimKey || 'Department';
    return (
      <div className="mt-3 space-y-3 pt-3 border-t border-slate-800/60">
        {data.length > 0 && (
          <SimpleBarChart
            data={data}
            dataKey={metric}
            labelKey={dim}
            height={200}
            layout="horizontal"
          />
        )}
        <EvidenceCard
          dataSource={queryResult.data_source}
          datasetVersion={queryResult.dataset_version}
          recordCount={queryResult.record_count}
          fieldsUsed={queryResult.fields_used}
        />
      </div>
    );
  }

  if (!response || response.response_type !== 'analytics') return null;

  const chart = response.chart;
  const evidence = response.evidence;
  const confidence = response.confidence;
  const compTable = response.comparative_table;
  const calcDetails = response.calculation_details;

  const [showCalcModal, setShowCalcModal] = useState(false);

  return (
    <div className="mt-3 space-y-4 pt-3 border-t border-slate-800/60">
      {/* Chart */}
      {chart && chart.data.length > 0 && (
        <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl p-3">
          {chart.title && (
            <p className="text-[10px] text-indigo-400 font-mono uppercase tracking-wide mb-2 flex items-center gap-1.5 font-bold">
              <BarChart2 className="w-3.5 h-3.5" /> {chart.title}
            </p>
          )}
          <SimpleBarChart
            data={chart.data}
            dataKey={chart.y_key}
            labelKey={chart.x_key}
            height={200}
            layout="horizontal"
          />
        </div>
      )}

      {/* Comparative Breakdown Table */}
      {compTable && compTable.length > 0 && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-xl overflow-hidden text-xs">
          <div className="px-3 py-2 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between font-mono text-[10px] text-slate-400">
            <span className="font-bold text-slate-300 uppercase">Comparative Metric Breakdown</span>
            <span>Selected Group vs Baseline</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-950/80 border-b border-slate-800 text-[10px] font-mono text-slate-400">
                  <th className="p-2">Metric</th>
                  <th className="p-2 text-right">Group Value</th>
                  <th className="p-2 text-right">Enterprise Avg</th>
                  <th className="p-2 text-right">Difference</th>
                  <th className="p-2">Interpretation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-[11px]">
                {compTable.slice(0, 6).map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-800/30">
                    <td className="p-2 font-medium text-slate-200">{row.label}</td>
                    <td className="p-2 text-right font-mono text-indigo-300 font-semibold">{row.target_group_value}{row.unit}</td>
                    <td className="p-2 text-right font-mono text-slate-400">{row.overall_baseline_value}{row.unit}</td>
                    <td className="p-2 text-right font-mono font-semibold text-emerald-400">{row.formatted_diff}</td>
                    <td className="p-2 text-slate-300 text-[10px]">
                      <span className={`px-1.5 py-0.5 rounded ${
                        row.interpretation.includes('Worse') ? 'bg-rose-500/10 text-rose-300' : 'bg-indigo-500/10 text-indigo-300'
                      }`}>
                        {row.interpretation}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Expandable How Was This Calculated Accordion */}
      {calcDetails && (
        <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs space-y-2">
          <button
            onClick={() => setShowCalcModal(!showCalcModal)}
            className="flex items-center justify-between w-full text-[11px] font-mono font-bold text-indigo-400 hover:text-indigo-300"
          >
            <span className="flex items-center gap-1">
              <Info className="w-3.5 h-3.5" /> HOW WAS THIS CALCULATED?
            </span>
            <span className="text-[10px] text-slate-500">{showCalcModal ? '[Hide Formula]' : '[Show Formula & Audit]'}</span>
          </button>

          {showCalcModal && (
            <div className="pt-2 border-t border-slate-800/80 space-y-2 text-[11px] font-mono text-slate-300">
              <div className="grid grid-cols-2 gap-2">
                <div><span className="text-slate-500">Target Group:</span> {calcDetails.target_group}</div>
                <div><span className="text-slate-500">Primary Metric:</span> {calcDetails.primary_metric}</div>
                <div><span className="text-slate-500">Group Average:</span> {calcDetails.group_average}</div>
                <div><span className="text-slate-500">Enterprise Baseline:</span> {calcDetails.baseline_average}</div>
              </div>
              <div className="p-2 bg-slate-900 border border-slate-800 rounded text-[10px] text-slate-300">
                <span className="text-indigo-400 font-bold block mb-1">Formula:</span>
                <code>{calcDetails.formula} = {calcDetails.percentage_difference.toFixed(1)}%</code>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Evidence + Confidence */}
      {evidence && (
        <EvidenceCard
          dataSource={evidence.data_source}
          datasetVersion={evidence.dataset_version}
          recordCount={evidence.row_count}
          fieldsUsed={evidence.fields_used}
        />
      )}


      {confidence != null && confidence > 0 && (
        <div className="flex justify-end">
          <ConfidenceBadge score={Math.round(confidence)} label="VERIFIED" />
        </div>
      )}
    </div>
  );
}

function SuggestedChips({ questions, onSelect, disabled }: {
  questions: string[];
  onSelect: (q: string) => void;
  disabled: boolean;
}) {
  return (
    <div className="mt-3 pt-3 border-t border-slate-800/60">
      <p className="text-[10px] text-slate-500 mb-2 flex items-center gap-1">
        <Sparkles className="w-3 h-3 text-indigo-400" /> Try one of these:
      </p>
      <div className="flex flex-wrap gap-2">
        {questions.map((q, i) => (
          <button
            key={i}
            onClick={() => onSelect(q)}
            disabled={disabled}
            className="px-2.5 py-1.5 bg-slate-950 hover:bg-indigo-950/50 border border-slate-700 hover:border-indigo-500/50 rounded-lg text-[11px] text-slate-300 hover:text-indigo-200 transition-colors text-left disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}

function AgentBubble({ msg, loading, onSuggestionClick }: {
  msg: Message;
  loading: boolean;
  onSuggestionClick: (q: string) => void;
}) {
  const isAnalytics = msg.response?.response_type === 'analytics' || !!msg.queryResult;
  const isError     = msg.response?.response_type === 'error';
  const isUnsupported = msg.response?.response_type === 'unsupported';

  return (
    <div className="flex gap-3 justify-start">
      {/* Avatar */}
      <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center shrink-0 mt-0.5">
        <Bot className="w-4 h-4 text-indigo-400" />
      </div>

      {/* Bubble */}
      <div className="max-w-[82%] rounded-xl rounded-tl-none bg-slate-950 border border-slate-800 p-3 text-xs leading-relaxed text-slate-200">

        {/* Intent badge for analytics */}
        {msg.response?.intent && isAnalytics && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] font-mono bg-indigo-900/40 text-indigo-400 border border-indigo-800/50 mb-2">
            <Database className="w-2.5 h-2.5" />
            {msg.response.intent.replace('_', ' ')}
          </span>
        )}

        {/* Error / unsupported icon */}
        {(isError || isUnsupported) && (
          <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] font-mono bg-amber-900/40 text-amber-400 border border-amber-800/50 mb-2">
            <AlertTriangle className="w-2.5 h-2.5" />
            {isError ? 'ERROR' : 'OUT OF SCOPE'}
          </span>
        )}

        {/* Main text — support basic markdown-ish line breaks */}
        <div className="whitespace-pre-line">{msg.text}</div>

        {/* Analytics results (chart + evidence + confidence) */}
        <AnalyticsResult
          response={msg.response}
          queryResult={msg.queryResult}
          metricKey={msg.metricKey}
          dimKey={msg.dimKey}
        />

        {/* Suggested questions (shown after greeting/help) */}
        {msg.response?.suggested_questions && msg.response.suggested_questions.length > 0 && (
          <SuggestedChips
            questions={msg.response.suggested_questions}
            onSelect={onSuggestionClick}
            disabled={loading}
          />
        )}
      </div>
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────

export default function AnalystPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 0,
      sender: 'agent',
      text: "Hi! I'm your Enterprise AI Analyst. What would you like to analyze today?",
      response: {
        response_type: 'conversation',
        message: '',
        intent: 'GREETING',
        suggested_questions: SUGGESTED_QUESTIONS.map(q => q.label),
      },
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const msgId = useRef(1);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const addMessage = (msg: Omit<Message, 'id'>) => {
    const id = msgId.current++;
    setMessages(prev => [...prev, { id, ...msg }]);
    return id;
  };

  // Handle suggestion chips inside the greeting bubble
  const handleSuggestionClick = async (question: string) => {
    if (loading) return;

    // Check if it matches a fast-path suggested question
    const preset = SUGGESTED_QUESTIONS.find(sq => sq.label === question);
    if (preset) {
      await handlePresetQuery(preset.label, preset.query, preset.dimKey, preset.metricKey);
      return;
    }
    // Otherwise treat as a typed chat message
    await handleChat(question);
  };

  // Fast-path: suggested questions use the QueryEngine directly (no orchestrator)
  const handlePresetQuery = async (
    question: string,
    query: any,
    dimKey: string,
    metricKey: string,
  ) => {
    addMessage({ sender: 'user', text: question });
    setLoading(true);
    try {
      const res = await executeQuery(query);
      addMessage({
        sender: 'agent',
        text: `Found ${res.record_count.toLocaleString()} result row(s) from the official enterprise dataset (v${res.dataset_version}).`,
        queryResult: res,
        metricKey,
        dimKey,
      });
    } catch (err: any) {
      addMessage({ sender: 'agent', text: `Query error: ${err.message}` });
    } finally {
      setLoading(false);
    }
  };

  // Main chat handler — all typed input goes through /chat
  const handleChat = async (text: string) => {
    if (!text.trim()) return;
    addMessage({ sender: 'user', text });
    setLoading(true);

    try {
      const chatRes = await sendChatMessage(text);
      addMessage({
        sender: 'agent',
        text: chatRes.message,
        response: chatRes,
      });
    } catch (err: any) {
      addMessage({
        sender: 'agent',
        text: `Connection error: ${err.message}. Please ensure the backend is running.`,
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const msg = input;
    setInput('');
    handleChat(msg);
  };

  return (
    <div className="space-y-5 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-white tracking-tight flex items-center gap-2">
            <Bot className="w-6 h-6 text-indigo-400" /> AI Analyst
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Conversational enterprise data analysis — backed by 200 K official records
          </p>
        </div>
        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-900/30 border border-emerald-800/50 text-emerald-400 text-[10px] font-mono">
          <CheckCircle2 className="w-3 h-3" /> Dataset Connected
        </div>
      </div>

      {/* Chat window */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl flex flex-col" style={{ minHeight: 520 }}>

        {/* Messages */}
        <div className="flex-1 p-4 space-y-4 overflow-y-auto" style={{ maxHeight: 520 }}>
          {messages.map(m =>
            m.sender === 'user' ? (
              /* User bubble */
              <div key={m.id} className="flex gap-3 justify-end">
                <div className="max-w-[80%] bg-indigo-600 text-white rounded-xl rounded-tr-none p-3 text-xs leading-relaxed">
                  {m.text}
                </div>
                <div className="w-7 h-7 rounded-lg bg-slate-700 border border-slate-600 flex items-center justify-center shrink-0 mt-0.5">
                  <User className="w-4 h-4 text-slate-300" />
                </div>
              </div>
            ) : (
              /* Agent bubble */
              <AgentBubble
                key={m.id}
                msg={m}
                loading={loading}
                onSuggestionClick={handleSuggestionClick}
              />
            )
          )}

          {/* Typing indicator */}
          {loading && (
            <div className="flex gap-3 justify-start">
              <div className="w-7 h-7 rounded-lg bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center shrink-0">
                <Loader2 className="w-4 h-4 text-indigo-400 animate-spin" />
              </div>
              <div className="bg-slate-950 border border-slate-800 rounded-xl rounded-tl-none p-3 text-xs text-indigo-400 font-mono animate-pulse">
                Analyzing...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <form
          onSubmit={handleSubmit}
          className="flex gap-2 p-3 border-t border-slate-800"
        >
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="Ask a question about the enterprise dataset…"
            className="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors shrink-0"
          >
            <Send className="w-3.5 h-3.5" /> Send
          </button>
        </form>
      </div>
    </div>
  );
}
