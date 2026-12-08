# System Architecture & Component Design

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** ARCH-001  
**Version:** 1.0.0  

---

## 1. Architectural Overview & Component Topology

The system adopts a decoupled, local-first client-server architecture designed for high inference throughput, deterministic local persistence, and minimal memory footprint.

```mermaid
graph TD
    User["Clinical User / Student Evaluator"] -->|Browser HTTPS/HTTP :3000| WebClient["React 18 + Vite Frontend"]
    Internet["Public Visitor"] -->|HTTPS *.ts.net| Funnel["Tailscale Funnel (TLS ends on host PC)"]
    Funnel -->|HTTP 127.0.0.1:8080| CaddyTunnel["caddy-tunnel (plain-HTTP reverse proxy)"]
    CaddyTunnel -->|"/"| WebClient
    CaddyTunnel -->|"/api, /docs"| ApiGateway
    
    subgraph Containerized Application Environment
        WebClient -->|REST API :8000| ApiGateway["FastAPI Application Gateway"]
        
        subgraph FastAPI Core Backend
            ApiGateway -->|Route Request| Router["API v1 Router"]
            Router -->|Bearer Token| AuthModule["Authentication & Security Manager"]
            Router -->|Multipart Image| DiagnosticService["Diagnostic Service"]
            
            AuthModule -->|User Entity| UserRepository["User Repository"]
            DiagnosticService -->|Inference Query| InferenceEngine["PyTorch DL Inference Engine"]
            DiagnosticService -->|Audit Log| DiagnosisRepository["Diagnosis Audit Repository"]
        end
        
        subgraph Persistence & Hardware
            UserRepository -->|Async SQL| SQLiteDB[("SQLite 3 Engine (WAL Mode)\nDocker Volume: skin_fungal_data")]
            DiagnosisRepository -->|Async SQL| SQLiteDB
            
            InferenceEngine -->|CUDA 12 Acceleration| RTX4050["NVIDIA RTX 4050 dGPU (6GB VRAM)"]
            InferenceEngine -.->|CPU Fallback| RyzenCPU["AMD Ryzen 7 7840HS CPU"]
            InferenceEngine -->|Read Only| ModelCache["Local Model Weights Cache"]
        end
    end
```

---

## 2. Component Directory & Responsibilities

### 2.1 Web Client (Frontend)
* **Technology:** React 18, TypeScript (Strict Mode), Vite, Tailwind CSS, Lucide Icons.
* **Responsibilities:**
  * File selection dropzone with instant client-side format/size validation.
  * Synchronous inference trigger and visual feedback (progress indicators).
  * Medical result presentation with verdict badges (`HEALTHY`, `INFECTED`, `NON_FUNGAL`, `NON_SKIN`, `NEEDS_CLOSEUP`), fungal infection categorization, and animated probability distribution bars.
  * Cure-plan provenance: a live MedlinePlus condition summary, official MedlinePlus drug-page links, and patient-note highlights.
  * Settings view for password changes, profile overview, and theme toggling (Dark, Light, Clinical Contrast).

### 2.2 API Application Gateway (Backend)
* **Technology:** Python 3.11, FastAPI, Pydantic v2, Uvicorn (ASGI).
* **Responsibilities:**
  * Enforcing HTTP contract validation and strict Pydantic parsing.
  * Route dispatch (`/api/v1/auth`, `/api/v1/diagnose`, `/api/v1/users`, `/api/v1/health`).
  * Unified error envelope interception and translation of domain exceptions into standardized JSON responses.

### 2.3 Authentication & Security Service
* **Technology:** Argon2id (`argon2-cffi`), PyJWT (`pyjwt`).
* **Responsibilities:**
  * Passwords hashed with high-memory, multi-pass Argon2id parameters.
  * Issue and verification of stateless HS256 JWT access tokens.
  * Creation of cryptographic, single-use password reset tokens with 15-minute validity windows.

### 2.4 Deep Learning Inference Engine
* **Technology:** PyTorch 2.x, Torchvision, PIL (Pillow), Hugging Face Transformers (`TinyCLIP-ViT-40M-32`, `LaurianeMD/vit-skin-disease`, `alxfgh/dinov2-base-finetuned-dermnet-lr3-5-0.05wd-csr`).
* **Responsibilities:**
  * Stage 1 Gate: Detecting whether human skin is present and assessing framing detail (`NON_SKIN` vs. `NEEDS_CLOSEUP` vs. `CLOSE_UP_DETAILED`) via `TinyCLIP-ViT-40M-32` zero-shot prototypes fused with Fitzpatrick-inclusive dermal chrominance masks.
  * Stage 2 Screening: Differentiating healthy skin from active dermatological lesions using `LaurianeMD/vit-skin-disease`.
  * Stage 3 Fungal Subtyping & Cure Plan: Mapping 91-class `DINOv2-DermNet` predictions into the 6 canonical fungal/healthy categories, computing calibrated Softmax probabilities, and attaching structured clinical cure plans for confirmed fungal infections.
  * Safeguards:
    * a TinyCLIP veto stops flat graphics from using the calibration-sample shortcut;
    * a TinyCLIP zero-shot **body-site prior** applies at ≥ 80% confidence;
    * a **non-fungal veto** applies when DINOv2 is ≥ 50% sure of a specific non-fungal condition;
    * abnormal lesions without fungal evidence are reported as **`NON_FUNGAL`**, with no cure plan.
  * Enrichment (outside the model): `services/medlineplus.py` adds the live condition summary (ICD-10) and drug-page links (RxNorm), with a 7-day cache, a 10-minute negative cache and concurrent lookups. `services/patient_notes.py` maps notes to existing plan lines.
  * Offline Resilience: Falling back transparently to `SkinFungalClassifierNet` (MobileNetV3 + Optical Biomarkers) if HuggingFace checkpoints are absent offline.
  * Automatic hardware dispatch to NVIDIA RTX 4050 (`cuda:0`) with transparent fallback to AMD CPU (`cpu`).

