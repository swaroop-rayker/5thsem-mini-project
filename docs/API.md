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
  "password": "SecurePassword123",
  "full_name": "Dr. Sarah Rao"
}
```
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
*(Note: `dev_reset_token` is included in local environment mode to facilitate zero-cost validation without external email servers).*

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
* **Auth Required:** Yes (`Authorization: Bearer <token>`)
* **Request Content-Type:** `multipart/form-data`
* **Form Fields:**
  * `image`: Binary file (JPEG, PNG, WebP $\le$ 10 MB)
* **Success Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "diagnosis_id": "9a2f1b4c-3d2e-4f5a-8b1c-7d9e0f2a3b4c",
    "verdict": "INFECTED",
    "infection_subtype": "Tinea Corporis (Body Ringworm)",
    "confidence_score": 0.9421,
    "confidence_percentage": "94.21%",
    "is_uncertain": false,
    "probability_breakdown": {
      "Tinea Corporis (Ringworm)": 0.9421,
      "Tinea Pedis (Athlete's Foot)": 0.0215,
      "Tinea Cruris (Jock Itch)": 0.0142,
      "Cutaneous Candidiasis": 0.0112,
      "Tinea Versicolor": 0.0071,
      "Healthy Skin": 0.0039
    },
    "clinical_summary": "Erythematous annular lesion displaying active scaly margins consistent with dermatophytosis (Tinea Corporis). Clinical correlation and potassium hydroxide (KOH) examination recommended.",
    "execution_metadata": {
      "latency_ms": 38.4,
      "device": "cuda:0",
      "model_version": "vit-dermnet-v1.2"
    }
  },
  "metadata": { "timestamp": "2026-11-02T22:00:00Z" }
}
```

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

