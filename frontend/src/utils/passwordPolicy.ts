/**
 * Client-side mirror of backend/app/core/password_policy.py.
 * The backend stays authoritative; this only gives instant feedback before submitting.
 */

export const MIN_PASSWORD_LENGTH = 8;
export const MAX_PASSWORD_LENGTH = 128;

export const PASSWORD_RULES_HINT =
  '8–128 characters with an uppercase letter, a lowercase letter and a digit. Avoid common passwords and your email name.';

const COMMON_PASSWORDS = new Set<string>([
  'password', 'password1', 'password12', 'password123', 'password1234',
  'password@123', 'password!', 'passw0rd', 'p@ssw0rd', 'p@ssword1',
  'qwerty123', 'qwerty1234', 'qwertyuiop1', 'abc12345', 'abcd1234',
  'abcdef12', 'abc123456', 'admin123', 'admin1234', 'administrator1',
  'welcome1', 'welcome123', 'welcome@123', 'letmein1', 'iloveyou1',
  'monkey123', 'dragon123', 'sunshine1', 'princess1', 'football1',
  'baseball1', 'superman1', 'batman123', 'starwars1', 'trustno1',
  'changeme1', 'changeme123', 'test1234', 'testing123', 'user1234',
  'login123', 'secret123', 'master123', 'hello123', 'default1',
  'india123', 'india@123', 'computer1', 'internet1', 'summer2024',
  'summer2025', 'summer2026', 'winter2025', 'winter2026', 'spring2026',
  'january2026', 'december2026', 'zaq12wsx', '1qaz2wsx', '1q2w3e4r',
  'q1w2e3r4', 'a1b2c3d4', 'aa123456', 'asdf1234', '1234qwer',
  '12345678a', '123456789a', 'a12345678', 'qwer1234', 'pass1234',
  'pass@123', 'doctor123', 'hospital1', 'clinic123', 'student123',
]);

/** Returns every rule the password breaks; an empty array means it is acceptable. */
export function passwordProblems(password: string, email?: string): string[] {
  const problems: string[] = [];
  if (password.length < MIN_PASSWORD_LENGTH) {
    problems.push(`Password must be at least ${MIN_PASSWORD_LENGTH} characters long.`);
  }
  if (password.length > MAX_PASSWORD_LENGTH) {
    problems.push(`Password must be at most ${MAX_PASSWORD_LENGTH} characters long.`);
  }
  if (!/[A-Z]/.test(password)) problems.push('Password must contain at least one uppercase letter.');
  if (!/[a-z]/.test(password)) problems.push('Password must contain at least one lowercase letter.');
  if (!/\d/.test(password)) problems.push('Password must contain at least one numeric digit.');
  if (COMMON_PASSWORDS.has(password.trim().toLowerCase())) {
    problems.push('This password is too common. Choose something less predictable.');
  }
  if (email) {
    const local = email.split('@')[0]?.trim().toLowerCase() ?? '';
    if (local.length >= 3 && password.toLowerCase().includes(local)) {
      problems.push('Password must not contain your email username.');
    }
  }
  return problems;
}

/** Turns an API validation error into the most specific message available. */
export function friendlyApiMessage(
  code: string,
  message: string,
  details?: Record<string, unknown>
): string {
  if (code === 'REQUEST_VALIDATION_ERROR' && details) {
    const first = Object.values(details).find((v) => typeof v === 'string') as string | undefined;
    if (first) return first.replace(/^Value error,\s*/i, '');
  }
  return message;
}
