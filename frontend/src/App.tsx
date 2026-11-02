import React, { useEffect, useState } from 'react';
import { Navbar } from './components/Navbar';
import { fetchHealthStatus } from './services/api';
import { HealthStatusDTO } from './types';
import { Cpu, Database, HardDrive, ShieldAlert, Sparkles, CheckCircle2 } from 'lucide-react';

export const App: React.FC = () => {
  const [currentView, setCurrentView] = useState<'home' | 'settings'>('home');
  const [health, setHealth] = useState<HealthStatusDTO | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;
    fetchHealthStatus()
      .then((data) => {
        if (isMounted) setHealth(data);
      })
      .catch((err) => {
        if (isMounted) setErrorMsg(err.message || 'Failed to connect to backend engine.');
      });

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      <Navbar
        currentView={currentView}
        onNavigate={setCurrentView}
        systemHealthy={health?.status === 'healthy'}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {errorMsg && (
          <div className="mb-6 p-4 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-200 flex items-center space-x-3 text-sm">
            <ShieldAlert className="w-5 h-5 flex-shrink-0 text-rose-400" />
            <span>{errorMsg} (Please ensure backend is started on port 8000)</span>
          </div>
        )}

        {currentView === 'home' ? (
          <div className="space-y-8">
            {/* Header Title Section */}
            <div className="border-b border-slate-800 pb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white flex items-center gap-2">
                  Dermatological Screening Workspace
                </h1>
                <p className="text-slate-400 text-sm mt-1 max-w-2xl">
                  Automated computer vision system for screening skin photographs for human fungal infections (Tinea Corporis, Tinea Pedis, Tinea Cruris, Candidiasis, Tinea Versicolor) versus healthy controls.
                </p>
              </div>
              <div className="flex items-center space-x-2">
                <span className="px-3 py-1 rounded bg-teal-950 text-teal-400 border border-teal-800 text-xs font-mono">
                  Target: p95 &lt; 300ms
                </span>
                <span className="px-3 py-1 rounded bg-slate-900 text-slate-400 border border-slate-800 text-xs font-mono">
                  Precision: FP32 / FP16
                </span>
              </div>
            </div>

            {/* Diagnostic Lab Quick Status & M0 Baseline */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 flex items-start space-x-4">
                <div className="p-2.5 rounded-lg bg-teal-500/10 border border-teal-500/20 text-teal-400">
                  <Cpu className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-200">Hardware Compute</h3>
                  <p className="text-xs text-slate-400 mt-1">
                    {health?.subsystems.hardware_acceleration.device_name || 'Detecting hardware...'}
                  </p>
                  <p className="text-[11px] font-mono text-teal-400 mt-1">
                    {health?.subsystems.hardware_acceleration.cuda_available
                      ? `CUDA Accelerated (${health.subsystems.hardware_acceleration.vram_total_mb} MB VRAM)`
                      : 'CPU Inference Engine Ready'}
                  </p>
                </div>
              </div>

              <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 flex items-start space-x-4">
                <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
                  <Database className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-200">Persistence Store</h3>
                  <p className="text-xs text-slate-400 mt-1">SQLite 3 (WAL Mode)</p>
                  <p className="text-[11px] font-mono text-emerald-400 mt-1">
                    Status: {health?.subsystems.database || 'Connecting...'}
                  </p>
                </div>
              </div>

              <div className="p-5 rounded-xl bg-slate-900/70 border border-slate-800 flex items-start space-x-4">
                <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400">
                  <HardDrive className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-200">Inference Backbone</h3>
                  <p className="text-xs text-slate-400 mt-1">Vision Transformer / EfficientNet</p>
                  <p className="text-[11px] font-mono text-amber-400 mt-1">
                    Status: {health?.subsystems.model_engine || 'Initialized'}
                  </p>
                </div>
              </div>
            </div>

            {/* Diagnostic Workspace Placeholder Container */}
            <div className="p-8 rounded-2xl bg-slate-900/50 border border-slate-800 text-center space-y-4">
              <div className="inline-flex p-3 rounded-2xl bg-teal-500/10 text-teal-400 border border-teal-500/30">
                <Sparkles className="w-8 h-8" />
              </div>
              <h2 className="text-xl font-bold text-white">Diagnostic Workspace Engine Scaffolding Ready</h2>
              <p className="text-slate-400 text-sm max-w-xl mx-auto">
                Milestone M0 Scaffolding established. The image upload dropzone, interactive lesion crosshair viewer, and deep learning inference trigger will be activated in Milestones M2 and M3.
              </p>
              <div className="inline-flex items-center space-x-2 text-xs font-mono text-emerald-400 bg-emerald-950/50 px-3 py-1.5 rounded-full border border-emerald-800/80">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Backend API Gateway Connected on :8000</span>
              </div>
            </div>
          </div>
        ) : (
          /* Settings View */
          <div className="max-w-4xl mx-auto space-y-6">
            <div className="border-b border-slate-800 pb-4">
              <h2 className="text-2xl font-bold text-white">Application Settings</h2>
              <p className="text-slate-400 text-sm mt-1">
                Manage your user profile, security credentials, and diagnostic workspace appearance.
              </p>
            </div>

            <div className="space-y-6">
              {/* Profile Card */}
              <div className="p-6 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
                <h3 className="text-base font-semibold text-slate-200">Clinical User Profile</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                  <div>
                    <label className="text-xs text-slate-400">Account Email</label>
                    <p className="font-mono text-slate-200 mt-1">clinician@local.hospital</p>
                  </div>
                  <div>
                    <label className="text-xs text-slate-400">Role / Clearance</label>
                    <p className="text-slate-200 mt-1">B.Tech 5th Sem CSE Evaluator</p>
                  </div>
                </div>
              </div>

              {/* Appearance Mode */}
              <div className="p-6 rounded-xl bg-slate-900/60 border border-slate-800 space-y-4">
                <h3 className="text-base font-semibold text-slate-200">Appearance Theme</h3>
                <div className="grid grid-cols-3 gap-3">
                  <button className="p-3 rounded-lg border border-teal-500 bg-teal-950/40 text-teal-300 text-xs font-medium text-center">
                    Dark Slate (Active)
                  </button>
                  <button className="p-3 rounded-lg border border-slate-700 bg-slate-800/40 text-slate-400 text-xs font-medium text-center hover:border-slate-600">
                    Clinical Light
                  </button>
                  <button className="p-3 rounded-lg border border-slate-700 bg-slate-800/40 text-slate-400 text-xs font-medium text-center hover:border-slate-600">
                    High Contrast
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Academic Integrity & Medical Disclaimer Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950/80 py-6 text-center text-xs text-slate-500">
        <p>
          VTU 5th Semester B.Tech Computer Science &amp; Engineering Mini-Project — “Skin Fungal Infection Detection Using Deep Learning”
        </p>
        <p className="mt-1 text-slate-600">
          Academic Research Prototype. Not certified for clinical medical diagnosis.
        </p>
      </footer>
    </div>
  );
};
