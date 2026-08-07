import React from 'react';

interface AgentStatusProps {
  status?: 'ready' | 'busy' | 'offline';
  agentName?: string;
}

export const AgentStatus: React.FC<AgentStatusProps> = ({
  status = 'ready',
  agentName = 'Data Engine Agent',
}) => {
  const isOnline = status !== 'offline';

  return (
    <div className="flex items-center gap-2 px-2.5 py-1 bg-slate-900 border border-slate-800 rounded-full text-xs font-medium text-slate-300">
      <span className="relative flex h-2 w-2">
        {isOnline && (
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
        )}
        <span className={`relative inline-flex rounded-full h-2 w-2 ${isOnline ? 'bg-emerald-500' : 'bg-slate-500'}`}></span>
      </span>
      <span>{agentName}: <strong className="text-white capitalize">{status}</strong></span>
    </div>
  );
};
