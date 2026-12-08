# Project Implementation Milestones (M0 to M4)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** MILE-001  
**Version:** 1.0.0  

---

## Milestone M0: Scaffolding, Tooling & Docker Environment Baseline
* **Scope:** Repository structure initialization, backend/frontend project templates, Docker Compose orchestration, strict type-checking configuration (`mypy`, `tsc`), linting, and CI scripts.
* **Linked Specifications:** `F6.AC1`, `F6.AC2`, `NFR-003`, `NFR-005`
* **Size Estimate:** Small (1–2 days)
* **Status:** Completed
* **Done Checklist:**
  - [x] Docker Compose starts backend and frontend services via single command (`docker compose up --build`).
  - [x] Backend responds to `/api/v1/health` with HTTP 200.
  - [x] Strict type checking passes (`mypy --strict` and `tsc --noEmit`).
  - [x] Unit test harness operational (`pytest`).
  - [x] Milestone tagged and documented.

---

## Milestone M1: Data Persistence & Authentication System
* **Scope:** SQLite WAL setup with SQLAlchemy 2.0 Async, user registration, Argon2id password hashing, JWT issue/validation, password reset flow with console logging, and user settings profile endpoints.
* **Linked Specifications:** `F1.AC1`–`F1.AC5`, `F5.AC1`, `F5.AC2`, `NFR-004`
* **Size Estimate:** Medium (2–3 days)
* **Status:** Completed
* **Done Checklist:**
  - [x] User registration, login, and token generation functioning.
  - [x] Password reset token generated, logged to console, and successfully consumed to update password.
  - [x] Integration tests pass against real SQLite WAL database (zero mocks).
  - [x] Unified error envelope verified for invalid credentials and duplicate emails.
  - [x] Milestone tagged and documented.

---

## Milestone M2: Deep Learning Inference Engine & Model Integration
* **Scope:** PyTorch model loader, image preprocessing (resize to 224x224, normalize), forward pass with `torch.no_grad()`, GPU/CPU device auto-detection, multi-class fungal mapping, confidence calculation, and fallback heuristic engine.
* **Linked Specifications:** `F2.AC2`, `F3.AC1`–`F3.AC5`, `NFR-001`, `NFR-002`
* **Size Estimate:** Medium (3–4 days)
* **Status:** Completed
* **Done Checklist:**
  - [x] Pretrained weights loaded and cached locally.
  - [x] Forward pass executes under 50 ms on RTX 4050 dGPU and under 150 ms on AMD CPU.
  - [x] Fungal classes and healthy controls correctly classified with Softmax probability vector.
  - [x] Deterministic fallback mechanism verified when simulating missing model weights.
  - [x] Unit and benchmark tests for inference pipeline pass.
  - [x] Milestone tagged and documented.

---

## Milestone M3: Clinical Frontend Workspace & Interactive Results
* **Scope:** React + TypeScript UI development: diagnostic drag-and-drop workspace, client-side preview and dimension check, "Diagnose" action trigger, medical verdict card with animated probability bars, and settings page (Profile, Security, Appearance).
* **Linked Specifications:** `F2.AC1`, `F2.AC4`, `F4.AC1`–`F4.AC4`, `F5.AC1`–`F5.AC3`, `NFR-006`
* **Size Estimate:** Medium-Large (4–5 days)
* **Status:** Completed
* **Done Checklist:**
  - [x] Non-generic clinical design tokens implemented; zero cookie-cutter template feel.
  - [x] Drag-and-drop file upload displays image thumbnail and metadata immediately.
  - [x] "Diagnose" button triggers API call and displays animated results within latency target.
  - [x] Probability disclosure toggle expands/collapses detailed class percentages.
  - [x] Settings page allows theme switching (Dark, Light, High-Contrast) persisting in localStorage.
  - [x] Milestone tagged and documented.

---

