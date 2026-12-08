import React, { useEffect, useState } from 'react';
import { Lock, RefreshCw, Trash2 } from 'lucide-react';
import { ApiServiceError, clearDiagnosisHistory, fetchDiagnosisHistory } from '../services/api';
import { DiagnosisHistoryItemDTO } from '../types';

interface HistoryDrawerProps {
  isAuthenticated: boolean;
  onRefreshTrigger?: number;
  onOpenAuth?: () => void;
  onTotalChange?: (total: number) => void;
}

export const HistoryDrawer: React.FC<HistoryDrawerProps> = ({
  isAuthenticated,
  onRefreshTrigger,
  onOpenAuth,
  onTotalChange,
}) => {
  const [items, setItems] = useState<DiagnosisHistoryItemDTO[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [confirmingClear, setConfirmingClear] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [clearMsg, setClearMsg] = useState<string | null>(null);

  const handleClearAll = async () => {
    setClearing(true);
    setClearMsg(null);
    try {
      const res = await clearDiagnosisHistory();
      setItems([]);
      setTotal(0);
      onTotalChange?.(0);
      setClearMsg(`Deleted ${res.deleted_records} record${res.deleted_records === 1 ? '' : 's'}.`);
    } catch (err) {
      setClearMsg(err instanceof ApiServiceError ? err.message : 'Could not clear the audit log.');
    } finally {
      setClearing(false);
      setConfirmingClear(false);
    }
  };

  const loadHistory = async () => {
    if (!isAuthenticated) {
      setItems([]);
      setTotal(0);
      onTotalChange?.(0);
      return;
    }

    setLoading(true);
    try {
      const data = await fetchDiagnosisHistory(25, 0);
      setItems(data.items);
      setTotal(data.total_records);
      onTotalChange?.(data.total_records);
    } catch {
      // Non-blocking fallback
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [isAuthenticated, onRefreshTrigger]);

  const formatDate = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return d.toLocaleString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return isoString;
    }
  };

  const getBadgeStyle = (verdict: DiagnosisHistoryItemDTO['verdict']) => {
    if (verdict === 'HEALTHY') {
      return {
        bg: 'var(--status-healthy-bg)',
        border: 'var(--status-healthy-border)',
        ink: 'var(--status-healthy-ink)',
      };
    }
    if (verdict === 'NON_SKIN') {
      return {
        bg: 'var(--status-nonskin-bg)',
        border: 'var(--status-nonskin-border)',
        ink: 'var(--status-nonskin-ink)',
      };
    }
    if (verdict === 'NEEDS_CLOSEUP' || verdict === 'NON_FUNGAL') {
      return {
        bg: 'var(--status-closeup-bg)',
        border: 'var(--status-closeup-border)',
        ink: 'var(--status-closeup-ink)',
      };
    }
    return {
      bg: 'var(--status-infected-bg)',
      border: 'var(--status-infected-border)',
      ink: 'var(--status-infected-ink)',
    };
  };

  return (
    <section
      aria-label="Diagnostic Audit Log"
      className="w-full bg-surface border border-hairline rounded-md overflow-hidden transition-colors"
    >
      <div className="px-4 py-3 border-b border-hairline flex items-center justify-between gap-3">
        <div>
          <span className="block text-[10px] font-mono uppercase tracking-[0.08em] text-ink-muted">
            Clinical Ledger // Persistent Store
          </span>
          <h2 className="text-base font-bold text-ink-primary tracking-tight">
            Diagnostic Audit Log
          </h2>
        </div>

        {isAuthenticated && (
          <div className="flex items-center gap-3">
            <span className="text-xs font-mono text-ink-secondary tabular-nums">
              Total Recorded: <strong className="text-ink-primary">{total}</strong>
            </span>
            <button
              type="button"
              onClick={loadHistory}
              disabled={loading}
              className="px-2.5 py-1 rounded border border-hairline bg-subtle hover:bg-canvas text-ink-primary text-xs font-medium flex items-center gap-1.5 transition-colors"
              title="Refresh audit log"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh</span>
            </button>
            {total > 0 && !confirmingClear && (
              <button
                type="button"
                onClick={() => {
                  setClearMsg(null);
                  setConfirmingClear(true);
                }}
                disabled={loading || clearing}
                className="px-2.5 py-1 rounded border border-hairline bg-subtle hover:bg-canvas text-xs font-medium flex items-center gap-1.5 transition-colors disabled:opacity-50"
                style={{ color: 'var(--status-infected-ink)' }}
                title="Delete every record in this audit log"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Clear all</span>
              </button>
            )}
          </div>
        )}
      </div>

      {/* Inline confirmation before a permanent delete */}
      {isAuthenticated && confirmingClear && (
        <div
          role="alertdialog"
          aria-label="Confirm clearing the audit log"
          className="px-4 py-3 border-b flex flex-wrap items-center justify-between gap-2 text-xs"
          style={{
            backgroundColor: 'var(--status-infected-bg)',
            borderColor: 'var(--status-infected-border)',
            color: 'var(--status-infected-ink)',
          }}
        >
          <span>
            Delete all <strong>{total}</strong> record{total === 1 ? '' : 's'} permanently? This can't be undone.
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleClearAll}
              disabled={clearing}
              className="px-2.5 py-1 rounded text-white text-xs font-semibold disabled:opacity-50"
              style={{ backgroundColor: 'var(--status-infected-ink)' }}
            >
              {clearing ? 'Deleting…' : 'Delete all'}
            </button>
            <button
              type="button"
              onClick={() => setConfirmingClear(false)}
              disabled={clearing}
              className="px-2.5 py-1 rounded border border-hairline bg-surface text-ink-primary text-xs font-medium"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {isAuthenticated && clearMsg && !confirmingClear && (
        <div className="px-4 py-2 border-b border-hairline text-xs text-ink-secondary">{clearMsg}</div>
      )}

      {!isAuthenticated ? (
        <div className="p-8 text-center space-y-3">
          <div className="w-10 h-10 mx-auto rounded border border-hairline bg-subtle flex items-center justify-center text-ink-secondary">
            <Lock className="w-4 h-4" />
          </div>
          <div className="space-y-1 max-w-md mx-auto">
            <h3 className="text-sm font-bold text-ink-primary">Sign In Required for Persistent Audit Log</h3>
            <p className="text-xs text-ink-secondary leading-relaxed">
              Screenings in Guest Mode run locally without writing personal diagnostic history. Sign in to record and audit past skin screenings.
            </p>
          </div>
          {onOpenAuth && (
            <button
              type="button"
              onClick={onOpenAuth}
              className="px-4 py-2 rounded bg-accent-primary hover:bg-accent-hover text-white text-xs font-semibold transition-colors"
            >
              Sign In / Create Account
            </button>
          )}
        </div>
      ) : items.length === 0 && !loading ? (
        <div className="p-8 text-center text-xs text-ink-secondary">
          No completed screenings recorded for this clinician account yet. Run a screening in the Screening Lab to populate this ledger.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs tabular-nums">
            <thead>
              <tr className="border-b border-hairline bg-subtle/60 text-[10px] font-mono uppercase tracking-[0.08em] text-ink-secondary">
                <th className="py-2.5 px-4 font-semibold">Classification</th>
                <th className="py-2.5 px-4 font-semibold">Verdict</th>
                <th className="py-2.5 px-4 font-semibold text-right">Confidence</th>
                <th className="py-2.5 px-4 font-semibold text-right">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {items.map((item) => {
                const badge = getBadgeStyle(item.verdict);
                const label =
                  item.verdict === 'HEALTHY'
                    ? 'Healthy Skin Tissue'
                    : item.verdict === 'NON_FUNGAL'
                      ? 'Non-fungal lesion (see a dermatologist)'
                      : item.infection_subtype || 'Infected Skin';

                return (
                  <tr key={item.id} className="hover:bg-subtle/40 transition-colors">
                    <td className="py-3 px-4 font-semibold text-ink-primary">{label}</td>
                    <td className="py-3 px-4">
                      <span
                        className="inline-block px-2 py-0.5 rounded border text-[10px] font-mono font-bold uppercase tracking-wider"
                        style={{
                          backgroundColor: badge.bg,
                          borderColor: badge.border,
                          color: badge.ink,
                        }}
                      >
                        {item.verdict}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-semibold text-ink-primary">
                      {item.verdict === 'NON_FUNGAL' ? '—' : `${(item.confidence_score * 100).toFixed(1)}%`}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-ink-secondary">
                      {formatDate(item.created_at)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
};
