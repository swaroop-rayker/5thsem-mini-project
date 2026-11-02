import React from 'react';
import { Activity, LogIn, LogOut, Sliders, Stethoscope, UserCheck } from 'lucide-react';
import { UserDTO } from '../types';

interface NavbarProps {
  currentView: 'home' | 'settings';
  onNavigate: (view: 'home' | 'settings') => void;
  systemHealthy?: boolean;
  currentUser: UserDTO | null;
  onOpenAuth: () => void;
  onSignOut: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentView,
  onNavigate,
  systemHealthy = true,
  currentUser,
  onOpenAuth,
  onSignOut,
}) => {
  return (
    <header className="w-full border-b border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 backdrop-blur-md sticky top-0 z-40 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center space-x-3 cursor-pointer" onClick={() => onNavigate('home')}>
          <div className="p-2 rounded-lg bg-teal-500/10 border border-teal-500/30 text-teal-600 dark:text-teal-400">
            <Stethoscope className="w-5 h-5" />
          </div>
          <div>
            <span className="text-base sm:text-lg font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-2">
              Skin Fungal Infection Detection <span className="text-xs px-2 py-0.5 rounded bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-400 border border-teal-200 dark:border-teal-800 font-mono">v1.0-VTU</span>
            </span>
            <p className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">Deep Learning Screening System</p>
          </div>
        </div>

        <nav className="flex items-center space-x-3">
          <div className="hidden md:flex items-center space-x-1 px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700/60 text-xs">
            <Activity className={`w-3.5 h-3.5 ${systemHealthy ? 'text-emerald-500 dark:text-emerald-400 animate-pulse' : 'text-amber-500 dark:text-amber-400'}`} />
            <span className="text-slate-700 dark:text-slate-300 font-medium">
              {systemHealthy ? 'Model Engine Ready' : 'Connecting Engine...'}
            </span>
          </div>

          <button
            onClick={() => onNavigate('home')}
            className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors ${
              currentView === 'home'
                ? 'bg-teal-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            Diagnosis Lab
          </button>

          <button
            onClick={() => onNavigate('settings')}
            className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors flex items-center gap-1.5 ${
              currentView === 'settings'
                ? 'bg-teal-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            <Sliders className="w-4 h-4" />
            <span className="hidden sm:inline">Settings</span>
          </button>

          {currentUser ? (
            <div className="flex items-center space-x-2 pl-2 border-l border-slate-200 dark:border-slate-800">
              <div className="hidden sm:flex items-center space-x-1.5 px-2.5 py-1 rounded-md bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700/80 text-xs text-teal-700 dark:text-teal-300">
                <UserCheck className="w-3.5 h-3.5" />
                <span className="max-w-[120px] truncate">{currentUser.email}</span>
              </div>
              <button
                onClick={onSignOut}
                title="Sign Out"
                className="p-1.5 rounded-md text-slate-500 hover:text-rose-600 dark:text-slate-400 dark:hover:text-rose-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={onOpenAuth}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 border border-slate-300 dark:border-slate-700 rounded-md text-sm font-medium transition-colors"
            >
              <LogIn className="w-4 h-4 text-teal-600 dark:text-teal-400" />
              <span>Sign In</span>
            </button>
          )}
        </nav>
      </div>
    </header>
  );
};
