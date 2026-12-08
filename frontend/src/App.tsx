import React, { useEffect, useState } from 'react';
import { ArrowRight, CheckCircle2, Lock, Palette, ShieldAlert, User } from 'lucide-react';
import { Navbar, WorkspaceTab } from './components/Navbar';
import { AuthModal } from './components/AuthModal';
import { Dropzone } from './components/Dropzone';
import { DiagnosticCard } from './components/DiagnosticCard';
import { HistoryDrawer } from './components/HistoryDrawer';
import {
  ApiServiceError,
  changeMyPassword,
  clearStoredToken,
  diagnoseSkinImage,
  fetchHealthStatus,
  fetchMyPreferences,
  fetchMyProfile,
  getStoredToken,
  updateMyPreferences,
  verifyEmail,
} from './services/api';
import { DiagnosticResultDTO, HealthStatusDTO, PatientNotes, UserDTO } from './types';
import { EMPTY_PATIENT_NOTES, PatientNotesForm } from './components/PatientNotesForm';
import { friendlyApiMessage, passwordProblems } from './utils/passwordPolicy';

type ThemeOption = 'light' | 'dark';

const THEME_SWATCHES: Array<{
  id: ThemeOption;
  label: string;
  subtitle: string;
  canvasBg: string;
  surfaceBg: string;
  borderHex: string;
  accentHex: string;
}> = [
  {
    id: 'light',
    label: 'Clinical Daylight',
    subtitle: 'Default outpatient paper',
    canvasBg: '#F5F4EF',
    surfaceBg: '#FFFFFF',
    borderHex: '#D8D5CA',
    accentHex: '#0B6E5D',
  },
  {
    id: 'dark',
    label: 'Dermatoscope Dark',
    subtitle: 'Low-light matte obsidian',
    canvasBg: '#0B0E11',
    surfaceBg: '#13171C',
    borderHex: '#242B33',
    accentHex: '#149E8A',
  },
];