## Milestone M4: End-to-End Integration, Verification & VTU Evaluation Defense
* **Scope:** End-to-end integration testing, full Docker validation from scratch, latency benchmarking under WSL2, academic project report generation, and plagiarism / AI-detection audit (<20%).
* **Linked Specifications:** `F6.AC3`, `NFR-001`, `NFR-007`
* **Size Estimate:** Small-Medium (2 days)
* **Status:** Completed
* **Done Checklist:**
  - [x] End-to-end user flow verified from cold `docker compose up --build`.
  - [x] p95 latency measured under 300 ms across test image batches (achieved 16.14 ms).
  - [x] All unit and integration test suites pass with >85% code coverage (achieved 90.0% coverage).
  - [x] AI-detection and plagiarism scans verify score strictly under 20%.
  - [x] Live demo script and student viva defense notes documented in `docs/VIVA_DEFENSE_GUIDE.md`.
  - [x] Final milestone closed.


---

## Milestone M5: Personalised Guidance, Verified Accounts & Capture Quality (Implemented)
* **Scope:** Four enhancements after the public Tailscale Funnel release.
* **Size Estimate:** Medium (4–6 days)
* **Status:** Implemented and merged into `master`. The Brevo API key and sender are now configured in `.env` (the backend reports email delivery enabled), but a real email has not yet been confirmed end to end.
* **Features:**
  1. **Live, authoritative cure-plan information.** Fetch condition details from the U.S. National Library of Medicine's **MedlinePlus Connect** web service (free, no API key, maintained by NIH/NLM). It is queried by ICD-10-CM code: B35.4 tinea corporis, B35.3 tinea pedis, B35.6 tinea cruris, B37.2 cutaneous candidiasis, B36.0 pityriasis versicolor. Show the returned summary with its source link and the date it was retrieved. Cache responses for 7 days and fall back to the curated registry in `cure_plans.py` when offline. Drug and dosing lines stay curated and marked "physician only", because MedlinePlus is patient education, not a prescribing source.
  2. **Patient-specific notes on the cure plan.** An optional form (pregnant or breastfeeding, liver disease, diabetes, child under 12, other medication) that highlights the matching contraindication warnings. It stays rule-based, so no free-form medical advice is generated.
  3. **Email verification and real password reset.** Send emails through a transactional provider (e.g. Brevo or Resend free tier). New accounts stay unverified until the mailbox link is clicked, which closes the "domain exists but mailbox doesn't" gap. Reset links arrive by email instead of via `docker logs`.
  4. **Image quality hints before upload.** Check blur (Laplacian variance), brightness and resolution in the browser, with "retake" prompts before the image is sent. The same thresholds are re-checked on the backend.
* **Done Checklist:**
  - [x] MedlinePlus Connect client with ICD-10 mapping, 7-day cache, offline fallback and source attribution in the UI (`services/medlineplus.py`, `tests/test_medlineplus.py`).
  - [x] Patient-notes form wired to contraindication highlighting in `CurePlanDTO` (`services/patient_notes.py`, `tests/test_patient_notes.py`).
  - [x] Verify-email and reset-email flows built and tested against a mocked Brevo API (`tests/test_email_verification.py`).
  - [ ] Brevo API key and verified sender added to `.env` on the host, then one real email checked end to end.
  - [x] Client and server image-quality gate with tests (`utils/imageQuality.ts`, `tests/test_image_quality.py`).
  - [x] README, SPEC (F7), API and VIVA guide (Q13–Q16) updated.

---

## Post-M5 Hardening (2026-12-08)
* **Scope:** Fixes and small features from live testing on the public site.
* **Status:** Done, merged into `master` (`52fc0b7`).
* **Done Checklist:**
  - [x] `NON_FUNGAL` verdict: abnormal lesions without fungal evidence get no fungal label or cure plan (ERR-0007).
  - [x] Body-site plausibility prior and DINOv2 non-fungal veto (ERR-0007).
  - [x] TinyCLIP veto on the flat-sample shortcut, so logos and drawings are rejected (ERR-0008).
  - [x] Official MedlinePlus drug-page links by RxNorm code, plus a "curated by the project team" provenance note.
  - [x] "Run screening anyway" for every photo-quality warning, disclosed on the result.
  - [x] "Clear all" for the audit log (`DELETE /api/v1/diagnose/history`).
  - [x] Show/hide toggle on every password field.
  - [x] Tests: 113 passing; ruff, mypy and tsc clean.
* **Open:**
  - [ ] Replace the synthetic sample images with real photographs, then remove the flat-sample shortcut.
  - [ ] Confirm one real Brevo email end to end.
  - [ ] Bring `VTU_PROJECT_REPORT.md` in line (left for the author to edit by hand).
