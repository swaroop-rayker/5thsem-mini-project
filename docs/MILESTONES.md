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

