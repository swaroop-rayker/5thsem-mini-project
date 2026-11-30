import React from 'react';
import { LogIn, LogOut, UserCheck } from 'lucide-react';
import { HardwareTelemetry, UserDTO } from '../types';

export type WorkspaceTab = 'home' | 'history' | 'settings';

interface NavbarProps {
  currentView: WorkspaceTab;
  onNavigate: (view: WorkspaceTab) => void;
  systemHealthy?: boolean;
  hardwareTelemetry?: HardwareTelemetry;
  historyCount?: number;
  currentUser: UserDTO | null;
  onOpenAuth: () => void;
  onSignOut: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentView,
  onNavigate,
  systemHealthy = true,
  hardwareTelemetry,
  historyCount,
  currentUser,
  onOpenAuth,
  onSignOut,
}) => {
  const computeLabel = !systemHealthy
    ? 'Connecting...'
    : hardwareTelemetry?.cuda_available
      ? 'CUDA Ready'
      : 'CPU Ready';

  return (
    <header className="w-full h-14 sticky top-0 z-40 bg-surface border-b border-hairline transition-colors">
      <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-4">
        {/* Brand + Minimal SVG Dermatoscope Emblem */}
        <button
          type="button"
          onClick={() => onNavigate('home')}
          className="flex items-center gap-3 text-left focus:outline-none group"
        >
          <div className="w-8 h-8 rounded-md bg-accent-tint border border-hairline flex items-center justify-center text-accent-ink flex-shrink-0">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.75"
              className="w-4 h-4"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="M11 7v2M11 13v2M7 11h2M13 11h2" strokeLinecap="round" />
              <path d="M16.5 16.5L21 21" strokeLinecap="round" />
            </svg>
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-sm sm:text-base font-bold tracking-tight text-ink-primary truncate">
                Skin Fungal Infection Detection
              </span>
              <span className="hidden lg:inline-block text-[10px] font-mono uppercase tracking-wider px-1.5 py-0.5 rounded bg-subtle border border-hairline text-ink-secondary">
                VTU-CSE
              </span>
            </div>
            <p className="text-[11px] text-ink-secondary hidden sm:block leading-none mt-0.5">
              Clinical Screening Console
            </p>
          </div>
        </button>

        {/* Center Segmented Navigation Tabs */}
        <nav
          aria-label="Primary Workspace"
          className="flex items-center p-0.5 rounded-md bg-subtle border border-hairline"
        >
          <button
            type="button"
            onClick={() => onNavigate('home')}
            className={`px-3 py-1 rounded text-xs sm:text-sm font-medium transition-colors whitespace-nowrap ${
              currentView === 'home'
                ? 'bg-accent-primary text-white font-semibold'
                : 'text-ink-secondary hover:text-ink-primary'
            }`}
          >
            Screening Lab
          </button>

          <button
            type="button"
            onClick={() => onNavigate('history')}
            className={`px-3 py-1 rounded text-xs sm:text-sm font-medium transition-colors whitespace-nowrap flex items-center gap-1.5 ${
              currentView === 'history'
                ? 'bg-accent-primary text-white font-semibold'
                : 'text-ink-secondary hover:text-ink-primary'
            }`}
          >
            <span>Audit Log</span>
            {currentUser && typeof historyCount === 'number' && historyCount > 0 && (
              <span
                className={`text-[10px] font-mono tabular-nums px-1.5 py-0.2 rounded ${
                  currentView === 'history'
                    ? 'bg-black/20 text-white'
                    : 'bg-surface border border-hairline text-ink-secondary'
                }`}
              >
                {historyCount}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={() => onNavigate('settings')}
            className={`px-3 py-1 rounded text-xs sm:text-sm font-medium transition-colors whitespace-nowrap ${
              currentView === 'settings'
                ? 'bg-accent-primary text-white font-semibold'
                : 'text-ink-secondary hover:text-ink-primary'
            }`}
          >
            Settings
          </button>
        </nav>

        {/* Right Telemetry Pill + Auth Action */}
        <div className="flex items-center gap-2.5 flex-shrink-0">
          <div
            className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded bg-subtle border border-hairline text-[11px] font-mono text-ink-primary tabular-nums"
            title={hardwareTelemetry?.device_name || 'Local Inference Runtime'}
          >
            <span
              className={`w-2 h-2 rounded-full ${
                systemHealthy ? 'bg-emerald-500' : 'bg-amber-500 animate-pulse'
              }`}
            />
            <span>{computeLabel}</span>
          </div>

          {currentUser ? (
            <div className="flex items-center gap-1.5 pl-2 border-l border-hairline">
              <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded bg-subtle border border-hairline text-xs text-ink-primary">
                <UserCheck className="w-3.5 h-3.5 text-accent-ink flex-shrink-0" />
                <span className="max-w-[135px] truncate font-mono text-[11px]">{currentUser.email}</span>
              </div>
              <button
                type="button"
                onClick={onSignOut}
                title="Sign Out"
                className="p-1.5 rounded border border-hairline bg-surface hover:bg-subtle text-ink-secondary hover:text-ink-primary transition-colors"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded border border-hairline bg-surface hover:bg-subtle text-ink-primary text-xs font-semibold transition-colors"
            >
              <LogIn className="w-3.5 h-3.5 text-accent-ink" />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
};
