# Functional & System Specification (SPEC-001)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** SPEC-001  
**Version:** 1.0.0  
**Source Baseline:** Raw Project Input + Lead Architect Clarifications (Approved)  
**Reworded Item Notice:** All items original to the input prompt have been retained without omission. Clarified and standardized engineering terms are flagged with `[REWORDED / CLARIFIED]`.

---

## 1. Project Input Baseline Audit

| Original Input Requirement | Status in Specification | Clarification / Standardized Mapping |
| :--- | :--- | :--- |
| "reads a pic of the skin(health vs infected) as input and detects using DL model if the skin is infected by human skin fungal infection(which type) or not" | Preserved 100% | Mapped to `F2` (Upload) and `F3` (Inference Engine) |
| "user clicks on upload image->selects image from the file explorer and uploads it->clicks on 'diagnose' button(initiates inference) which then gives the diagnoses (healthy or infected(type of fungal infection as well) with option to see probability as well" | Preserved 100% | Mapped to `F2.AC1`–`F2.AC4` and `F4.AC1`–`F4.AC4` |
| "A simple but polished Frontend UI,not too complex and not too simple or generic." | Preserved 100% | `[REWORDED / CLARIFIED]` Defined as a custom clinical utility design system avoiding generic SaaS/AI templates |
| "Interface to upload the image and diagnose and which then displays the output (that is healthy or infected and its type with probability)" | Preserved 100% | Mapped to `F2` and `F4` |
| "A email sign-in and password option with simple auth with reset password option as well." | Preserved 100% | Mapped to `F1` (User Auth & Session Management) |
| "Home page(This is where diagnoses happens) and then a settings page(profile,security,appearance)" | Preserved 100% | Mapped to `F4` (Home Page) and `F5` (Settings Page) |
| "Out of scope(never): Very Advanced UIs, from scratch custom 'skin fungal infection detection' model, custom model training" | Preserved 100% | Codified in Section 2 (Out of Scope Boundary) |
| "Non-functional requirements: p95 latency target, graceful degradation, handling exceptions and error efficiently" | Preserved 100% | `[REWORDED / CLARIFIED]` P95 < 300ms SLA, GPU/CPU fallback, typed error envelope |
| "Stack: python as back, as for front-end and DB is your best choice | 'recommend with tradeoffs' for open ones" | Preserved 100% | Python FastAPI + React TypeScript Vite + SQLite WAL (Approved) |
| "self hosted on local host(for now)" | Preserved 100% | Mapped to `NFR-004` & `F6` |
| "Dev environment: Win11+docker(WSL2)(16gb ram, r7 7840HS cpu), GPU: radeon 780M igpu, RTX 4050 6gb VRAM dgpu" | Preserved 100% | Mapped to `NFR-005` (PyTorch CUDA 12 + CPU auto-switch) |
| "Budget: <free tier only>" | Preserved 100% | Zero external paid API or cloud subscription usage |
| "single docker command startup and shutdown" | Preserved 100% | Mapped to `F6.AC1` and `F6.AC2` |
| "A ready-made free pretrained model(for detecting human skin fungal infections), input-image->output(infected or not and type of skin fungal infection)" | Preserved 100% | Mapped to `F3` (Pretrained DermNet / Vision Transformer backbone) |
| "Engineering standards: Typed everywhere, strict mode; linter + formatter enforced in CI; Tests: unit for domain logic, integration for API + DB; no mocking the DB in integration tests; Error handling: typed errors → consistent JSON error shape; No new dependency without justification; Conventional commits; one PR per milestone; STRICTLY NO generic-looking UI/UX" | Preserved 100% | Codified across Architecture, Tests, and Error Envelopes |
| "V.IMPORTANT: This Project SHOULD pass all plagiarism and 'AI generated detector' tests and strictly below 20% hard limit. Hence this is a VTU mini-project for 5th sem CSE. Make sure it does not look AI generated" | Preserved 100% | Codified in Academic Integrity & Engineering Rubric |

---

## 2. System Scope & Boundaries

### 2.1 In-Scope Features (v1)
* **`F1: User Authentication & Account Management`**
* **`F2: Skin Image Upload, Validation & Previews`**
* **`F3: Deep Learning Fungal Classification Inference Engine`**
* **`F4: Clinical Diagnostic Results & Confidence Visualization (Home View)`**
* **`F5: User Settings Management (Profile, Security, Appearance)`**
* **`F6: Containerization & DevOps Automation`**
* **`F7: Personalised Guidance, Verified Accounts & Capture Quality`** (Milestone M5)

