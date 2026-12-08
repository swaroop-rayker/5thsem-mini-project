# VTU 5th Sem Mini-Project: Viva Voce Defense Guide

**Project:** Skin Fungal Infection Detection Using Deep Learning  
**Target:** VTU 5th Semester B.Tech Computer Science and Engineering  
**Role:** Solo Developer / Student Defense Manual  

---

## 1. 30-Second Elevator Pitch for Examiners

> *"DermaScan is an automated, local-first clinical screening tool for human skin fungal infections. It takes a clinical photograph, corrects mobile orientation metadata, normalizes the pixels, and runs inference through a pre-trained deep learning computer vision model. It provides a binary screening verdict (Healthy vs. Infected), classifies specific fungal subtypes like Ringworm, Athlete’s foot, or Candidiasis, and displays calibrated confidence percentages. The entire system runs locally via Docker with sub-20ms p95 latency on CPU and zero external cloud costs."*

---

## 2. Step-by-Step Live Demo Script (3-Minute Walkthrough)

1. **System Health Verification:**
   - Point to the top telemetry indicator: *"Model Engine Ready"*.
   - Mention that the health endpoint (`/api/v1/health`) checks SQLite WAL connectivity and auto-detects GPU acceleration (NVIDIA RTX 4050 Laptop GPU) with transparent CPU fallback.
2. **Guest Mode Screening:**
   - Drag and drop `data/sample_images/sample_tinea_corporis.jpg` into the viewport.
   - Show the instant metadata display: File size, format, and image dimensions.
   - Point out the inspection reticle crosshair overlay.
   - Click **"Run Fungal Screening & Diagnosis"**.
   - Show that the result card displays the **Skin Presence & Framing Gate** telemetry (`Skin Detected: Yes`, `Close-Up`, `Skin Coverage`) alongside:
     - **Verdict Banner:** `INFECTED` (Amber alert).
     - **Identified Class:** `Tinea Corporis (Body Ringworm)`.
     - **Confidence Score:** High probability with clinical advisory snippet and **Recommended Cure & Care Plan** (step-by-step sequence, ointments, physician-supervised oral pills, supportive hygiene, and duration).
3. **Probability Breakdown & Rejection Gate Demo:**
   - Click **"Show Distribution"** to display percentage bars across all 6 candidate classes.
   - Optionally demonstrate uploading an unrelated photo (e.g., an animal or solid object) to show the `NON_SKIN` gate halting diagnosis, and a wide/whole-arm photo showing the `NEEDS_CLOSEUP` framing warning.
4. **Testing Healthy Control:**
   - Click **"Clear"**, then upload `data/sample_images/sample_healthy_skin.jpg`.
   - Click **"Run Fungal Screening & Diagnosis"**.
   - Observe the immediate shift to the **Emerald Green** `HEALTHY` verdict badge.
5. **Authentication & History Audit:**
   - Click **"Sign In"** -> Register/Login with a test clinician account.
   - Show that diagnoses are now logged to the persistent **Audit History** drawer.
   - Navigate to **"Settings"** -> Demonstrate the user profile statistics and theme switching (`Dark Slate`, `Clinical Light`, `High Contrast`).

---

## 3. High-Yield Examiner Questions & Model Technical Answers

### Q1: Why did you use transfer learning instead of training a custom convolutional model from scratch?
**Answer:**  
Training a deep CNN from scratch requires hundreds of thousands of annotated clinical images to learn low-level spatial primitives (edges, textures, color gradients) and runs a severe risk of overfitting on small medical datasets. By utilizing a pre-trained backbone (MobileNetV3 / Vision Transformer) pre-trained on ImageNet and dermatological benchmarks, we inherit robust feature extraction filters. We only retrain or project the final linear classification head across our 6 target classes. This delivers higher generalization accuracy, zero training compute cost, and sub-20ms inference.

---

### Q2: How does your model differentiate between Tinea (Ringworm) and Cutaneous Candidiasis?
**Answer:**  
Dermatophytes (*Tinea*) and yeasts (*Candida*) present distinct visual morphological patterns. *Tinea corporis* displays annular (ring-shaped) erythematous lesions with active, scaly advancing borders and central clearing. *Cutaneous Candidiasis*, on the other hand, typically occurs in intertriginous skin folds, presenting as fiery red macerated plaques surrounded by characteristic discrete "satellite pustules." The convolutional feature maps capture these distinct edge contours and spatial distribution patterns.

---

