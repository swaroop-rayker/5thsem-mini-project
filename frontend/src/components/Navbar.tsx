import React from 'react';
import { Activity, Sliders, Stethoscope } from 'lucide-react';

interface NavbarProps {
  currentView: 'home' | 'settings';
  onNavigate: (view: 'home' | 'settings') => void;
  systemHealthy?: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({ currentView, onNavigate, systemHealthy = true }) => {
  return (
    <header className="w-full border-b border-slate-800 bg-slate-900/90 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center space-x-3 cursor-pointer" onClick={() => onNavigate('home')}>
          <div className="p-2 rounded-lg bg-teal-500/10 border border-teal-500/30 text-teal-400">
            <Stethoscope className="w-5 h-5" />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
              DermaScan <span className="text-xs px-2 py-0.5 rounded bg-teal-950 text-teal-400 border border-teal-800 font-mono">v1.0-VTU</span>
            </span>
            <p className="text-xs text-slate-400 hidden sm:block">Skin Fungal Infection Screening Lab</p>
          </div>
        </div>

        <nav className="flex items-center space-x-3">
          <div className="flex items-center space-x-1 px-3 py-1.5 rounded-full bg-slate-800/80 border border-slate-700/60 text-xs">
            <Activity className={`w-3.5 h-3.5 ${systemHealthy ? 'text-emerald-400 animate-pulse' : 'text-amber-400'}`} />
            <span className="text-slate-300 font-medium">
              {systemHealthy ? 'Model Engine Ready' : 'Connecting Engine...'}
            </span>
          </div>

          <button
            onClick={() => onNavigate('home')}
            className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors ${
              currentView === 'home'
                ? 'bg-teal-600 text-white shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-slate-800'
            }`}
          >
            Diagnosis Lab
          </button>

          <button
            onClick={() => onNavigate('settings')}
            className={`px-3.5 py-1.5 rounded-md text-sm font-medium transition-colors flex items-center gap-1.5 ${
              currentView === 'settings'
                ? 'bg-teal-600 text-white shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-slate-800'
            }`}
          >
            <Sliders className="w-4 h-4" />
            <span>Settings</span>
          </button>
        </nav>
      </div>
    </header>
  );
};