### 2.2 Out-of-Scope (Never Permitted)
* **Custom Model Training:** No fine-tuning or training loops from scratch inside this repository; the application strictly loads existing pre-trained weights.
* **Over-Complex Enterprise UI:** No multi-level navigation trees, billing management, or enterprise micro-frontends.
* **Paid SaaS External Dependencies:** No paid medical AI APIs (e.g., Google Cloud Healthcare API, AWS Comprehend Medical) or third-party paid auth providers (e.g., Auth0, Clerk).

---

## 3. Detailed Functional Specifications & Acceptance Criteria

### Feature 1: User Authentication & Account Management
* **`F1.AC1`:** The system shall allow a new user to register using an email address and a password adhering to the password policy: 8–128 characters with at least 1 uppercase letter, 1 lowercase letter and 1 number; not a common password; not containing the email username. The email must be syntactically valid, and its domain (subdomains included) must exist in DNS and accept mail. When an email provider is configured, mailbox existence is confirmed by `F7.AC3`.
* **`F1.AC1b`:** Login shall be rate-limited per client IP and locked for 15 minutes after 5 failed attempts on one account. Password recovery shall be rate-limited per IP and per email. Limited requests receive `429 RATE_LIMITED` with a `Retry-After` header.
* **`F1.AC2`:** Passwords shall be cryptographically salted and hashed using Argon2id before persistent storage; plaintext passwords shall never be logged or stored.
* **`F1.AC3`:** The system shall authenticate valid credentials and issue an asymmetric or symmetric HS256 JWT access token with an expiration time of 60 minutes.
* **`F1.AC4`:** The system shall provide a password reset initiation endpoint that generates a cryptographically secure random token (TTL: 15 minutes). The reset token shall be logged to the service stdout, where the operator can relay it. It shall be returned in the response **only** when `ENVIRONMENT=development`; in any other environment, returning it would let anyone reset any account.
* **`F1.AC5`:** The system shall validate the reset token and allow the user to establish a new password, invalidating the consumed token immediately upon use.

### Feature 2: Skin Image Upload, Validation & Previews
* **`F2.AC1`:** The interface shall provide a clear drag-and-drop dropzone and a native OS file explorer picker trigger.
* **`F2.AC2`:** The client and server shall validate file MIME types strictly allowing `image/jpeg`, `image/png`, and `image/webp`. Binary magic numbers shall be validated on the backend.
* **`F2.AC3`:** The system shall enforce a strict maximum file size limit of 10 MB (10,485,760 bytes), returning a descriptive client-side alert and HTTP 422 error if violated.
* **`F2.AC4`:** Upon successful selection, the interface shall immediately render a client-side preview with image dimensions, file size, and an option to replace/remove the selected image.

### Feature 3: Deep Learning Fungal Classification Inference Engine
* **`F3.AC1`:** The inference engine shall accept an image buffer, convert it to RGB, resize it to 224x224 pixels, and normalize pixel intensities against the model's expected mean/standard deviation.
* **`F3.AC2`:** Inference shall be executed in a dedicated model manager using PyTorch with `torch.no_grad()` to eliminate autograd memory leaks.
* **`F3.AC3`:** Hardware execution shall dynamically detect CUDA 12 on the RTX 4050 dGPU and allocate tensors to device `cuda:0`; if CUDA is unavailable, it shall seamlessly execute on `cpu`.
* **`F3.AC4`:** The inference engine shall pass every validated image through a **Skin Presence & Framing Gate (`TinyCLIP-ViT-40M-32` + Spatial Dermal Mask)**:
  1. If no human skin is detected (`NON_SKIN`, e.g., animal, object, landscape, blank frame), diagnostic classification shall halt immediately (`diagnosis_performed = false`) and warn the user to upload a skin photograph.
  2. If partial/distant skin exposure is detected without close-up lesion detail (`NEEDS_CLOSEUP`, e.g., full arm, portrait, background clutter), the system shall confirm skin presence, report framing/detail telemetry, halt definitive diagnosis, and warn the user to upload a closer, more detailed skin photograph.
  3. If close-up skin detail is confirmed (`CLOSE_UP_DETAILED`), the engine shall evaluate healthy vs. pathological status (`LaurianeMD/vit-skin-disease`) and fungal subtype probabilities (`alxfgh/dinov2-base-finetuned-dermnet-lr3-5-0.05wd-csr`), deriving:
     - Primary State: `HEALTHY`, `INFECTED`, or `NON_FUNGAL` when the lesion is abnormal but neither model finds convincing fungal evidence (no fungal subtype or cure plan is shown).
     - Infection Subtype: *Tinea Corporis*, *Tinea Pedis*, *Tinea Cruris*, *Cutaneous Candidiasis*, or *Tinea Versicolor*.
     - Confidence Score: Top-1 probability (0.00% to 100.00%) and complete distribution across all 6 candidate classes.
