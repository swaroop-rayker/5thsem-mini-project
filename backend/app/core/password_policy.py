"""Single source of truth for password strength rules (register, reset and change)."""

import re

MIN_PASSWORD_LENGTH = 8
# Upper bound keeps Argon2id hashing cost predictable and blocks oversized payloads.
MAX_PASSWORD_LENGTH = 128

# Most common leaked passwords and their obvious variants, compared case-insensitively.
# Kept in sync with frontend/src/utils/passwordPolicy.ts.
COMMON_PASSWORDS: frozenset[str] = frozenset(
    {
        "password",
        "password1",
        "password12",
        "password123",
        "password1234",
        "password@123",
        "password!",
        "passw0rd",
        "p@ssw0rd",
        "p@ssword1",
        "qwerty123",
        "qwerty1234",
        "qwertyuiop1",
        "abc12345",
        "abcd1234",
        "abcdef12",
        "abc123456",
        "admin123",
        "admin1234",
        "administrator1",
        "welcome1",
        "welcome123",
        "welcome@123",
        "letmein1",
        "iloveyou1",
        "monkey123",
        "dragon123",
        "sunshine1",
        "princess1",
        "football1",
        "baseball1",
        "superman1",
        "batman123",
        "starwars1",
        "trustno1",
        "changeme1",
        "changeme123",
        "test1234",
        "testing123",
        "user1234",
        "login123",
        "secret123",
        "master123",
        "hello123",
        "default1",
        "india123",
        "india@123",
        "computer1",
        "internet1",
        "summer2024",
        "summer2025",
        "summer2026",
        "winter2025",
        "winter2026",
        "spring2026",
        "january2026",
        "december2026",
        "zaq12wsx",
        "1qaz2wsx",
        "1q2w3e4r",
        "q1w2e3r4",
        "a1b2c3d4",
        "aa123456",
        "asdf1234",
        "1234qwer",
        "12345678a",
        "123456789a",
        "a12345678",
        "qwer1234",
        "pass1234",
        "pass@123",
        "doctor123",
        "hospital1",
        "clinic123",
        "student123",
    }
)


def password_problems(password: str, email: str | None = None) -> list[str]:
    """Returns every rule the password breaks (empty list means it is acceptable)."""
    problems: list[str] = []
    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if not re.search(r"[A-Z]", password):
        problems.append("Password must contain at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        problems.append("Password must contain at least one lowercase letter.")
    if not re.search(r"\d", password):
        problems.append("Password must contain at least one numeric digit.")
    if password.strip().lower() in COMMON_PASSWORDS:
        problems.append("This password is too common. Choose something less predictable.")
    if email:
        local_part = email.split("@", 1)[0].strip().lower()
        if len(local_part) >= 3 and local_part in password.lower():
            problems.append("Password must not contain your email username.")
    return problems


def ensure_strong_password(password: str, email: str | None = None) -> str:
    """Raises ValueError with the first broken rule; returns the password unchanged otherwise."""
    problems = password_problems(password, email)
    if problems:
        raise ValueError(problems[0])
    return password
