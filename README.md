# Skin Fungal Infection Detection Using Deep Learning

5th Semester B.Tech Computer Science & Engineering Mini-Project (VTU).

Local-first clinical screening web application that validates skin photographs through a three-stage computer vision pipeline and outputs diagnostic verdicts (`HEALTHY`, `INFECTED`, `NON_FUNGAL`, `NON_SKIN`, or `NEEDS_CLOSEUP`), calibrated six-class probability distributions, and structured clinical cure plans.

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
* **Live condition summaries (M5):** Each plan adds an attributed patient-education summary from the U.S. National Library of Medicine's **MedlinePlus Connect** (by ICD-10 code, cached 7 days, offline fallback to the curated plan). Doses stay curated.
* **Patient notes (M5):** Optional ticks (pregnant/breastfeeding, liver disease, diabetes, child under 12, other medication) highlight the plan's existing warnings that apply; nothing new is generated.
* **Verified accounts (M5):** DNS-checked emails at sign-up. With a Brevo key configured, a mailbox confirmation link is required and reset links arrive by email (see *Email delivery* below).
* **Inference safeguards:**
  * A `NON_FUNGAL` verdict for abnormal lesions without convincing fungal evidence: no fungal label, no antifungal plan, and a dermatologist recommended.
  * A body-site check, so foot-only Tinea Pedis can't be reported on a chest photo.
  * A TinyCLIP veto, so flat logos and drawings can't pass as skin.
* **Drug information links:** Every medicine in a cure plan links to its official MedlinePlus drug page (looked up live by RxNorm code). Doses and schedules are curated by the project team, and the UI says so.
* **Audit log & accounts:** "Clear all" for your own screening history (with confirmation); show/hide toggle on every password field.
* **Capture-quality gate (M5):** The browser and server both reject photos that are too small, dark, washed out or blurry (variance of the Laplacian), with retake hints. "Run screening anyway" lets the user proceed knowingly, and the result discloses the overridden warnings.
* **Backend:** FastAPI, PyTorch, HuggingFace Transformers, SQLAlchemy 2.0 Async (`sqlite+aiosqlite` in WAL mode), Argon2id, PyJWT.
* **Frontend:** React 18, TypeScript (strict), Vite, Tailwind CSS with Clinical Daylight and Dermatoscope Dark themes (`docs/DESIGN.md`).

---

## Quick Start (Local Docker Compose)

```bash
cp .env.example .env    # then set SECRET_KEY: python -c "import secrets; print(secrets.token_hex(32))"
docker compose up --build
```

`SECRET_KEY` signs login tokens. Compose refuses to start without it, and the backend refuses to run in production with the default or a short key. `.env` is git-ignored; never commit it.

### Email delivery (optional, Brevo)
1. Create a free account at [brevo.com](https://www.brevo.com). Under **Senders, Domains & Dedicated IPs → Senders**, add and verify the address mail should come from.
2. Create an API key under **SMTP & API → API Keys**.
3. In `.env`, set `BREVO_API_KEY=<key>`, `EMAIL_SENDER=<verified address>` and `PUBLIC_APP_URL=<public site URL>` (the Funnel URL), then `docker compose up -d backend`.

With both values set, new accounts must click the emailed confirmation link before signing in, and password-reset links are emailed. Leave `BREVO_API_KEY` empty to keep the no-email behaviour: tokens go to `docker logs skin_fungal_backend`, and are returned by the API only in development. Mail sent from a free-mail address (e.g. Gmail) without your own domain may land in spam, so tell users to check there.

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

### 2. Host the Full Stack on Your Own PC (Tailscale Funnel)
**Live URL:** https://5thsem-mini-project.tailbbc71a.ts.net

The complete application (frontend + AI backend + SQLite WAL) runs on the developer's Windows PC and is published through **Tailscale Funnel**. The home connection (Airtel broadband) sits behind ISP-level **CGNAT**, so no inbound port can be opened. Funnel avoids this by making an *outbound* connection to Tailscale's relays:

```
Visitor ──HTTPS──▶ Tailscale Funnel relay ──(outbound tunnel)──▶ tailscaled on the PC
        (TLS ends on the PC) ──HTTP──▶ caddy-tunnel :8080 ──▶ frontend (Nginx) / backend (FastAPI)
```

```bash
docker compose up -d                                  # backend + frontend
docker compose --profile tunnel up -d caddy-tunnel    # plain-HTTP Caddy on 127.0.0.1:8080 (Caddyfile.tunnel)
tailscale funnel --bg 8080                            # publish https://<machine>.<tailnet>.ts.net
tailscale funnel status                               # check it
tailscale funnel --https=443 off                      # take the site offline
```

* **One-time setup:** install Tailscale for Windows (`winget install --id Tailscale.Tailscale -e --source winget`) and sign in. The first `funnel` run prints a link to enable HTTPS and Funnel for the tailnet. The public hostname is the Tailscale machine name.
* **Why Caddy runs in plain HTTP:** Funnel already terminates TLS with a valid certificate for the `ts.net` name. If Caddy also redirected to HTTPS, requests would loop, and it can't get its own certificate anyway. [`Caddyfile.tunnel`](Caddyfile.tunnel) keeps the same routes as [`Caddyfile`](Caddyfile), minus HTTPS.
* **Security:** the tunnel is outbound-only, so no router port forwarding or host-firewall inbound rule is needed. `caddy-tunnel` binds to `127.0.0.1` only.
* **The PC must stay awake.** In Modern Standby the Docker VM freezes and the site goes down. Set "When plugged in, put my device to sleep after" to **Never** (`powercfg /change standby-timeout-ac 0`).
* **Vercel:** point `VITE_API_BASE_URL` at the `ts.net` URL. CORS already accepts `*.vercel.app` origins.
* **Testing:** use a normal browser or a phone. The in-app browser pane in the Claude desktop app blocks the page's own script requests and shows a blank page; that's a limit of that pane, not of the site.

#### Alternative: DuckDNS + Caddy HTTPS (requires a public IPv4)
`docker compose --profile duckdns up -d` serves `https://5thsem-mini-project.duckdns.org` with automatic Let's Encrypt certificates ([`Caddyfile`](Caddyfile)). This **does not work on this connection**. Let's Encrypt validation timed out on ports 80 and 443, and a traceroute showed the home router doesn't own the public IP (CGNAT). It only becomes usable with a public or static IPv4 from the ISP, plus a router port forward of TCP 80/443 to the PC and a host-firewall rule. Norton 360 is the active firewall on this PC, so the rule must allow `com.docker.backend.exe`. Don't run it at the same time as Funnel.

### 3. Alternative Cloud Backend Host (`backend/`)
Because the backend loads PyTorch, Transformers, and ~988 MB of pretrained HuggingFace checkpoints (`TinyCLIP`, `ViT`, `DINOv2`) plus SQLite WAL persistence, it exceeds Vercel's 250 MB serverless function bundle limit. If not self-hosting on your PC, deploy `backend/` on a Docker-capable service (such as **Hugging Face Spaces Docker SDK**, **Render**, or **Railway** using [`backend/Dockerfile`](backend/Dockerfile)).

CORS is pre-configured via `CORS_ORIGIN_REGEX=https://.*\.(vercel\.app|duckdns\.org)` in [`backend/app/core/config.py`](backend/app/core/config.py).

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
