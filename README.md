# Skin Fungal Infection Detection Using Deep Learning

5th Semester B.Tech Computer Science & Engineering Mini-Project (VTU).

Local-first clinical screening web application that validates skin photographs through a three-stage computer vision pipeline and outputs diagnostic verdicts (`HEALTHY`, `INFECTED`, `NON_SKIN`, or `NEEDS_CLOSEUP`), calibrated six-class probability distributions, and structured clinical cure plans.

---

## Architecture & Core Capabilities

* **Stage 1 — Optical Skin Presence & Framing Gate:** `TinyCLIP-ViT-40M-32` zero-shot screening paired with Fitzpatrick-inclusive YCbCr/RGB spatial coverage analysis rejects non-skin inputs (diagrams, screenshots, objects, animals) and warns when distant/low-detail exposures require a close-up recapture.
* **Stage 2 & 3 — Four-Signal Pathology Consensus:** Fuses `LaurianeMD/vit-skin-disease`, `dinov2-base-finetuned-dermnet`, `TinyCLIP` pathology prompts, and optical erythema/margin biomarkers (`SkinFungalClassifierNet`) across six classes:
  * Healthy Skin (Normal Control)
  * *Tinea Corporis* (Body Ringworm)
  * *Tinea Pedis* (Athlete's Foot)
  * *Tinea Cruris* (Jock Itch)
  * Cutaneous Candidiasis
  * *Tinea Versicolor* (Pityriasis Versicolor)
* **Recommended Cure Plan Dossier:** Surfaces OTC topical ointments, physician-prescription oral antifungal options, ordered treatment timelines, hygiene containment steps, and clinical disclaimers.
* **Backend:** FastAPI, PyTorch, HuggingFace Transformers, SQLAlchemy 2.0 Async (`sqlite+aiosqlite` in WAL mode), Argon2id, PyJWT.
* **Frontend:** React 18, TypeScript (strict), Vite, Tailwind CSS with Clinical Daylight and Dermatoscope Dark themes (`docs/DESIGN.md`).

---

## Quick Start (Local Docker Compose)

```bash
docker compose up --build
```

* Frontend UI: `http://localhost:3000`
* Backend API & Swagger Docs: `http://localhost:8000/docs`

---

## Local Development

### Backend (`Python 3.11+`)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend (`Node.js 20+`)

```bash
cd frontend
npm ci
npm run dev
```

---

## Vercel + GitHub Deployment Guide

### 1. Host Frontend on Vercel
Vercel builds and serves the React/Vite static bundle cleanly:

1. Import this GitHub repository in the Vercel Dashboard.
2. Vercel auto-detects [`vercel.json`](vercel.json) (or you can set **Root Directory** to `frontend`, which uses [`frontend/vercel.json`](frontend/vercel.json)).
   * **Build Command:** `cd frontend && npm ci && npm run build` (or `npm run build` if Root Directory is `frontend`)
   * **Output Directory:** `frontend/dist` (or `dist` if Root Directory is `frontend`)
3. Add the Environment Variable in Vercel when connecting a live backend:
   * `VITE_API_BASE_URL=https://<your-backend-host>`

### 2. Host Backend (`backend/`) Separately
Because the backend loads PyTorch, Transformers, and ~988 MB of pretrained HuggingFace checkpoints (`TinyCLIP`, `ViT`, `DINOv2`) plus SQLite WAL persistence, it exceeds Vercel's 250 MB serverless function bundle limit and requires a Docker-compatible container host (such as **Hugging Face Spaces Docker SDK**, **Render**, **Railway**, or a VPS running `backend/Dockerfile`).

CORS is pre-configured via `CORS_ORIGIN_REGEX=https://.*\.vercel\.app` in [`backend/app/core/config.py`](backend/app/core/config.py) so your Vercel deployment can call the hosted backend directly.

---

## Verification Commands

```bash
# Backend tests, strict type checking, and lint
cd backend
pytest tests/ -v
mypy --strict app tests
ruff check app tests

# Frontend strict type checking and production bundle
cd frontend
npx tsc --noEmit
npm run build
```