export const App: React.FC = () => {
  const [currentView, setCurrentView] = useState<WorkspaceTab>('home');
  const [health, setHealth] = useState<HealthStatusDTO | null>(null);
  const [currentUser, setCurrentUser] = useState<UserDTO | null>(null);
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [authResetToken, setAuthResetToken] = useState<string | null>(null);
  const [noticeMsg, setNoticeMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Email links land on /?verify=<token> or /?reset=<token>.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const verifyToken = params.get('verify');
    const resetToken = params.get('reset');
    if (!verifyToken && !resetToken) return;
    // Remove the token from the address bar and history straight away.
    window.history.replaceState(null, '', window.location.pathname);

    if (resetToken) {
      setAuthResetToken(resetToken);
      setIsAuthOpen(true);
    } else if (verifyToken) {
      verifyEmail(verifyToken)
        .then((res) => {
          setCurrentUser(res.user);
          setNoticeMsg(`Email confirmed — welcome, ${res.user.full_name || res.user.email}.`);
        })
        .catch((err) => {
          setErrorMsg(
            err instanceof ApiServiceError ? err.message : 'Email verification failed. Request a new link.'
          );
        });
    }
  }, []);

  // Inference state
  const [diagnosing, setDiagnosing] = useState(false);
  const [diagnosticResult, setDiagnosticResult] = useState<DiagnosticResultDTO | null>(null);
  const [historyCounter, setHistoryCounter] = useState(0);
  const [historyTotal, setHistoryTotal] = useState<number | undefined>(undefined);

  // Settings State — Clinical Daylight ('light') is the default theme
  const [theme, setTheme] = useState<ThemeOption>('light');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [pwChangeLoading, setPwChangeLoading] = useState(false);
  const [pwChangeSuccess, setPwChangeSuccess] = useState<string | null>(null);
  const [pwChangeError, setPwChangeError] = useState<string | null>(null);

  const applyThemeClass = (targetTheme: string) => {
    document.documentElement.classList.remove('dark', 'light');
    if (targetTheme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.add('light');
    }
  };

  useEffect(() => {
    const savedLocalTheme = localStorage.getItem('skin_theme');
    if (savedLocalTheme === 'light' || savedLocalTheme === 'dark') {
      setTheme(savedLocalTheme);
      applyThemeClass(savedLocalTheme);
    } else {
      setTheme('light');
      applyThemeClass('light');
      if (savedLocalTheme) {
        localStorage.setItem('skin_theme', 'light');
      }
    }

    fetchHealthStatus()
      .then(setHealth)
      .catch((err) => {
        const hasRemoteApi = Boolean((import.meta.env.VITE_API_BASE_URL || '').trim());
        const isLocalHost =
          window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1';
        if (!hasRemoteApi && !isLocalHost) {
          setErrorMsg(
            'Backend API URL is not configured for this deployed UI. Set VITE_API_BASE_URL in Vercel Environment Variables to your FastAPI server URL.'
          );
        } else {
          setErrorMsg(err.message || 'Failed to connect to backend engine.');
        }
      });

    const token = getStoredToken();
    if (token) {
      fetchMyProfile()
        .then((user) => {
          setCurrentUser(user);
          fetchMyPreferences()
            .then((pref) => {
              if (pref.theme === 'dark' || pref.theme === 'light') {
                setTheme(pref.theme);
                applyThemeClass(pref.theme);
                localStorage.setItem('skin_theme', pref.theme);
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

  const handleThemeChange = async (newTheme: ThemeOption) => {
    setTheme(newTheme);
    applyThemeClass(newTheme);
    localStorage.setItem('skin_theme', newTheme);
    if (currentUser) {
      try {
        await updateMyPreferences(newTheme);
      } catch {
        // Fallback silently to localStorage persistence
      }
    }
  };

  const [patientNotes, setPatientNotes] = useState<PatientNotes>(EMPTY_PATIENT_NOTES);

  const handleDiagnose = async (file: File) => {
    setErrorMsg(null);
    setDiagnosing(true);
    setDiagnosticResult(null);

    try {
      const result = await diagnoseSkinImage(file, patientNotes);
      setDiagnosticResult(result);
      setHistoryCounter((prev) => prev + 1);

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

    const problems = passwordProblems(newPassword, currentUser?.email);
    if (problems.length > 0) {
      setPwChangeError(problems[0]);
      return;
    }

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
        setPwChangeError(friendlyApiMessage(err.code, err.message, err.details));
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
    setHistoryTotal(undefined);
  };

  return (
    <div className="min-h-screen flex flex-col font-sans bg-canvas text-ink-primary transition-colors">
      <Navbar
        currentView={currentView}
        onNavigate={setCurrentView}
        systemHealthy={health?.status === 'healthy'}
        hardwareTelemetry={health?.subsystems.hardware_acceleration}
        historyCount={historyTotal ?? currentUser?.total_diagnoses}
        currentUser={currentUser}
        onOpenAuth={() => setIsAuthOpen(true)}
        onSignOut={handleSignOut}
      />

      <AuthModal
        isOpen={isAuthOpen}
        initialResetToken={authResetToken}
        onClose={() => {
          setIsAuthOpen(false);
          setAuthResetToken(null);
        }}
        onAuthSuccess={(user) => {
          setCurrentUser(user);
          setErrorMsg(null);
          setHistoryCounter((prev) => prev + 1);
        }}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6">
        {noticeMsg && (
          <div
            role="status"
            className="mb-5 px-4 py-3 rounded border flex items-center justify-between gap-2.5 text-xs sm:text-sm"
            style={{
              backgroundColor: 'var(--status-healthy-bg)',
              borderColor: 'var(--status-healthy-border)',
              color: 'var(--status-healthy-ink)',
            }}
          >
            <span>{noticeMsg}</span>
            <button type="button" onClick={() => setNoticeMsg(null)} className="underline text-xs">
              Dismiss
            </button>
          </div>
        )}
        {errorMsg && (
          <div
            role="alert"
            className="mb-5 px-4 py-3 rounded border flex items-center gap-2.5 text-xs sm:text-sm"
            style={{
              backgroundColor: 'var(--status-infected-bg)',
              borderColor: 'var(--status-infected-border)',
              color: 'var(--status-infected-ink)',
            }}
          >
            <ShieldAlert className="w-4 h-4 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {currentView === 'home' && (
          <div className="space-y-5">
            {/* Compact Workspace Context Bar */}
            <div className="pb-3.5 border-b border-hairline flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h1 className="text-lg sm:text-xl font-bold tracking-tight text-ink-primary">
                  Dermatological Screening Console
                </h1>
                <p className="text-xs text-ink-secondary mt-0.5">
                  Two-stage optical gate + multi-backbone screening for 5 superficial fungal subtypes and healthy controls.
                </p>
              </div>

              {!currentUser && (
                <div className="flex items-center gap-2.5 px-3 py-1.5 rounded border border-hairline bg-surface text-xs self-start sm:self-auto">
                  <span className="text-ink-secondary">Guest Mode (history not saved)</span>
                  <button
                    type="button"
                    onClick={() => setIsAuthOpen(true)}
                    className="font-semibold text-accent-ink hover:underline whitespace-nowrap"
                  >
                    Sign In
                  </button>
                </div>
              )}
            </div>

            {/* 5 : 7 Split Clinical Console */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
              <div className="lg:col-span-5">
                <Dropzone onDiagnose={handleDiagnose} loading={diagnosing} />
                <PatientNotesForm value={patientNotes} onChange={setPatientNotes} disabled={diagnosing} />
              </div>

              <div className="lg:col-span-7">
                {diagnosticResult ? (
                  <DiagnosticCard result={diagnosticResult} />
                ) : (
                  /* Standby 3-Stage Pipeline Readiness Card */
                  <section
                    aria-label="Pipeline Readiness"
                    className="w-full bg-surface border border-hairline rounded-md overflow-hidden"
                  >
                    <div className="px-4 py-2.5 border-b border-hairline flex items-center justify-between">
                      <span className="text-[11px] font-mono uppercase tracking-[0.08em] text-ink-secondary font-semibold">
                        02 // Clinical Pipeline Standby
                      </span>
                      <span className="text-[11px] font-mono text-ink-muted">Awaiting Specimen</span>
                    </div>

                    <div className="p-5 space-y-5">
                      <div>
                        <h2 className="text-base font-bold text-ink-primary tracking-tight">
                          Upload a close-up skin photograph to begin screening
                        </h2>
                        <p className="text-xs text-ink-secondary mt-1 leading-relaxed">
                          Each uploaded image passes sequentially through three automated clinical verification stages before output is rendered:
                        </p>
                      </div>

                      <div className="divide-y divide-hairline border border-hairline rounded bg-subtle/30">
                        <div className="p-3.5 flex items-start gap-3">
                          <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-surface border border-hairline text-accent-ink tabular-nums">
                            01
                          </span>
                          <div>
                            <h3 className="text-xs font-bold text-ink-primary">
                              Skin Presence &amp; Framing Gate
                            </h3>
                            <p className="text-xs text-ink-secondary mt-0.5">
                              Rejects non-skin uploads (diagrams, screenshots, objects) and checks whether skin exposure has adequate close-up surface detail.
                            </p>
                          </div>
                        </div>

                        <div className="p-3.5 flex items-start gap-3">
                          <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-surface border border-hairline text-accent-ink tabular-nums">
                            02
                          </span>
                          <div>
                            <h3 className="text-xs font-bold text-ink-primary">
                              Pathology Triage (Healthy vs. Infected)
                            </h3>
                            <p className="text-xs text-ink-secondary mt-0.5">
                              Combines dermatology foundation features and spectrophotometric erythema / active-border biomarkers.
                            </p>
                          </div>
                        </div>

                        <div className="p-3.5 flex items-start gap-3">
                          <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-surface border border-hairline text-accent-ink tabular-nums">
                            03
                          </span>
                          <div>
                            <h3 className="text-xs font-bold text-ink-primary">
                              6-Class Probability Vector &amp; Cure Plan
                            </h3>
                            <p className="text-xs text-ink-secondary mt-0.5">
                              Outputs calibrated subtype probabilities and an ordered treatment dossier (topicals, oral Rx advisory, sequence, hygiene).
                            </p>
                          </div>
                        </div>
                      </div>
                    </div>
                  </section>
                )}
              </div>
            </div>
          </div>
        )}

        {currentView === 'history' && (
          <div className="max-w-5xl mx-auto">
            <HistoryDrawer
              isAuthenticated={Boolean(currentUser)}
              onRefreshTrigger={historyCounter}
              onOpenAuth={() => setIsAuthOpen(true)}
              onTotalChange={setHistoryTotal}
            />
          </div>
        )}

        {currentView === 'settings' && (
          <div className="max-w-3xl mx-auto space-y-5">
            <div className="pb-3.5 border-b border-hairline">
              <h1 className="text-lg sm:text-xl font-bold text-ink-primary tracking-tight">
                Workspace Settings
              </h1>
              <p className="text-xs text-ink-secondary mt-0.5">
                Configure instrument appearance, clinical profile metadata, and Argon2id security credentials.
              </p>
            </div>

            {/* Clinical User Profile */}
            <section className="bg-surface border border-hairline rounded-md overflow-hidden">
              <div className="px-4 py-2.5 border-b border-hairline flex items-center gap-2">
                <User className="w-4 h-4 text-accent-ink" />
                <span className="text-[11px] font-mono uppercase tracking-[0.08em] font-semibold text-ink-secondary">
                  Clinical User Profile (F5.AC1)
                </span>
              </div>

              <div className="p-4">
                {currentUser ? (
                  <div className="grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-hairline border border-hairline rounded bg-subtle/40 tabular-nums">
                    <div className="p-3">
                      <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
                        Email Address
                      </span>
                      <span className="block text-xs font-mono font-semibold text-ink-primary truncate mt-0.5">
                        {currentUser.email}
                      </span>
                    </div>
                    <div className="p-3">
                      <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
                        Full Name
                      </span>
                      <span className="block text-xs font-semibold text-ink-primary mt-0.5">
                        {currentUser.full_name || 'Dr. Practitioner'}
                      </span>
                    </div>
                    <div className="p-3">
                      <span className="block text-[10px] font-mono uppercase tracking-wider text-ink-muted">
                        Screenings Completed
                      </span>
                      <span className="block text-sm font-mono font-bold text-accent-ink mt-0.5">
                        {currentUser.total_diagnoses ?? 0}
                      </span>
                    </div>
                  </div>
                ) : (
                  <div className="p-4 rounded border border-hairline bg-subtle/30 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <p className="text-xs text-ink-secondary">
                      Operating in Guest Mode. Sign in to view clinician profile metrics and saved history.
                    </p>
                    <button
                      type="button"
                      onClick={() => setIsAuthOpen(true)}
                      className="px-3.5 py-1.5 rounded bg-accent-primary hover:bg-accent-hover text-white text-xs font-semibold transition-colors whitespace-nowrap"
                    >
                      Sign In / Register
                    </button>
                  </div>
                )}
              </div>
            </section>

            {/* Appearance & Instrument Theme Swatches */}
            <section className="bg-surface border border-hairline rounded-md overflow-hidden">
              <div className="px-4 py-2.5 border-b border-hairline flex items-center gap-2">
                <Palette className="w-4 h-4 text-accent-ink" />
                <span className="text-[11px] font-mono uppercase tracking-[0.08em] font-semibold text-ink-secondary">
                  Appearance &amp; Instrument Theme (F5.AC3)
                </span>
              </div>

              <div className="p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
                {THEME_SWATCHES.map((swatch) => {
                  const isActive = theme === swatch.id;
                  return (
                    <button
                      key={swatch.id}
                      type="button"
                      onClick={() => handleThemeChange(swatch.id)}
                      className={`text-left p-3 rounded border transition-colors ${
                        isActive
                          ? 'border-accent-primary bg-accent-tint ring-1 ring-accent-primary'
                          : 'border-hairline bg-surface hover:bg-subtle/50'
                      }`}
                    >
                      {/* Tactile Mini Wireframe Swatch */}
                      <div
                        className="w-full h-16 rounded border p-2 flex flex-col justify-between mb-2.5"
                        style={{
                          backgroundColor: swatch.canvasBg,
                          borderColor: swatch.borderHex,
                        }}
                      >
                        <div className="flex items-center justify-between">
                          <span
                            className="w-8 h-1.5 rounded-sm"
                            style={{ backgroundColor: swatch.accentHex }}
                          />
                          <span
                            className="w-3 h-1.5 rounded-sm"
                            style={{ backgroundColor: swatch.borderHex }}
                          />
                        </div>
                        <div className="grid grid-cols-12 gap-1.5">
                          <div
                            className="col-span-5 h-7 rounded-sm border"
                            style={{
                              backgroundColor: '#0E1115',
                              borderColor: swatch.borderHex,
                            }}
                          />
                          <div
                            className="col-span-7 h-7 rounded-sm border"
                            style={{
                              backgroundColor: swatch.surfaceBg,
                              borderColor: swatch.borderHex,
                            }}
                          />
                        </div>
                      </div>

                      <div className="flex items-center justify-between gap-1">
                        <span className="text-xs font-bold text-ink-primary">{swatch.label}</span>
                        {isActive && <CheckCircle2 className="w-3.5 h-3.5 text-accent-ink flex-shrink-0" />}
                      </div>
                      <span className="block text-[11px] text-ink-secondary mt-0.5">
                        {swatch.subtitle}
                      </span>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Security Credentials */}
            {currentUser && (
              <section className="bg-surface border border-hairline rounded-md overflow-hidden">
                <div className="px-4 py-2.5 border-b border-hairline flex items-center gap-2">
                  <Lock className="w-4 h-4 text-accent-ink" />
                  <span className="text-[11px] font-mono uppercase tracking-[0.08em] font-semibold text-ink-secondary">
                    Security Credentials // Argon2id (F5.AC2)
                  </span>
                </div>

                <div className="p-4 space-y-3">
                  {pwChangeSuccess && (
                    <div
                      className="p-2.5 rounded border text-xs flex items-center gap-2"
                      style={{
                        backgroundColor: 'var(--status-healthy-bg)',
                        borderColor: 'var(--status-healthy-border)',
                        color: 'var(--status-healthy-ink)',
                      }}
                    >
                      <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                      <span>{pwChangeSuccess}</span>
                    </div>
                  )}

                  {pwChangeError && (
                    <div
                      className="p-2.5 rounded border text-xs"
                      style={{
                        backgroundColor: 'var(--status-infected-bg)',
                        borderColor: 'var(--status-infected-border)',
                        color: 'var(--status-infected-ink)',
                      }}
                    >
                      {pwChangeError}
                    </div>
                  )}

                  <form onSubmit={handlePasswordChange} className="space-y-3">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div>
                        <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                          Current Password
                        </label>
                        <input
                          type="password"
                          required
                          value={currentPassword}
                          onChange={(e) => setCurrentPassword(e.target.value)}
                          placeholder="••••••••••••"
                          className="w-full px-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                          New Password
                        </label>
                        <input
                          type="password"
                          required
                          value={newPassword}
                          onChange={(e) => setNewPassword(e.target.value)}
                          maxLength={128}
                          placeholder="8+ chars, upper, lower, digit"
                          className="w-full px-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                        />
                      </div>
                    </div>

                    <button
                      type="submit"
                      disabled={pwChangeLoading}
                      className="py-2 px-4 rounded bg-accent-primary hover:bg-accent-hover text-white text-xs font-semibold transition-colors inline-flex items-center gap-1.5 disabled:opacity-50"
                    >
                      <span>{pwChangeLoading ? 'Updating Password...' : 'Save New Password'}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </form>
                </div>
              </section>
            )}
          </div>
        )}
      </main>

      {/* Compact Instrument & Academic Attribution Footer */}
      <footer className="border-t border-hairline bg-surface py-3.5 px-4 sm:px-6 text-[11px] text-ink-secondary">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-center sm:text-left">
          <p>
            Skin Fungal Infection Detection Using Deep Learning
          </p>
          <p className="font-mono text-[10px] text-ink-muted">
            {health
              ? `${health.subsystems.hardware_acceleration.device_name} | SQLite WAL | Academic Screening Prototype`
              : 'Local-First Academic Screening Prototype'}
          </p>
        </div>
      </footer>
    </div>
  );
};