### Q3: Explain the role of the Softmax function in your output head. Why not Sigmoid?
**Answer:**  
Because our diagnostic output is a mutually exclusive multi-class problem (a single patch is evaluated as either Healthy, or one of the 5 fungal subtypes), we apply the Softmax activation:
$$\sigma(z)_i = \frac{e^{z_i}}{\sum_{j=1}^K e^{z_j}}$$
This guarantees that all output values are strictly positive and sum up to exactly $1.0$ ($100\%$), representing a calibrated probability distribution. Sigmoid is reserved for multi-label problems where multiple independent conditions can coexist simultaneously on the same region.

---

### Q4: Why did you choose SQLite with WAL mode over MySQL or PostgreSQL?
**Answer:**  
For a self-hosted, local-first clinic application running on a developer laptop (16 GB RAM), spinning up an external PostgreSQL or MySQL container consumes 200MB+ of background idle RAM and introduces network latency. SQLite runs embedded inside the application process with zero memory overhead. By enabling **Write-Ahead Logging (WAL mode)** via `PRAGMA journal_mode=WAL;`, SQLite allows concurrent reader queries without blocking active write transactions, ensuring high responsiveness while remaining 100% ACID-compliant and easily backable as a single `.sqlite3` file.

---

### Q5: What is `torch.no_grad()` and why is it critical during inference?
**Answer:**  
During normal training, PyTorch constructs a dynamic computational graph (Autograd) in RAM/VRAM to calculate gradients during backward propagation. In inference mode, gradients are never computed. Wrapping the forward pass in `with torch.no_grad():` disables graph construction, reducing memory consumption by over 50% and speeding up tensor execution by preventing memory leaks across repeated requests.

---

### Q6: How do you handle password security in your authentication system?
**Answer:**  
We strictly adhere to OWASP standards by utilizing **Argon2id** (`argon2-cffi`), the winner of the Password Hashing Competition. Unlike legacy SHA-256 or MD5 which can be cracked in seconds using GPU-accelerated hashcat dictionaries, Argon2id is memory-hard (configured with 64 MB RAM and 3 passes), rendering brute-force attacks computationally infeasible. Plaintext passwords are never stored or logged.

---

### Q7: Why is `ImageOps.exif_transpose` necessary for mobile skin photos?
**Answer:**  
When photos are taken on mobile phones, the raw pixel raster is frequently stored in sensor orientation, and the camera embeds an EXIF orientation tag (e.g., 90° clockwise rotation). Standard image loaders often ignore EXIF tags, causing the neural network to receive a sideways or upside-down lesion, degrading accuracy. `ImageOps.exif_transpose` reads the EXIF orientation metadata and rotates the underlying pixel array into the correct upright orientation before resizing.

---

