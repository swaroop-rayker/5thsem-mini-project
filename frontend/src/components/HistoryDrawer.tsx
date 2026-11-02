import React, { useEffect, useState } from 'react';
import { History, ShieldCheck, AlertTriangle, RefreshCw, Calendar } from 'lucide-react';
import { fetchDiagnosisHistory } from '../services/api';
import { DiagnosisHistoryItemDTO } from '../types';

interface HistoryDrawerProps {
  onRefreshTrigger?: number;
}

export const HistoryDrawer: React.FC<HistoryDrawerProps> = ({ onRefreshTrigger }) => {
  const [items, setItems] = useState<DiagnosisHistoryItemDTO[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const data = await fetchDiagnosisHistory(10, 0);
      setItems(data.items);
      setTotal(data.total_records);
    } catch {
      // Non-blocking for unauthenticated or empty history
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [onRefreshTrigger]);

  if (items.length === 0 && !loading) {
    return null;
  }

  const formatDate = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return d.toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return isoString;
    }
  };

  return (
    <div className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-xl space-y-4 transition-colors">
      <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
        <div className="flex items-center space-x-2">
          <History className="w-5 h-5 text-teal-600 dark:text-teal-400" />
          <h3 className="text-base font-bold text-slate-900 dark:text-white tracking-tight">Recent Diagnostic Audit History</h3>
        </div>
        <div className="flex items-center space-x-3">
          <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Total Recorded: {total}</span>
          <button
            onClick={loadHistory}
            disabled={loading}
            className="p-1 rounded-md text-slate-400 hover:text-slate-700 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            title="Refresh history"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="divide-y divide-slate-100 dark:divide-slate-800/80">
        {items.map((item) => {
          const isHealthy = item.verdict === 'HEALTHY';
          return (
            <div key={item.id} className="py-3 flex items-center justify-between gap-4">
              <div className="flex items-center space-x-3">
                <div
                  className={`p-1.5 rounded-lg border ${
                    isHealthy
                      ? 'bg-emerald-100 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/20 text-emerald-600 dark:text-emerald-400'
                      : 'bg-amber-100 dark:bg-amber-500/10 border-amber-200 dark:border-amber-500/20 text-amber-600 dark:text-amber-400'
                  }`}
                >
                  {isHealthy ? <ShieldCheck className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
                </div>

                <div>
                  <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
                    {isHealthy ? 'Healthy Skin Tissue' : item.infection_subtype || 'Infected Skin'}
                  </h4>
                  <div className="flex items-center space-x-2 text-[11px] text-slate-500 dark:text-slate-400 font-mono mt-0.5">
                    <Calendar className="w-3 h-3 text-slate-400 dark:text-slate-500" />
                    <span>{formatDate(item.created_at)}</span>
                  </div>
                </div>
              </div>

              <div className="text-right">
                <span
                  className={`inline-block px-2 py-0.5 rounded text-xs font-mono font-bold ${
                    isHealthy
                      ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800'
                      : 'bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-800'
                  }`}
                >
                  {(item.confidence_score * 100).toFixed(1)}%
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
