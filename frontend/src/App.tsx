import React, { useEffect, useState } from 'react';
import { Navbar } from './components/Navbar';
import { AuthModal } from './components/AuthModal';
import { Dropzone } from './components/Dropzone';
import { DiagnosticCard } from './components/DiagnosticCard';
import { HistoryDrawer } from './components/HistoryDrawer';
import {
  changeMyPassword,
  clearStoredToken,
  diagnoseSkinImage,
  fetchHealthStatus,
  fetchMyPreferences,
  fetchMyProfile,
  getStoredToken,
  updateMyPreferences,
  ApiServiceError,
} from './services/api';
import { DiagnosticResultDTO, HealthStatusDTO, UserDTO } from './types';
import {
  Cpu,
  Database,
  HardDrive,
  ShieldAlert,
  CheckCircle2,
  Lock,
  User,
  Palette,
  ArrowRight,
  ShieldCheck,
  Stethoscope,
} from 'lucide-react';

export const App: React.FC = () => {
  const [currentView, setCurrentView] = useState<'home' | 'settings'>('home');
  const [health, setHealth] = useState<HealthStatusDTO | null>(null);
  const [currentUser, setCurrentUser] = useState<UserDTO | null>(null);
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Inference state
  const [diagnosing, setDiagnosing] = useState(false);
  const [diagnosticResult, setDiagnosticResult] = useState<DiagnosticResultDTO | null>(null);
  const [historyCounter, setHistoryCounter] = useState(0);

  // Settings State
  const [theme, setTheme] = useState<'dark' | 'light' | 'high-contrast'>('dark');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [pwChangeLoading, setPwChangeLoading] = useState(false);
  const [pwChangeSuccess, setPwChangeSuccess] = useState<string | null>(null);
  const [pwChangeError, setPwChangeError] = useState<string | null>(null);

  useEffect(() => {
    // Check local theme cache
    const savedLocalTheme = localStorage.getItem('skin_theme') as 'dark' | 'light' | 'high-contrast' | null;
    if (savedLocalTheme) {
      setTheme(savedLocalTheme);
      applyThemeClass(savedLocalTheme);
    } else {
      applyThemeClass('dark');
    }

    // Check system health
    fetchHealthStatus()
      .then(setHealth)
      .catch((err) => {
        setErrorMsg(err.message || 'Failed to connect to backend engine.');
      });

    // Check existing authentication session
    const token = getStoredToken();
    if (token) {
      fetchMyProfile()
        .then((user) => {
          setCurrentUser(user);
          // Fetch saved theme preferences
          fetchMyPreferences()
            .then((pref) => {
              if (pref.theme === 'dark' || pref.theme === 'light' || pref.theme === 'high-contrast') {
                setTheme(pref.theme);
                applyThemeClass(pref.theme);
              }
            })
            .catch(() => {});
        })
        .catch(() => {
          clearStoredToken();
          setCurrentUser(null);
        });
    }
  }, []);

  const applyThemeClass = (targetTheme: string) => {
    document.documentElement.classList.remove('dark', 'light', 'high-contrast');
    if (targetTheme === 'light') {
      document.documentElement.classList.add('light');
    } else if (targetTheme === 'high-contrast') {
      document.documentElement.classList.add('dark', 'high-contrast');
    } else {
      document.documentElement.classList.add('dark');
    }
  };

  const handleThemeChange = async (newTheme: 'dark' | 'light' | 'high-contrast') => {
    setTheme(newTheme);
    applyThemeClass(newTheme);
    localStorage.setItem('skin_theme', newTheme);
    if (currentUser) {
      try {
        await updateMyPreferences(newTheme);
      } catch {
        // Fallback silently to client-side persistence
      }
    }
  };

  const handleDiagnose = async (file: File) => {
    setErrorMsg(null);
    setDiagnosing(true);
    setDiagnosticResult(null);

    try {
      const result = await diagnoseSkinImage(file);
      setDiagnosticResult(result);
      setHistoryCounter((prev) => prev + 1);

      // Refresh user profile if authenticated to update diagnosis count
      if (currentUser) {
        fetchMyProfile().then(setCurrentUser).catch(() => {});
      }
    } catch (err) {
      if (err instanceof ApiServiceError) {
        setErrorMsg(`${err.code}: ${err.message}`);
      } else {
        setErrorMsg('Failed to complete skin diagnosis. Please verify image input.');
      }
    } finally {
      setDiagnosing(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwChangeError(null);
    setPwChangeSuccess(null);
    setPwChangeLoading(true);

    try {
      const res = await changeMyPassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setPwChangeSuccess(res.message);
      setCurrentPassword('');
      setNewPassword('');
    } catch (err) {
      if (err instanceof ApiServiceError) {
        setPwChangeError(err.message);
      } else {
        setPwChangeError('Failed to change password. Verify your current password.');
      }
    } finally {
      setPwChangeLoading(false);
    }
  };

  const handleSignOut = () => {
    clearStoredToken();
    setCurrentUser(null);
    setDiagnosticResult(null);
  };

  return (
    <div
      className={`min-h-screen flex flex-col font-sans transition-colors duration-200 ${
        theme === 'light' ? 'bg-slate-50 text-slate-900' : 'bg-slate-950 text-slate-100'
      }`}
    >
      <Navbar
        currentView={currentView}
        onNavigate={setCurrentView}
        systemHealthy={health?.status === 'healthy'}
        currentUser={currentUser}
        onOpenAuth={() => setIsAuthOpen(true)}
        onSignOut={handleSignOut}
      />

      <AuthModal
        isOpen={isAuthOpen}
        onClose={() => setIsAuthOpen(false)}
        onAuthSuccess={(user) => {
          setCurrentUser(user);
          setErrorMsg(null);
          setHistoryCounter((prev) => prev + 1);
        }}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {errorMsg && (
          <div className="mb-6 p-4 rounded-xl bg-rose-50 dark:bg-rose-950/70 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 flex items-center space-x-3 text-sm">
            <ShieldAlert className="w-5 h-5 flex-shrink-0 text-rose-600 dark:text-rose-400" />
            <span>{errorMsg}</span>
          </div>
        )}

        {currentView === 'home' ? (
          <div className="space-y-8">
            {/* Header Title Section */}
            <div className="border-b border-slate-200 dark:border-slate-800 pb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white flex items-center gap-2.5">
                  <Stethoscope className="w-7 h-7 text-teal-600 dark:text-teal-400" />
                  <span>Dermatological Screening Workspace</span>
                </h1>
                <p className="text-slate-600 dark:text-slate-400 text-sm mt-1 max-w-2xl">
                  Automated computer vision system for screening skin photographs for human fungal infections (Tinea Corporis, Tinea Pedis, Tinea Cruris, Candidiasis, Tinea Versicolor) versus healthy controls.
                </p>
              </div>
            </div>

            {/* Guest mode notification */}
            {!currentUser && (
              <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs transition-colors">
                <div className="flex items-center space-x-2.5 text-slate-700 dark:text-slate-300">
                  <ShieldCheck className="w-4 h-4 text-teal-600 dark:text-teal-400" />
                  <span>
                    Operating in Guest Mode. Diagnoses execute in real-time, but session history won't be saved.
                  </span>
                </div>
                <button
                  onClick={() => setIsAuthOpen(true)}
                  className="px-3 py-1.5 bg-teal-600 hover:bg-teal-500 text-white font-medium rounded-lg text-xs transition-colors whitespace-nowrap shadow-sm"
                >
                  Sign In / Register
                </button>
              </div>
            )}

            {/* Diagnostic Core Interactive Viewport */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
              {/* Left Column: Image Dropzone and Controls */}
              <div className="lg:col-span-7 space-y-6">
                <Dropzone onDiagnose={handleDiagnose} loading={diagnosing} />
              </div>

              {/* Right Column: Diagnostic Result Output Card */}
              <div className="lg:col-span-5 space-y-6">
                {diagnosticResult ? (
                  <DiagnosticCard result={diagnosticResult} />
                ) : (
                  <div className="p-8 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center space-y-3 transition-colors">
                    <div className="w-12 h-12 mx-auto rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700/80 flex items-center justify-center text-slate-500 dark:text-slate-400">
                      <Stethoscope className="w-6 h-6" />
                    </div>
                    <h3 className="text-base font-bold text-slate-800 dark:text-slate-200">Awaiting Skin Photograph</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 max-w-xs mx-auto leading-relaxed font-medium">
                      Upload image
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Telemetry Hardware Strip */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
              <div className="p-4 rounded-xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 flex items-start space-x-3.5 transition-colors">
                <div className="p-2 rounded-lg bg-teal-500/10 border border-teal-500/20 text-teal-600 dark:text-teal-400">
                  <Cpu className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-semibold text-slate-800 dark:text-slate-200">Hardware Compute</h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                    {health?.subsystems.hardware_acceleration.device_name || 'Detecting hardware...'}
                  </p>
                  <p className="text-[10px] font-mono text-teal-600 dark:text-teal-400">
                    {health?.subsystems.hardware_acceleration.cuda_available
                      ? `CUDA Accelerated (${health.subsystems.hardware_acceleration.vram_total_mb} MB VRAM)`
                      : 'CPU Inference Engine Ready'}
                  </p>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 flex items-start space-x-3.5 transition-colors">
                <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 dark:text-emerald-400">
                  <Database className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-semibold text-slate-800 dark:text-slate-200">Persistence Store</h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">SQLite 3 (WAL Mode Active)</p>
                  <p className="text-[10px] font-mono text-emerald-600 dark:text-emerald-400">
                    Status: {health?.subsystems.database || 'Connected'}
                  </p>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 flex items-start space-x-3.5 transition-colors">
                <div className="p-2 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-600 dark:text-amber-400">
                  <HardDrive className="w-4 h-4" />
                </div>
                <div>
                  <h4 className="text-xs font-semibold text-slate-800 dark:text-slate-200">Inference Backbone</h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">MobileNetV3 / Vision Transformer</p>
                  <p className="text-[10px] font-mono text-amber-600 dark:text-amber-400">
                    Status: {health?.subsystems.model_engine || 'Ready'}
                  </p>
                </div>
              </div>
            </div>

            {/* Audit History Drawer for Authenticated Clinicians */}
            {currentUser && <HistoryDrawer onRefreshTrigger={historyCounter} />}
          </div>
        ) : (
          /* Settings View */
          <div className="max-w-3xl mx-auto space-y-8">
            <div className="border-b border-slate-200 dark:border-slate-800 pb-4">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Workspace Settings</h2>
              <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">
                Manage your user profile, security credentials, and diagnostic workspace appearance.
              </p>
            </div>

            {/* Profile Section */}
            <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 transition-colors">
              <div className="flex items-center space-x-3">
                <div className="p-2 rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                  <User className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-slate-200">Clinical User Profile</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Account status and audit credentials per F5.AC1.</p>
                </div>
              </div>

              {currentUser ? (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
                  <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider block">Email Address</span>
                    <span className="font-mono text-sm text-slate-900 dark:text-slate-200 truncate block mt-0.5">{currentUser.email}</span>
                  </div>
                  <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider block">Full Name</span>
                    <span className="text-sm text-slate-900 dark:text-slate-200 block mt-0.5">{currentUser.full_name || 'Dr. Practitioner'}</span>
                  </div>
                  <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider block">Diagnoses Completed</span>
                    <span className="text-sm font-bold text-teal-600 dark:text-teal-400 block mt-0.5">{currentUser.total_diagnoses ?? 0}</span>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 text-center space-y-2">
                  <p className="text-xs text-slate-500 dark:text-slate-400">You are currently operating in guest mode.</p>
                  <button
                    onClick={() => setIsAuthOpen(true)}
                    className="px-4 py-2 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-medium transition-colors"
                  >
                    Sign In to View Full Profile
                  </button>
                </div>
              )}
            </div>

            {/* Appearance Section */}
            <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 transition-colors">
              <div className="flex items-center space-x-3">
                <div className="p-2 rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                  <Palette className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-slate-200">Appearance Theme</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Select workspace contrast and tone per F5.AC3.</p>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3 pt-2">
                <button
                  onClick={() => handleThemeChange('dark')}
                  className={`p-3.5 rounded-xl border text-xs font-medium text-center transition-all ${
                    theme === 'dark'
                      ? 'border-teal-600 bg-teal-50 dark:bg-teal-950/40 text-teal-700 dark:text-teal-300 ring-1 ring-teal-500'
                      : 'border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-slate-700 dark:text-slate-400 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  Dark Slate (Default)
                </button>
                <button
                  onClick={() => handleThemeChange('light')}
                  className={`p-3.5 rounded-xl border text-xs font-medium text-center transition-all ${
                    theme === 'light'
                      ? 'border-teal-600 bg-teal-50 dark:bg-teal-950/40 text-teal-700 dark:text-teal-300 ring-1 ring-teal-500'
                      : 'border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-slate-700 dark:text-slate-400 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  Clinical Light
                </button>
                <button
                  onClick={() => handleThemeChange('high-contrast')}
                  className={`p-3.5 rounded-xl border text-xs font-medium text-center transition-all ${
                    theme === 'high-contrast'
                      ? 'border-teal-600 bg-teal-50 dark:bg-teal-950/40 text-teal-700 dark:text-teal-300 ring-1 ring-teal-500'
                      : 'border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 text-slate-700 dark:text-slate-400 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  High Contrast
                </button>
              </div>
            </div>

            {/* Security Section */}
            {currentUser && (
              <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4 transition-colors">
                <div className="flex items-center space-x-3">
                  <div className="p-2 rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                    <Lock className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-semibold text-slate-900 dark:text-slate-200">Security Credentials</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">Update account password with Argon2id hashing per F5.AC2.</p>
                  </div>
                </div>

                {pwChangeSuccess && (
                  <div className="p-3 bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs rounded-lg flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                    <span>{pwChangeSuccess}</span>
                  </div>
                )}

                {pwChangeError && (
                  <div className="p-3 bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-300 text-xs rounded-lg">
                    {pwChangeError}
                  </div>
                )}

                <form onSubmit={handlePasswordChange} className="space-y-3 pt-2">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs text-slate-700 dark:text-slate-400 mb-1">Current Password</label>
                      <input
                        type="password"
                        required
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        placeholder="••••••••••••"
                        className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-teal-500 focus:bg-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-slate-700 dark:text-slate-400 mb-1">New Password</label>
                      <input
                        type="password"
                        required
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="Min 8 chars, 1 uppercase, 1 digit"
                        className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-teal-500 focus:bg-white"
                      />
                    </div>
                  </div>

                  <button
                    type="submit"
                    disabled={pwChangeLoading}
                    className="py-2 px-4 bg-teal-600 hover:bg-teal-500 text-white rounded-lg text-xs font-medium transition-colors flex items-center gap-1.5 disabled:opacity-50"
                  >
                    {pwChangeLoading ? 'Updating Password...' : 'Save New Password'}
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </form>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Academic Integrity & Medical Disclaimer Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800/80 bg-slate-100 dark:bg-slate-950/80 py-6 text-center text-xs text-slate-600 dark:text-slate-500 transition-colors">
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
