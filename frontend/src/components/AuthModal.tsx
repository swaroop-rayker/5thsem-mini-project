import React, { useState } from 'react';
import { ArrowRight, CheckCircle2, KeyRound, Lock, Mail, UserPlus, X } from 'lucide-react';
import {
  ApiServiceError,
  loginAccount,
  registerAccount,
  requestPasswordReset,
  submitPasswordReset,
} from '../services/api';
import { UserDTO } from '../types';
import { PASSWORD_RULES_HINT, friendlyApiMessage, passwordProblems } from '../utils/passwordPolicy';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onAuthSuccess: (user: UserDTO) => void;
}

type AuthMode = 'login' | 'register' | 'forgot' | 'reset';

export const AuthModal: React.FC<AuthModalProps> = ({ isOpen, onClose, onAuthSuccess }) => {
  const [mode, setMode] = useState<AuthMode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [devResetToken, setDevResetToken] = useState<string | null>(null);

  if (!isOpen) return null;

  const switchMode = (nextMode: AuthMode) => {
    setMode(nextMode);
    setErrorMsg(null);
    setSuccessMsg(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSuccessMsg(null);

    const pwToCheck = mode === 'register' ? password : mode === 'reset' ? newPassword : null;
    if (pwToCheck !== null) {
      const problems = passwordProblems(pwToCheck, mode === 'register' ? email : undefined);
      if (problems.length > 0) {
        setErrorMsg(problems[0]);
        return;
      }
    }

    setLoading(true);

    try {
      if (mode === 'login') {
        const res = await loginAccount({ email, password });
        onAuthSuccess(res.user);
        onClose();
      } else if (mode === 'register') {
        const res = await registerAccount({ email, password, full_name: fullName });
        onAuthSuccess(res.user);
        onClose();
      } else if (mode === 'forgot') {
        const res = await requestPasswordReset(email);
        setSuccessMsg(res.message);
        if (res.dev_reset_token) {
          setDevResetToken(res.dev_reset_token);
          setResetToken(res.dev_reset_token);
          setMode('reset');
        }
      } else if (mode === 'reset') {
        const res = await submitPasswordReset({ token: resetToken, new_password: newPassword });
        setSuccessMsg(res.message);
        setTimeout(() => switchMode('login'), 1800);
      }
    } catch (err) {
      if (err instanceof ApiServiceError) {
        setErrorMsg(friendlyApiMessage(err.code, err.message, err.details));
      } else {
        setErrorMsg('Authentication request failed. Please check credentials.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/65"
    >
      <div className="w-full max-w-md bg-surface border border-hairline rounded-md overflow-hidden">
        {/* Modal Header */}
        <div className="px-5 py-3.5 border-b border-hairline flex items-center justify-between bg-subtle/40">
          <div>
            <span className="block text-[10px] font-mono uppercase tracking-[0.08em] text-ink-muted">
              Clinician Access // Argon2id + JWT
            </span>
            <h2 id="auth-modal-title" className="text-base font-bold text-ink-primary tracking-tight">
              {mode === 'login' && 'Sign In to Clinical Console'}
              {mode === 'register' && 'Create Clinician Account'}
              {mode === 'forgot' && 'Password Recovery'}
              {mode === 'reset' && 'Reset Account Password'}
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close authentication modal"
            className="p-1.5 rounded border border-hairline bg-surface hover:bg-subtle text-ink-secondary hover:text-ink-primary transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Segmented Mode Selector */}
        <div className="px-5 pt-4">
          <div className="grid grid-cols-3 p-0.5 rounded bg-subtle border border-hairline text-xs">
            <button
              type="button"
              onClick={() => switchMode('login')}
              className={`py-1.5 rounded font-medium transition-colors ${
                mode === 'login'
                  ? 'bg-accent-primary text-white font-semibold'
                  : 'text-ink-secondary hover:text-ink-primary'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => switchMode('register')}
              className={`py-1.5 rounded font-medium transition-colors ${
                mode === 'register'
                  ? 'bg-accent-primary text-white font-semibold'
                  : 'text-ink-secondary hover:text-ink-primary'
              }`}
            >
              Register
            </button>
            <button
              type="button"
              onClick={() => switchMode('forgot')}
              className={`py-1.5 rounded font-medium transition-colors ${
                mode === 'forgot' || mode === 'reset'
                  ? 'bg-accent-primary text-white font-semibold'
                  : 'text-ink-secondary hover:text-ink-primary'
              }`}
            >
              Recover
            </button>
          </div>
        </div>

        <div className="p-5 space-y-4">
          <p className="text-xs text-ink-secondary leading-relaxed">
            {mode === 'login' && 'Enter your registered credentials to store and inspect persistent diagnostic logs.'}
            {mode === 'register' && `Password: ${PASSWORD_RULES_HINT} Use a real email address — its domain is checked.`}
            {mode === 'forgot' && 'Enter your email address to request a recovery token. The administrator issues it from the server log.'}
            {mode === 'reset' && `Paste the recovery token and choose a new password. ${PASSWORD_RULES_HINT}`}
          </p>

          {errorMsg && (
            <div
              role="alert"
              className="p-3 rounded border text-xs"
              style={{
                backgroundColor: 'var(--status-infected-bg)',
                borderColor: 'var(--status-infected-border)',
                color: 'var(--status-infected-ink)',
              }}
            >
              {errorMsg}
            </div>
          )}

          {successMsg && (
            <div
              className="p-3 rounded border text-xs flex items-center gap-2"
              style={{
                backgroundColor: 'var(--status-healthy-bg)',
                borderColor: 'var(--status-healthy-border)',
                color: 'var(--status-healthy-ink)',
              }}
            >
              <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
              <span>{successMsg}</span>
            </div>
          )}

          {devResetToken && mode === 'reset' && (
            <div className="p-3 rounded border border-hairline bg-accent-tint text-accent-ink text-xs">
              <span className="font-mono uppercase tracking-wider text-[10px] font-bold block mb-1">
                Localhost Recovery Token
              </span>
              <code className="font-mono text-[11px] break-all text-ink-primary">{devResetToken}</code>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {mode === 'register' && (
              <div>
                <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                  Full Name
                </label>
                <div className="relative">
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Dr. Sarah Rao"
                    className="w-full pl-9 pr-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                  />
                  <UserPlus className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
                </div>
              </div>
            )}

            {(mode === 'login' || mode === 'register' || mode === 'forgot') && (
              <div>
                <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                  Email Address
                </label>
                <div className="relative">
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="clinician@hospital.org"
                    className="w-full pl-9 pr-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                  />
                  <Mail className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
                </div>
              </div>
            )}

            {(mode === 'login' || mode === 'register') && (
              <div>
                <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                  Password
                </label>
                <div className="relative">
                  <input
                    type="password"
                    required
                    maxLength={128}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••••••"
                    className="w-full pl-9 pr-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                  />
                  <Lock className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
                </div>
              </div>
            )}

            {mode === 'reset' && (
              <>
                <div>
                  <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                    Reset Token
                  </label>
                  <div className="relative">
                    <input
                      type="text"
                      required
                      value={resetToken}
                      onChange={(e) => setResetToken(e.target.value)}
                      placeholder="Paste recovery token"
                      className="w-full pl-9 pr-3 py-2 bg-canvas border border-hairline rounded text-xs font-mono text-ink-primary focus:outline-none focus:border-accent-primary"
                    />
                    <KeyRound className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
                  </div>
                </div>
                <div>
                  <label className="block text-[11px] font-mono uppercase tracking-wider text-ink-secondary mb-1">
                    New Password
                  </label>
                  <div className="relative">
                    <input
                      type="password"
                      required
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      maxLength={128}
                      placeholder="8+ chars, upper, lower, digit"
                      className="w-full pl-9 pr-3 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary"
                    />
                    <Lock className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
                  </div>
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded bg-accent-primary hover:bg-accent-hover text-white font-semibold text-xs sm:text-sm transition-colors flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <span>
                {loading
                  ? 'Authenticating...'
                  : mode === 'login'
                    ? 'Sign In'
                    : mode === 'register'
                      ? 'Register Clinician Account'
                      : mode === 'forgot'
                        ? 'Dispatch Reset Token'
                        : 'Save New Password'}
              </span>
              {!loading && <ArrowRight className="w-4 h-4" />}
            </button>

            {mode === 'forgot' && (
              <button
                type="button"
                onClick={() => switchMode('reset')}
                className="w-full text-xs text-accent-ink hover:underline"
              >
                I already have a reset token
              </button>
            )}
          </form>
        </div>
      </div>
    </div>
  );
};
