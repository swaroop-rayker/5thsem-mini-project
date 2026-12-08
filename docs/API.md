# API Interface Specification (RESTful v1)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** API-001  
**Version:** 1.0.0  
**Base URL:** `http://localhost:8000/api/v1`  
**Protocol:** HTTP/1.1 (JSON & Multipart/form-data)  

---

## 1. Unified Response & Error Envelopes

### 1.1 Success Envelope
All JSON read/write operations (except binary file downloads) return a standard envelope:

```json
{
  "success": true,
  "data": { ... },
  "metadata": {
    "timestamp": "2026-11-02T22:00:00Z"
  }
}
```

### 1.2 Error Envelope
All error responses from HTTP 400 through 500 conform strictly to:

```json
{
  "success": false,
  "error": {
    "code": "STRING_ERROR_CODE",
    "message": "Human-readable description of the error.",
    "details": {},
    "timestamp": "2026-11-02T22:00:00Z"
  }
}
```

#### Standard Error Code Taxonomy
* `AUTH_INVALID_CREDENTIALS`: Email or password incorrect.
* `AUTH_TOKEN_EXPIRED`: JWT token has elapsed 60-minute lifetime.
* `AUTH_UNAUTHORIZED`: Missing or malformed Authorization header.
* `RESET_TOKEN_INVALID`: Password recovery token expired or already consumed.
* `IMAGE_TOO_LARGE`: Uploaded payload exceeds 10 MB limit.
* `IMAGE_UNSUPPORTED_TYPE`: MIME type not in `[image/jpeg, image/png, image/webp]`.
* `IMAGE_CORRUPTED`: Binary payload cannot be decoded by PIL into RGB raster.
* `IMAGE_RESOLUTION_TOO_LOW` / `IMAGE_TOO_DARK` / `IMAGE_OVEREXPOSED` / `IMAGE_TOO_BLURRY` (`422`): the photo failed the capture-quality gate (§3.1). `details.issues` lists every failed check with a retake hint; `details.metrics` has the measured values.
* `AUTH_EMAIL_UNDELIVERABLE` (`422`): the email's domain has no DNS / mail exchanger.
* `AUTH_EMAIL_NOT_VERIFIED` (`403`): login before clicking the confirmation link (only while an email provider is configured).
* `VERIFY_TOKEN_INVALID` / `VERIFY_TOKEN_EXPIRED` (`422`): bad, used or expired email-verification link.
* `RATE_LIMITED` (`429`): too many auth attempts; see the `Retry-After` header.
* `INFERENCE_TIMEOUT`: Model forward pass exceeded execution deadline.
* `DATABASE_ERROR`: Storage integrity constraint or query failure.

---

## 2. Authentication Endpoints (`/api/v1/auth`)

### 2.1 Register New Account
* **Endpoint:** `POST /api/v1/auth/register`
* **Auth Required:** No
* **Request Payload (`application/json`):**
```json
{
  "email": "clinician@hospital.org",
  "password": "Tr1cky-Lantern-Moss",
  "full_name": "Dr. Sarah Rao"
}
```
* **Validation:**
  * `email`: must be syntactically valid (`422 REQUEST_VALIDATION_ERROR`), and its domain or subdomain must exist and accept mail (`422 AUTH_EMAIL_UNDELIVERABLE`; skipped if DNS is unreachable).
  * `password`: 8–128 characters, with upper, lower and digit; not a common password; must not contain the email username (`422 REQUEST_VALIDATION_ERROR`).
  * Rate limit: 10 registrations per hour per IP (`429 RATE_LIMITED`).
* **Success Response (`201 Created`):**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": "c1f7b9e0-8b1a-4d2e-9f3a-1b2c3d4e5f6a",
      "email": "clinician@hospital.org",
      "full_name": "Dr. Sarah Rao",
      "created_at": "2026-11-02T22:00:00Z"
    },
    "token": {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer",
      "expires_in_seconds": 3600
    }
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

### 2.2 Account Login
* **Endpoint:** `POST /api/v1/auth/login`
* **Auth Required:** No
* **Request Payload (`application/json`):**
```json
{
  "email": "clinician@hospital.org",
  "password": "SecurePassword123"
}
```
* **Success Response (`200 OK`):** Same schema as Register response.
* **Error Response (`401 Unauthorized`):**
```json
{
  "success": false,
  "error": {
    "code": "AUTH_INVALID_CREDENTIALS",
    "message": "Invalid email or password provided.",
    "details": {},
    "timestamp": "2026-11-02T22:00:00Z"
  }
}
```

