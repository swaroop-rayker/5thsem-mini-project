# ADR-0005: Stateless JWT Authentication & Local Password Reset Protocol

**Date:** 2026-11-02  
**Status:** Accepted  

---

## 1. Context & Problem Statement
The application requires an email and password authentication system with password reset capability. It must function on localhost within a self-contained Docker environment without incurring costs for transactional email APIs (e.g., SendGrid, Mailgun) or requiring external SMTP servers.

## 2. Decision
1. **Password Hashing:** Adopt **Argon2id** (`argon2-cffi`), the OWASP recommended password hashing algorithm, configured with 3 time passes, 64 MB memory limit, and parallelism of 4.
2. **Session Authentication:** Issue stateless **HS256 JWT tokens** with a 60-minute expiration window, carrying the user ID and email in the payload. The client presents this token in the `Authorization: Bearer <token>` HTTP header.
3. **Password Reset Protocol:**
   * User requests a reset by submitting their email address.
   * Backend generates a high-entropy cryptographically secure random token (32 bytes urlsafe base64) with a 15-minute Time-To-Live (TTL).
   * A SHA-256 hash of the token is stored in the `password_reset_tokens` table.
   * **Local Environment Handling:** The reset URL (`http://localhost:3000/reset-password?token=...`) is immediately printed to the backend stdout console logs and returned in an HTTP debugging header (`X-Dev-Reset-Token`). This allows the developer to copy and test the reset link without external email infrastructure.
   * Upon redemption, the user supplies the token and new password; the backend validates the hash, verifies `expires_at > now()`, sets the new password, and marks the token consumed.

## 3. Alternatives Considered
* **Stateful Server-Side Sessions with Redis:**
  * *Pros:* Immediate token revocation.
  * *Cons:* Requires an additional Redis container and session management overhead.
* **Third-Party Identity as a Service (Auth0, Firebase Auth):**
  * *Pros:* Managed UI and email dispatch.
  * *Cons:* Requires external cloud setup, internet access, and introduces third-party dependency vulnerabilities.

## 4. Consequences
* **Positive:**
  * Zero-cost, self-contained authentication with OWASP-grade cryptographic safety.
  * Frictionless localhost developer testing via console-dispatched reset tokens.
  * No external network dependencies.
* **Negative:**
  * Access tokens cannot be revoked before their 60-minute expiration without a token blacklist (acceptable for single-user local scope).