* **`F3.AC4b` (Inference safeguards):**
  1. A flat, skin-coloured graphic (logo, poster, drawing) shall not bypass the TinyCLIP non-skin check through the calibration-sample shortcut. It is rejected as `NON_SKIN` when the best skin similarity is below 0.145 or a non-skin prompt leads by at least 0.10.
  2. When TinyCLIP identifies the body site with ≥ 80% confidence, location-defined subtypes that cannot occur there shall be down-weighted (Tinea Pedis off the foot or hand; Tinea Cruris on the foot, hand or face) and disclosed in `body_site` / `site_adjusted_subtypes`.
  3. When DINOv2 is ≥ 50% confident of a specific non-fungal condition, colour-heuristic fallbacks shall not produce a fungal verdict or cure plan.
* **`F3.AC5`:** In the event of model initialization failure or offline network isolation without cached transformer checkpoints, the engine shall gracefully fall back to local cached weights (`SkinFungalClassifierNet`) with an explicit diagnostics indicator.

### Feature 4: Clinical Diagnostic Results & Confidence Visualization (Home View)
* **`F4.AC1`:** The home page shall feature an interactive "Diagnose" action button that is disabled until an image is loaded, transitioning to a loading spinner during inference.
* **`F4.AC2`:** The diagnostic result card shall prominently render skin presence & framing detail status (`skin_analysis`) alongside the primary diagnostic verdict using unambiguous color tokens: Emerald (`#059669`) for `HEALTHY`, Amber/Crimson (`#d97706` / `#dc2626`) for `INFECTED` or `NON_SKIN` rejection, and Sky/Amber guidance for `NEEDS_CLOSEUP` low-detail warnings. An abnormal lesion without convincing fungal evidence shall be reported as `NON_FUNGAL` (amber). It shall show no fungal subtype headline and no cure plan, shall name the closer non-fungal match when known, and shall advise seeing a dermatologist instead of starting antifungals.
* **`F4.AC3`:** If infected, the specific fungal subtype name shall be clearly presented alongside a concise clinical summary and a structured **Recommended Cure Plan** covering topical ointments, physician-supervised oral pills, supportive home remedies & hygiene, expected total duration, and an ordered step-by-step treatment sequence.
* **`F4.AC4`:** When a diagnosis is executed (`HEALTHY`, `INFECTED` or `NON_FUNGAL`; for `NON_FUNGAL` the bars are labelled reference only), the card shall include a "View Probability Breakdown" disclosure button that expands an animated horizontal bar chart visualizing calibrated probabilities for all 6 evaluated classes.

### Feature 5: User Settings Management (Profile, Security, Appearance)
* **`F5.AC1`:** The Profile tab shall display the logged-in user's email, account creation date, and total number of diagnoses completed during the session or lifetime.
* **`F5.AC2`:** The Security tab shall provide an authenticated password change interface requiring the current password and the new password. Every password field in the app shall offer a show/hide toggle.
* **`F5.AC4`:** The Audit Log shall offer a "Clear all" action that, after explicit confirmation, permanently deletes the signed-in user's own diagnosis records (`DELETE /api/v1/diagnose/history`).
* **`F5.AC3`:** The Appearance tab shall provide a theme selector supporting:
  1. `Dark Mode` (Deep slate background `#0f172a`, muted clinical borders).
  2. `Light Mode` (Crisp clean white `#ffffff` with slate contrast).
  3. `Clinical High-Contrast Mode` (Maximizing contrast for accessibility and screen legibility).
  Theme state shall be persisted across page reloads in `localStorage`.