---

### 2.2a Email Verification (M5)
When `BREVO_API_KEY` and `EMAIL_SENDER` are configured, `POST /auth/register` returns `201` with `"token": null`, `"verification_required": true` and `"verification_email_sent": true|false`, and emails a link to `PUBLIC_APP_URL/?verify=<token>` (valid 24 h, single use, stored only as a SHA-256 hash). Login returns `403 AUTH_EMAIL_NOT_VERIFIED` until the link is used. Without a provider, registration returns a session token as before; the verification token is logged and, in development only, returned as `dev_verification_token`. Accounts that existed before M5 are treated as verified.

* **`POST /api/v1/auth/verify-email`** — body `{"token": "<from the link>"}`. Marks the user verified and returns the same payload as login (`user.is_verified: true` plus `token`). Errors: `VERIFY_TOKEN_INVALID`, `VERIFY_TOKEN_EXPIRED`.
* **`POST /api/v1/auth/resend-verification`** — body `{"email": "..."}`. Sends a fresh link to an unverified account. Always answers `200` with the same message, whether or not the account exists. Rate-limited like password recovery.

---

### 2.3 Initiate Password Reset
* **Endpoint:** `POST /api/v1/auth/forgot-password`
* **Auth Required:** No
* **Request Payload (`application/json`):**
```json
{
  "email": "clinician@hospital.org"
}
```
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "message": "If the account exists, a password reset link has been dispatched.",
    "dev_reset_token": "mock-reset-token-for-localhost-testing"
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```
*(M5: with an email provider configured, the reset link `PUBLIC_APP_URL/?reset=<token>` is emailed and `dev_reset_token` is always `null`; completing a reset through an emailed link also marks the account verified.)*

*(Note: `dev_reset_token` is populated **only when `ENVIRONMENT=development`**. In production (the Docker/Funnel deployment) it is always `null`, and the token is only written to the backend console (`docker logs skin_fungal_backend`). The response is identical whether or not the account exists. Rate limits: 5 requests per 15 min per IP and 3 per 15 min per email; excess requests get `429 RATE_LIMITED`.)*

---

### 2.4 Complete Password Reset
* **Endpoint:** `POST /api/v1/auth/reset-password`
* **Auth Required:** No
* **Request Payload (`application/json`):**
```json
{
  "token": "4f8a1e2b-...",
  "new_password": "NewSecurePassword456"
}
```
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "message": "Password successfully reset. You may now log in with the new password."
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

## 3. Diagnosis Endpoints (`/api/v1/diagnose`)

### 3.1 Execute Skin Image Diagnosis
* **Endpoint:** `POST /api/v1/diagnose`
* **Auth Required:** Optional (`Authorization: Bearer <token>` persists diagnosis history when `diagnosis_performed` is `true`)
* **Request Content-Type:** `multipart/form-data`
* **Form Fields:**
  * `image`: Binary file (JPEG, PNG, WebP $\le$ 10 MB)
  * Optional patient notes (M5), each `"true"` or omitted: `pregnant_or_breastfeeding`, `liver_disease`, `diabetes`, `child_under_12`, `other_medication`.
* **Capture-quality gate (M5):** before inference, the photo is measured on a copy downscaled to ≤ 512 px. It is rejected with `422` if its shortest side is under 224 px (`IMAGE_RESOLUTION_TOO_LOW`), mean brightness is under 45 (`IMAGE_TOO_DARK`) or over 235 (`IMAGE_OVEREXPOSED`), or the Laplacian variance is under 10 (`IMAGE_TOO_BLURRY`). The browser runs the same check before upload. Sending the form field `override_quality=true` (the UI's "Run screening anyway" button) screens the photo despite any of these warnings, and lists the overridden codes in the result's `quality_warnings`.
* **Body-site plausibility:** `body_site` (e.g. `"chest / back / abdomen"`) is set when TinyCLIP recognises the site with ≥ 80% confidence. Location-defined subtypes that can't occur there are down-weighted and listed in `site_adjusted_subtypes`: Tinea Pedis outside the foot or hand, and Tinea Cruris on the foot, hand or face. If DINOv2 is ≥ 50% sure of a specific non-fungal condition, the colour heuristics cannot turn the result into a fungal verdict.
* **`NON_FUNGAL` verdict:** returned when the lesion is abnormal but neither model finds convincing fungal evidence. Then `infection_subtype` is `"None"`, there is no `cure_plan`, `is_uncertain` is `true`, `possible_condition` names the closer non-fungal match (e.g. `"Psoriasis"`, or `null`), and `clinical_summary` advises a dermatologist rather than antifungals. `probability_breakdown` is still included for reference.
* **Cure-plan additions (M5)** inside `cure_plan` when infected:
  * `icd10_code` (e.g. `"B35.4"`), plus `source_name`, `source_title`, `source_url`, `source_summary` (HTML reduced to `p, ul, ol, li, strong, em, b, i, br`) and `retrieved_at`, from **MedlinePlus Connect**. They are `null` when the service is unreachable and nothing is cached (7-day cache). Drug and dosing lines are never taken from MedlinePlus.
  * `drug_links`: `[{drug, rxcui, routes, title, url, retrieved_at}]`, the official MedlinePlus drug-information page for each medicine the plan names. They are looked up live through MedlinePlus Connect by **RxNorm ingredient code** (Terbinafine 37801, Clotrimazole 2623, Ketoconazole 6135, Miconazole 6932, Econazole 3743, Ciclopirox 21090, Nystatin 7597, Selenium Sulfide 36345, Fluconazole 4450, Itraconazole 28031), choosing the dosage form the plan uses (e.g. *Clotrimazole Topical*, not the lozenge). Results are cached for 7 days; failures are remembered for 10 minutes; a link is omitted when unavailable. Steroids named only as "do not apply" are never linked. **Doses and schedules remain curated project text.**
  * `patient_notes` (echo of the ticked notes, or `null`) and `patient_highlights`: `[{factor, factor_label, section, index, text}]`, where each `text` is copied verbatim from the plan section it points to.
* **Success Response (`200 OK` - Infected Skin Detected):**
```json
{
  "success": true,
  "data": {
    "diagnosis_id": "9a2f1b4c-3d2e-4f5a-8b1c-7d9e0f2a3b4c",
    "verdict": "INFECTED",
    "diagnosis_performed": true,
    "infection_subtype": "Tinea Corporis (Body Ringworm)",
    "confidence_score": 0.9421,
    "confidence_percentage": "94.21%",
    "is_uncertain": false,
    "skin_analysis": {
      "skin_detected": true,
      "detail_level": "CLOSE_UP_DETAILED",
      "detail_label": "Close-Up Detailed Skin",
      "closeness_score": 0.96,
      "closeness_percentage": "96.0%",
      "skin_coverage_percentage": "88.4%",
      "assessment_message": "Close-up human skin photograph verified with clear surface detail."
    },
    "probability_breakdown": {
      "Healthy Skin (Normal Control)": 0.0039,
      "Tinea Corporis (Body Ringworm)": 0.9421,
      "Tinea Pedis (Athlete's Foot)": 0.0215,
      "Tinea Cruris (Jock Itch)": 0.0142,
      "Cutaneous Candidiasis": 0.0112,
      "Tinea Versicolor (Pityriasis Versicolor)": 0.0071
    },
    "clinical_summary": "Erythematous annular lesion displaying active scaly margins consistent with dermatophytosis (Tinea Corporis). Clinical correlation and potassium hydroxide (KOH) examination recommended.",
    "cure_plan": {
      "condition_name": "Tinea Corporis (Body Ringworm)",
      "summary": "Targeted topical allylamine or azole antifungal regimen with strict hygiene containment.",
      "topical_ointments": [
        "Terbinafine 1% cream — apply a thin layer twice daily covering the lesion plus a 2 cm margin of surrounding normal skin."
      ],
      "oral_pills": [
        "Physician-Supervised Only (widespread/refractory lesions): Oral Terbinafine 250 mg once daily for 2 weeks or Itraconazole 100–200 mg daily."
      ],
      "home_remedies_and_hygiene": [
        "Keep affected area clean and completely dry; wear loose breathable cotton clothing."
      ],
      "total_duration": "2 to 4 weeks (continue 1 full week after visible lesion clearing to prevent recurrence).",
      "treatment_sequence": [
        {
          "step_number": 1,
          "phase": "Day 1: Hygiene & Clinical Confirmation",
          "action": "Cleanse gently with mild soap, pat dry with a separate towel, and avoid topical steroid creams.",
          "duration": "Day 1 onward"
        }
      ],
      "medical_disclaimer": "Preliminary screening guidance only. Confirm via 10–20% KOH direct microscopy or fungal culture and consult a licensed physician before starting oral antifungals."
    },
    "execution_metadata": {
      "latency_ms": 182.4,
      "device": "cuda:0",
      "model_version": "tinyclip-vit-dinov2-derm-v2.0"
    }
  },
  "metadata": { "timestamp": "2026-11-30T14:00:00Z" }
}
```

* **Note on Non-Skin & Low-Detail Responses (`200 OK` with `diagnosis_performed: false`):**
  * When an unrelated object/animal/landscape is uploaded, `verdict` is `"NON_SKIN"`, `skin_analysis.skin_detected` is `false`, `skin_analysis.detail_level` is `"NONE"`, `probability_breakdown` is `{}`, and `cure_plan` is `null`.
  * When distant/partial skin exposure is uploaded (e.g., whole arm or portrait), `verdict` is `"NEEDS_CLOSEUP"`, `skin_analysis.skin_detected` is `true`, `skin_analysis.detail_level` is `"LOW_DETAIL"`, `probability_breakdown` is `{}`, and `cure_plan` is `null`.

* **Error Response (`422 Unprocessable Entity` - Corrupt / Invalid Image):**
```json
{
  "success": false,
  "error": {
    "code": "IMAGE_CORRUPTED",
    "message": "Uploaded file is not a valid skin image raster.",
    "details": {
      "filename": "sample.txt",
      "detected_mime": "text/plain"
    },
    "timestamp": "2026-11-02T22:00:00Z"
  }
}
```

---

### 3.2 Retrieve User Diagnosis History
* **Endpoint:** `GET /api/v1/diagnose/history?limit=20&offset=0`
* **Auth Required:** Yes (`Authorization: Bearer <token>`)
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "total_records": 12,
    "items": [
      {
        "id": "9a2f1b4c-3d2e-4f5a-8b1c-7d9e0f2a3b4c",
        "verdict": "INFECTED",
        "infection_subtype": "Tinea Corporis (Body Ringworm)",
        "confidence_score": 0.9421,
        "created_at": "2026-11-02T22:00:00Z"
      }
    ]
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

### 3.3 Clear Diagnosis History
* **Endpoint:** `DELETE /api/v1/diagnose/history`
* **Auth Required:** Yes (Bearer token)
* **Behaviour:** permanently deletes every audit record of the signed-in user, and only that user's. It cannot be undone. The UI asks for confirmation first ("Clear all" → "Delete all").
* **Success Response (`200 OK`):** `{"success": true, "data": {"deleted_records": 3}}`. Clearing an empty log returns `0`.

---

## 4. User Profile & Settings Endpoints (`/api/v1/users`)

### 4.1 Get Profile Summary
* **Endpoint:** `GET /api/v1/users/me`
* **Auth Required:** Yes (`Authorization: Bearer <token>`)
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "id": "c1f7b9e0-8b1a-4d2e-9f3a-1b2c3d4e5f6a",
    "email": "clinician@hospital.org",
    "full_name": "Dr. Sarah Rao",
    "total_diagnoses": 14,
    "created_at": "2026-11-02T22:00:00Z"
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

### 4.2 Update Password (Security)
* **Endpoint:** `PUT /api/v1/users/me/password`
* **Auth Required:** Yes (`Authorization: Bearer <token>`)
* **Request Payload (`application/json`):**
```json
{
  "current_password": "SecurePassword123",
  "new_password": "UpdatedPassword789"
}
```
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "message": "Password changed successfully."
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

### 4.3 Update Appearance Preference
* **Endpoint:** `PUT /api/v1/users/me/preferences`
* **Auth Required:** Yes (`Authorization: Bearer <token>`)
* **Request Payload (`application/json`):**
```json
{
  "theme": "high-contrast"
}
```
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "theme": "high-contrast",
    "updated_at": "2026-11-02T22:00:00Z"
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

---

## 5. System Health Endpoint (`/api/v1/health`)

* **Endpoint:** `GET /api/v1/health`
* **Auth Required:** No
* **Success Response (`200 OK`):**
```json
{
  "status": "healthy",
  "subsystems": {
    "database": "connected",
    "model_engine": "loaded",
    "hardware_acceleration": {
      "cuda_available": true,
      "device_name": "NVIDIA GeForce RTX 4050 Laptop GPU",
      "vram_total_mb": 6144
    }
  },
  "version": "1.0.0",
  "timestamp": "2026-11-02T22:00:00Z"
}
```

