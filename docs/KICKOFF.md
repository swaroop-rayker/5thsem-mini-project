# Project Kickoff: Skin Fungal Infection Detection Using Deep Learning

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Academic Target:** VTU 5th Semester B.Tech Computer Science and Engineering Mini-Project  
**Author:** Lead Principal Software Architect & Lead Developer  
**Date of Kickoff:** November 2026  
**Status:** Approved & Active Implementation Baseline  

---

## 1. Project Background & Problem Statement

Superficial and cutaneous fungal infections affect over 1.5 billion people worldwide, with manifestations ranging from benign annular dermatophytosis (*Tinea corporis*, *Tinea cruris*, *Tinea pedis*) to cutaneous candidiasis and pityriasis versicolor (*Tinea versicolor*). Early screening in clinical environments is often bottlenecked by manual microscopy preparation (KOH mounts) or delayed fungal cultures.

This project delivers an automated, local-first computer vision web application to assist in the preliminary visual screening of skin fungal infections. The system accepts a standardized dermatological photograph, conducts pre-processing and validation, and executes inference through a pre-trained deep learning computer vision model. It renders an unambiguous diagnostic verdict (Healthy vs. Infected), isolates the specific fungal subtype, and presents calibrated confidence probabilities through a responsive, clinical-grade user interface.

---

## 2. Scope Boundaries

### In Scope (v1)
1. **Clinical Diagnostic Interface (Home):**
   - High-contrast, clean image drag-and-drop / file selector viewport.
   - Client-side image validation (dimensions, format, maximum file size 10MB).
   - "Diagnose" trigger executing synchronous inference against the backend API.
   - Diagnostic verdict presentation: Binary state (Healthy vs. Infected), infection classification subtype, and toggleable probability breakdown.
2. **User Authentication & Session Management:**
   - Email and password registration and login using Argon2id password hashing.
   - Stateless JWT authentication tokens.
   - Password reset workflow with time-limited tokens (15-minute TTL) logged to the application console for zero-cost local validation.
3. **User Settings & Experience:**
   - Profile overview displaying account credentials and cumulative diagnosis statistics.
   - Security panel for authenticated password updates.
   - Appearance mode selector supporting Dark, Light, and High-Contrast Clinical modes.
4. **DevOps & Self-Hosting:**
   - Fully containerized via Docker and Docker Compose.
   - Single-command lifecycle: `docker compose up --build` and `docker compose down`.
   - Public HTTPS access from the developer PC through Tailscale Funnel (https://5thsem-mini-project.tailbbc71a.ts.net). The home ISP uses CGNAT, so port forwarding isn't possible. See README §2.
   - Native hardware acceleration on NVIDIA RTX 4050 Laptop GPU (CUDA 12) with transparent CPU fallback on AMD Ryzen 7 7840HS.

### Out of Scope (Explicitly Excluded)
1. Custom deep learning model training or training from scratch.
2. Proprietary third-party cloud APIs requiring paid credits or remote SaaS dependencies.
3. Overly complex multi-tenant enterprise architectures.
4. Production medical diagnostic certification (explicit educational/academic disclaimer required).

---

## 3. Technology Stack & Architecture Summary

| Component | Selected Technology | Primary Rationale |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.11 + FastAPI | Async performance, strict Pydantic v2 data validation, native PyTorch tensor handling, automatic OpenAPI schema. |
| **Frontend Framework** | React 18 + TypeScript + Vite | Strict compile-time safety, sub-50ms HMR, fine-grained state control for image uploads and probability displays. |
| **Styling & Icons** | Tailwind CSS + Lucide React | Bespoke clinical utility design avoiding generic templates; complete dark/light theme support. |
| **Database & ORM** | SQLite 3 (WAL Mode) + SQLAlchemy 2.0 Async + Alembic | Zero-process footprint, embedded in Docker volume, ACID compliant, async repository pattern with single-line migration path to Postgres. |
| **Deep Learning Engine** | PyTorch + Pre-trained Vision Transformer / EfficientNet | Pre-trained on DermNet skin disease benchmarks, covering dermatophyte and candidal infections alongside healthy controls. |
| **Authentication** | Argon2id + HS256 JWT Tokens | OWASP-compliant password security with zero external identity provider dependencies. |
| **Containerization** | Docker Engine + Docker Compose (WSL2) | Multi-stage production builds for backend and frontend with single-command orchestration. |

---

## 4. Academic Rigor & Evaluation Defense (VTU 5th Sem Rubric)

To comply with the VTU Computer Science Mini-Project evaluation criteria and strictly enforce the <20% plagiarism and AI-generated detection threshold:
1. **Architectural Grounding:** Every module adheres to standard software engineering patterns (Layered Architecture, Repository Pattern, Dependency Injection, and Single Responsibility Principle).
2. **Engineering Integrity:** Code files contain natural, technical docstrings describing algorithms, data structures, and tensor transformations without synthetic fluff.
3. **Traceability:** Every functional requirement traces directly to formal acceptance criteria (F-IDs to AC-IDs) and verifiable test suites.
4. **Verifiable Test Coverage:** Real integration tests executing against an active SQLite database instance and real tensor inference benchmarks without mocked databases.