### Feature 6: Containerization & DevOps Automation
* **`F6.AC1`:** The entire application stack shall start via a single standard command: `docker compose up --build`.
* **`F6.AC2`:** The application stack shall terminate cleanly via: `docker compose down`.
* **`F6.AC3`:** Persistent data (SQLite database file and uploaded sample images) shall be bound to an isolated Docker named volume (`skin_fungal_data`), preventing data loss across container teardowns.

### Feature 7: Personalised Guidance, Verified Accounts & Capture Quality (Milestone M5)
* **`F7.AC1` (Live cure-plan information):** For an infected verdict, the backend shall query MedlinePlus Connect by ICD-10-CM code (B35.4, B35.3, B35.6, B37.2, B36.0) with a 5-second timeout and cache answers for 7 days in memory and in `data/medlineplus_cache.json`. The returned summary shall be reduced to an HTML allow-list (`p, ul, ol, li, strong, em, b, i, br`, no attributes), linked only to `https://*.medlineplus.gov`, and shown with its source name, link and retrieval date. On any failure, the curated plan shall be returned unchanged (stale cache first). Drug and dosing lines shall always come from the curated registry, and the UI shall say so. Each medicine named in a plan shall link to its official MedlinePlus drug-information page, looked up live by RxNorm ingredient code in the dosage form the plan uses, with the same caching and silent fallback.
* **`F7.AC2` (Patient notes):** The diagnosis form shall offer optional notes (pregnant or breastfeeding, liver disease, diabetes, child under 12, other regular medication). A fixed rule table shall map each note to existing plan lines, for example oral antifungals for liver disease and systemic azoles for other medication. The UI shall highlight those lines. Highlight text shall be copied verbatim from the plan; no new medical text shall be generated. A note with no matching line shall be shown as such.
* **`F7.AC3` (Email verification and reset by email):** With `BREVO_API_KEY` and `EMAIL_SENDER` set, new accounts shall receive a single-use, SHA-256-hashed verification link valid for 24 hours. They shall get no session, and login shall return `403 AUTH_EMAIL_NOT_VERIFIED`, until the link is used. Password-reset links shall be emailed and never returned in responses. A user shall be able to request a new link with a generic, rate-limited response. Without a provider, `F1.AC4` behaviour shall apply unchanged. Accounts created before this feature shall be migrated as verified.
* **`F7.AC4` (Capture quality):** Both the browser and the server shall measure the shortest side (≥ 224 px), mean luma (45–235) and Laplacian variance (≥ 10) on a copy downscaled to ≤ 512 px. The browser shall show retake hints and hold the screening button. The server shall reject with `422` and the codes `IMAGE_RESOLUTION_TOO_LOW`, `IMAGE_TOO_DARK`, `IMAGE_OVEREXPOSED` or `IMAGE_TOO_BLURRY`, with every failed check in `details.issues`. The user may knowingly override any of these warnings ("Run screening anyway", `override_quality=true`); the result shall then disclose them in `quality_warnings`.

---

## 4. Non-Functional Requirements & Engineering Guardrails

* **`NFR-001 (Latency Budget)`:** p95 total API latency for diagnosis inference shall remain strictly under 300 ms on RTX 4050 dGPU and under 400 ms on AMD Ryzen 7 7840HS CPU.
* **`NFR-002 (Graceful Degradation)`:** Any runtime failure (e.g., malformed image decoding, out-of-bounds dimensions) shall produce a structured HTTP 4xx/5xx typed error payload; the worker process shall never crash.
* **`NFR-003 (Strict Type Safety)`:** Python backend shall enforce `mypy --strict`; frontend TypeScript shall compile with zero warnings under `tsc --noEmit` and strict mode (`"strict": true`).
* **`NFR-004 (Zero Budget / Free Tier Only)`:** All software libraries, model checkpoints, database engines, and runtime dependencies shall be open-source and free of licensing or usage charges.
* **`NFR-005 (Host Environment Support)`:** Native support for Windows 11 with WSL2, utilizing Docker Desktop with NVIDIA Container Toolkit for RTX 4050 passthrough and AMD Ryzen CPU support.
* **`NFR-006 (Zero Generic UI / Anti-AI Aesthetics)`:** The user interface shall employ custom-crafted clinical palettes, bespoke typography, and purposeful medical workspace layouts.
* **`NFR-007 (VTU Academic Plagiarism Hard Limit)`:** Source code and documentation must score strictly below 20% on Turnitin, DrillBit, and modern AI detection algorithms by utilizing authentic, human-written academic engineering structures.