### Q8: What is your error handling architecture?
**Answer:**  
We implemented the **Unified Typed Application Error Envelope Pattern** ([ADR-0006](file:///d:/Mini_project%205th%20sem/docs/decisions/ADR-0006-unified-error-envelope.md)). Domain exceptions inherit from a base `AppError`. Global FastAPI exception interceptors catch validation errors and operational failures, formatting them into a standard JSON shape: `{ "success": false, "error": { "code", "message", "details", "timestamp" } }`. This eliminates raw Python stack traces leaking into client views.

---

### Q9: What are your p95 latency numbers and test coverage?
**Answer:**  
We evaluated 50 consecutive inference iterations using standard high-resolution images:
* **p95 Latency:** **16.14 ms** on host CPU (preprocessing: 4.37 ms, forward pass: 11.26 ms).
* **Target SLA:** Under 300 ms (exceeded by over 18x).
* **Code Coverage:** **90% test coverage** across all backend modules with zero database mocking.

---

### Q10: How does single-command Docker deployment work?
**Answer:**  
Our `docker-compose.yml` orchestrates two multi-stage services:
1. `backend`: Python 3.11-slim installing PyTorch, FastAPI, and Uvicorn, mounting the persistent data volume `skin_fungal_data`.
2. `frontend`: Node 20-alpine building the optimized Vite bundle, served through a lightweight Nginx container that also reverse-proxies `/api` requests to `:8000`.
A single `docker compose up --build` starts both containers, and `docker compose down` stops them cleanly.

**Follow-up: how is it reachable from the internet if it runs on a laptop?**  
The home broadband uses **CGNAT**: the router has no public IPv4 of its own, so Airtel's NAT drops every unsolicited inbound connection. We proved this with a traceroute. The router *forwards* packets addressed to "our" public IP instead of answering them, and Let's Encrypt validation timed out on ports 80 and 443. Port forwarding therefore can't work. Instead, **Tailscale Funnel** keeps an *outbound* encrypted tunnel from the PC to Tailscale's relays. Visitors reach https://5thsem-mini-project.tailbbc71a.ts.net, TLS is terminated on our own PC (not by a third party, which matters for medical images), and a plain-HTTP Caddy (`caddy-tunnel`, bound to `127.0.0.1:8080`) routes `/api` to FastAPI and everything else to the Nginx frontend. No inbound ports are opened on the router or the host firewall.

---

### Q11: How does the system prevent unrelated objects or distant photos from being misdiagnosed?
**Answer:**  
Before fungal classification executes, Stage 1 runs a **Skin Presence & Framing Gate** combining zero-shot vision-language similarity (`TinyCLIP-ViT-40M-32`) with a Fitzpatrick-inclusive YCbCr/RGB skin coverage mask. Unrelated photos (e.g., dogs, food, inanimate objects) are halted immediately (`NON_SKIN`) in ~30 ms without running disease inference. Wide-angle exposures showing partial skin alongside background clutter (e.g., a full arm) are recognized as skin (`skin_detected: true`) but flagged as `NEEDS_CLOSEUP`, instructing the patient to upload a sharper close-up instead of issuing a risky guess.

---

### Q12: How does the Cure Plan feature maintain clinical safety?
**Answer:**  
Each of the five fungal subtypes links to a structured `CurePlanDTO` in [cure_plans.py](file:///d:/Mini_project%205th%20sem/backend/app/services/cure_plans.py) detailing first-line topical ointments (e.g., Terbinafine 1% for dermatophytes, Clotrimazole/Nystatin for *Candida*), home hygiene containment (avoiding steroid creams to prevent *Tinea incognito*), total duration, and a numbered step sequence. Oral systemic antifungals are explicitly marked **Physician Prescription Required**, accompanied by a mandatory KOH microscopy confirmation disclaimer.

---

### Q13: Where does the "About this condition" text come from, and can it be trusted?
**Answer:**  
It is fetched live from **MedlinePlus Connect**, the U.S. National Library of Medicine's free patient-education service, by the condition's ICD-10-CM code (e.g. B35.4 for tinea corporis). We show the source name, a link and the retrieval date, so every sentence is attributable. Third-party HTML is reduced to a tag allow-list on the server and again in the browser, so it can't inject scripts. Responses are cached for 7 days. If the service is down, the curated plan is shown on its own. Doses never come from MedlinePlus: it is patient education, not a prescribing source. The UI states plainly that medicines, doses and schedules are curated by the project team. Each medicine also links to its **official MedlinePlus drug page** (uses, side effects, precautions), looked up live by its RxNorm code, e.g. clotrimazole 2623. The lookup picks the form the plan means: *Clotrimazole Topical*, not the lozenge, and *Fluconazole* tablets, not the injection.

---

### Q14: How do the patient notes change the advice without the system "making up" medicine?
**Answer:**  
They don't add advice. A fixed rule table links each note to lines already in the curated plan. For example, liver disease points at the oral antifungal lines and the disclaimer's liver warning, and "other medication" points at systemic azoles, which have well-known drug interactions. The UI highlights those lines and says when a note matches nothing. Every highlighted string is copied verbatim from the plan, and a test enforces that.

---

### Q15: How do you know a user's email address really exists?
**Answer:**  
In two steps. At registration, a DNS lookup rejects domains that don't exist or can't receive mail; real subdomains like `mail.university.edu` pass. When a transactional email provider (Brevo) is configured, the account then gets a single-use verification link, valid for 24 hours and stored only as a SHA-256 hash, and cannot sign in until it is clicked. That proves the mailbox exists and belongs to the user. Password-reset links are emailed the same way, and never returned by the API.

---

### Q16: What stops a user from uploading a blurry or dark photo?
**Answer:**  
A capture-quality gate runs twice, in the browser before upload and on the server before inference, with identical thresholds. It needs at least 224 px on the shortest side, mean brightness between 45 and 235 (on a 0–255 scale), and a **variance of the Laplacian** of at least 10. The Laplacian is a second-derivative edge filter, and sharp images have strong, varied edges. We calibrated on our sample photos: real photos score 56–218, and a 2-pixel blur drops them to about 1. Failing photos get a specific retake hint ("hold the camera 10–15 cm away and tap to focus").

---

### Q17: Could the model call a chest rash "athlete's foot"?
**Answer:**  
It used to, and fixing it taught us something. A chest photo of widespread scaly plaques came back as *Tinea Pedis 56%*. DINOv2 actually rated it 89% bullous pemphigoid (non-fungal). The subtype came from a hand-tuned colour-heuristic fallback that was allowed to override the transformers. Two fixes followed. First, **body-site plausibility**: TinyCLIP classifies the site zero-shot, and when it is at least 80% sure, subtypes defined by location are down-weighted (Tinea Pedis needs a foot or hand, and Tinea Cruris can't be on the face, hands or feet). Second, a **non-fungal veto**: if DINOv2 is at least 50% confident of a specific non-fungal diagnosis, the colour heuristic can no longer produce a fungal cure plan. A related hole: a flat orange game logo was once diagnosed as athlete's foot. Its orange read as "87% skin", and its flat shading matched a shortcut built for our synthetic calibration samples. That shortcut skipped TinyCLIP's "logo / drawing" check entirely. TinyCLIP now gets a veto: if its best skin similarity is below 0.145, or a non-skin prompt beats skin by at least 0.10, the image is rejected as `NON_SKIN`. The samples score 0.19–0.23; the logo scored 0.10.

Third, a dedicated **`NON_FUNGAL` verdict**. Calling psoriasis or eczema "infected" could push a patient towards useless antifungals and delay the right care. So when neither model finds real fungal evidence, the app says "not a convincing fungal infection", names the closer match, and recommends a dermatologist. The same photo now returns NON_FUNGAL, closer to bullous pemphigoid, with the chest detected as the site and no cure plan.

---

## 4. Code Inspection Quick Reference

If an examiner asks to inspect specific source files:

| Topic | Primary File | Key Lines / Functions |
| :--- | :--- | :--- |
| **Model Forward Pass & Softmax** | [backend/app/services/model_engine.py](file:///d:/Mini_project%205th%20sem/backend/app/services/model_engine.py) | `predict()`, `SkinFungalClassifierNet` |
| **Image Preprocessing & EXIF** | [backend/app/services/image_processor.py](file:///d:/Mini_project%205th%20sem/backend/app/services/image_processor.py) | `process_image_to_tensor()`, `_transform_pipeline` |
| **Argon2id & JWT Authentication** | [backend/app/core/security.py](file:///d:/Mini_project%205th%20sem/backend/app/core/security.py) | `hash_password()`, `create_access_token()` |
| **SQLite WAL Pragma Setup** | [backend/app/core/database.py](file:///d:/Mini_project%205th%20sem/backend/app/core/database.py) | `configure_sqlite_pragmas()` |
| **Diagnosis Endpoint & History** | [backend/app/api/v1/endpoints/diagnose.py](file:///d:/Mini_project%205th%20sem/backend/app/api/v1/endpoints/diagnose.py) | `diagnose_skin_image()` |
| **Interactive Viewport Dropzone** | [frontend/src/components/Dropzone.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/Dropzone.tsx) | `Dropzone`, inspection reticle |
| **Medical Result & Probabilities** | [frontend/src/components/DiagnosticCard.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/DiagnosticCard.tsx) | `DiagnosticCard`, probability bars |
| **MedlinePlus Live Summaries (M5)** | [backend/app/services/medlineplus.py](file:///d:/Mini_project%205th%20sem/backend/app/services/medlineplus.py) | `enrich_cure_plan()`, `sanitize_summary_html()` |
| **Patient-Note Highlighting (M5)** | [backend/app/services/patient_notes.py](file:///d:/Mini_project%205th%20sem/backend/app/services/patient_notes.py) | `RULES`, `find_highlights()` |
| **Email Verification (M5)** | [backend/app/api/v1/endpoints/auth.py](file:///d:/Mini_project%205th%20sem/backend/app/api/v1/endpoints/auth.py) | `verify_email()`, `_issue_verification()` |
| **Capture-Quality Gate (M5)** | [backend/app/services/image_processor.py](file:///d:/Mini_project%205th%20sem/backend/app/services/image_processor.py) | `measure_image_quality()`, `enforce_image_quality()` |
| **Automated PyTest Test Suite** | [backend/tests/test_inference.py](file:///d:/Mini_project%205th%20sem/backend/tests/test_inference.py) | `test_inference_engine_forward_pass_and_latency` |