### 2.5 Data Persistence Layer
* **Technology:** SQLAlchemy 2.0 (Asyncio), `aiosqlite`, SQLite 3 with Write-Ahead Logging (WAL).
* **Responsibilities:**
  * Storing user credentials, audit history, and diagnosis metadata.
  * Ensuring zero-ops local deployment with full ACID compliance and zero external database container dependencies.

---

## 3. Data Flow Diagrams

### 3.1 Level 0: Context Data Flow Diagram
```mermaid
flowchart LR
    User["Clinical User"] -->|"Uploads Skin Photo & Requests Diagnosis"| System["Skin Fungal Detection System"]
    System -->|"Returns Diagnostic Verdict, Fungal Type & Probabilities"| User
    User -->|"Supplies Credentials / Reset Tokens"| System
    System -->|"Returns Session Token & Account Status"| User
```

### 3.2 Level 1: Image Diagnosis Pipeline Data Flow
```mermaid
sequenceDiagram
    autonumber
    actor User as Clinical User
    participant UI as React UI (Browser)
    participant API as FastAPI Router
    participant Service as Diagnostic Service
    participant Model as PyTorch Inference Engine
    participant DB as SQLite (WAL)

    User->>UI: Selects skin image file
    UI->>UI: Validates MIME (JPEG/PNG) & Size (<=10MB)
    UI->>UI: Generates local object URL for preview
    User->>UI: Clicks "Run Diagnosis"
    UI->>API: POST /api/v1/diagnose (multipart/form-data)
    Note over API: Verifies Bearer JWT Token
    API->>Service: analyze_skin_sample(image_bytes, user_id)
    Service->>Service: PIL Image open, convert to RGB
    Service->>Service: Bilinear resize (224, 224) & ImageNet Normalize
    Service->>Model: predict(tensor) [torch.no_grad()]
    Model->>Model: Forward pass on RTX 4050 (or CPU fallback)
    Model-->>Service: Raw Logits Tensor [1, N_CLASSES]
    Service->>Service: Softmax -> Derive class index, confidence, probabilities
    Service->>DB: INSERT into diagnosis_history (user_id, verdict, subtype, confidence)
    DB-->>Service: Saved Record ID
    Service-->>API: DiagnosticResultDTO
    API-->>UI: HTTP 200 OK (Diagnostic Payload)
    UI-->>User: Renders Verdict Badge, Fungal Subtype & Probability Bars
```

---

## 4. Cross-Cutting Concerns

### 4.1 Uniform Error Handling & Envelope Pattern
All uncaught exceptions and operational errors are captured by a centralized FastAPI exception handler and formatted into a consistent envelope:

$$\text{Error Envelope} = \{ \text{success: false}, \text{error: } \{ \text{code, message, details, timestamp} \} \}$$

```json
{
  "success": false,
  "error": {
    "code": "INVALID_IMAGE_PAYLOAD",
    "message": "The uploaded payload is corrupt or not a recognized image format.",
    "details": {
      "field": "image",
      "allowed": ["image/jpeg", "image/png", "image/webp"]
    },
    "timestamp": "2026-11-02T22:00:00Z"
  }
}
```

### 4.2 Graceful Degradation Strategy
1. **GPU Acceleration Loss:** If CUDA initialization throws an exception (e.g. driver mismatch in WSL2), the inference engine logs an alert and shifts execution to the host CPU transparently without failing client requests.
2. **Ambiguous Skin Sample:** If the highest class probability is below a calibrated threshold ($40\%$), the response marks `is_uncertain: true` and appends a clinical recommendation to supply a higher-resolution photograph or perform physical examination.
3. **Database Write Failure:** If audit logging fails, the user's immediate diagnosis result is still returned with an advisory warning in response headers, ensuring patient screening is never blocked by telemetry issues.

### 4.3 Security & Academic Compliance
* **Argon2id Key Derivation:** Resistant against GPU-accelerated dictionary attacks.
* **SQL Injection Immunity:** All queries use SQLAlchemy 2.0 type-safe expressions with parameterized bindings.
* **No Cloud Leakage:** All inference and image processing remains 100% on the local host machine, preserving user data privacy.

