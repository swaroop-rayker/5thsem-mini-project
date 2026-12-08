# Data Model & Schema Specification

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** DATA-001  
**Version:** 1.0.0  
**Engine:** SQLite 3 (WAL Mode) via SQLAlchemy 2.0 (Asyncio) & Alembic  

---

## 1. Relational Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ PASSWORD_RESET_TOKENS : "requests"
    USERS ||--o{ EMAIL_VERIFICATION_TOKENS : "confirms mailbox with"
    USERS ||--o{ DIAGNOSES : "conducts"
    USERS ||--|| USER_PREFERENCES : "configures"

    USERS {
        uuid id PK "Primary Key"
        string email UK "Indexed unique email"
        string password_hash "Argon2id cryptographic hash"
        string full_name "Optional user display name"
        boolean is_active "Account status flag"
        boolean is_verified "Mailbox confirmed via emailed link"
        datetime created_at "Account creation timestamp (UTC)"
        datetime updated_at "Account last modified timestamp (UTC)"
    }

    PASSWORD_RESET_TOKENS {
        uuid id PK "Primary Key"
        uuid user_id FK "References USERS(id) ON DELETE CASCADE"
        string token_hash UK "SHA-256 hash of token"
        datetime expires_at "Token expiry timestamp (15-min TTL)"
        datetime consumed_at "Timestamp of token consumption"
        datetime created_at "Generation timestamp (UTC)"
    }

    EMAIL_VERIFICATION_TOKENS {
        uuid id PK "Primary Key"
        uuid user_id FK "References USERS(id) ON DELETE CASCADE"
        string token_hash UK "SHA-256 hash of token"
        datetime expires_at "Token expiry timestamp (24-hour TTL)"
        datetime consumed_at "Timestamp of token consumption"
        datetime created_at "Generation timestamp (UTC)"
    }

    DIAGNOSES {
        uuid id PK "Primary Key"
        uuid user_id FK "References USERS(id) ON DELETE CASCADE"
        string image_filename "Stored image reference identifier"
        string verdict "Categorical: HEALTHY, INFECTED or NON_FUNGAL"
        string infection_subtype "Fungal class: Tinea Corporis, Pedis, etc."
        float confidence_score "Top-1 Softmax probability [0.00, 1.00]"
        json probability_breakdown "Full probability vector across classes"
        float inference_latency_ms "Duration of model forward pass in ms"
        string device_used "Hardware execution device: cuda:0 or cpu"
        datetime created_at "Inference timestamp (UTC)"
    }

    USER_PREFERENCES {
        uuid id PK "Primary Key"
        uuid user_id FK "References USERS(id) ON DELETE CASCADE, UNIQUE"
        string theme "Appearance theme: dark, light, high-contrast"
        datetime updated_at "Last updated timestamp (UTC)"
    }
```

---

## 2. Table Specifications & Column Definitions

### 2.1 Table: `users`
Represents registered clinical users and researchers.

| Column | Type | Constraints | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | `UUID v4` | Unique account identifier |
| `email` | `VARCHAR(255)` | `NOT NULL, UNIQUE` | None | Normalized lowercase user email address |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | None | Argon2id salted password hash |
| `full_name` | `VARCHAR(120)` | `NULLABLE` | `NULL` | Optional user display name |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | Soft deactivation flag |
| `is_verified` | `BOOLEAN` | `NOT NULL` | `FALSE` (new rows) | Mailbox confirmed through the emailed link (M5) |
| `created_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Timestamp of account registration |
| `updated_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Timestamp of last profile modification |

* **Indexes:**
  * `idx_users_email` (BTREE on `email`) — Fast credential lookup on login.
* **Migration:** `is_verified` was added after the first release. `init_db()` adds it to existing databases with `ALTER TABLE … DEFAULT 1`, so accounts created before M5 count as verified; new accounts start unverified.

---

### 2.2 Table: `password_reset_tokens`
Tracks one-time, time-bound password recovery tokens.

| Column | Type | Constraints | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | `UUID v4` | Unique token record identifier |
| `user_id` | `VARCHAR(36)` | `NOT NULL, FK(users.id)` | None | Target user requiring reset |
| `token_hash` | `VARCHAR(64)` | `NOT NULL, UNIQUE` | None | SHA-256 hash of random reset string |
| `expires_at` | `DATETIME` | `NOT NULL` | None | Strict 15-minute expiration boundary |
| `consumed_at` | `DATETIME` | `NULLABLE` | `NULL` | Timestamp when successfully redeemed |
| `created_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Timestamp of reset token issuance |

* **Indexes:**
  * `idx_reset_token_hash` (BTREE on `token_hash`) — Instant token validation.
  * `idx_reset_user_expires` (BTREE on `user_id`, `expires_at`) — Efficient active token sweeps.

---

### 2.2b Table: `email_verification_tokens` (M5)
Single-use mailbox confirmation tokens, with the same hashed-token pattern as password resets.

| Column | Type | Constraints | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | `UUID v4` | Token record identifier |
| `user_id` | `VARCHAR(36)` | `NOT NULL, FK(users.id) ON DELETE CASCADE` | None | Account being verified |
| `token_hash` | `VARCHAR(64)` | `NOT NULL, UNIQUE` | None | SHA-256 hash of the emailed token (the raw token is never stored) |
| `expires_at` | `DATETIME` | `NOT NULL` | None | 24-hour expiry (`VERIFY_TOKEN_EXPIRE_HOURS`) |
| `consumed_at` | `DATETIME` | `NULLABLE` | `NULL` | Set when the link is used |
| `created_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Issue time |

---

### 2.3 Table: `diagnoses`
Audit trail of all skin image inferences executed by users.

| Column | Type | Constraints | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | `UUID v4` | Unique diagnosis record identifier |
| `user_id` | `VARCHAR(36)` | `NOT NULL, FK(users.id)` | None | Authenticated owner of the record |
| `image_filename` | `VARCHAR(255)` | `NOT NULL` | None | Local filesystem reference in data volume |
| `verdict` | `VARCHAR(32)` | `NOT NULL` | None | `HEALTHY`, `INFECTED`, or `NON_FUNGAL` (abnormal lesion without convincing fungal evidence) |
| `infection_subtype` | `VARCHAR(64)` | `NULLABLE` | None | Specific fungal type or `NONE` |
| `confidence_score` | `FLOAT` | `NOT NULL` | None | Probability of predicted class (0.00–1.00) |
| `probability_breakdown` | `TEXT (JSON)` | `NOT NULL` | None | Serialized JSON dictionary of all classes |
| `inference_latency_ms` | `FLOAT` | `NOT NULL` | None | Processing duration of forward pass |
| `device_used` | `VARCHAR(32)` | `NOT NULL` | None | Execution hardware identifier (`cuda:0` / `cpu`) |
| `created_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Timestamp of diagnosis execution |

* **Indexes:**
  * `idx_diagnoses_user_created` (BTREE on `user_id`, `created_at DESC`) — Paginated user history retrieval.

---

### 2.4 Table: `user_preferences`
Key-value preferences for UI appearance and clinical workspace customisation.

| Column | Type | Constraints | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `VARCHAR(36)` | `PRIMARY KEY` | `UUID v4` | Record identifier |
| `user_id` | `VARCHAR(36)` | `NOT NULL, UNIQUE, FK` | None | One-to-one link to `users.id` |
| `theme` | `VARCHAR(32)` | `NOT NULL` | `'dark'` | Theme: `dark`, `light`, `high-contrast` |
| `updated_at` | `DATETIME` | `NOT NULL` | `UTC_NOW` | Timestamp of last preference change |

---

## 3. Data Integrity Invariants & Business Rules

1. **Email Immutability & Normalization:** Emails are normalized to lowercase (`lower(trim(email))`) before indexing and queries. Duplicate email registrations are strictly rejected by the database unique constraint.
2. **Password Security Invariant:** Plaintext passwords are never persisted. Hashes are generated using Argon2id with 3 passes, 64 MB memory limit, and parallelism of 4.
3. **Reset Token Lifecycle Invariant:** A token is valid if and only if:
   $$\text{consumed\_at is NULL} \quad \land \quad \text{expires\_at} > \text{UTC\_TIMESTAMP}()$$
   Once consumed, `consumed_at` is set immediately in the same transaction. Email-verification tokens follow the same rule, with a 24-hour expiry; consuming one sets `users.is_verified = TRUE`.
4. **Diagnosis Output & Audit Invariant:**
   * Completed diagnostic records persisted in `diagnoses` satisfy `verdict IN ('HEALTHY', 'INFECTED', 'NON_FUNGAL')`. Pre-screening gate rejections (`NON_SKIN`) and framing warnings (`NEEDS_CLOSEUP`, where `diagnosis_performed == False`) are returned to the client immediately without polluting clinical audit history.
   * If `verdict IN ('HEALTHY', 'NON_FUNGAL')`, `infection_subtype` must be `'None'` (or `'NONE'`). A `NON_FUNGAL` record never carries a fungal subtype or cure plan.
   * If `verdict == 'INFECTED'`, `infection_subtype` must be one of the validated fungal classes.
   * Users may permanently delete their own history (`DELETE /api/v1/diagnose/history`). The delete is scoped by `user_id`, so it can never remove another user's rows.
   * `confidence_score` must strictly satisfy $0.0 \le \text{confidence\_score} \le 1.0$.
5. **Database Storage Invariant:** The database runs in SQLite WAL (Write-Ahead Logging) mode, enabling non-blocking concurrent reads while writes occur.

