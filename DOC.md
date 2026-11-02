# Engineering Standards & Documentation Rules (DOC.md)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Role:** Lead Principal Software Architect & Solo Developer  
**Target:** VTU 5th Semester B.Tech Computer Science and Engineering Mini-Project  
**Status:** Mandatory Engineering Policy & Operational Manual  

---

## 1. Documentation Maintenance Rules

1. **Docs are the Single Source of Truth:**
   If implementation code and documentation disagree at any time, stop and ask. Never assume code overrides the architectural specification.

2. **Synchronized Documentation Updates:**
   Any modification to data schemas, API interfaces, or system architecture requires updating the corresponding documentation file (`docs/DATA_MODEL.md`, `docs/API.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`) in the exact same pull request/commit.

3. **Architectural Decisions Require ADRs:**
   Any architectural, infrastructure, or technology stack change must be preceded by a formal Architectural Decision Record in `docs/decisions/ADR-000N-<slug>.md`.

4. **Milestone Progression & Checklists:**
   After completing each milestone:
   - Check off completed items in `docs/MILESTONES.md`.
   - Update any affected documentation to reflect the new capabilities.
   - Verify that test suites and demonstration targets are satisfied.

5. **Strict Requirement Governance:**
   Never silently alter, omit, or re-scope a requirement. If a requirement proves infeasible or ambiguous, propose the modification formally and await explicit approval.

---

## 2. Project Overview & Primary Constraints

This project is an automated dermatological screening application that accepts skin photographs and classifies whether the skin is infected with a human fungal infection (and its specific subtype) or healthy, presenting calibrated confidence scores.

### Absolute Invariants
* **Strictly Free Tier:** Zero paid third-party APIs or cloud subscriptions.
* **No Custom Training:** Never train a model from scratch or execute custom fine-tuning loops; load a verified pre-trained dermatology vision checkpoint.
* **Strictly Non-Generic UI:** Avoid cookie-cutter SaaS templates, generic purple/inter styling, and AI dashboard looks. Implement a bespoke clinical utility interface.
* **Academic Integrity (<20% AI & Plagiarism Limit):** Code and documentation must reflect authentic, idiomatic computer science engineering adhering to VTU guidelines.
* **Single Command Operations:**
  * Start: `docker compose up --build`
  * Stop: `docker compose down`

---

## 3. Development Commands & Environment

### Docker Lifecycle
```bash
# Build and run full application stack (Frontend :3000, Backend :8000)
docker compose up --build

# Run in detached background mode
docker compose up -d

# View live application logs
docker compose logs -f backend

# Clean shutdown
docker compose down
```

### Backend (Python 3.11+ / FastAPI)
```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1

# Install dependencies
pip install -r backend/requirements.txt

# Run development server with live reload
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# Strict Type Checking (Mandatory in CI)
mypy --strict backend/app

# Linting & Formatting
ruff check backend/app
ruff format backend/app

# Run Test Suite (Zero-Mock Database Integration)
pytest backend/tests -v
```

### Frontend (React 18 / TypeScript / Vite)
```bash
cd frontend

# Install dependencies
npm install

# Run development server with HMR
npm run dev

# Strict TypeScript Compilation Check
npm run typecheck  # or npx tsc --noEmit

# Linting & Formatting
npm run lint
npm run format

# Production Build
npm run build
```

---

## 4. Engineering Guidelines & Coding Standards

### Backend Architecture
* **Directory Structure:**
  ```
  backend/
  ├── app/
  │   ├── api/v1/         # Route endpoints (auth, diagnose, users, health)
  │   ├── core/           # Config, security (Argon2id, JWT), exceptions, envelopes
  │   ├── models/         # SQLAlchemy 2.0 ORM database models
  │   ├── schemas/        # Pydantic v2 validation DTOs
  │   ├── services/       # Domain business logic & PyTorch model manager
  │   └── main.py         # FastAPI application entrypoint
  ├── tests/              # Unit & integration tests
  └── requirements.txt
  ```
* **Strict Typing:** All function arguments and return types must be explicitly annotated. No untyped dictionaries or `Any` escape hatches.
* **Database Tests Invariant:** Do not mock the database in integration tests. Run tests against an in-memory or transient SQLite WAL database instance.
* **Error Handling:** Raise typed domain exceptions (`AppError` subclasses). Global exception handlers map them to `{ success: false, error: { code, message, details, timestamp } }`.

### Frontend Architecture
* **Directory Structure:**
  ```
  frontend/
  ├── src/
  │   ├── assets/         # Medical badges, icons, static illustrations
  │   ├── components/     # Modular UI elements (Dropzone, ResultCard, Gauge, Navbar)
  │   ├── pages/          # Home (Diagnostic Lab), Settings, Auth (Login, Reset)
  │   ├── services/       # Typed Axios / Fetch API client wrappers
  │   ├── types/          # Shared TypeScript interfaces & DTOs
  │   └── App.tsx
  ├── tailwind.config.js
  └── vite.config.ts
  ```
* **Design Identity:** Custom clinical utility palette:
  * Backgrounds: Deep Slate `#0f172a`, Off-White `#f8fafc`
  * Primary Accent: Medical Teal `#0d9488`
  * Status Colors: Healthy Emerald `#059669`, Infection Alert Amber `#d97706`, Urgent Crimson `#dc2626`

---

## 5. Git & Commit Hygiene
* **Conventional Commits:** Prefix all commit messages with standard tokens:
  * `feat:` New user-facing functionality.
  * `fix:` Bug resolution (reference entry in `docs/ERRORS.md`).
  * `docs:` Documentation updates.
  * `refactor:` Code improvements without behavioral changes.
  * `test:` Unit or integration test additions.
* **One PR Per Milestone:** Deliver atomic pull requests corresponding directly to milestones `M0` through `M4`.
