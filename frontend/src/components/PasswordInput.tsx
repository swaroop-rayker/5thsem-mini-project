import React, { useState } from 'react';
import { Eye, EyeOff, Lock } from 'lucide-react';

interface PasswordInputProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  autoComplete?: 'current-password' | 'new-password';
  /** Shows the lock icon on the left (sign-in dialog style). */
  withIcon?: boolean;
  id?: string;
}

/** Password field with a show/hide toggle; the text is hidden again on each mount. */
export const PasswordInput: React.FC<PasswordInputProps> = ({
  value,
  onChange,
  placeholder,
  autoComplete = 'current-password',
  withIcon = false,
  id,
}) => {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <input
        id={id}
        type={visible ? 'text' : 'password'}
        required
        maxLength={128}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        autoCapitalize="off"
        autoCorrect="off"
        spellCheck={false}
        className={`w-full ${withIcon ? 'pl-9' : 'pl-3'} pr-10 py-2 bg-canvas border border-hairline rounded text-sm text-ink-primary focus:outline-none focus:border-accent-primary`}
      />
      {withIcon && <Lock className="w-4 h-4 text-ink-muted absolute left-3 top-2.5 pointer-events-none" />}
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'Hide password' : 'Show password'}
        aria-pressed={visible}
        title={visible ? 'Hide password' : 'Show password'}
        className="absolute right-1.5 top-1/2 -translate-y-1/2 p-1.5 rounded text-ink-muted hover:text-ink-primary focus:outline-none focus-visible:ring-1 focus-visible:ring-accent-primary"
      >
        {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
    </div>
  );
};
